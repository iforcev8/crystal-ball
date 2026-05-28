# Crystal Ball 🔮

**Open-source Business Simulation Platform — Connect multi-source data, understand business logic, simulate decision outcomes.**

[中文](README.md) | English

Crystal Ball is an LLM-powered business simulation platform. Unlike traditional statistical forecasting tools, it works by having the LLM **"read and understand"** your business data and documents, then reason about the possible outcomes of different decisions based on that understanding.

### How It Works

```
Multi-source Data ──→ Knowledge Graph ──→ Business Profile ──→ LLM Round-by-Round ──→ Predictions
       │                    │                   │                      │
       │  Structured tables │  Entity relations │  Business summary   │  Context-based
       │  Unstructured docs │  Causal links     │  Key factors        │  causal reasoning
       │  External sources  │  Data statistics  │  Industry traits    │  not curve fitting
```

**How it differs from traditional forecasting:**
- Traditional: historical data → statistical model → trend extrapolation (needs lots of homogeneous data, can't explain "why")
- Crystal Ball: business context → LLM understands causality → reasons about "what if..." (works with small data, explainable)

### Supported Data Sources

| Data Type | Examples | Processing |
|-----------|----------|------------|
| **Structured tables** | CSV, Excel (sales transactions, user behavior, financial data) | Auto-parse column structure, extract entities and statistics, build knowledge graph |
| **Unstructured documents** | Markdown, PDF, text (industry reports, meeting notes, competitor analysis) | LLM extracts key information, integrates into business profile as reasoning context |
| **External connectors** | Databricks, databases (planned) | Direct query without export |

All data sources are unified into a **Knowledge Graph + Business Profile**, serving as the LLM's "memory" during simulation.

---

## ✨ Key Features

- **Zero modeling barrier** — No statistical model training required; LLM understands business logic from data context
- **Multi-source data fusion** — Structured tables + unstructured documents unified into business understanding
- **Knowledge graph driven** — Auto-builds NetworkX business knowledge graph capturing entity relationships and causal chains
- **Project-based organization** — Manage data sources, scenarios, and results per project
- **Multi-scenario comparison** — Compare runs with different variable configurations within the same project
- **Explainable predictions** — Every simulation round includes reasoning, not just numbers
- **Domain agnostic** — E-commerce, content, retail, finance... works for any business domain

## 📋 Workflow

```
Create Project → Connect Data → Generate Profile → Configure Scenario → Run Simulation → Compare Results
```

1. **Create Project** — Organize all analysis work around a business topic
2. **Connect Data** — Upload CSV/Excel tables or Markdown/PDF documents; system auto-parses and builds knowledge graph
3. **Generate Profile** — Auto-extract business summary, key factors, and industry traits from data
4. **Configure Scenario** — Define assumptions, adjust variable parameters (discount intensity, ad budget, channel strategy, etc.)
5. **Run Simulation** — LLM engine reasons round-by-round, outputs KPI predictions + trends + risk analysis
6. **Compare Results** — Compare different parameter combinations within the project to support decisions

## 🚀 Quick Start

### Prerequisites

- Python ≥ 3.10
- Node.js ≥ 18
- OpenAI-compatible LLM API Key (Qwen, GPT-4, Claude, etc.)

### Install

```bash
git clone https://github.com/iforcev8/crystal-ball.git
cd crystal-ball

# Backend
python -m venv .venv && source .venv/bin/activate
pip install -r backend/requirements.txt

# Frontend
cd frontend && npm install && cd ..

# Configure
cp .env.example .env
# Edit .env — set LLM_API_KEY and LLM_BASE_URL
```

### Run

```bash
# Terminal 1: Backend (port 8000)
source .venv/bin/activate
python -m backend.main

# Terminal 2: Frontend (port 3000)
cd frontend && npm run dev
```

Open http://localhost:3000. First launch defaults to Demo mode for a full walkthrough.

### Docker

```bash
docker compose up --build
# Visit http://localhost:80
```

## 🎮 Demo Mode

Ships with two complete example projects:

| Project | Data Source | Scenario Examples |
|---------|------------|-------------------|
| **Baby E-commerce 2024** | 48K rows omnichannel sales data | 618 promo optimization, new brand launch strategy |
| **Blog Growth** | 5K rows traffic & conversion data | Content growth strategy comparison |

Each includes pre-built run results and comparison views. Switch to Live mode to connect the real backend.

## 🏗 Tech Stack

| Layer | Technology |
|-------|-----------|
| Frontend | Vue 3 + Vite + ECharts + vue-router |
| Backend | Python / Flask + pydantic-settings |
| LLM | OpenAI-compatible API (Qwen, GPT-4, etc.) |
| Knowledge Graph | NetworkX (in-memory) + LadybugDB (optional persistence) |
| Data Parsing | openpyxl + csv |
| Deployment | Docker + Nginx |

## 📁 Project Structure

```
crystal-ball/
├── backend/
│   ├── main.py                  # Flask app entry
│   ├── settings.py              # Configuration
│   ├── api/v1/                  # REST API
│   │   ├── datasources.py       # Data source upload, parse, graph build
│   │   ├── profiles.py          # Business profile generation
│   │   ├── runs.py              # Simulation lifecycle
│   │   └── reports.py           # Report generation
│   ├── core/
│   │   ├── data/                # Table parsing + column mapping
│   │   ├── graph/               # Knowledge graph (NetworkX provider)
│   │   ├── profile/             # Business profiling + factor extraction
│   │   ├── simulation/          # LLM simulation engine
│   │   ├── nlp/                 # LLM client + text processing
│   │   └── report/              # Report pipeline
│   └── scripts/                 # Data generation scripts
├── frontend/
│   └── src/
│       ├── views/cb/            # Page components
│       ├── api/                 # API client
│       └── store/               # Reactive state management
├── locales/                     # i18n (en, zh)
├── docker-compose.yml           # Container orchestration
└── .env                         # Local config (not committed)
```

## 🔧 Core Concepts

### Project

The top-level organizational unit. A project binds to one data source; within it you create multiple scenarios, run simulations, and compare results.

### Knowledge Graph

After data upload, the system automatically extracts entities and relationships from column structures and data samples, building a NetworkX graph. The graph is used for:
- Helping LLM understand business context
- Auto-generating variable definitions
- Supporting causal reasoning

### Simulation Engine

Each round is an LLM call:

```
Business Profile (fixed) + Variable States (adjustable) + Previous Round (rolling)
→ LLM Reasoning
→ KPI Predictions + Explanation + Confidence + Risk Alerts
```

No training, no statistical model — pure LLM reasoning grounded in your real business context.

### Scenario Comparison

All run results within a project can be freely compared — across different scenarios and variable configurations. The system auto-identifies common KPIs and generates differential analysis.

## 📊 Use Cases

| Scenario | Example |
|----------|---------|
| Promotion planning | "Double the ad budget vs. deeper discounts — which gives better ROI?" |
| New product launch | "Price at $29 vs $39, with different influencer mixes — predicted sales?" |
| Content optimization | "More articles vs. higher quality — how do traffic and conversion change?" |
| Inventory management | "Early clearance sale vs. hold for peak season — which maximizes profit?" |

## 🗺 Roadmap

- [x] CSV/Excel upload + parsing
- [x] LLM-driven column mapping
- [x] NetworkX knowledge graph auto-build
- [x] Business profile generation
- [x] Scenario configuration + variable management
- [x] LLM simulation engine (round-by-round)
- [x] Multi-scenario comparison
- [x] Project-based organization
- [ ] Document upload for enhanced context (MD/PDF)
- [ ] Auto-generated decision reports
- [ ] Enterprise data connectors (Databricks, Snowflake)
- [ ] Multi-user collaboration + permissions
- [ ] Custom simulation engine plugins

## 🤝 Contributing

Contributions welcome! Especially in:

- Industry scenario templates (retail, finance, SaaS, logistics)
- Simulation accuracy evaluation methods
- LLM provider integrations
- UI/UX improvements
- i18n translations

## 📄 License

This project uses a **dual-license model**:

- **Non-commercial use** (learning, research, education) — Free
- **Commercial use** (production deployment, SaaS, product integration) — Requires commercial license

See [LICENSE](LICENSE). For commercial licensing, contact: crystal-ball@example.com
