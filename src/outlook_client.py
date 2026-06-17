"""
outlook_client.py — Microsoft Outlook / Office 365 integration
Uses Microsoft Graph API (free with any Microsoft 365 account)

Setup: https://portal.azure.com > App registrations > New registration
Required permissions: Mail.Read (delegated)
"""

import os
import json
import webbrowser
from datetime import datetime
from typing import Optional
from urllib.parse import urlencode, urlparse, parse_qs

from dotenv import load_dotenv

load_dotenv()


try:
    import urllib.request
    import urllib.error
    REQUESTS_AVAILABLE = True
except ImportError:
    REQUESTS_AVAILABLE = False


GRAPH_API_BASE = "https://graph.microsoft.com/v1.0"
AUTH_BASE = "https://login.microsoftonline.com"
SCOPES = "Mail.Read offline_access"


class OutlookClient:
    """
    Microsoft Outlook email client using Graph API.

    Usage:
        client = OutlookClient()
        auth_url = client.get_auth_url()
        # User opens URL, copies callback URL
        client.exchange_code(callback_url)
        emails = client.fetch_emails(max_results=10)
    """

    def __init__(self):
        self.client_id = os.getenv("OUTLOOK_CLIENT_ID")
        self.client_secret = os.getenv("OUTLOOK_CLIENT_SECRET")
        self.tenant_id = os.getenv("OUTLOOK_TENANT_ID", "common")
        self.redirect_uri = "http://localhost:8080/callback"
        self._access_token = None
        self._token_cache_file = "config/outlook_token.json"

        self._load_cached_token()

    # ── Authentication ─────────────────────────────────────────────────────────

    def get_auth_url(self) -> str:
        """Generate OAuth2 authorization URL. Open this in browser."""
        if not self.client_id:
            raise ValueError("OUTLOOK_CLIENT_ID not set in .env")

        params = {
            "client_id": self.client_id,
            "response_type": "code",
            "redirect_uri": self.redirect_uri,
            "scope": SCOPES,
            "response_mode": "query",
        }
        url = f"{AUTH_BASE}/{self.tenant_id}/oauth2/v2.0/authorize?{urlencode(params)}"
        return url

    def exchange_code(self, callback_url_or_code: str) -> bool:
        """
        Exchange authorization code for access token.

        Args:
            callback_url_or_code: Either the full callback URL or just the code param

        Returns:
            True on success
        """
        if not self.client_id or not self.client_secret:
            raise ValueError("OUTLOOK_CLIENT_ID and OUTLOOK_CLIENT_SECRET required")

        # Extract code from URL if full URL provided
        if callback_url_or_code.startswith("http"):
            parsed = urlparse(callback_url_or_code)
            code = parse_qs(parsed.query).get("code", [None])[0]
            if not code:
                raise ValueError("No 'code' parameter found in callback URL")
        else:
            code = callback_url_or_code

        token_url = f"{AUTH_BASE}/{self.tenant_id}/oauth2/v2.0/token"
        data = {
            "client_id": self.client_id,
            "client_secret": self.client_secret,
            "code": code,
            "redirect_uri": self.redirect_uri,
            "grant_type": "authorization_code",
            "scope": SCOPES,
        }

        response = self._post(token_url, data, content_type="form")
        if response and "access_token" in response:
            self._access_token = response["access_token"]
            self._save_token(response)
            print("[Success] Outlook authenticated successfully!")
            return True

        print(f"[Error] Token exchange failed: {response}")
        return False

    # ── Email Fetching ─────────────────────────────────────────────────────────

    def fetch_emails(
        self,
        max_results: int = 20,
        folder: str = "Inbox",
        unread_only: bool = False,
    ) -> list[dict]:
        """
        Fetch emails from Outlook via Microsoft Graph API.

        Args:
            max_results: Number of emails to fetch
            folder: Folder name (Inbox, SentItems, Drafts, etc.)
            unread_only: Only fetch unread messages

        Returns:
            List of email dicts matching the same schema as GmailClient
        """
        if not self._access_token:
            print("[Error] Not authenticated. Call get_auth_url() and exchange_code() first.")
            return []

        params = {
            "$top": max_results,
            "$select": "subject,from,receivedDateTime,body,bodyPreview,isRead",
            "$orderby": "receivedDateTime desc",
        }
        if unread_only:
            params["$filter"] = "isRead eq false"

        url = f"{GRAPH_API_BASE}/me/mailFolders/{folder}/messages?{urlencode(params)}"
        response = self._get(url)

        if not response or "value" not in response:
            print(f"[Error] Could not fetch emails: {response}")
            return []

        emails = []
        for msg in response["value"]:
            emails.append(self._parse_message(msg))

        print(f"[Success] Fetched {len(emails)} Outlook emails.")
        return emails

    def _parse_message(self, msg: dict) -> dict:
        """Convert Graph API message to standard email dict."""
        sender_info = msg.get("from", {}).get("emailAddress", {})
        sender = f"{sender_info.get('name', '')} <{sender_info.get('address', '')}>".strip()

        body_content = msg.get("body", {}).get("content", "")
        if msg.get("body", {}).get("contentType") == "html":
            # Simple HTML strip
            import re
            body_content = re.sub(r"<[^>]+>", " ", body_content)
            body_content = re.sub(r"\s+", " ", body_content).strip()

        date_str = msg.get("receivedDateTime", "")
        try:
            date = datetime.fromisoformat(date_str.replace("Z", "+00:00"))
        except Exception:
            date = None

        return {
            "id": msg.get("id", ""),
            "subject": msg.get("subject", "(No Subject)"),
            "sender": sender,
            "date": date,
            "date_str": date_str,
            "body": body_content,
            "snippet": msg.get("bodyPreview", ""),
            "labels": [],
            "is_read": msg.get("isRead", True),
            "word_count": len(body_content.split()),
        }

    # ── Internal HTTP helpers ──────────────────────────────────────────────────

    def _get(self, url: str) -> Optional[dict]:
        """Authenticated GET request to Graph API."""
        req = urllib.request.Request(
            url,
            headers={
                "Authorization": f"Bearer {self._access_token}",
                "Content-Type": "application/json",
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                return json.loads(resp.read())
        except urllib.error.HTTPError as e:
            body = e.read().decode()
            print(f"[HTTP Error {e.code}] {body}")
            if e.code == 401:
                print("[Info] Token may be expired. Re-authenticate.")
            return None

    def _post(self, url: str, data: dict, content_type: str = "json") -> Optional[dict]:
        """POST request (used for token exchange)."""
        if content_type == "form":
            from urllib.parse import urlencode as ue
            payload = ue(data).encode()
            ct = "application/x-www-form-urlencoded"
        else:
            payload = json.dumps(data).encode()
            ct = "application/json"

        req = urllib.request.Request(url, data=payload, headers={"Content-Type": ct}, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                return json.loads(resp.read())
        except urllib.error.HTTPError as e:
            print(f"[HTTP Error {e.code}] {e.read().decode()}")
            return None

    def _load_cached_token(self):
        """Load cached access token if available."""
        try:
            with open(self._token_cache_file) as f:
                data = json.load(f)
                self._access_token = data.get("access_token")
        except (FileNotFoundError, json.JSONDecodeError):
            pass

    def _save_token(self, token_data: dict):
        """Cache token to disk."""
        import pathlib
        pathlib.Path(self._token_cache_file).parent.mkdir(parents=True, exist_ok=True)
        with open(self._token_cache_file, "w") as f:
            json.dump(token_data, f, indent=2)
