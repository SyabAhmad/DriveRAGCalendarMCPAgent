from __future__ import annotations
from typing import List, Dict
import os

from dotenv import load_dotenv
load_dotenv()

import dateparser
import openai

OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY")
if OPENAI_API_KEY:
    openai.api_key = OPENAI_API_KEY


def extract_appointments_from_text(text: str) -> List[Dict]:
    """Use a small LLM-assisted extraction to find appointment-like lines and normalize dates.

    Returns list of {title, start_iso, end_iso (optional), description}.
    This is a best-effort extractor for the MVP.
    """
    # Heuristic: ask the LLM to list candidate appointment sentences.
    if OPENAI_API_KEY:
        prompt = (
            "Extract any meeting or appointment mentions from the following text. "
            "For each item return a JSON object with keys: title, datetime_text, duration_minutes (nullable), description. "
            "Return a JSON array only. If none, return [].\n\nText:\n" + text
        )
        resp = openai.ChatCompletion.create(model="gpt-4o-mini", messages=[{"role":"user","content":prompt}], max_tokens=600)
        content = resp["choices"][0]["message"]["content"].strip()
        # Try to parse JSON from content
        import json
        try:
            items = json.loads(content)
        except Exception:
            items = []
    else:
        # Fallback heuristic: find lines containing dates like Aug or digits
        items = []
        for line in text.splitlines():
            if any(month in line for month in ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"]) or any(digit in line for digit in ["AM","PM",":"]):
                items.append({"title": line.strip(), "datetime_text": line.strip(), "duration_minutes": None, "description": line.strip()})

    normalized = []
    for it in items:
        dt_text = it.get("datetime_text") or it.get("datetime") or ""
        # Try direct parse first
        parsed = dateparser.parse(dt_text, settings={"PREFER_DATES_FROM": "future"})
        # If parse failed, try searching for dates inside the text
        if not parsed:
            try:
                from dateparser.search import search_dates

                found = search_dates(dt_text, settings={"PREFER_DATES_FROM": "future"})
                if found:
                    # take first found date
                    parsed = found[0][1]
            except Exception:
                parsed = None
        if parsed:
            start_iso = parsed.isoformat()
            end_iso = None
            if it.get("duration_minutes"):
                import datetime

                end_iso = (parsed + datetime.timedelta(minutes=int(it.get("duration_minutes")))).isoformat()
            normalized.append({
                "title": it.get("title") or "Meeting",
                "start_iso": start_iso,
                "end_iso": end_iso,
                "description": it.get("description") or "",
            })
    return normalized


if __name__ == "__main__":
    sample = "Project sync, Aug 23, 3PM. Discuss milestones."
    print(extract_appointments_from_text(sample))
