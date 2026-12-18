"""Upload the generated KIRAXMIND Short to the authenticated YouTube channel."""
from __future__ import annotations

import json
import os
from pathlib import Path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

ROOT = Path(__file__).resolve().parents[2]
VIDEO = ROOT / "output" / "KIRAXMIND-short.mp4"
METADATA = ROOT / "output" / "metadata.json"
SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]


def main() -> None:
    required = ("YOUTUBE_CLIENT_ID", "YOUTUBE_CLIENT_SECRET", "YOUTUBE_REFRESH_TOKEN")
    missing = [name for name in required if not os.getenv(name)]
    if missing:
        raise RuntimeError("Missing GitHub Actions secrets: " + ", ".join(missing))

    if not VIDEO.is_file() or not METADATA.is_file():
        raise FileNotFoundError("Generated video or metadata is missing.")

    creds = Credentials(
        token=None,
        refresh_token=os.environ["YOUTUBE_REFRESH_TOKEN"],
        token_uri="https://oauth2.googleapis.com/token",
        client_id=os.environ["YOUTUBE_CLIENT_ID"],
        client_secret=os.environ["YOUTUBE_CLIENT_SECRET"],
        scopes=SCOPES,
    )
    creds.refresh(Request())

    metadata = json.loads(METADATA.read_text(encoding="utf-8"))
    body = {
        "snippet": {
            "title": str(metadata.get("title", "KIRAXMIND Short"))[:100],
            "description": str(metadata.get("description", ""))[:5000],
            "categoryId": "22",
        },
        # Keep uploads private until the channel owner reviews them.
        "status": {"privacyStatus": "private", "selfDeclaredMadeForKids": False},
    }

    youtube = build("youtube", "v3", credentials=creds, cache_discovery=False)
    request = youtube.videos().insert(
        part="snippet,status",
        body=body,
        media_body=MediaFileUpload(str(VIDEO), chunksize=-1, resumable=True),
    )
    response = None
    while response is None:
        _, response = request.next_chunk()
    print("YouTube upload complete. Video ID:", response.get("id"))


if __name__ == "__main__":
    main()
