<div align="center">

<img src="./static/image/MiroFish_logo_compressed.jpeg" alt="MiroFish Logo" width="75%"/>

# MiroFish — Apple Silicon Edition

**群体智能引擎 · Apple Silicon 深度优化版**
<br/>
*Swarm Intelligence Engine — Optimized for Apple Silicon (M1/M2/M3/M4)*

[![Platform](https://img.shields.io/badge/Platform-Apple%20Silicon-black?style=flat-square&logo=apple&logoColor=white)](https://www.apple.com/mac/)
[![MLX](https://img.shields.io/badge/Inference-mlx--lm-FF6B35?style=flat-square)](https://github.com/ml-explore/mlx)
[![Speedup](https://img.shields.io/badge/Speedup-~11x%20faster-brightgreen?style=flat-square)](https://github.com/bennix/mirrorfish_appleSilicon)
[![Python](https://img.shields.io/badge/Python-3.10%2B-blue?style=flat-square&logo=python)](https://www.python.org/)
[![Vue](https://img.shields.io/badge/Vue-3-42b883?style=flat-square&logo=vue.js)](https://vuejs.org/)

[English](#english) | [中文文档](#中文文档)

</div>

---

<a name="中文文档"></a>

## 这是什么？

这是 [MiroFish](https://github.com/666ghj/MiroFish) 的 **Apple Silicon 专属优化分支**。

原版使用 Ollama 进行本地推理，在 M 系列芯片上每次模拟需要 **6-8 小时**。本版本将推理引擎替换为 Apple 官方的 **mlx-lm**（基于 MLX 框架），充分利用 M 系列芯片的统一内存架构和神经网络加速单元，**同等规模模拟仅需 40-80 分钟**，提速约 **11 倍**。

### 与原版对比

| 项目 | 原版 MiroFish | Apple Silicon 版 |
|------|--------------|-----------------|
| 推理引擎 | Ollama | **mlx-lm**（Apple MLX） |
| 72轮 / 35 Agent 耗时 | ~8 小时 | **~1 小时** |
| 硬件要求 | 任意平台 | Apple Silicon Mac (M1/M2/M3/M4) |
| 内存占用 | 较高 | 统一内存，效率更高 |
| 启动方式 | 手动逐步启动 | **一键脚本** `start_all.sh` |
| 自动恢复 | 无 | **看门狗** 崩溃自动重启 |
| 报告导出 | 在线查看 | **支持 Markdown 导出** |
| 历史删除 | 仅删除记录 | **同步清除图谱/数据库** |

---

## 快速开始

### 前置要求

- Apple Silicon Mac（M1 / M2 / M3 / M4 均可）
- macOS 13+
- Node.js 18+
- Python 3.10+
- [uv](https://github.com/astral-sh/uv)（Python 包管理器）
- [Ollama](https://ollama.com)（用于报告生成）

### 1. 克隆仓库

```bash
git clone https://github.com/bennix/mirrorfish_appleSilicon.git
cd mirrorfish_appleSilicon
```

### 2. 配置环境

```bash
cp .env.example .env
```

编辑 `.env`，填入以下关键配置：

```env
LLM_API_KEY=mlx                         # 本地推理填 mlx
AGENT_PROVIDER=mlx                      # Agent 使用 mlx-lm
REASONING_PROVIDER=mlx                  # 推理使用 mlx-lm
REPORT_PROVIDER=ollama                  # 报告生成使用 Ollama
ANALYSIS_PROVIDER=ollama
MLX_BASE_URL=http://localhost:8080/v1   # mlx-lm 服务地址
```

### 3. 一键启动

```bash
bash start_all.sh
```

脚本自动完成：
1. 启动 **Ollama**（报告/分析模型）
2. 启动 **mlx-lm**（Agent 推理引擎，首次运行自动下载模型 ~2.5GB）
3. 启动 **MiroFish** 前端 + 后端
4. 后台运行**看门狗**，mlx-lm 崩溃后 15 秒内自动重启

访问：**http://localhost:3000**

---

## 架构说明

```
                +-----------------------------------------+
                |         MiroFish Frontend               |
                |        Vue 3 + Vite (port 3000)         |
                +-----------------+-----------------------+
                                  |
                +-----------------v-----------------------+
                |         MiroFish Backend                |
                |       Flask + Python (port 5002)        |
                +----------+------------------+-----------+
                           |                  |
             +-------------v----+    +--------v-----------+
             |    mlx-lm        |    |      Ollama        |
             |  Agent/Reasoning |    |  Report/Analysis   |
             |   (port 8080)    |    |   (port 11434)     |
             |  Qwen3-4B-4bit   |    |   qwen3:14b        |
             +------------------+    +--------------------+
```

### 角色路由策略

| 角色 | 模型 | 理由 |
|------|------|------|
| Agent 行为 | mlx-lm / Qwen3-4B | 高并发、追求速度 |
| 推理分析 | mlx-lm / Qwen3-4B | 快速逻辑推断 |
| 报告生成 | Ollama / Qwen3:14b | 追求质量、长文本 |
| 图谱本体提取 | mlx-lm / Qwen3-4B | 结构化提取 |

---

## 功能特性

- **文档导入**：上传 PDF/Word/TXT，自动提取知识构建图谱
- **知识图谱**：本地 SQLite（local_zep），实体-关系可视化
- **多智能体仿真**：基于 OASIS 框架，双平台（Twitter + Reddit）并行模拟
- **预测报告**：AI 自动生成结构化预测报告，支持 **Markdown 一键导出**
- **深度互动**：与模拟世界中的 Agent 进行知识图谱增强对话
- **历史管理**：查看历史模拟，删除时**同步清除**图谱/数据库/文件

---

## 本版改动说明

在原版基础上做了以下改动：

1. **推理引擎替换**：Ollama → mlx-lm，新增 `mlx` provider 路由
2. **图谱提取 Bug 修复**：修复 Qwen3 思考模式消耗全部 token 导致 0 实体的问题
3. **一键启动脚本**：新增 `start_all.sh`，含看门狗自动重启机制
4. **Markdown 导出**：报告页面支持一键导出 `.md` 文件
5. **历史彻底删除**：删除记录时同步清除 SQLite 图谱节点/边
6. **页面刷新恢复**：模拟进行中刷新页面不再重置，自动恢复当前进度
7. **暂停状态恢复**：`paused` 状态的模拟可直接重新启动

---

## 项目结构

```
mirrorfish_appleSilicon/
├── start_all.sh              # 一键启动脚本（含看门狗）
├── start_mlx.sh              # 单独启动 mlx-lm
├── backend/
│   ├── app/
│   │   ├── api/              # Flask API 路由
│   │   ├── services/         # 核心业务逻辑
│   │   ├── utils/
│   │   │   ├── llm_client.py        # mlx/ollama/cloud 统一客户端
│   │   │   └── local_zep/           # 本地知识图谱（SQLite）
│   │   └── config.py                # 多 provider 路由配置
│   └── scripts/              # 模拟运行脚本
└── frontend/
    └── src/
        ├── components/
        │   ├── Step3Simulation.vue  # 模拟控制面板
        │   ├── Step4Report.vue      # 报告页（含 MD 导出）
        │   └── HistoryDatabase.vue  # 历史管理
        └── views/
```

---

## 致谢

- 原项目：[MiroFish](https://github.com/666ghj/MiroFish) by [@666ghj](https://github.com/666ghj)
- 仿真框架：[OASIS / camel-oasis](https://github.com/camel-ai/oasis)
- 推理框架：[Apple MLX](https://github.com/ml-explore/mlx) · [mlx-lm](https://github.com/ml-explore/mlx-lm)
- 知识图谱：[Zep](https://www.getzep.com/)

---

<a name="english"></a>

## What is this?

This is an **Apple Silicon-optimized fork** of [MiroFish](https://github.com/666ghj/MiroFish).

The original version uses Ollama for local inference, requiring **6-8 hours** per simulation on M-series chips. This fork replaces the inference engine with Apple's official **mlx-lm** (based on the MLX framework), fully utilizing the unified memory architecture and Neural Engine of M-series chips. **Same-scale simulations now complete in 40-80 minutes** — approximately **11x faster**.

### Comparison with Original

| Feature | Original MiroFish | Apple Silicon Edition |
|---------|------------------|-----------------------|
| Inference Engine | Ollama | **mlx-lm** (Apple MLX) |
| 72 rounds / 35 agents | ~8 hours | **~1 hour** |
| Hardware | Any platform | Apple Silicon (M1/M2/M3/M4) |
| Memory | Higher usage | Unified memory, more efficient |
| Startup | Manual steps | **One-click** `start_all.sh` |
| Auto Recovery | None | **Watchdog** auto-restarts mlx-lm |
| Report Export | View only | **Markdown export** |
| History Delete | Record only | **Purges graph/DB/files** |

---

## Quick Start

### Prerequisites

- Apple Silicon Mac (M1 / M2 / M3 / M4)
- macOS 13+
- Node.js 18+
- Python 3.10+
- [uv](https://github.com/astral-sh/uv) — Python package manager
- [Ollama](https://ollama.com) — for report generation

### 1. Clone

```bash
git clone https://github.com/bennix/mirrorfish_appleSilicon.git
cd mirrorfish_appleSilicon
```

### 2. Configure

```bash
cp .env.example .env
```

Edit `.env` with these key settings:

```env
LLM_API_KEY=mlx
AGENT_PROVIDER=mlx
REASONING_PROVIDER=mlx
REPORT_PROVIDER=ollama
ANALYSIS_PROVIDER=ollama
MLX_BASE_URL=http://localhost:8080/v1
```

### 3. Launch

```bash
bash start_all.sh
```

The script automatically:
1. Starts **Ollama** (report/analysis model)
2. Starts **mlx-lm** (agent inference; downloads ~2.5GB model on first run)
3. Starts **MiroFish** frontend + backend
4. Runs a background **watchdog** that auto-restarts mlx-lm within 15s if it crashes

Open **http://localhost:3000**

---

## Architecture

```
                +-----------------------------------------+
                |         MiroFish Frontend               |
                |        Vue 3 + Vite (port 3000)         |
                +-----------------+-----------------------+
                                  |
                +-----------------v-----------------------+
                |         MiroFish Backend                |
                |       Flask + Python (port 5002)        |
                +----------+------------------+-----------+
                           |                  |
             +-------------v----+    +--------v-----------+
             |    mlx-lm        |    |      Ollama        |
             |  Agent/Reasoning |    |  Report/Analysis   |
             |   (port 8080)    |    |   (port 11434)     |
             |  Qwen3-4B-4bit   |    |   qwen3:14b        |
             +------------------+    +--------------------+
```

### LLM Role Routing

| Role | Model | Reason |
|------|-------|--------|
| Agent actions | mlx-lm / Qwen3-4B | High concurrency, speed |
| Reasoning | mlx-lm / Qwen3-4B | Fast logical inference |
| Report generation | Ollama / Qwen3:14b | Quality, long-form text |
| Graph ontology | mlx-lm / Qwen3-4B | Structured extraction |

---

## Features

- **Document Import** — Upload PDF/Word/TXT, auto-builds knowledge graph
- **Knowledge Graph** — Local SQLite (local_zep), entity-relationship visualization
- **Multi-Agent Simulation** — OASIS framework, dual-platform (Twitter + Reddit) parallel simulation
- **Prediction Report** — AI-generated structured report with **one-click Markdown export**
- **Deep Interaction** — Chat with agents enhanced by the knowledge graph
- **History Management** — Browse past simulations; deletion **completely purges** graph/DB/files

---

## Changes from Original MiroFish

1. **Inference engine swap**: Ollama → mlx-lm, added `mlx` provider routing
2. **Graph extraction fix**: Fixed Qwen3 thinking mode consuming all tokens, causing 0 entities
3. **One-click startup**: New `start_all.sh` with watchdog auto-restart
4. **Markdown export**: Report page supports one-click `.md` download
5. **Complete history deletion**: Deleting a record also purges SQLite graph nodes/edges
6. **Page refresh recovery**: Refreshing during a simulation restores progress instead of restarting
7. **Paused state resume**: Simulations in `paused` state can be directly restarted

---

## Credits

- Original project: [MiroFish](https://github.com/666ghj/MiroFish) by [@666ghj](https://github.com/666ghj)
- Simulation framework: [OASIS / camel-oasis](https://github.com/camel-ai/oasis)
- Inference framework: [Apple MLX](https://github.com/ml-explore/mlx) · [mlx-lm](https://github.com/ml-explore/mlx-lm)
- Knowledge graph: [Zep](https://www.getzep.com/)

[MITNC-1.0](LICENSE-MITNC) · [Independent work by bennix only / 仅限 bennix 可独立授权的原创内容](LICENSING.md)

## Official distribution territory and assumption of risk

**Worldwide distribution excluding the European Economic Area (EEA).** The maintainer offers this non-commercial community release outside the EEA. The maintainer distributes this release free of charge, does not display advertisements in it, and does not collect or monetize users’ personal data in connection with its distribution. The EEA comprises the Member States of the European Union, Iceland, Liechtenstein and Norway. The maintainer does not offer official installers, system images, pre-built binaries, binary updates or support to persons located in the EEA. If you are located in the EEA, please do not download these materials from the maintainer’s official distribution channels.

**Source code and future releases.** The license accompanying each version governs that version. For any future version expressly released under separate terms excluding the EEA, persons located in the EEA must not download, clone or compile the covered source code to the extent provided by those terms and permitted by applicable law. This notice preserves rights already granted, including rights under applicable open-source and third-party licenses.

**Disclaimer and user responsibility.** To the fullest extent permitted by applicable law, the software and associated materials are provided “as is,” without warranty of any kind. Users assume the risks of their own acquisition, compilation, installation and use, and are responsible for complying with laws applicable to their conduct. Back up important data, isolate experimental workflows and verify automated output. To the fullest extent permitted by law, the maintainer disclaims liability for loss of data, damage to systems or other loss arising from such use. Mandatory statutory rights and liability that cannot lawfully be excluded remain unaffected.
