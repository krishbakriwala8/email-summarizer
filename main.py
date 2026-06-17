#!/usr/bin/env python3
"""
main.py - Email Summarizer CLI
Fetches real Gmail emails and summarizes them with Groq AI (free).

Usage:
    python main.py                    # fetch last 10 inbox emails
    python main.py --max 20           # fetch last 20 emails
    python main.py --unread           # only unread emails
    python main.py --output digest.md # save results to file
    python main.py --format json      # JSON output
    python main.py --length detailed  # more detailed summaries
"""

import argparse
import sys
import os
from pathlib import Path
from datetime import datetime

# Fix Windows PowerShell UTF-8 encoding crash (emoji support)
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

sys.path.insert(0, str(Path(__file__).parent / "src"))

from dotenv import load_dotenv
load_dotenv()

from gmail_client import GmailClient
from summarizer import EmailSummarizer


def parse_args():
    p = argparse.ArgumentParser(description="AI Email Summarizer - Real Gmail emails with Groq AI")
    p.add_argument("--max",     type=int, default=10,       help="Number of emails to fetch (default: 10)")
    p.add_argument("--unread",  action="store_true",         help="Only fetch unread emails")
    p.add_argument("--label",   default="INBOX",             help="Gmail label: INBOX, SENT, STARRED (default: INBOX)")
    p.add_argument("--query",   default="",                  help="Gmail search query e.g. 'from:boss@company.com'")
    p.add_argument("--length",  default="medium",            choices=["short", "medium", "detailed"])
    p.add_argument("--format",  default="markdown",          choices=["markdown", "json", "text"])
    p.add_argument("--output",  default=None,                help="Save digest to this file e.g. digest.md")
    return p.parse_args()


def check_env():
    """Validate .env is configured before running."""
    api_key = os.getenv("GROQ_API_KEY", "").strip()
    if not api_key or api_key == "gsk_your_key_here":
        print("\n" + "="*55)
        print("  GROQ_API_KEY not configured")
        print("="*55)
        print("\n  1. Open your .env file")
        print("  2. Replace 'gsk_your_key_here' with your real key")
        print("  3. Get a free key at: https://console.groq.com\n")
        sys.exit(1)


def main():
    args = parse_args()
    check_env()

    print("\n" + "="*55)
    print("  Email Summarizer AI")
    print("="*55)

    # Step 1: Authenticate Gmail
    print("\n[1/3] Connecting to Gmail...")
    client = GmailClient()
    if not client.authenticate():
        print("\n[ERROR] Gmail authentication failed.")
        print("Follow the steps in GMAIL_SETUP.md")
        sys.exit(1)

    # Step 2: Fetch real emails
    print("\n[2/3] Fetching emails...")
    emails = client.fetch_emails(
        max_results=args.max,
        unread_only=args.unread,
        label=args.label,
        query=args.query,
    )

    if not emails:
        print("\n[WARN] No emails found. Try removing --unread or changing --label.")
        sys.exit(0)

    # Step 3: Summarize with Groq AI
    print(f"\n[3/3] Summarizing {len(emails)} emails with Groq AI...\n")
    summarizer = EmailSummarizer(backend="groq", summary_length=args.length)

    try:
        summaries = summarizer.summarize_batch(emails)
    except ValueError as e:
        print(e)
        sys.exit(1)

    # Output
    digest = summarizer.export_digest(summaries, fmt=args.format)

    if args.output:
        out_path = Path(args.output)
        out_path.write_text(digest, encoding="utf-8")
        print(f"\n[SAVED] Digest saved to: {out_path.resolve()}")
    else:
        print("\n" + "="*55)
        print(digest)

    # Stats
    total_in  = sum(s.original_word_count for s in summaries)
    total_out = sum(s.summary_word_count for s in summaries)
    actions   = sum(len(s.action_items) for s in summaries)
    high      = sum(1 for s in summaries if s.priority == "High")
    reduction = round((total_in - total_out) / total_in * 100) if total_in > 0 else 0

    print(f"\n{'='*55}")
    print(f"  Done: {len(summaries)} emails | {total_in} -> {total_out} words | {reduction}% reduction")
    print(f"  High priority: {high} | Action items: {actions}")
    print(f"{'='*55}\n")


if __name__ == "__main__":
    main()