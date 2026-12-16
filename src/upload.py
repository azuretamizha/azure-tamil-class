"""Upload to the Azure Tamizha channel + chapters + module playlist + thumbnail."""
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from googleapiclient.http import MediaFileUpload

from config import YT_PRIVACY, env

SCOPES = ["https://www.googleapis.com/auth/youtube"]


def _client():
    creds = Credentials(None, refresh_token=env("YT_REFRESH_TOKEN", required=True),
                        token_uri="https://oauth2.googleapis.com/token",
                        client_id=env("YT_CLIENT_ID", required=True),
                        client_secret=env("YT_CLIENT_SECRET", required=True), scopes=SCOPES)
    return build("youtube", "v3", credentials=creds, cache_discovery=False)


def _mmss(t):
    t = int(t)
    return f"{t // 3600}:{(t % 3600) // 60:02d}:{t % 60:02d}" if t >= 3600 else f"{t // 60}:{t % 60:02d}"


def chapters_text(chapters):
    kept = []
    for start, name in chapters:          # YouTube: first at 0:00, each chapter >= 10 s
        if kept and start - kept[-1][0] < 10:
            continue
        kept.append((start, name))
    if len(kept) < 3:
        return ""
    return "\n".join(f"{_mmss(s)} {n}" for s, n in kept)


def _quota_guard(e):
    if "quotaExceeded" in str(e) or "uploadLimitExceeded" in str(e):
        raise SystemExit("YOUTUBE DAILY LIMIT REACHED (quotaExceeded): no more uploads today. "
                         "It resets around 1:30 PM IST.") from e


def _playlist(yt, prog, unit):
    key = str(unit["module"]["module_no"])
    if key in prog["playlists"]:
        return prog["playlists"][key]
    title = f"Azure Tamil | Module {key}: {unit['module']['title']}"[:150]
    resp = yt.playlists().insert(part="snippet,status", body={
        "snippet": {"title": title, "description": f"{unit['course_title']} - Module {key}",
                    "defaultLanguage": "ta"},
        "status": {"privacyStatus": "public"}}).execute()
    prog["playlists"][key] = resp["id"]
    return resp["id"]


def upload(final, thumb, data, chapters, unit, prog):
    yt = _client()
    chap = chapters_text(chapters)
    desc = data["description"]
    if chap:
        desc += "\n\n📚 இந்த class-ல:\n" + chap
    desc += ("\n\nஇந்த course-ஐ ஆரம்பத்திலிருந்து பார்க்க Playlist-ஐ follow பண்ணுங்க."
             "\n#Azure #AzureTamil #CloudComputing #Tamil")
    tags, size = [], 0
    for t in data["tags"]:
        t = str(t).lstrip("#")
        if size + len(t) > 450:
            break
        tags.append(t)
        size += len(t) + 1
    body = {"snippet": {"title": data["video_title"][:100], "description": desc[:4900], "tags": tags,
                        "categoryId": "27", "defaultLanguage": "ta", "defaultAudioLanguage": "ta"},
            "status": {"privacyStatus": YT_PRIVACY, "selfDeclaredMadeForKids": False}}
    media = MediaFileUpload(str(final), mimetype="video/mp4", chunksize=8 * 1024 * 1024, resumable=True)
    request = yt.videos().insert(part="snippet,status", body=body, media_body=media)
    response = None
    try:
        while response is None:
            _, response = request.next_chunk()
    except HttpError as e:
        _quota_guard(e)
        raise
    vid = response["id"]
    print(f"Uploaded: https://youtu.be/{vid}")

    try:
        yt.thumbnails().set(videoId=vid, media_body=MediaFileUpload(str(thumb), mimetype="image/png")).execute()
    except HttpError as e:
        print(f"Thumbnail skipped (verify the channel phone number to enable): {e}")
    try:
        pl = _playlist(yt, prog, unit)
        yt.playlistItems().insert(part="snippet", body={"snippet": {
            "playlistId": pl, "resourceId": {"kind": "youtube#video", "videoId": vid}}}).execute()
    except HttpError as e:
        print(f"Playlist step skipped: {e}")
    return vid
