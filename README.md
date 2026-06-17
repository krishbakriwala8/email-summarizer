# Email Summarizer AI

AI-powered communication tool that connects to your real Gmail inbox and summarizes emails using Groq AI (free tier).

Built with Python, Gmail API, Groq (llama-3.1-8b-instant), and Streamlit.

---

## What it does

- Fetches real emails from your Gmail inbox via OAuth2
- Summarizes each email with AI — TL;DR, key points, action items
- Detects priority (High / Medium / Low), category, and sentiment
- Exports a full digest as Markdown, JSON, or plain text
- Web UI via Streamlit or command-line interface

---

## Project Structure

```
email-summarizer/
├── main.py                 # CLI entry point
├── app.py                  # Streamlit web UI
├── requirements.txt        # Dependencies
├── .env.example            # Config template — copy to .env
├── GMAIL_SETUP.md          # Step-by-step Gmail API setup guide
├── src/
│   ├── gmail_client.py     # Gmail OAuth2 + email fetching
│   ├── summarizer.py       # Groq AI summarization engine
│   └── outlook_client.py   # Microsoft Outlook integration
└── config/
    └── credentials.json    # Gmail OAuth credentials (not committed)
```

---

## Setup

### 1. Clone the repo

```bash
git clone https://github.com/YOUR_USERNAME/email-summarizer.git
cd email-summarizer
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure environment

```bash
# Windows
copy .env.example .env

# Mac/Linux
cp .env.example .env
```

Open `.env` and add your Groq API key:

```
GROQ_API_KEY=gsk_your_key_here
```

Get a free key at: https://console.groq.com (6,000 requests/day free)

### 4. Set up Gmail API

Follow the step-by-step guide in **GMAIL_SETUP.md** to:
- Create a Google Cloud project
- Enable Gmail API
- Download `credentials.json` into the `config/` folder

### 5. Run

```bash
# CLI
python main.py

# Web UI
streamlit run app.py
```

On first run a browser opens for Gmail login. After that it runs automatically using the saved token.

---

## CLI Usage

```bash
python main.py                          # last 10 inbox emails
python main.py --max 20                 # fetch 20 emails
python main.py --unread                 # unread only
python main.py --output digest.md       # save to file
python main.py --format json            # JSON output
python main.py --length detailed        # more detailed summaries
python main.py --query "from:boss@company.com"   # filter by sender
python main.py --label STARRED          # specific Gmail label
```

---

## Output Example

```
[High] Q3 Budget Review - Action Required by Friday
From: s.chen@company.com | Date: Mon, 15 Jul 2024
Priority: High | Category: Project | Sentiment: Urgent

TL;DR
Team is 23% over Q3 cloud budget and requires revised spend
forecasts from all team leads by Friday EOD.

Key Points
- AWS costs spiked $47,000 over budget due to new ML pipeline
- Q4 allocation will be cut 15% without course-correction
- All team leads must submit revised forecasts by Friday 5pm

Action Items
- [ ] Submit revised Q4 spend forecast by Friday 5pm
- [ ] Identify 2-3 areas to reduce cloud costs by 10%
- [ ] Schedule 30-min review call with Sarah next week

350 words -> 48 words (86% reduction)
```

---

## Free AI Models Supported

| Provider | Model | Speed | Free Limit |
|----------|-------|-------|------------|
| Groq (recommended) | llama-3.1-8b-instant | Very fast | 6,000 req/day |
| Groq | mixtral-8x7b-32768 | Fast | 6,000 req/day |
| Ollama (local) | llama3.2 | Offline | Unlimited |

---

## Tech Stack

- **Python 3.11**
- **Gmail API** — OAuth2, read-only scope
- **Groq API** — free LLM inference (llama-3.1-8b-instant)
- **Streamlit** — web interface
- **google-auth-oauthlib** — OAuth2 flow

---

## Security

- Read-only Gmail access — cannot send, delete or modify emails
- OAuth token stored locally in `config/token.json`
- API keys stored in `.env` — never committed to git
- Add to `.gitignore` before pushing:
  ```
  .env
  config/credentials.json
  config/token.json
  ```
