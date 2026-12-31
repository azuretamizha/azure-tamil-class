"""Upload to the Azure Tamizha channel with SEO title/description, chapters, thumbnail,
course + module playlists, and a 'next class' link added to the previous video.
Quota (checked Dec 2026): videos.insert has its own allowance of 100 uploads/day. Other calls share
10,000 units/day: thumbnail 50 + 2 playlist items 100 + previous-video update 51 + checks = about 250 per class."""
import re
import time

from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from googleapiclient.http import MediaFileUpload

from config import YT_PRIVACY, env
from docs_shots import credit_lines

SCOPES = ["https://www.googleapis.com/auth/youtube"]
SEO_TAGS = ["azure tutorial in tamil", "azure in tamil", "azure tamil", "microsoft azure tamil",
            "cloud computing tamil", "cloud computing in tamil", "azure for beginners tamil",
            "az-900 tamil", "azure tamizha", "learn azure tamil"]
HASHTAGS = "#AzureTamil #AzureTutorialTamil #CloudComputingTamil"
COURSE_PLAYLIST = "Azure Tutorial in Tamil – Full Course (Beginner to Cloud Engineer)"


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


PART_RE = re.compile(r"\s*\(?\bpart[\s-]*\d+\)?", re.I)


def _topic(unit, data):
    """Topic text without any 'Part N' Gemini added; the code adds the part number itself."""
    topic = data.get("title_topic") or unit["lesson"]["title_en"]
    return PART_RE.sub("", topic).strip(" -|:") or unit["lesson"]["title_en"]


def seo_title(unit, data):
    topic = _topic(unit, data)
    part = f" (Part {unit['part_no']})" if unit["total_parts"] > 1 else ""
    prefix = f"Azure Tutorial in Tamil | Class {unit['global_lesson_no']}: "
    for suffix in (" | Cloud for Beginners", ""):
        title = f"{prefix}{topic}{part}{suffix}"
        if len(title) <= 100:
            return title
    return (prefix + topic)[:100 - len(part)] + part


def seo_description(unit, data, chapters, prev_id, course_pl):
    topic = _topic(unit, data)
    part = f" (Part {unit['part_no']})" if unit["total_parts"] > 1 else ""
    lines = [f"Azure Tutorial in Tamil – Class {unit['global_lesson_no']}{part}: {topic}",
             "Microsoft Azure & Cloud Computing-ஐ zero-ல இருந்து தமிழ்ல கத்துக்கோங்க – IT background தேவையில்லை.",
             "", data["description"], ""]
    credit = credit_lines(data)                # CC BY 4.0 attribution for portal screenshots
    if credit:
        lines += credit + [""]
    if prev_id:
        lines.append(f"▶ முந்தைய class: https://youtu.be/{prev_id}")
    if course_pl:
        lines.append(f"📚 Full course playlist: https://www.youtube.com/playlist?list={course_pl}")
    chap = chapters_text(chapters)
    if chap:
        lines += ["", "📌 இந்த class-ல:", chap]
    lines += ["", HASHTAGS]
    return "\n".join(lines)[:4900]


def _tags(data):
    tags, size, seen = [], 0, set()
    for t in SEO_TAGS + [str(x).lstrip("#") for x in data["tags"]]:
        key = t.lower().strip()
        if not key or key in seen or size + len(t) > 450:
            continue
        seen.add(key)
        tags.append(t)
        size += len(t) + 1
    return tags


def _quota_guard(e):
    if "quotaExceeded" in str(e) or "uploadLimitExceeded" in str(e):
        raise SystemExit("YOUTUBE DAILY LIMIT REACHED (quotaExceeded): no more uploads today. "
                         "It resets around 1:30 PM IST.") from e


def _playlist(yt, prog, key, title, desc):
    if key in prog["playlists"]:
        return prog["playlists"][key]
    resp = yt.playlists().insert(part="snippet,status", body={
        "snippet": {"title": title[:150], "description": desc, "defaultLanguage": "ta"},
        "status": {"privacyStatus": "public"}}).execute()
    prog["playlists"][key] = resp["id"]
    return resp["id"]


PL_WAITS = [10, 30, 60]                # waits between playlist-add tries (4 tries in all)


def _is_quota(e):
    return any(k in str(e) for k in ("quotaExceeded", "dailyLimitExceeded", "uploadLimitExceeded"))


def _in_playlist(yt, pl, vid):
    r = yt.playlistItems().list(part="id", playlistId=pl, videoId=vid, maxResults=1).execute()
    return bool(r.get("items"))


def _add_to_playlist(yt, pl, vid, position=None):
    """Add with retries. Before each retry it checks the video is not already there (an earlier
    try may have worked even though it reported an error), so it never adds twice."""
    last = None
    for i in range(len(PL_WAITS) + 1):
        try:
            if i and _in_playlist(yt, pl, vid):
                return
            snippet = {"playlistId": pl, "resourceId": {"kind": "youtube#video", "videoId": vid}}
            if position is not None:
                snippet["position"] = position
            yt.playlistItems().insert(part="snippet", body={"snippet": snippet}).execute()
            return
        except Exception as e:
            last = e
            if _is_quota(e):                       # will not clear until tomorrow: no point retrying
                raise
            if "manualSortRequired" in str(e):     # playlist not on manual order: add at the end
                position = None
            if i < len(PL_WAITS):
                print(f"Playlist add failed ({str(e)[:200]}); retrying in {PL_WAITS[i]}s")
                time.sleep(PL_WAITS[i])
    raise last


def _add_in_order(yt, pl, vid, prog):
    """Add a video missed by an earlier run, placed just before the next class already there."""
    if _in_playlist(yt, pl, vid):
        return
    hist = [h.get("video_id") for h in prog.get("history", [])]
    later = set(hist[hist.index(vid) + 1:]) if vid in hist else set()
    position, page = None, None
    while later:
        r = yt.playlistItems().list(part="snippet", playlistId=pl, maxResults=50, pageToken=page).execute()
        hits = [it["snippet"]["position"] for it in r.get("items", [])
                if it["snippet"]["resourceId"]["videoId"] in later]
        if hits:
            position = min(hits)
            break
        page = r.get("nextPageToken")
        if not page:
            break
    _add_to_playlist(yt, pl, vid, position)


def _retry_pending(yt, prog):
    """Playlist adds that failed in earlier runs: do them first, so the order stays right."""
    pending, still = prog.get("pending_playlist", []), []
    for n, p in enumerate(pending):
        try:
            _add_in_order(yt, p["playlist"], p["video_id"], prog)
            print(f"Pending playlist add done: {p['video_id']} -> {p.get('name', p['playlist'])}")
        except Exception as e:
            print(f"Pending playlist add still failing ({p['video_id']}): {str(e)[:200]}")
            still.append(p)
            if _is_quota(e):
                still += pending[n + 1:]
                break
    if still:
        prog["pending_playlist"] = still
    else:
        prog.pop("pending_playlist", None)


def _playlist_step(yt, prog, name, get_pl, vid):
    """Add `vid` to a playlist; if it still fails, remember it so the next run adds it."""
    try:
        pl = get_pl()
    except Exception as e:
        print(f"{name} skipped (could not get playlist): {e}")
        return
    if not pl:
        return
    try:
        _add_to_playlist(yt, pl, vid)
    except Exception as e:
        print(f"{name} add failed; saved as pending for the next run: {str(e)[:200]}")
        prog.setdefault("pending_playlist", []).append({"video_id": vid, "playlist": pl, "name": name})


def _link_previous(yt, prev_id, vid):
    """Add 'next class' link to the previous video's description."""
    items = yt.videos().list(part="snippet", id=prev_id).execute().get("items", [])
    if not items:
        return
    sn = items[0]["snippet"]
    if f"youtu.be/{vid}" in sn.get("description", ""):
        return
    keep = {k: sn[k] for k in ("title", "description", "tags", "categoryId",
                               "defaultLanguage", "defaultAudioLanguage") if k in sn}
    keep["description"] = (f"▶ அடுத்த class: https://youtu.be/{vid}\n\n" + keep.get("description", ""))[:4900]
    yt.videos().update(part="snippet", body={"id": prev_id, "snippet": keep}).execute()
    print(f"Previous video {prev_id} now links to this class")


def find_existing(unit, prog):
    """Safety net against duplicates: if the channel already has this Class N / Part P
    (uploaded by a run whose progress save failed), return its video id. About 2 quota units."""
    yt = _client()
    ch = yt.channels().list(part="contentDetails", mine=True).execute()["items"][0]
    uploads = ch["contentDetails"]["relatedPlaylists"]["uploads"]
    items = yt.playlistItems().list(part="snippet", playlistId=uploads, maxResults=50).execute().get("items", [])
    known = {h.get("video_id") for h in prog.get("history", [])}
    n = unit["global_lesson_no"]
    part = f" (Part {unit['part_no']})" if unit["total_parts"] > 1 else ""
    desc_mark = f"Azure Tutorial in Tamil – Class {n}{part}:"
    for it in items:
        sn = it["snippet"]
        vid = sn["resourceId"]["videoId"]
        title = sn.get("title", "")
        same_title = title.startswith(f"Azure Tutorial in Tamil | Class {n}: ") and (not part or part in title)
        if vid not in known and (sn.get("description", "").startswith(desc_mark) or same_title):
            return vid, title
    return None, None


def upload(final, thumb, data, chapters, unit, prog):
    yt = _client()
    prev_id = prog["history"][-1]["video_id"] if prog.get("history") else None
    course_pl = None
    try:
        course_pl = _playlist(yt, prog, "course", COURSE_PLAYLIST,
                              "Microsoft Azure full course in Tamil, from zero to cloud engineer.")
    except Exception as e:
        print(f"Course playlist skipped: {e}")
    if prog.get("pending_playlist"):
        _retry_pending(yt, prog)

    body = {"snippet": {"title": seo_title(unit, data),
                        "description": seo_description(unit, data, chapters, prev_id, course_pl),
                        "tags": _tags(data), "categoryId": "27",
                        "defaultLanguage": "ta", "defaultAudioLanguage": "ta"},
            "status": {"privacyStatus": YT_PRIVACY, "selfDeclaredMadeForKids": False}}
    print(f"Title: {body['snippet']['title']}")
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

    _playlist_step(yt, prog, "Course playlist", lambda: course_pl, vid)
    _playlist_step(yt, prog, "Module playlist", lambda: _playlist(
        yt, prog, str(unit["module"]["module_no"]),
        f"Azure Tamil | Module {unit['module']['module_no']}: {unit['module']['title']}",
        f"{unit['course_title']} - Module {unit['module']['module_no']}"), vid)
    steps = [("Thumbnail", lambda: yt.thumbnails().set(
                 videoId=vid, media_body=MediaFileUpload(str(thumb), mimetype="image/png")).execute()),
             ("Previous-video link", lambda: prev_id and _link_previous(yt, prev_id, vid))]
    for name, fn in steps:          # extras must never fail the upload (or progress is not saved)
        try:
            fn()
        except Exception as e:
            print(f"{name} skipped: {e}")
    return vid
