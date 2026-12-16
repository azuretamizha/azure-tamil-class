"""Phase 3: real Azure portal screenshots for "portal_steps" slides.

Screenshots come ONLY from Microsoft's official docs repos (MicrosoftDocs/azure-docs and
MicrosoftDocs/azure-compute-docs, both CC BY 4.0) and only for articles in data/docs_articles.json.
They are downloaded on every run into output/ and never committed. Anything that fails leaves
the slide as a normal text slide - a class is never stopped by this step."""
import json
import posixpath
import re
import urllib.request

from config import DATA

DOCS_FILE = DATA / "docs_articles.json"
RAW = "https://raw.githubusercontent.com/MicrosoftDocs/{repo}/main/articles/"
ALLOWED_REPOS = {"azure-docs", "azure-compute-docs"}
MAX_BYTES = 3 * 1024 * 1024
MAX_IMAGES = 20             # screenshots offered to Gemini per article
MAX_PER_SLIDE = 6           # screenshots downloaded per slide
CREDIT = "Screenshot: Microsoft Learn (MicrosoftDocs/{repo}) · CC BY 4.0"
LICENSE_URL = "https://creativecommons.org/licenses/by/4.0/"

IMG_RE = re.compile(
    r':::image\b[^\n]*?\bsource="(?P<src1>[^"]+)"[^\n]*?\balt-text="(?P<alt1>[^"]*)"'
    r'|!\[(?P<alt2>[^\]]*)\]\((?P<src2>[^)\s]+)')

MATCH_PROMPT = """You match the spoken steps of a Tamil Azure portal class to official screenshots.
SLIDE: {heading}
SCREENSHOTS (number: what it shows):
{shots}

STEPS (number: what the teacher says, in Tamil):
{steps}

For each step pick the screenshot number that best shows what is being said at that moment,
or 0 if none fits. Screenshots usually go forward in order. Return ONLY JSON:
{{"match": [one number per step, exactly {count} numbers]}}"""


def load_articles():
    try:
        data = json.loads(DOCS_FILE.read_text(encoding="utf-8"))
    except Exception as e:
        print(f"docs_articles.json unreadable ({e}); no portal screenshots")
        return {}
    return {k: v for k, v in data.items()
            if isinstance(v, dict) and v.get("repo") in ALLOWED_REPOS and str(v.get("path", "")).endswith(".md")}


def _get(url, limit=MAX_BYTES):
    if not url.startswith("https://raw.githubusercontent.com/MicrosoftDocs/"):
        raise ValueError(f"not an allowed source: {url}")
    req = urllib.request.Request(url, headers={"User-Agent": "azure-tamil-class"})
    with urllib.request.urlopen(req, timeout=25) as r:
        body = r.read(limit + 1)
    if len(body) > limit:
        raise ValueError("file too large")
    return body


def article_images(article):
    """[(url, alt)] for the screenshots in one docs article, in page order."""
    base = RAW.format(repo=article["repo"])
    text = _get(base + article["path"]).decode("utf-8", "replace")
    folder = posixpath.dirname(article["path"])
    out, seen = [], set()
    for m in IMG_RE.finditer(text):
        src = (m.group("src1") or m.group("src2") or "").strip()
        alt = " ".join((m.group("alt1") or m.group("alt2") or "").split())
        if not src or "://" in src or src.startswith(("~", "/")) or not re.search(r"\.(png|jpe?g)$", src, re.I):
            continue
        rel = posixpath.normpath(posixpath.join(folder, src))
        if rel.startswith(".."):
            continue
        url = base + rel
        if url in seen:
            continue
        seen.add(url)
        out.append((url, alt or posixpath.basename(src)))
        if len(out) == MAX_IMAGES:
            break
    return out


def _match(seg, images):
    """One number per step (1-based image, 0 = none). Gemini first; page order if that fails."""
    steps = seg["steps"]
    try:
        from gemini import ask_json
        prompt = MATCH_PROMPT.format(
            heading=seg.get("slide_heading", ""), count=len(steps),
            shots="\n".join(f"{i}: {alt}" for i, (_, alt) in enumerate(images, 1)),
            steps="\n".join(f"{i}: {st['say']}" for i, st in enumerate(steps, 1)))
        got = ask_json(prompt, temperature=0.2, retries=3).get("match")
        nums = [int(x) for x in got]
        if len(nums) == len(steps) and all(0 <= n <= len(images) for n in nums):
            return nums
        print(f"Screenshot match had the wrong shape ({got}); using page order")
    except Exception as e:
        print(f"Screenshot match failed ({str(e)[-200:]}); using page order")
    return [min(i, len(images)) for i in range(1, len(steps) + 1)]


def _download(url, path):
    body = _get(url)
    if not (body.startswith(b"\x89PNG") or body.startswith(b"\xff\xd8")):
        raise ValueError("not a PNG/JPG image")
    path.write_bytes(body)
    return path


def attach(data, workdir):
    """Adds step['shot'] (local image path) to portal_steps slides that name a docs article,
    seg['shot_credit'], and data['docs_used'] (for the video description)."""
    articles = load_articles()
    used = []
    for i, seg in enumerate(data["segments"], 1):
        key = seg.get("docs")
        if seg.get("type") != "portal_steps" or key not in articles:
            continue
        art = articles[key]
        try:
            images = article_images(art)
            if not images:
                print(f"Slide {i}: no screenshots in {art['path']}; text slide kept")
                continue
            nums = _match(seg, images)
            if not any(nums):
                print(f"Slide {i}: no screenshot fits the steps; text slide kept")
                continue
            # 0 = keep the previous screenshot (or the first one that comes later)
            first = next(n for n in nums if n)
            filled, last = [], first
            for n in nums:
                last = n or last
                filled.append(last)
            wanted = list(dict.fromkeys(filled))[:MAX_PER_SLIDE]
            workdir.mkdir(parents=True, exist_ok=True)
            local = {}
            for n in wanted:
                url = images[n - 1][0]
                ext = ".png" if url.lower().endswith(".png") else ".jpg"
                try:
                    local[n] = str(_download(url, workdir / f"s{i:03d}_doc{n}{ext}"))
                except Exception as e:
                    print(f"Slide {i}: screenshot {n} skipped ({e})")
            if not local:
                continue
            fallback = local[next(iter(local))]
            for st, n in zip(seg["steps"], filled):
                st["shot"] = local.get(n, fallback)
            seg["shot_credit"] = CREDIT.format(repo=art["repo"])
            used.append({"repo": art["repo"], "path": art["path"]})
            print(f"Slide {i}: {len(local)} portal screenshot(s) from {art['repo']}/{art['path']}")
        except Exception as e:
            print(f"Slide {i}: portal screenshots skipped ({str(e)[-300:]})")
    data["docs_used"] = used
    return data


def credit_lines(data):
    """Description lines required by CC BY 4.0 (only when screenshots were used)."""
    repos = sorted({u["repo"] for u in data.get("docs_used") or []})
    if not repos:
        return []
    links = ", ".join(f"https://github.com/MicrosoftDocs/{r}" for r in repos)
    return [f"📷 Portal screenshots: Microsoft Learn documentation ({links}), "
            f"licensed CC BY 4.0 ({LICENSE_URL}). Cropped/zoomed for this video."]
