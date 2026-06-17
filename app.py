"""
app.py — Streamlit Web UI for Email Summarizer
Connects to REAL Gmail inbox using OAuth2 + Groq AI (free)

Run: streamlit run app.py
"""

import sys
import os
import json
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).parent / "src"))

import streamlit as st
from dotenv import load_dotenv, set_key

load_dotenv()

# ── Page config ────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Email Summarizer AI",
    page_icon="📧",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
.metric-row { display:flex; gap:12px; margin-bottom:1rem; }
.metric-box { flex:1; background:var(--secondary-background-color);
              border-radius:10px; padding:14px; text-align:center; }
.metric-box .val { font-size:1.8rem; font-weight:700; }
.metric-box .lbl { font-size:0.78rem; color:gray; margin-top:2px; }
.action-item { background:#1a2332; border-left:3px solid #00cc96;
               padding:8px 12px; margin:3px 0; border-radius:0 8px 8px 0; font-size:0.9rem; }
.email-card  { border:1px solid rgba(255,255,255,0.08); border-radius:10px;
               padding:1rem; margin-bottom:0.75rem; }
</style>
""", unsafe_allow_html=True)

PRIORITY_ICON = {"High": "🔴", "Medium": "🟡", "Low": "🟢"}
SENTIMENT_ICON = {"Positive": "😊", "Neutral": "😐", "Negative": "😟", "Urgent": "🚨"}
CATEGORY_ICON = {
    "Meeting": "📅", "Invoice": "💰", "HR": "👥", "Newsletter": "📰",
    "Support": "🛠️", "Project": "🚀", "Personal": "👤", "Other": "📁",
}

# ── Sidebar ────────────────────────────────────────────────────────────────────
with st.sidebar:
    st.title("⚙️ Configuration")
    st.divider()

    # Groq API key
    st.subheader("1. Groq API Key")
    saved_key = os.getenv("GROQ_API_KEY", "")
    key_input = st.text_input(
        "Paste your Groq key",
        value=saved_key if saved_key != "gsk_your_key_here" else "",
        type="password",
        help="Free at console.groq.com — 6,000 requests/day",
        placeholder="gsk_...",
    )
    if key_input:
        os.environ["GROQ_API_KEY"] = key_input
        # Save to .env file if it exists
        env_path = Path(".env")
        if env_path.exists():
            set_key(str(env_path), "GROQ_API_KEY", key_input)

    model_choice = st.selectbox("AI Model", [
        "llama-3.1-8b-instant",
        "mixtral-8x7b-32768",
        "gemma2-9b-it",
    ], help="llama-3.1-8b-instant is fastest and free")
    os.environ["GROQ_MODEL"] = model_choice

    st.divider()

    # Gmail settings
    st.subheader("2. Gmail Settings")
    max_emails   = st.slider("Emails to fetch", 1, 50, 10)
    unread_only  = st.checkbox("Unread only", value=False)
    label        = st.selectbox("Label / Folder", ["INBOX", "SENT", "STARRED", "IMPORTANT"])
    query        = st.text_input("Search filter (optional)", placeholder="from:boss@company.com")
    summary_len  = st.radio("Summary detail", ["short", "medium", "detailed"], index=1)

    st.divider()

    # Connect button
    connect_btn = st.button("🔗 Connect Gmail & Fetch Emails", type="primary", use_container_width=True)

    st.divider()
    st.caption(
        "**Setup needed?**\nSee `GMAIL_SETUP.md` for step-by-step instructions "
        "to get your `credentials.json` from Google Cloud Console."
    )

# ── Main area ──────────────────────────────────────────────────────────────────
st.title("📧 Email Summarizer AI")
st.caption("Real Gmail emails · Groq AI (free) · Structured summaries with action items")

# ── Validation helpers ─────────────────────────────────────────────────────────
def validate_setup() -> tuple[bool, str]:
    api_key = os.getenv("GROQ_API_KEY", "").strip()
    if not api_key or api_key == "gsk_your_key_here":
        return False, "⚠️ Groq API key not set. Enter it in the sidebar."
    creds = Path("config/credentials.json")
    if not creds.exists():
        return False, "⚠️ `config/credentials.json` not found. Follow **GMAIL_SETUP.md** to download it."
    return True, ""

# ── Fetch + summarize on button click ─────────────────────────────────────────
if connect_btn:
    ok, msg = validate_setup()
    if not ok:
        st.error(msg)
        st.stop()

    # Fetch emails
    with st.status("Connecting to Gmail...", expanded=True) as status:
        try:
            from gmail_client import GmailClient
            client = GmailClient()
            st.write("🔑 Authenticating with Gmail...")
            if not client.authenticate():
                st.error("Gmail authentication failed. Check `GMAIL_SETUP.md`.")
                st.stop()

            st.write(f"📥 Fetching {max_emails} emails from {label}...")
            emails = client.fetch_emails(
                max_results=max_emails,
                unread_only=unread_only,
                label=label,
                query=query,
            )

            if not emails:
                status.update(label="No emails found.", state="error")
                st.warning("No emails found. Try unchecking 'Unread only' or changing the label.")
                st.stop()

            st.write(f"✅ Fetched **{len(emails)}** emails")
            status.update(label=f"Fetched {len(emails)} emails — now summarizing...", state="running")

            # Summarize
            from summarizer import EmailSummarizer
            summarizer = EmailSummarizer(backend="groq", summary_length=summary_len)
            summaries = []
            prog = st.progress(0)
            for i, email in enumerate(emails, 1):
                st.write(f"🤖 [{i}/{len(emails)}] {email.get('subject','')[:60]}")
                summary = summarizer.summarize(email)
                summaries.append(summary)
                prog.progress(i / len(emails))

            prog.empty()
            status.update(label=f"✅ {len(summaries)} emails summarized!", state="complete")
            st.session_state["summaries"] = summaries

        except ValueError as e:
            st.error(str(e))
            st.stop()
        except Exception as e:
            st.error(f"Error: {e}")
            st.stop()

# ── Display results ────────────────────────────────────────────────────────────
if "summaries" in st.session_state and st.session_state["summaries"]:
    summaries = st.session_state["summaries"]

    # Stats row
    total_in    = sum(s.original_word_count for s in summaries)
    total_out   = sum(s.summary_word_count for s in summaries)
    reduction   = round((total_in - total_out) / total_in * 100) if total_in > 0 else 0
    high_count  = sum(1 for s in summaries if s.priority == "High")
    action_count= sum(len(s.action_items) for s in summaries)

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("📧 Emails",        len(summaries))
    c2.metric("📉 Words Reduced", f"{reduction}%")
    c3.metric("🔴 High Priority", high_count)
    c4.metric("✅ Action Items",  action_count)

    st.divider()

    # All action items at a glance
    all_actions = [(s.subject, a) for s in summaries for a in s.action_items]
    if all_actions:
        with st.expander(f"✅ All Action Items ({len(all_actions)})", expanded=True):
            for subj, action in all_actions:
                st.markdown(
                    f"<div class='action-item'>☐ {action} <span style='color:gray;font-size:0.8em'>— {subj[:45]}</span></div>",
                    unsafe_allow_html=True,
                )

    st.divider()

    # Filters
    col_f1, col_f2, col_f3 = st.columns(3)
    with col_f1:
        filter_priority = st.multiselect(
            "Priority", ["High", "Medium", "Low"],
            default=["High", "Medium", "Low"]
        )
    with col_f2:
        cats = sorted(set(s.category for s in summaries))
        filter_cat = st.multiselect("Category", cats, default=cats)
    with col_f3:
        sort_by = st.selectbox("Sort by", ["Priority", "Date (newest)", "Date (oldest)"])

    # Sort
    order = {"High": 0, "Medium": 1, "Low": 2}
    filtered = [s for s in summaries if s.priority in filter_priority and s.category in filter_cat]
    if sort_by == "Priority":
        filtered = sorted(filtered, key=lambda s: order.get(s.priority, 9))
    elif sort_by == "Date (newest)":
        filtered = list(reversed(filtered))

    st.subheader(f"📑 Summaries ({len(filtered)})")

    for s in filtered:
        picon = PRIORITY_ICON.get(s.priority, "⚪")
        cicon = CATEGORY_ICON.get(s.category, "📁")
        sicon = SENTIMENT_ICON.get(s.sentiment, "")

        with st.expander(f"{picon} {cicon} {s.subject}", expanded=(s.priority == "High")):
            col1, col2, col3 = st.columns([3, 1, 1])
            with col1:
                st.caption(f"**From:** {s.sender}")
                st.caption(f"**Date:** {s.date_str[:30] if s.date_str else '—'}")
            with col2:
                st.metric("Priority",  f"{picon} {s.priority}")
            with col3:
                st.metric("Sentiment", f"{sicon} {s.sentiment}")

            st.markdown("---")
            st.markdown(f"**💡 TL;DR:** {s.one_liner}")

            if s.key_points:
                st.markdown("**Key Points:**")
                for pt in s.key_points:
                    st.markdown(f"&nbsp;&nbsp;• {pt}")

            if s.action_items:
                st.markdown("**✅ Action Items:**")
                for item in s.action_items:
                    st.markdown(
                        f"<div class='action-item'>☐ {item}</div>",
                        unsafe_allow_html=True,
                    )

            if s.original_word_count > 0:
                st.caption(
                    f"📊 {s.original_word_count} words → {s.summary_word_count} words "
                    f"({s.reduction_pct:.0f}% reduction) · {s.category}"
                )

    # Export
    st.divider()
    col_e1, col_e2 = st.columns(2)
    with col_e1:
        export_fmt = st.selectbox("Export format", ["markdown", "json", "text"])
    with col_e2:
        st.write("")
        st.write("")
        if st.button("📥 Export Digest", use_container_width=True):
            from summarizer import EmailSummarizer
            summ = EmailSummarizer()
            digest = summ.export_digest(summaries, fmt=export_fmt)
            ext = {"markdown": "md", "json": "json", "text": "txt"}[export_fmt]
            fname = f"email_digest_{datetime.now().strftime('%Y%m%d_%H%M')}.{ext}"
            st.download_button(
                f"⬇️ Download {fname}",
                data=digest,
                file_name=fname,
                mime="text/plain",
                use_container_width=True,
            )

else:
    # Welcome state — show setup instructions
    ok, err_msg = validate_setup()

    if not ok:
        st.info(err_msg)

    st.markdown("""
    ### How to get started

    **1. Get a free Groq API key**
    - Go to [console.groq.com](https://console.groq.com) and sign up
    - Create an API key → paste it in the sidebar

    **2. Set up Gmail API** *(one time only)*
    - Follow the steps in **`GMAIL_SETUP.md`** in your project folder
    - Download `credentials.json` → place it in the `config/` folder

    **3. Click "Connect Gmail & Fetch Emails"** in the sidebar

    ---
    The app will open your browser for Gmail sign-in, fetch your real emails,
    and summarize them with AI in seconds.
    """)
