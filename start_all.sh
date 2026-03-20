#!/bin/bash
# ──────────────────────────────────────────────────────────────
# MiroFish 全栈一键启动脚本
# 启动顺序：Ollama → mlx-lm → MiroFish（前端+后端）
# 用法：./start_all.sh
# 停止：Ctrl+C（自动关闭所有后台进程）
# ──────────────────────────────────────────────────────────────

set -e
cd "$(dirname "$0")"

GREEN='\033[0;32m'; CYAN='\033[0;36m'; YELLOW='\033[1;33m'; RED='\033[0;31m'; BOLD='\033[1m'; NC='\033[0m'

VENV="backend/.venv"
MLX_MODEL="mlx-community/Qwen3-4B-4bit"
MLX_PORT=8080
LOG_DIR=".logs"
MLX_LOG="$LOG_DIR/mlx.log"
OLLAMA_LOG="$LOG_DIR/ollama.log"

mkdir -p "$LOG_DIR"

# ── Banner ──
echo -e "${CYAN}"
echo "  ███╗   ███╗██╗██████╗  ██████╗ ███████╗██╗███████╗██╗  ██╗"
echo "  ████╗ ████║██║██╔══██╗██╔═══██╗██╔════╝██║██╔════╝██║  ██║"
echo "  ██╔████╔██║██║██████╔╝██║   ██║█████╗  ██║███████╗███████║"
echo "  ██║╚██╔╝██║██║██╔══██╗██║   ██║██╔══╝  ██║╚════██║██╔══██║"
echo "  ██║ ╚═╝ ██║██║██║  ██║╚██████╔╝██║     ██║███████║██║  ██║"
echo "  ╚═╝     ╚═╝╚═╝╚═╝  ╚═╝ ╚═════╝ ╚═╝     ╚═╝╚══════╝╚═╝  ╚═╝"
echo -e "${NC}"
echo -e "  群体智能引擎 · 预测万物"
echo ""

# ── 清理函数：Ctrl+C 时关闭所有后台进程 ──
PIDS=()
cleanup() {
  echo ""
  echo -e "${YELLOW}[停止] 正在关闭所有服务...${NC}"
  for pid in "${PIDS[@]}"; do
    kill "$pid" 2>/dev/null && echo -e "  终止进程 $pid" || true
  done
  # 关闭 mlx-lm（可能有子进程）
  pkill -f "mlx_lm server" 2>/dev/null || pkill -f "mlx_lm.server" 2>/dev/null || true
  echo -e "${GREEN}[完成] 所有服务已停止。${NC}"
  exit 0
}
trap cleanup SIGINT SIGTERM

# ── 检查 .env ──
if [ ! -f ".env" ]; then
  echo -e "${YELLOW}[警告] .env 不存在，从 .env.example 复制...${NC}"
  cp .env.example .env
  echo -e "${RED}[操作] 请先编辑 .env，然后重新运行。${NC}"
  exit 1
fi

LLM_KEY=$(grep -E "^LLM_API_KEY=" .env | cut -d= -f2 | tr -d ' ')
if [ -z "$LLM_KEY" ] || [ "$LLM_KEY" = "your_api_key_here" ]; then
  echo -e "${RED}[错误] LLM_API_KEY 未配置（本地模式填 mlx 或 ollama）${NC}"
  exit 1
fi

# ── 检查依赖 ──
NEED_SETUP=0
[ ! -d "node_modules" ] || [ ! -d "frontend/node_modules" ] && NEED_SETUP=1
[ ! -d "$VENV" ] && NEED_SETUP=1
if [ "$NEED_SETUP" = "1" ]; then
  echo -e "${GREEN}[安装] 安装依赖（首次约需 1-3 分钟）...${NC}"
  npm run setup:all
fi

# ════════════════════════════════════════
# Step 1：Ollama
# ════════════════════════════════════════
echo -e "${BOLD}[1/3] Ollama${NC}（report/analysis 大模型）"
if curl -s http://localhost:11434/api/tags >/dev/null 2>&1; then
  echo -e "  ${GREEN}已在运行${NC}，跳过启动"
else
  echo -e "  启动 ollama serve → ${OLLAMA_LOG}"
  ollama serve >"$OLLAMA_LOG" 2>&1 &
  PIDS+=($!)
  # 等待 Ollama 就绪（最多 30s）
  for i in $(seq 1 30); do
    curl -s http://localhost:11434/api/tags >/dev/null 2>&1 && break
    sleep 1
  done
  if ! curl -s http://localhost:11434/api/tags >/dev/null 2>&1; then
    echo -e "  ${YELLOW}[警告] Ollama 未能在 30s 内就绪，继续启动其他服务${NC}"
  else
    echo -e "  ${GREEN}Ollama 就绪${NC}"
  fi
fi

# ════════════════════════════════════════
# Step 2：mlx-lm
# ════════════════════════════════════════
echo -e "${BOLD}[2/3] mlx-lm${NC}（agent/reasoning 快速推理，端口 $MLX_PORT）"
if curl -s http://localhost:$MLX_PORT/v1/models >/dev/null 2>&1; then
  echo -e "  ${GREEN}已在运行${NC}，跳过启动"
else
  if [ ! -d "$VENV" ]; then
    echo -e "  ${RED}[错误] 虚拟环境不存在，请先运行 ./start.sh 完成初始化${NC}"
    exit 1
  fi

  source "$VENV/bin/activate"

  # 确保 pip 可用
  if ! python -m pip --version >/dev/null 2>&1; then
    python -m ensurepip --upgrade
  fi

  # 安装 mlx-lm（如未安装）
  if ! python -c "import mlx_lm" 2>/dev/null; then
    echo -e "  安装 mlx-lm..."
    python -m pip install "mlx-lm>=0.21.0" -q
  fi

  echo -e "  启动 mlx-lm → ${MLX_LOG}"
  echo -e "  模型：${CYAN}${MLX_MODEL}${NC}（首次运行自动下载 ~2.5GB）"

  python -m mlx_lm server \
    --model "$MLX_MODEL" \
    --port "$MLX_PORT" \
    --host "127.0.0.1" \
    >"$MLX_LOG" 2>&1 &
  PIDS+=($!)

  # 等待 mlx-lm 就绪（最多 120s，首次下载模型需要时间）
  echo -n "  等待模型加载"
  for i in $(seq 1 120); do
    if curl -s http://localhost:$MLX_PORT/v1/models >/dev/null 2>&1; then
      echo ""
      echo -e "  ${GREEN}mlx-lm 就绪${NC}"
      break
    fi
    echo -n "."
    sleep 1
  done
  if ! curl -s http://localhost:$MLX_PORT/v1/models >/dev/null 2>&1; then
    echo ""
    echo -e "  ${YELLOW}[警告] mlx-lm 未能在 120s 内就绪（可能正在下载模型）${NC}"
    echo -e "  ${YELLOW}  查看日志：tail -f ${MLX_LOG}${NC}"
  fi

  deactivate 2>/dev/null || true
fi

# ── mlx-lm 看门狗：崩溃后自动重启 ──
mlx_watchdog() {
  source "$VENV/bin/activate" 2>/dev/null || true
  while true; do
    sleep 15
    if ! curl -s http://localhost:$MLX_PORT/v1/models >/dev/null 2>&1; then
      echo -e "\n${YELLOW}[看门狗] mlx-lm 已停止，正在重启...${NC}"
      python -m mlx_lm server \
        --model "$MLX_MODEL" \
        --port "$MLX_PORT" \
        --host "127.0.0.1" \
        >>"$MLX_LOG" 2>&1 &
      PIDS+=($!)
      # 等待就绪
      for i in $(seq 1 60); do
        curl -s http://localhost:$MLX_PORT/v1/models >/dev/null 2>&1 && break
        sleep 1
      done
      if curl -s http://localhost:$MLX_PORT/v1/models >/dev/null 2>&1; then
        echo -e "${GREEN}[看门狗] mlx-lm 重启成功${NC}"
      else
        echo -e "${RED}[看门狗] mlx-lm 重启失败，查看 ${MLX_LOG}${NC}"
      fi
    fi
  done
}
mlx_watchdog &
PIDS+=($!)

# ════════════════════════════════════════
# Step 3：MiroFish 前端 + 后端
# ════════════════════════════════════════
echo -e "${BOLD}[3/3] MiroFish${NC}"
ZEP_KEY=$(grep -E "^ZEP_API_KEY=" .env 2>/dev/null | cut -d= -f2 | tr -d ' ')
if [ -z "$ZEP_KEY" ]; then
  echo -e "  ${GREEN}[图谱] 本地 SQLite 模式${NC}"
else
  echo -e "  ${GREEN}[图谱] Zep Cloud 模式${NC}"
fi

echo ""
echo -e "${GREEN}  全部就绪，正在启动...${NC}"
echo ""
echo -e "  前端：  ${CYAN}http://localhost:3000${NC}"
echo -e "  后端：  ${CYAN}http://localhost:5001${NC}"
echo -e "  mlx-lm：${CYAN}http://localhost:$MLX_PORT${NC}"
echo -e "  日志：  ${CYAN}.logs/${NC}"
echo ""
echo -e "${YELLOW}  按 Ctrl+C 停止所有服务${NC}"
echo ""

npm run dev
