#!/usr/bin/env python3
"""
Markdown + Mermaid → PDF 导出脚本
用法：python docs/export_pdf.py
输出：docs/simulation_speedup_analysis.pdf
"""

import os
import re
import subprocess
import tempfile
import json
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent
MD_FILE    = SCRIPT_DIR / "simulation_speedup_analysis.md"
OUT_PDF    = SCRIPT_DIR / "simulation_speedup_analysis.pdf"
CHROME     = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"

# 这些图类型体量大，单独占一页
LARGE_DIAGRAM_TYPES = {"flowchart", "graph", "sequencediagram", "mindmap", "gantt"}


def render_mermaid(code: str, index: int, tmp_dir: str) -> str:
    """用 mmdc 把 mermaid 代码渲染成 SVG，返回 SVG 内容字符串"""
    puppeteer_cfg = os.path.join(tmp_dir, "puppeteer.json")
    with open(puppeteer_cfg, "w") as f:
        json.dump({
            "args": ["--no-sandbox", "--disable-setuid-sandbox"],
            "executablePath": CHROME
        }, f)

    in_file  = os.path.join(tmp_dir, f"diagram_{index}.mmd")
    out_file = os.path.join(tmp_dir, f"diagram_{index}.svg")

    with open(in_file, "w", encoding="utf-8") as f:
        f.write(code)

    result = subprocess.run(
        ["npx", "--yes", "@mermaid-js/mermaid-cli@latest",
         "-i", in_file, "-o", out_file,
         "--puppeteerConfigFile", puppeteer_cfg,
         "--backgroundColor", "white"],
        capture_output=True, text=True, timeout=120
    )
    if result.returncode != 0:
        print(f"  [警告] 图 {index} 渲染失败：{result.stderr[-300:]}")
        return f'<div class="render-error">图表 {index} 渲染失败</div>'

    with open(out_file, "r", encoding="utf-8") as f:
        svg = f.read()

    # 去掉 SVG 顶部的 XML 声明，保留纯 SVG 标签
    svg = re.sub(r'^<\?xml[^>]+\?>\s*', '', svg)
    svg = re.sub(r'<!DOCTYPE[^>]+>\s*', '', svg)
    return svg


def is_large(diagram_type: str) -> bool:
    return diagram_type.lower().split()[0] in LARGE_DIAGRAM_TYPES


def md_to_html(md_text: str, tmp_dir: str) -> str:
    """解析 MD，渲染 Mermaid，返回完整 HTML"""
    import html as html_module

    mermaid_pattern = re.compile(r'```mermaid\s*\n(.*?)```', re.DOTALL)
    diagram_index = 0
    html_parts = []
    last_end = 0

    for m in mermaid_pattern.finditer(md_text):
        # 处理图表之前的纯文本 MD
        before = md_text[last_end:m.start()]
        if before.strip():
            html_parts.append(("md", before))

        code = m.group(1).strip()
        dtype = code.split()[0] if code else "unknown"
        print(f"  渲染图 {diagram_index + 1}：{dtype} ...")
        svg = render_mermaid(code, diagram_index, tmp_dir)
        html_parts.append(("diagram", svg, is_large(dtype)))
        diagram_index += 1
        last_end = m.end()

    # 剩余文本
    remaining = md_text[last_end:]
    if remaining.strip():
        html_parts.append(("md", remaining))

    # 将 MD 片段转为 HTML（用 pandoc）
    def convert_md_fragment(text):
        result = subprocess.run(
            ["pandoc", "--from=markdown", "--to=html5",
             "--no-highlight", "--wrap=none"],
            input=text, capture_output=True, text=True, encoding="utf-8"
        )
        return result.stdout

    body = ""
    for part in html_parts:
        if part[0] == "md":
            body += convert_md_fragment(part[1])
        elif part[0] == "diagram":
            svg_html = part[1]
            large = part[2]
            cls = "diagram diagram-large" if large else "diagram"
            body += f'<div class="{cls}">{svg_html}</div>\n'

    return body


def build_html(body: str) -> str:
    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<style>
  /* ── 页面尺寸 ── */
  @page {{
    size: A4;
    margin: 18mm 20mm 18mm 20mm;
  }}

  /* ── 基础字体 ── */
  body {{
    font-family: "PingFang SC", "Heiti SC", "Microsoft YaHei", "STHeiti",
                 "Noto Sans CJK SC", Arial, sans-serif;
    font-size: 11pt;
    line-height: 1.7;
    color: #1a1a1a;
  }}

  /* ── 标题层级 ── */
  h1 {{
    font-size: 22pt; font-weight: 700;
    border-bottom: 3px solid #1a73e8;
    padding-bottom: 6px; margin-top: 0;
    page-break-after: avoid;
  }}
  h2 {{
    font-size: 15pt; font-weight: 700;
    border-left: 4px solid #1a73e8;
    padding-left: 10px; margin-top: 28px;
    page-break-after: avoid;
  }}
  h3 {{
    font-size: 12pt; font-weight: 600;
    color: #333; margin-top: 18px;
    page-break-after: avoid;
  }}

  /* ── 表格 ── */
  table {{
    border-collapse: collapse;
    width: 100%;
    margin: 14px 0;
    font-size: 10pt;
    page-break-inside: avoid;
  }}
  th {{
    background: #1a73e8;
    color: white;
    padding: 7px 10px;
    text-align: left;
  }}
  td {{
    padding: 6px 10px;
    border-bottom: 1px solid #e0e0e0;
  }}
  tr:nth-child(even) td {{ background: #f8f9fa; }}

  /* ── 引用块 ── */
  blockquote {{
    border-left: 4px solid #1a73e8;
    background: #f0f7ff;
    margin: 14px 0;
    padding: 10px 16px;
    border-radius: 0 6px 6px 0;
    page-break-inside: avoid;
  }}

  /* ── 代码 ── */
  code {{
    background: #f1f3f4;
    padding: 1px 5px;
    border-radius: 3px;
    font-family: "SF Mono", Monaco, monospace;
    font-size: 9.5pt;
  }}

  /* ── 列表 ── */
  ul, ol {{ padding-left: 20px; margin: 8px 0; }}
  li {{ margin: 4px 0; }}

  /* ── 分隔线 ── */
  hr {{
    border: none;
    border-top: 1px solid #e0e0e0;
    margin: 20px 0;
  }}

  /* ── 普通图表 ── */
  .diagram {{
    margin: 18px auto;
    text-align: center;
    page-break-inside: avoid;
  }}
  .diagram svg {{
    max-width: 100%;
    height: auto;
  }}

  /* ── 大图：强制独占一页 ── */
  .diagram-large {{
    page-break-before: always;
    page-break-after: always;
    display: flex;
    align-items: center;
    justify-content: center;
    min-height: 80vh;
  }}
  .diagram-large svg {{
    max-width: 100%;
    max-height: 240mm;
    width: auto;
    height: auto;
  }}

  .render-error {{
    color: #c00;
    border: 1px dashed #c00;
    padding: 8px;
    margin: 10px 0;
  }}
</style>
</head>
<body>
{body}
</body>
</html>"""


def html_to_pdf(html_file: str, out_pdf: str):
    """用 Chrome headless 打印 PDF"""
    subprocess.run([
        CHROME,
        "--headless=new",
        "--disable-gpu",
        "--no-sandbox",
        "--print-to-pdf=" + out_pdf,
        "--print-to-pdf-no-header",
        "--no-margins",
        "file://" + os.path.abspath(html_file)
    ], check=True, capture_output=True, timeout=120)


def main():
    print(f"读取：{MD_FILE}")
    md_text = MD_FILE.read_text(encoding="utf-8")

    with tempfile.TemporaryDirectory() as tmp_dir:
        print("渲染 Mermaid 图表 ...")
        body = md_to_html(md_text, tmp_dir)

        html_content = build_html(body)
        html_file = os.path.join(tmp_dir, "output.html")
        with open(html_file, "w", encoding="utf-8") as f:
            f.write(html_content)

        print("生成 PDF ...")
        html_to_pdf(html_file, str(OUT_PDF))

    print(f"\n完成：{OUT_PDF}")


if __name__ == "__main__":
    main()
