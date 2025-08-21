from __future__ import annotations
import os
from typing import List, Optional

from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from google_auth_oauthlib.flow import InstalledAppFlow

SCOPES = ["https://www.googleapis.com/auth/drive.readonly"]


def authenticate_drive(credentials_path: Optional[str] = None, token_path: str = "token_drive.json") -> Credentials:
    """Authenticate to Google Drive using OAuth installed app flow.

    Requires a `credentials.json` file (OAuth client ID) pointed by credentials_path or by env var.
    Saves/loads token to `token_drive.json`.
    """
    credentials_path = credentials_path or os.environ.get("GOOGLE_CREDENTIALS_JSON", "credentials.json")
    if os.path.exists(token_path):
        creds = Credentials.from_authorized_user_file(token_path, SCOPES)
        return creds
    flow = InstalledAppFlow.from_client_secrets_file(credentials_path, SCOPES)
    creds = flow.run_local_server(port=0)
    with open(token_path, "w", encoding="utf-8") as f:
        f.write(creds.to_json())
    return creds


def list_drive_files(creds: Credentials, page_size: int = 100) -> List[dict]:
    service = build("drive", "v3", credentials=creds)
    results = service.files().list(pageSize=page_size, fields="files(id,name,mimeType,modifiedTime)").execute()
    items = results.get("files", [])
    return items


def download_file_text(creds: Credentials, file_id: str, mime_type: Optional[str] = None) -> str:
    """Download textual content from Drive. For Google Docs, export as text/plain.

    Returns extracted text (best-effort).
    """
    service = build("drive", "v3", credentials=creds)
    file = service.files().get(fileId=file_id, fields="id,name,mimeType").execute()
    mt = mime_type or file.get("mimeType")
    if mt == "application/vnd.google-apps.document":
        # export as plain text
        resp = service.files().export(fileId=file_id, mimeType="text/plain").execute()
        return resp.decode("utf-8") if isinstance(resp, bytes) else str(resp)
    else:
        # try simple media download for plain text types
        request = service.files().get_media(fileId=file_id)
        fh = request.execute()
        return fh.decode("utf-8") if isinstance(fh, bytes) else str(fh)
