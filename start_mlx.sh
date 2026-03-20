#!/bin/bash
# ──────────────────────────────────────────────────────────────
# MiroFish mlx-lm 推理服务启动脚本（Apple Silicon 专用）
# 用法：./start_mlx.sh
#
# 功能：
#   在端口 8080 启动 mlx-lm OpenAI 兼容服务
#   服务 Qwen3-4B（agent + reasoning 角色，高频调用）
#   report / analysis 角色继续使用 Ollama qwen3:14b
# ──────────────────────────────────────────────────────────────

set -e
cd "$(dirname "$0")"

GREEN='\033[0;32m'; CYAN='\033[0;36m'; YELLOW='\033[1;33m'; RED='\033[0;31m'; NC='\033[0m'

MODEL="mlx-community/Qwen3-4B-4bit"
PORT=8080

echo -e "${CYAN}[mlx-lm] 启动推理服务${NC}"
echo -e "  模型：${CYAN}${MODEL}${NC}"
echo -e "  端口：${CYAN}http://localhost:${PORT}/v1${NC}"
echo ""

# ── 检查 Python 虚拟环境 ──
VENV="backend/.venv"
if [ ! -d "$VENV" ]; then
  echo -e "${RED}[错误] 未找到虚拟环境 ${VENV}，请先运行 ./start.sh 完成初始化。${NC}"
  exit 1
fi

# ── 激活虚拟环境 ──
source "${VENV}/bin/activate"

# ── 检查 mlx-lm 是否已安装 ──
if ! python -c "import mlx_lm" 2>/dev/null; then
  echo -e "${YELLOW}[安装] mlx-lm 未安装，正在安装...${NC}"
  # 确保 pip 可用
  if ! python -m pip --version >/dev/null 2>&1; then
    python -m ensurepip --upgrade
  fi
  python -m pip install "mlx-lm>=0.21.0"
  echo -e "${GREEN}[安装] mlx-lm 安装完成。${NC}"
fi

# ── 检查 Ollama 是否在运行（report/analysis 仍需要）──
if ! curl -s http://localhost:11434/api/tags >/dev/null 2>&1; then
  echo -e "${YELLOW}[警告] Ollama 未运行。report/analysis 角色（qwen3:14b）将不可用。${NC}"
  echo -e "${YELLOW}         如需完整功能，请另开终端运行：ollama serve${NC}"
  echo ""
fi

echo -e "${GREEN}[启动] 正在加载模型，首次运行会自动从 HuggingFace 下载（约 2.5GB）...${NC}"
echo -e "${YELLOW}  按 Ctrl+C 停止服务${NC}"
echo ""

# ── 启动 mlx-lm server ──
python -m mlx_lm server \
  --model "${MODEL}" \
  --port "${PORT}" \
  --host "127.0.0.1"
