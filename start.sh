#!/bin/bash
# ──────────────────────────────────────────────────────────────
# MiroFish 一键启动脚本
# 用法：./start.sh
# ──────────────────────────────────────────────────────────────

set -e
cd "$(dirname "$0")"

# ── 颜色 ──
GREEN='\033[0;32m'; CYAN='\033[0;36m'; YELLOW='\033[1;33m'; RED='\033[0;31m'; NC='\033[0m'

echo -e "${CYAN}"
echo "  ███╗   ███╗██╗██████╗  ██████╗ ███████╗██╗███████╗██╗  ██╗"
echo "  ████╗ ████║██║██╔══██╗██╔═══██╗██╔════╝██║██╔════╝██║  ██║"
echo "  ██╔████╔██║██║██████╔╝██║   ██║█████╗  ██║███████╗███████║"
echo "  ██║╚██╔╝██║██║██╔══██╗██║   ██║██╔══╝  ██║╚════██║██╔══██║"
echo "  ██║ ╚═╝ ██║██║██║  ██║╚██████╔╝██║     ██║███████║██║  ██║"
echo "  ╚═╝     ╚═╝╚═╝╚═╝  ╚═╝ ╚═════╝ ╚═╝     ╚═╝╚══════╝╚═╝  ╚═╝"
echo -e "${NC}"
echo -e "  群体智能引擎 · 预测万物${NC}"
echo ""

# ── 检查 .env ──
if [ ! -f ".env" ]; then
  echo -e "${YELLOW}[警告] .env 文件不存在，从 .env.example 复制...${NC}"
  cp .env.example .env
  echo -e "${RED}[操作] 请先编辑 .env 填入 LLM_API_KEY，然后重新运行此脚本。${NC}"
  exit 1
fi

# ── 检查 LLM_API_KEY ──
LLM_KEY=$(grep -E "^LLM_API_KEY=" .env | cut -d= -f2 | tr -d ' ')
if [ -z "$LLM_KEY" ] || [ "$LLM_KEY" = "your_api_key_here" ]; then
  echo -e "${RED}[错误] .env 中的 LLM_API_KEY 未配置。${NC}"
  echo -e "${YELLOW}  本地模式：填入 ollama 或 mlx${NC}"
  echo -e "${YELLOW}  云端模式：填入真实 API Key${NC}"
  exit 1
fi

# ── 检查依赖是否已安装 ──
NEED_SETUP=0

if [ ! -d "node_modules" ] || [ ! -d "frontend/node_modules" ]; then
  echo -e "${YELLOW}[安装] Node 依赖未安装...${NC}"
  NEED_SETUP=1
fi

if [ ! -d "backend/.venv" ]; then
  echo -e "${YELLOW}[安装] Python 虚拟环境未创建...${NC}"
  NEED_SETUP=1
fi

if [ "$NEED_SETUP" = "1" ]; then
  echo -e "${GREEN}[安装] 正在安装所有依赖（首次运行约需 1-3 分钟）...${NC}"
  npm run setup:all
  echo -e "${GREEN}[安装] 依赖安装完成。${NC}"
  echo ""
fi

# ── 检测 ZEP_API_KEY ──
ZEP_KEY=$(grep -E "^ZEP_API_KEY=" .env 2>/dev/null | cut -d= -f2 | tr -d ' ')
if [ -z "$ZEP_KEY" ]; then
  echo -e "${GREEN}[图谱] 使用本地知识图谱（SQLite + LLM，无需 Zep Cloud）${NC}"
else
  echo -e "${GREEN}[图谱] 使用 Zep Cloud 知识图谱${NC}"
fi

# ── 启动 ──
echo ""
echo -e "${GREEN}[启动] 正在启动前端 + 后端...${NC}"
echo -e "  前端：${CYAN}http://localhost:3000${NC}"
echo -e "  后端：${CYAN}http://localhost:5001${NC}"
echo ""
echo -e "${YELLOW}  按 Ctrl+C 停止所有服务${NC}"
echo ""

npm run dev
