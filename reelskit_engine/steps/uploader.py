import os
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from config import YOUTUBE_CLIENT_SECRET_PATH


def upload_to_youtube(video_path: Path, script: dict) -> str:
    try:
        from googleapiclient.discovery import build
        from googleapiclient.http import MediaFileUpload
        from google_auth_oauthlib.flow import InstalledAppFlow
        from google.auth.transport.requests import Request
        import pickle
    except ImportError:
        raise RuntimeError(
            "YouTube upload requires: pip install google-api-python-client google-auth-oauthlib google-auth-httplib2"
        )

    SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]
    token_path = Path("youtube_token.pickle")
    creds = None

    if token_path.exists():
        with open(token_path, "rb") as f:
            creds = pickle.load(f)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            secret_path = YOUTUBE_CLIENT_SECRET_PATH
            if not Path(secret_path).exists():
                raise RuntimeError(
                    f"YouTube OAuth client secret not found at: {secret_path}\n"
                    "Download it from Google Cloud Console → APIs & Services → Credentials"
                )
            flow = InstalledAppFlow.from_client_secrets_file(secret_path, SCOPES)
            creds = flow.run_local_server(port=0)
        with open(token_path, "wb") as f:
            pickle.dump(creds, f)

    youtube = build("youtube", "v3", credentials=creds)

    body = {
        "snippet": {
            "title": script.get("title", "YouTube Video"),
            "description": script.get("description", ""),
            "tags": script.get("tags", []),
            "categoryId": "27",
        },
        "status": {
            "privacyStatus": "private",
        },
    }

    media = MediaFileUpload(str(video_path), mimetype="video/mp4", resumable=True)
    request = youtube.videos().insert(part=",".join(body.keys()), body=body, media_body=media)

    print("  [uploader] Uploading to YouTube (this may take several minutes)...")
    response = None
    while response is None:
        status, response = request.next_chunk()
        if status:
            pct = int(status.progress() * 100)
            print(f"  [uploader] Upload progress: {pct}%")

    video_id = response.get("id")
    video_url = f"https://www.youtube.com/watch?v={video_id}"
    print(f"  [uploader] Uploaded successfully: {video_url}")
    return video_url
