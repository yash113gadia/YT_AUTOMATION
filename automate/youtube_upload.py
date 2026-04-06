"""Upload finished videos to YouTube via the YouTube Data API v3."""

from __future__ import annotations

import logging
from pathlib import Path

from config import YOUTUBE_CLIENT_SECRET_FILE, output_dir, project_path
from prompt_parser import ProjectData

log = logging.getLogger(__name__)

YOUTUBE_API_SERVICE = "youtube"
YOUTUBE_API_VERSION = "v3"
SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]
TOKEN_FILE = Path(__file__).resolve().parent / "youtube_token.json"


def _get_authenticated_service():
    """Build an authenticated YouTube API service using OAuth2."""
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow
    from googleapiclient.discovery import build

    creds = None
    if TOKEN_FILE.exists():
        creds = Credentials.from_authorized_user_file(str(TOKEN_FILE), SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            from google.auth.transport.requests import Request
            creds.refresh(Request())
        else:
            secret_file = Path(YOUTUBE_CLIENT_SECRET_FILE)
            if not secret_file.exists():
                raise RuntimeError(
                    f"YouTube client secret not found: {secret_file}\n"
                    "1. Go to https://console.cloud.google.com\n"
                    "2. Enable YouTube Data API v3\n"
                    "3. Create OAuth credentials (Desktop app)\n"
                    "4. Download client_secret.json to automate/\n"
                    "   Or set YOUTUBE_CLIENT_SECRET_FILE env var"
                )
            flow = InstalledAppFlow.from_client_secrets_file(str(secret_file), SCOPES)
            creds = flow.run_local_server(port=0)

        TOKEN_FILE.write_text(creds.to_json())

    return build(YOUTUBE_API_SERVICE, YOUTUBE_API_VERSION, credentials=creds)


def upload(project: ProjectData, dry_run: bool = False) -> str | None:
    """Upload the final video for a project. Returns video URL or None."""
    odir = output_dir(project.name)
    final_video = odir / f"{project.name}_FINAL.mp4"

    if not final_video.exists():
        log.warning("[%s] Final video not found: %s — skipping upload", project.name, final_video)
        return None

    yt = project.youtube
    if not yt.title:
        log.warning("[%s] No YouTube title found — skipping upload", project.name)
        return None

    # Build description with hashtags
    description = yt.description

    body = {
        "snippet": {
            "title": yt.title,
            "description": description,
            "tags": yt.tags,
            "categoryId": "27",  # Education
            "defaultLanguage": "en",
        },
        "status": {
            "privacyStatus": "private",  # Upload as private first for review
            "selfDeclaredMadeForKids": True,
        },
    }

    if dry_run:
        log.info("[%s] DRY RUN — would upload:", project.name)
        log.info("  File:  %s", final_video)
        log.info("  Title: %s", yt.title)
        log.info("  Tags:  %s", ", ".join(yt.tags[:5]))
        log.info("  Made for kids: True")
        log.info("  Privacy: private (change to public after review)")
        return None

    log.info("[%s] Uploading to YouTube...", project.name)
    log.info("  Title: %s", yt.title)

    from googleapiclient.http import MediaFileUpload

    youtube = _get_authenticated_service()
    media = MediaFileUpload(str(final_video), mimetype="video/mp4", resumable=True)

    request = youtube.videos().insert(
        part="snippet,status",
        body=body,
        media_body=media,
    )

    response = None
    while response is None:
        status, response = request.next_chunk()
        if status:
            log.info("  Upload progress: %d%%", int(status.progress() * 100))

    video_id = response["id"]
    video_url = f"https://youtu.be/{video_id}"
    log.info("  Upload complete: %s", video_url)

    # Set thumbnail from scene 1 image
    thumbnail_path = project_path(project.name) / (
        project.scenes[0].save_image_as if project.scenes else "scene_01_hook.png"
    )
    if thumbnail_path.exists():
        try:
            youtube.thumbnails().set(
                videoId=video_id,
                media_body=MediaFileUpload(str(thumbnail_path), mimetype="image/png"),
            ).execute()
            log.info("  Thumbnail set from: %s", thumbnail_path.name)
        except Exception as e:
            log.warning("  Could not set thumbnail: %s", e)

    return video_url


# ── CLI ────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    import sys
    logging.basicConfig(level=logging.INFO, format="%(message)s")

    from prompt_parser import parse_project, parse_all_projects

    dry = "--dry-run" in sys.argv
    if "--project" in sys.argv:
        idx = sys.argv.index("--project") + 1
        projects = [parse_project(sys.argv[idx])]
    else:
        projects = parse_all_projects()

    for p in projects:
        upload(p, dry_run=dry)
