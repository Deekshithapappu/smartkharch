# 💰 SmartKharch — UPI Expense Tracker & AI Monthly Advisor

A Progressive Web App (PWA) that logs every UPI payment with a reason, stores expenses in Excel, and uses Google Gemini AI to analyze monthly spending and give personalized savings advice.

## ✨ Features

- **➕ Quick Expense Entry** — Log expenses in 5 seconds with amount, payee, category, and reason
- **📤 Bank CSV Import** — Upload your bank statement and auto-categorize transactions
- **📊 Dashboard** — Beautiful charts showing spending patterns
- **🤖 AI Advisor** — Gemini AI analyzes your spending and suggests where to save
- **📥 Excel Download** — Download formatted .xlsx reports
- **📱 PWA** — Install on your phone like a native app

## 🚀 Quick Start

### Prerequisites
- Python 3.11+
- A Gemini API key (free) → [aistudio.google.com/apikey](https://aistudio.google.com/apikey)

### Setup

```bash
# Clone the repo
git clone https://github.com/YOUR_USERNAME/smartkharch.git
cd smartkharch

# Create .env file
cp .env.example .env
# Edit .env and add your GEMINI_API_KEY

# Install dependencies
pip install -r backend/requirements.txt

# Run the server
uvicorn backend.main:app --reload

# Open in browser
# http://localhost:8000
```

### 🌐 Deploy to Render.com (Free)

1. Push code to GitHub
2. Sign up at [render.com](https://render.com) with GitHub
3. New → Web Service → Connect your repo
4. Add environment variable: `GEMINI_API_KEY` = your key
5. Deploy! Your app will be live at `https://smartkharch.onrender.com`

## 📁 Project Structure

```
smartKharch/
├── backend/
│   ├── main.py              # FastAPI server with all API endpoints
│   ├── excel_manager.py     # Excel CRUD operations
│   ├── csv_parser.py        # Bank CSV parser (SBI/HDFC/ICICI)
│   ├── ai_analyzer.py       # Gemini AI + rule-based fallback
│   ├── categories.py        # 13 expense categories
│   └── requirements.txt     # Python dependencies
├── frontend/
│   ├── index.html           # PWA SPA shell
│   ├── style.css            # Premium dark theme
│   ├── app.js               # Core app logic
│   ├── manifest.json        # PWA manifest
│   ├── service-worker.js    # Offline caching
│   └── icons/               # PWA icons
├── data/                    # Auto-created Excel files
├── .env                     # API keys (never committed)
├── .env.example             # Template for .env
├── .gitignore               # Git ignore rules
├── render.yaml              # Render.com config
└── README.md                # This file
```

## 🔒 Security

- API keys are stored in `.env` (excluded from git)
- Never hardcoded in source code
- Use environment variables for all secrets

## 📝 License

MIT License — free to use, modify, and distribute.
