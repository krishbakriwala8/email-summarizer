"""
summarizer.py — AI summarization using Groq (free, fast)
Model: llama-3.1-8b-instant — best free model for email summarization
"""

import os
import json
from dataclasses import dataclass
from dotenv import load_dotenv

load_dotenv()


@dataclass
class EmailSummary:
    subject: str
    sender: str
    date_str: str
    one_liner: str
    key_points: list
    action_items: list
    category: str
    priority: str
    sentiment: str
    original_word_count: int
    summary_word_count: int
    reduction_pct: float

    def to_markdown(self) -> str:
        priority_emoji = {"High": "🔴", "Medium": "🟡", "Low": "🟢"}.get(self.priority, "⚪")
        sentiment_emoji = {"Positive": "😊", "Neutral": "😐", "Negative": "😟", "Urgent": "🚨"}.get(self.sentiment, "")
        lines = [
            f"## 📧 {self.subject}",
            f"**From:** {self.sender}",
            f"**Date:** {self.date_str}",
            f"**Priority:** {priority_emoji} {self.priority}  |  **Category:** {self.category}  |  **Sentiment:** {sentiment_emoji} {self.sentiment}",
            "",
            f"### TL;DR",
            f"> {self.one_liner}",
            "",
        ]
        if self.key_points:
            lines.append("### Key Points")
            for pt in self.key_points:
                lines.append(f"- {pt}")
            lines.append("")
        if self.action_items:
            lines.append("### ✅ Action Items")
            for item in self.action_items:
                lines.append(f"- [ ] {item}")
            lines.append("")
        if self.original_word_count > 0:
            lines.append(
                f"*{self.original_word_count} words → {self.summary_word_count} words "
                f"({self.reduction_pct:.0f}% reduction)*"
            )
        return "\n".join(lines)

    def to_dict(self) -> dict:
        return {
            "subject": self.subject,
            "sender": self.sender,
            "date": self.date_str,
            "one_liner": self.one_liner,
            "key_points": self.key_points,
            "action_items": self.action_items,
            "category": self.category,
            "priority": self.priority,
            "sentiment": self.sentiment,
            "stats": {
                "original_words": self.original_word_count,
                "summary_words": self.summary_word_count,
                "reduction_pct": round(self.reduction_pct, 1),
            },
        }


SYSTEM_PROMPT = (
    "You are an expert email analyst. Analyze emails and return structured JSON summaries. "
    "Always respond with valid JSON only — no markdown, no backticks, no extra text."
)


def build_prompt(subject: str, sender: str, body: str, length: str) -> str:
    length_guide = {
        "short":    "2-3 bullet points maximum",
        "medium":   "3-5 bullet points",
        "detailed": "5-7 bullet points with full context",
    }.get(length, "3-5 bullet points")

    # Truncate very long emails to avoid token limits
    body_trimmed = body[:4000] if len(body) > 4000 else body

    return f"""Analyze this real email and return ONLY this JSON (no markdown, no backticks):
{{
  "one_liner": "One clear sentence summarising the email's main point",
  "key_points": ["point 1", "point 2", "point 3"],
  "action_items": ["specific task the recipient must do"],
  "category": "one of: Meeting | Invoice | HR | Newsletter | Support | Project | Personal | Other",
  "priority": "one of: High | Medium | Low",
  "sentiment": "one of: Positive | Neutral | Negative | Urgent"
}}

Guidelines:
- key_points: {length_guide}
- action_items: ONLY concrete tasks needed from the recipient. Empty list [] if no action needed.
- priority High = needs reply within 24h, has deadline, or is marked urgent
- sentiment Urgent = hard deadlines or escalation language present

EMAIL TO ANALYZE:
Subject: {subject}
From: {sender}

{body_trimmed}"""


class EmailSummarizer:
    def __init__(self, backend: str = "groq", summary_length: str = None):
        self.backend = backend
        self.length = summary_length or os.getenv("SUMMARY_LENGTH", "medium")
        self._groq_client = None

    def _get_groq_client(self):
        if self._groq_client is None:
            from groq import Groq
            api_key = os.getenv("GROQ_API_KEY", "").strip()
            if not api_key or api_key == "gsk_your_key_here":
                raise ValueError(
                    "\n[ERROR] GROQ_API_KEY not set!\n"
                    "1. Open your .env file\n"
                    "2. Replace 'gsk_your_key_here' with your real key\n"
                    "3. Get a free key at: https://console.groq.com\n"
                )
            self._groq_client = Groq(api_key=api_key)
        return self._groq_client

    def summarize(self, email: dict) -> "EmailSummary":
        subject = email.get("subject", "(No Subject)")
        sender = email.get("sender", "Unknown")
        body = email.get("body") or email.get("snippet", "")
        date_str = str(email.get("date_str", ""))
        original_words = len(body.split())

        if not body.strip():
            body = email.get("snippet", "No content available.")

        prompt = build_prompt(subject, sender, body, self.length)

        try:
            client = self._get_groq_client()
            model = os.getenv("GROQ_MODEL", "llama-3.1-8b-instant")

            response = client.chat.completions.create(
                model=model,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": prompt},
                ],
                temperature=0.2,
                max_tokens=700,
                response_format={"type": "json_object"},
            )

            raw = response.choices[0].message.content.strip()
            result = json.loads(raw)
            result = self._validate(result)

        except ValueError as e:
            # API key not set
            raise
        except json.JSONDecodeError:
            # Try to extract JSON if model adds extra text
            import re
            match = re.search(r'\{.*\}', raw, re.DOTALL)
            if match:
                result = json.loads(match.group())
                result = self._validate(result)
            else:
                result = self._empty_result()
        except Exception as e:
            print(f"\n[WARN] AI error for '{subject[:40]}': {e}")
            return self._make_fallback(email, str(e))

        summary_text = result["one_liner"] + " ".join(result.get("key_points", []))
        summary_words = len(summary_text.split())
        reduction = max(0.0, (original_words - summary_words) / original_words * 100) if original_words > 0 else 0.0

        return EmailSummary(
            subject=subject,
            sender=sender,
            date_str=date_str,
            one_liner=result["one_liner"],
            key_points=result.get("key_points", []),
            action_items=result.get("action_items", []),
            category=result.get("category", "Other"),
            priority=result.get("priority", "Medium"),
            sentiment=result.get("sentiment", "Neutral"),
            original_word_count=original_words,
            summary_word_count=summary_words,
            reduction_pct=reduction,
        )

    def summarize_batch(self, emails: list) -> list:
        summaries = []
        total = len(emails)
        for i, email in enumerate(emails, 1):
            subj = email.get("subject", "...")[:55]
            print(f"[{i}/{total}] {subj}")
            summary = self.summarize(email)
            summaries.append(summary)
        print(f"\n✅ Done — {len(summaries)} emails summarized.")
        return summaries

    def export_digest(self, summaries: list, fmt: str = "markdown") -> str:
        if fmt == "json":
            return json.dumps([s.to_dict() for s in summaries], indent=2, default=str)

        if fmt == "text":
            lines = ["EMAIL DIGEST\n" + "=" * 50]
            for s in summaries:
                emoji = {"High": "🔴", "Medium": "🟡", "Low": "🟢"}.get(s.priority, "")
                lines += [
                    f"\n{emoji} [{s.priority}] {s.subject}",
                    f"From: {s.sender}",
                    f"Summary: {s.one_liner}",
                    f"Category: {s.category}",
                ]
                if s.action_items:
                    lines.append("Actions:")
                    for a in s.action_items:
                        lines.append(f"  ☐ {a}")
                lines.append("-" * 40)
            return "\n".join(lines)

        # Default: markdown
        high = [s for s in summaries if s.priority == "High"]
        med  = [s for s in summaries if s.priority == "Medium"]
        low  = [s for s in summaries if s.priority == "Low"]

        total_in = sum(s.original_word_count for s in summaries)
        total_out = sum(s.summary_word_count for s in summaries)
        reduction = round((total_in - total_out) / total_in * 100) if total_in > 0 else 0
        all_actions = [a for s in summaries for a in s.action_items]

        header = (
            f"# 📬 Email Digest — {len(summaries)} Emails\n\n"
            f"| Stat | Value |\n|------|-------|\n"
            f"| 🔴 High Priority | {len(high)} |\n"
            f"| 🟡 Medium Priority | {len(med)} |\n"
            f"| 🟢 Low Priority | {len(low)} |\n"
            f"| ✅ Action Items | {len(all_actions)} |\n"
            f"| 📉 Words Reduced | {total_in:,} → {total_out:,} ({reduction}%) |\n\n"
        )

        if all_actions:
            header += "## ✅ All Action Items\n"
            for action in all_actions:
                header += f"- [ ] {action}\n"
            header += "\n---\n\n"

        sections = []
        for group_label, group in [("🔴 High Priority", high), ("🟡 Medium Priority", med), ("🟢 Low Priority", low)]:
            if group:
                sections.append(f"## {group_label}\n\n" + "\n\n---\n\n".join(s.to_markdown() for s in group))

        return header + "\n\n".join(sections)

    @staticmethod
    def _validate(result: dict) -> dict:
        defaults = {
            "one_liner": "No summary generated.",
            "key_points": [],
            "action_items": [],
            "category": "Other",
            "priority": "Medium",
            "sentiment": "Neutral",
        }
        for k, v in defaults.items():
            if k not in result or not result[k]:
                result[k] = v
        for list_key in ("key_points", "action_items"):
            if isinstance(result[list_key], str):
                result[list_key] = [result[list_key]]
        return result

    @staticmethod
    def _empty_result() -> dict:
        return {
            "one_liner": "Could not parse AI response.",
            "key_points": [],
            "action_items": [],
            "category": "Other",
            "priority": "Medium",
            "sentiment": "Neutral",
        }

    @staticmethod
    def _make_fallback(email: dict, error: str) -> "EmailSummary":
        body = email.get("body", "")
        return EmailSummary(
            subject=email.get("subject", "(No Subject)"),
            sender=email.get("sender", "Unknown"),
            date_str=str(email.get("date_str", "")),
            one_liner=email.get("snippet", "Could not summarize.")[:200],
            key_points=["AI summarization failed — check your GROQ_API_KEY in .env"],
            action_items=[],
            category="Other",
            priority="Medium",
            sentiment="Neutral",
            original_word_count=len(body.split()),
            summary_word_count=0,
            reduction_pct=0.0,
        )
