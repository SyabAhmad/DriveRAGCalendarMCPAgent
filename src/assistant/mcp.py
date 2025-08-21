from __future__ import annotations
from typing import List, Dict, Optional

from .drive_connector import authenticate_drive, list_drive_files, download_file_text
from .calendar import authenticate_calendar, create_calendar_event


class DriveMCPClient:
    """Minimal MCP-style client for Drive """

    def __init__(self, credentials_path: Optional[str] = None):
        self.creds = authenticate_drive(credentials_path)

    def list_files(self, limit: int = 50) -> List[Dict]:
        return list_drive_files(self.creds, page_size=limit)

    def download_text(self, file_id: str, mime_type: Optional[str] = None) -> str:
        return download_file_text(self.creds, file_id, mime_type)


class CalendarMCPClient:
    """Minimal MCP-style client for Calendar """

    def __init__(self, credentials_path: Optional[str] = None):
        self.creds = authenticate_calendar(credentials_path)

    def create_event(self, event: Dict) -> Dict:
        return create_calendar_event(self.creds, event)
