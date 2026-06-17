"""
gmail_client.py — Real Gmail API integration
Fetches actual emails from your Gmail inbox using OAuth2
"""

import os
import base64
import json
import re
from datetime import datetime
from pathlib import Path
from typing import Optional
from dotenv import load_dotenv

load_dotenv()

try:
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow
    from googleapiclient.discovery import build
    from googleapiclient.errors import HttpError
    GMAIL_AVAILABLE = True
except ImportError:
    GMAIL_AVAILABLE = False

# Read-only scope — cannot send, delete or modify emails
SCOPES = ["https://www.googleapis.com/auth/gmail.readonly"]


class GmailClient:
    def __init__(self):
        self.credentials_file = os.getenv("GMAIL_CREDENTIALS_FILE", "config/credentials.json")
        self.token_file = os.getenv("GMAIL_TOKEN_FILE", "config/token.json")
        self.service = None
        self._authenticated = False

    def authenticate(self) -> bool:
        if not GMAIL_AVAILABLE:
            print("[ERROR] Google libraries missing. Run: pip install -r requirements.txt")
            return False

        creds = None
        token_path = Path(self.token_file)

        # Load saved token if exists
        if token_path.exists():
            try:
                creds = Credentials.from_authorized_user_file(str(token_path), SCOPES)
            except Exception:
                creds = None

        # Refresh expired token
        if creds and creds.expired and creds.refresh_token:
            try:
                creds.refresh(Request())
                print("[OK] Token refreshed.")
            except Exception:
                creds = None

        # First-time login — opens browser
        if not creds or not creds.valid:
            creds_path = Path(self.credentials_file)
            if not creds_path.exists():
                print(f"\n[ERROR] credentials.json not found at: {self.credentials_file}")
                print("Follow GMAIL_SETUP.md to get this file from Google Cloud Console.")
                return False

            print("\n[INFO] Opening browser for Gmail login...")
            print("[INFO] Sign in and grant read-only access when prompted.\n")
            flow = InstalledAppFlow.from_client_secrets_file(str(creds_path), SCOPES)
            creds = flow.run_local_server(port=0)

            # Save token for future runs
            token_path.parent.mkdir(parents=True, exist_ok=True)
            token_path.write_text(creds.to_json())
            print("[OK] Gmail authenticated! Token saved for future use.")

        try:
            self.service = build("gmail", "v1", credentials=creds)
            self._authenticated = True
            profile = self.service.users().getProfile(userId="me").execute()
            print(f"[OK] Connected as: {profile.get('emailAddress')}")
            return True
        except Exception as e:
            print(f"[ERROR] Could not connect to Gmail: {e}")
            return False

    def fetch_emails(
        self,
        max_results: int = 10,
        unread_only: bool = False,
        label: str = "INBOX",
        query: str = "",
    ) -> list[dict]:
        """Fetch real emails from Gmail."""
        if not self._authenticated:
            raise RuntimeError("Call authenticate() first.")

        # Build search query
        q_parts = []
        if unread_only:
            q_parts.append("is:unread")
        if query:
            q_parts.append(query)
        search_query = " ".join(q_parts)

        try:
            print(f"\n[Gmail] Fetching up to {max_results} emails from {label}...")
            result = self.service.users().messages().list(
                userId="me",
                maxResults=max_results,
                labelIds=[label],
                q=search_query,
            ).execute()

            messages = result.get("messages", [])
            if not messages:
                print("[INFO] No emails found.")
                return []

            emails = []
            for i, msg_ref in enumerate(messages, 1):
                print(f"  Fetching {i}/{len(messages)}...", end="\r")
                email_data = self._parse_message(msg_ref["id"])
                if email_data:
                    emails.append(email_data)

            print(f"[OK] Fetched {len(emails)} emails.          ")
            return emails

        except HttpError as e:
            print(f"[ERROR] Gmail API error: {e}")
            return []

    def _parse_message(self, message_id: str) -> Optional[dict]:
        try:
            msg = self.service.users().messages().get(
                userId="me", id=message_id, format="full"
            ).execute()

            headers = {
                h["name"].lower(): h["value"]
                for h in msg.get("payload", {}).get("headers", [])
            }

            subject = headers.get("subject", "(No Subject)")
            sender = headers.get("from", "Unknown")
            date_str = headers.get("date", "")
            date = self._parse_date(date_str)
            body = self._extract_body(msg["payload"])
            snippet = msg.get("snippet", "")
            is_read = "UNREAD" not in msg.get("labelIds", [])

            return {
                "id": message_id,
                "subject": subject,
                "sender": sender,
                "date": date,
                "date_str": date_str,
                "body": body if body else snippet,
                "snippet": snippet,
                "is_read": is_read,
                "word_count": len((body or snippet).split()),
            }
        except Exception as e:
            print(f"\n[WARN] Skipping message {message_id}: {e}")
            return None

    def _extract_body(self, payload: dict) -> str:
        """Recursively extract plain text from email payload."""
        body = ""

        mime = payload.get("mimeType", "")

        if "parts" in payload:
            # Prefer plain text, fall back to HTML
            plain, html = "", ""
            for part in payload["parts"]:
                part_mime = part.get("mimeType", "")
                data = part.get("body", {}).get("data", "")
                if part_mime == "text/plain" and data:
                    plain += base64.urlsafe_b64decode(data).decode("utf-8", errors="replace")
                elif part_mime == "text/html" and data:
                    html += self._strip_html(
                        base64.urlsafe_b64decode(data).decode("utf-8", errors="replace")
                    )
                elif "parts" in part:
                    plain += self._extract_body(part)
            body = plain if plain.strip() else html
        else:
            data = payload.get("body", {}).get("data", "")
            if data:
                raw = base64.urlsafe_b64decode(data).decode("utf-8", errors="replace")
                body = self._strip_html(raw) if "html" in mime else raw

        return body.strip()

    @staticmethod
    def _strip_html(html: str) -> str:
        clean = re.sub(r"<style[^>]*>.*?</style>", " ", html, flags=re.DOTALL)
        clean = re.sub(r"<script[^>]*>.*?</script>", " ", clean, flags=re.DOTALL)
        clean = re.sub(r"<[^>]+>", " ", clean)
        clean = re.sub(r"[ \t]+", " ", clean)
        clean = re.sub(r"\n{3,}", "\n\n", clean)
        return clean.strip()

    @staticmethod
    def _parse_date(date_str: str) -> Optional[datetime]:
        for fmt in [
            "%a, %d %b %Y %H:%M:%S %z",
            "%d %b %Y %H:%M:%S %z",
            "%a, %d %b %Y %H:%M:%S %Z",
            "%a, %d %b %Y %H:%M:%S +0000 (UTC)",
        ]:
            try:
                return datetime.strptime(date_str.strip()[:31], fmt)
            except ValueError:
                continue
        return None
