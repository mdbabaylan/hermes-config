# 🤖 Hermes Agent - Personal Configuration

My personal [Hermes Agent](https://github.com/hermes/agent) setup with custom skills, toolsets, and configurations for AI-assisted development, trading analysis, and productivity automation.

## 🏗️ Repository Structure

```
hermes-config/
├── skills/                    # Custom Hermes skills
│   ├── trading/              # Quant trading & prediction market tools
│   ├── research/             # Research & analysis workflows
│   └── software-development/ # Dev automation & code review
├── config/
│   └── config.yaml.example   # Template configuration (no secrets)
├── .env.example              # Environment variables template
├── README.md                 # This file
└── .gitignore               # Keeps secrets out
```

## 🚀 Quick Start

1. **Clone this repo**
   ```bash
   git clone https://github.com/YOUR_USERNAME/hermes-config.git ~/.hermes
   cd ~/.hermes
   ```

2. **Copy environment template**
   ```bash
   cp .env.example .env
   # Edit .env with your actual API keys
   ```

3. **Copy config template**
   ```bash
   cp config/config.yaml.example config/config.yaml
   # Adjust settings as needed
   ```

4. **Install Hermes Agent** (if not already)
   ```bash
   # Follow Hermes Agent installation guide
   # This repo only contains your personal config + skills
   ```

## 🛠️ Custom Skills Included

### Trading
- `quant_trade/` — Prediction market analyzer with Google Grounding + Kelly criterion sizing

### Research
- `polymarket-ai-analyzer/` — AI market trend analysis
- `job-discovery-tracker/` — Automated job discovery pipeline

### Software Development
- `ai-project-scaffold/` — Production-ready AI app scaffolding
- `code-review/` — Automated code review workflows

## 🔐 Security

- **NEVER commit `.env` or `config.yaml`** — These contain API keys
- **Personal memory excluded** — `memory/` directory is gitignored
- **Session data excluded** — `sessions/` directory is gitignored

## 📝 License

Personal configuration — feel free to use as reference for your own setup.

---

*Built with [Hermes Agent](https://github.com/hermes/agent)*
