# Gmail API Setup — Step by Step

Follow these steps **once** to connect your real Gmail inbox.
After setup, the app remembers your login automatically.

---

## Step 1 — Create a Google Cloud Project

1. Go to **https://console.cloud.google.com**
2. Click the project dropdown at the top → **"New Project"**
3. Name it `email-summarizer` → click **Create**
4. Make sure this new project is selected in the dropdown

---

## Step 2 — Enable Gmail API

1. In the left menu go to **APIs & Services → Library**
2. Search for **"Gmail API"**
3. Click it → click **"Enable"**

---

## Step 3 — Create OAuth2 Credentials

1. Go to **APIs & Services → Credentials**
2. Click **"+ Create Credentials"** → choose **"OAuth client ID"**
3. If prompted to configure consent screen:
   - Click **"Configure Consent Screen"**
   - Choose **External** → click Create
   - Fill in **App name**: `Email Summarizer`
   - Fill in **User support email**: your Gmail address
   - Fill in **Developer contact email**: your Gmail address
   - Click **Save and Continue** (skip Scopes and Test Users)
   - Click **Back to Dashboard**
4. Now go back to **Credentials → + Create Credentials → OAuth client ID**
5. Application type: **Desktop app**
6. Name: `Email Summarizer`
7. Click **Create**

---

## Step 4 — Download credentials.json

1. A popup appears — click **"Download JSON"**
2. Rename the downloaded file to exactly: `credentials.json`
3. Move it into the `config/` folder of this project:

```
email-summarizer/
└── config/
    └── credentials.json   ← place it here
```

---

## Step 5 — Add Test User (important!)

Since your app is in "testing" mode, you must add yourself as a test user:

1. Go to **APIs & Services → OAuth consent screen**
2. Scroll down to **"Test users"** → click **"+ Add Users"**
3. Enter your Gmail address → click **Save**

---

## Step 6 — Configure .env

1. Copy `.env.example` to `.env`:
   ```
   copy .env.example .env       (Windows)
   cp .env.example .env         (Mac/Linux)
   ```
2. Open `.env` and fill in:
   ```
   GROQ_API_KEY=gsk_your_actual_key_here
   ```
   Get your free Groq key at: **https://console.groq.com**

---

## Step 7 — Run the App

```bash
# CLI — fetch and summarize your last 10 inbox emails
python main.py

# Web UI
streamlit run app.py
```

On **first run**:
- A browser window opens automatically
- Sign in with your Gmail account
- Click **"Allow"** to grant read-only access
- The window closes — the app continues
- A `token.json` is saved in `config/` so you won't need to log in again

---

## Common Issues

**"Access blocked: app hasn't completed verification"**
→ Click **"Advanced"** → **"Go to Email Summarizer (unsafe)"**
→ This is normal for personal/development apps

**"credentials.json not found"**
→ Make sure the file is at `config/credentials.json` (not in the root folder)

**"Token has been expired or revoked"**
→ Delete `config/token.json` and run again — it will re-authenticate

**Browser doesn't open**
→ Copy the URL printed in the terminal and open it manually

---

## Security Notes

- The app only requests **read-only** Gmail access — it cannot send, delete or modify emails
- Your credentials stay on your local machine — never uploaded anywhere
- Add these to `.gitignore` before pushing to GitHub:
  ```
  .env
  config/credentials.json
  config/token.json
  ```
