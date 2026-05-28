# Crystal Ball 🔮

**开源业务模拟决策平台 — 上传数据，定义假设，预见结果。**

Crystal Ball 是一个基于 LLM 的业务模拟工具。上传你的真实业务数据（CSV/Excel），系统自动构建业务知识图谱、提取关键因子；通过调整变量参数，模拟不同策略的执行结果——在投入真实资源之前，先看到可能的未来。

---

## ✨ 核心特点

- **零建模门槛** — 无需训练统计模型，LLM 从数据上下文中理解业务逻辑
- **知识图谱驱动** — 自动从表格数据构建 NetworkX 业务知识图谱，捕捉实体关系
- **项目化组织** — 以项目为单位管理数据源、场景和运行结果，支持团队协作
- **多场景对比** — 同一项目内不同变量配置的运行结果可直接对比
- **可解释预测** — 每一轮模拟都附带推理过程，不只是数字
- **领域无关** — 电商、内容、零售、金融……任何有表格数据的业务都适用

## 📋 工作流程

```
创建项目 → 上传数据 → 生成画像 → 配置场景 → 运行模拟 → 对比结果
```

1. **创建项目** — 围绕一个业务主题组织所有分析工作
2. **上传数据** — 拖入 CSV/Excel，系统自动解析列结构并构建知识图谱
3. **生成画像** — 基于数据自动提取业务摘要、关键因子和行业特征
4. **配置场景** — 设定假设条件，调整变量参数（折扣力度、投放预算、渠道策略等）
5. **运行模拟** — LLM 引擎逐轮推演，输出 KPI 预测 + 趋势 + 风险分析
6. **对比结果** — 在项目内对比不同参数组合的运行结果，辅助决策

## 🚀 快速开始

### 环境要求

- Python ≥ 3.10
- Node.js ≥ 18
- OpenAI 兼容的 LLM API Key（通义千问、GPT-4、Claude 等）

### 安装

```bash
git clone https://github.com/your-username/crystal-ball.git
cd crystal-ball

# 后端
python -m venv .venv && source .venv/bin/activate
pip install -r backend/requirements.txt

# 前端
cd frontend && npm install && cd ..

# 配置
cp .env.example .env
# 编辑 .env，设置 LLM_API_KEY 和 LLM_BASE_URL
```

### 运行

```bash
# 终端 1：后端 (端口 5678)
source .venv/bin/activate
python -m backend.main

# 终端 2：前端 (端口 1234)
cd frontend && npm run dev
```

打开 http://localhost:1234 即可使用。首次启动默认进入 Demo 模式，可直接体验完整流程。

### Docker 一键部署

```bash
docker compose up --build
# 访问 http://localhost:80
```

## 🎮 Demo 模式

首次打开时，系统自带两个完整的演示项目：

| 项目 | 数据源 | 场景示例 |
|------|--------|----------|
| **母婴电商2024分析** | 48K行全渠道销售数据 | 618大促投放优化、新品牌推广策略 |
| **博客运营增长** | 5K行流量转化数据 | 内容增长策略对比 |

每个项目包含预置的运行结果和对比视图，帮助你快速理解平台能力。切换到 Live 模式后连接真实后端。

## 🏗 技术架构

| 层 | 技术栈 |
|----|--------|
| 前端 | Vue 3 + Vite + ECharts + vue-router |
| 后端 | Python / Flask + pydantic-settings |
| LLM | OpenAI 兼容 API（通义千问、GPT-4 等） |
| 知识图谱 | NetworkX（内存图）+ LadybugDB（可选持久化） |
| 数据解析 | openpyxl + csv |
| 部署 | Docker + Nginx |

## 📁 项目结构

```
crystal-ball/
├── backend/
│   ├── main.py                  # Flask 应用入口
│   ├── settings.py              # 配置管理
│   ├── api/v1/                  # REST API
│   │   ├── datasources.py       # 数据源上传、解析、图谱构建
│   │   ├── profiles.py          # 业务画像生成
│   │   ├── runs.py              # 模拟运行生命周期
│   │   └── reports.py           # 报告生成
│   ├── core/
│   │   ├── data/                # 表格解析 + 列映射
│   │   ├── graph/               # 知识图谱（NetworkX provider）
│   │   ├── profile/             # 业务画像 + 因子提取
│   │   ├── simulation/          # LLM 模拟引擎
│   │   ├── nlp/                 # LLM 客户端 + 文本处理
│   │   └── report/              # 报告管线
│   └── scripts/                 # 数据生成脚本
├── frontend/
│   └── src/
│       ├── views/cb/            # 页面组件
│       ├── api/                 # API 客户端
│       └── store/               # 响应式状态管理
├── locales/                     # 国际化 (en, zh)
├── docker-compose.yml           # 容器编排
└── .env                         # 本地配置（不提交）
```

## 🔧 核心概念

### 项目 (Project)

项目是 Crystal Ball 的顶层组织单元。一个项目绑定一个数据源，在此基础上可以创建多个场景、运行多次模拟、并在项目内对比结果。

### 知识图谱 (Knowledge Graph)

上传数据后，系统自动从列结构和数据样本中提取实体和关系，构建 NetworkX 图。图谱用于：
- 辅助 LLM 理解业务上下文
- 自动生成变量定义
- 支持因果推理

### 模拟引擎 (Simulation Engine)

每一轮模拟是一次 LLM 调用：

```
业务画像（固定） + 变量状态（可调） + 上一轮结果（滚动）
→ LLM 推理
→ KPI 预测 + 解释 + 置信度 + 风险提示
```

### 方案对比 (Compare)

同一项目内的所有运行结果可以自由对比——包括不同场景、不同变量配置的结果。系统自动识别公共 KPI 并生成差异分析。

## 📊 适用场景

| 场景 | 示例 |
|------|------|
| 大促策略规划 | "618 投放预算翻倍 vs 加大折扣，哪个 ROI 更高？" |
| 新品上市评估 | "定价 299 vs 399，不同 KOL 组合下的销量预测" |
| 内容运营优化 | "增加发布频率 vs 提升内容质量，流量和转化如何变化？" |
| 库存管理 | "提前清仓打折 vs 维持原价等旺季，利润哪个更优？" |

## 🗺 路线图

- [x] CSV/Excel 上传 + 解析
- [x] LLM 驱动列映射
- [x] NetworkX 知识图谱自动构建
- [x] 业务画像生成
- [x] 场景配置 + 变量管理
- [x] LLM 模拟引擎（逐轮推演）
- [x] 多场景对比
- [x] 项目化组织
- [ ] 文档上传增强上下文（MD/PDF）
- [ ] 决策报告自动生成
- [ ] 企业数据连接器（Databricks、Snowflake）
- [ ] 多人协作 + 权限管理
- [ ] 自定义模拟引擎插件

## 🤝 贡献

欢迎贡献！特别是以下方向：

- 行业场景模板（零售、金融、SaaS、物流）
- 模拟精度评估方法
- LLM 提供商集成
- UI/UX 改进
- 国际化翻译

请参照 [贡献指南](CONTRIBUTING.md)（即将补充）提交 PR。

## 📄 License

本项目采用**双授权模式**：

- **非商业用途**（学习、研究、教育）— 免费使用
- **商业用途**（生产部署、SaaS、商业产品集成）— 需获取商业许可

详见 [LICENSE](LICENSE)。商业授权请联系：crystal-ball@example.com
