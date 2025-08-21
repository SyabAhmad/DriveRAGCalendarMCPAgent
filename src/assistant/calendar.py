from __future__ import annotations
from typing import Dict, Optional
import os

from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

SCOPES = ["https://www.googleapis.com/auth/calendar.events"]


def authenticate_calendar(credentials_path: Optional[str] = None, token_path: str = "token_calendar.json") -> Credentials:
    credentials_path = credentials_path or os.environ.get("GOOGLE_CREDENTIALS_JSON", "credentials.json")
    if os.path.exists(token_path):
        creds = Credentials.from_authorized_user_file(token_path, SCOPES)
        return creds
    flow = InstalledAppFlow.from_client_secrets_file(credentials_path, SCOPES)
    creds = flow.run_local_server(port=0)
    with open(token_path, "w", encoding="utf-8") as f:
        f.write(creds.to_json())
    return creds


def create_calendar_event(creds: Credentials, event: Dict) -> Dict:
    """Event dict expects: summary, start (dict with dateTime, timeZone), end (dict), description (opt), location (opt)"""
    service = build("calendar", "v3", credentials=creds)
    created = service.events().insert(calendarId="primary", body=event).execute()
    return created
