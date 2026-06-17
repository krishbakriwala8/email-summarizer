# 📧 Email Summarizer AI — Complete Setup Guide

> **Built with free AI APIs** | Works with Gmail & Microsoft Outlook | Zero cost to run

---

## 🚀 Quick Start (5 Minutes)

### Step 1: Clone and Install

```bash
git clone https://github.com/yourusername/email-summarizer.git
cd email-summarizer

# Create virtual environment (recommended)
python -m venv venv
source venv/bin/activate       # Mac/Linux
# or: venv\Scripts\activate    # Windows

# Install dependencies
pip install -r requirements.txt
```

### Step 2: Configure Your API Key

```bash
# Copy the template
cp .env.example .env

# Edit .env with your preferred editor
nano .env    # or: code .env
```

### Step 3: Run Demo (No Setup Needed)

```bash
# Test with built-in sample emails — no API keys required
python main.py --demo

# Launch the web interface
streamlit run app.py
```

---

## 🤖 AI Model Setup (Choose ONE — All Free)

### Option A: Groq API ⭐ RECOMMENDED

**Best for:** Speed, quality, reliability | **Cost:** FREE (6,000 requests/day)

1. Go to **https://console.groq.com**
2. Sign up with your email
3. Navigate to **API Keys** → **Create API Key**
4. Copy the key into your `.env`:

```env
AI_BACKEND=groq
GROQ_API_KEY=gsk_your_key_here
GROQ_MODEL=llama-3.1-8b-instant
```

**Available free models:**
| Model | Speed | Quality | Context |
|-------|-------|---------|---------|
| `llama-3.1-8b-instant` | ⚡ Fastest | ⭐⭐⭐⭐ | 128K |
| `mixtral-8x7b-32768` | Fast | ⭐⭐⭐⭐⭐ | 32K |
| `gemma2-9b-it` | Fast | ⭐⭐⭐⭐ | 8K |

---

### Option B: Hugging Face Inference API

**Best for:** No signup required (limited), open source models | **Cost:** FREE

1. Optional: sign up at **https://huggingface.co** for higher limits
2. Go to **Settings → Access Tokens → New token**
3. Add to `.env`:

```env
AI_BACKEND=huggingface
HF_API_KEY=hf_your_key_here      # Optional but recommended
HF_MODEL=facebook/bart-large-cnn
```

**Note:** The free tier is rate-limited. For production use, consider a paid plan or Groq.

---

### Option C: Ollama (100% Local — No API Key)

**Best for:** Privacy, no rate limits, offline use | **Cost:** FREE forever

1. Download Ollama from **https://ollama.ai**
2. Install and start it:

```bash
# Pull a model (one-time download)
ollama pull llama3.2        # 2GB, great quality
# or: ollama pull mistral   # 4GB, excellent quality

# Start the server (runs automatically after install)
ollama serve
```

3. Add to `.env`:

```env
AI_BACKEND=ollama
OLLAMA_URL=http://localhost:11434
OLLAMA_MODEL=llama3.2
```

---

## 📬 Email Source Setup

### Gmail API Setup

1. **Go to Google Cloud Console**: https://console.cloud.google.com

2. **Create a project** (or select existing):
   - Click "Select a project" → "New Project"
   - Name it `email-summarizer`

3. **Enable Gmail API**:
   - Go to "APIs & Services" → "Library"
   - Search "Gmail API" → Click "Enable"

4. **Create OAuth2 Credentials**:
   - Go to "APIs & Services" → "Credentials"
   - Click "Create Credentials" → "OAuth client ID"
   - Application type: **Desktop app**
   - Download the JSON file

5. **Place credentials**:
   ```bash
   mkdir -p config
   mv ~/Downloads/client_secret_*.json config/credentials.json
   ```

6. **First run** (opens browser for auth):
   ```bash
   python main.py --source gmail --max 5
   ```

   This will:
   - Open your browser
   - Ask you to sign in to Gmail
   - Grant read-only access
   - Save a token for future runs

7. **Add to `.env`**:
   ```env
   GMAIL_CREDENTIALS_FILE=config/credentials.json
   GMAIL_TOKEN_FILE=config/token.json
   ```

> **Security note:** The app only requests `gmail.readonly` scope — it can never send, delete, or modify emails.

---

### Microsoft Outlook / Office 365 Setup

1. **Go to Azure Portal**: https://portal.azure.com

2. **Register an app**:
   - Search "App registrations" → "New registration"
   - Name: `Email Summarizer`
   - Supported account types: "Accounts in any organizational directory and personal Microsoft accounts"
   - Redirect URI: `http://localhost:8080/callback`

3. **Add API permissions**:
   - Click "API permissions" → "Add a permission"
   - Select "Microsoft Graph" → "Delegated permissions"
   - Search and add: `Mail.Read`, `offline_access`
   - Click "Grant admin consent"

4. **Get Client Secret**:
   - Click "Certificates & secrets" → "New client secret"
   - Copy the **Value** (not the ID!)

5. **Add to `.env`**:
   ```env
   OUTLOOK_CLIENT_ID=your_application_client_id
   OUTLOOK_CLIENT_SECRET=your_client_secret_value
   OUTLOOK_TENANT_ID=common
   ```

6. **Authenticate**:
   ```bash
   python main.py --source outlook --max 10
   ```

---

## 🖥️ Usage Guide

### Command Line

```bash
# Demo mode (no setup needed)
python main.py --demo

# Summarize last 10 Gmail emails
python main.py --source gmail --max 10

# Only unread emails, save to file
python main.py --source gmail --unread --output digest.md

# Use local Ollama model
python main.py --source gmail --backend ollama

# JSON output for integration
python main.py --source gmail --format json --output emails.json

# Detailed summaries
python main.py --source gmail --length detailed
```

### Web Interface

```bash
# Launch Streamlit app
streamlit run app.py

# Access at: http://localhost:8501
```

### Python API

```python
from src.summarizer import EmailSummarizer

summarizer = EmailSummarizer(backend="groq", summary_length="medium")

email = {
    "subject": "Project Update",
    "sender": "manager@company.com",
    "date_str": "Mon, 15 Jul 2024",
    "body": "Long email body here...",
}

summary = summarizer.summarize(email)
print(summary.one_liner)
print(summary.action_items)
print(summary.to_markdown())

# Batch summarize
emails = [...]  # list of email dicts
summaries = summarizer.summarize_batch(emails)
digest = summarizer.export_digest(summaries, fmt="markdown")
```

---

## 📁 Project Structure

```
email-summarizer/
├── main.py              # CLI entry point
├── app.py               # Streamlit web UI
├── requirements.txt     # Dependencies
├── .env.example         # Config template → copy to .env
│
├── src/
│   ├── gmail_client.py  # Gmail API integration
│   ├── outlook_client.py# Outlook/Office 365 integration
│   └── summarizer.py    # AI summarization engine
│
├── config/
│   ├── credentials.json # Gmail OAuth credentials (you provide)
│   └── token.json       # Auto-generated after first auth
│
└── docs/
    └── SETUP_GUIDE.md   # This file
```

---

## ❓ Troubleshooting

### "GROQ_API_KEY not set"
→ Make sure you've created a `.env` file (not just `.env.example`)
→ Check the key starts with `gsk_`

### Gmail: "credentials.json not found"
→ Download from Google Cloud Console → APIs & Services → Credentials
→ Place it at `config/credentials.json`

### Gmail: "Access blocked: app hasn't completed verification"
→ Click "Advanced" → "Go to Email Summarizer (unsafe)" — this is normal for personal projects

### Ollama: "Connection refused"
→ Run `ollama serve` in a separate terminal first
→ Or check if Ollama is already running: `curl http://localhost:11434/api/tags`

### HuggingFace: "Model is loading"
→ Wait 30-60 seconds and retry — free tier models cold-start on first request

---

## 🔒 Privacy & Security

- **Gmail**: Read-only OAuth scope — the app cannot send or delete emails
- **Outlook**: `Mail.Read` permission only — same restriction
- **API keys**: Stored locally in `.env` — never committed to git
- **Email content**: Sent to AI API for summarization (Groq/HF) — use Ollama for full privacy
- **Token storage**: OAuth tokens saved locally in `config/` — add to `.gitignore`

Add to your `.gitignore`:
```
.env
config/credentials.json
config/token.json
config/outlook_token.json
```

---

## 📊 Free Tier Limits

| Provider | Free Limit | Reset |
|----------|-----------|-------|
| Groq | 6,000 requests/day | Daily |
| HuggingFace | ~1,000 req/day (no key) | Daily |
| Ollama | Unlimited | N/A |
| Gmail API | 1 billion units/day | Daily |
| Outlook Graph | 10,000 req/10 min | Per 10 min |

For typical use (20-50 emails/day), all free tiers are more than sufficient.

---

*Built for portfolio demonstration | AI/ML Engineering Project*
