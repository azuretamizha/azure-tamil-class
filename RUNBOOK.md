# Azure Tamizha – Runbook

A simple guide to run, check and fix the channel **without help**.
Nothing here needs Claude. Keep this file up to date when something changes.

---

## 1. How it works (one picture)

```
cron-job.org (5 times a day)
      │  POST to GitHub API (token)
      ▼
GitHub Actions: "Azure Tamil Class" workflow
      │  Gemini writes the class → review → voice → slides → video
      ▼
YouTube upload (@AzureTamizha) → progress saved in data/progress.json
```

- **Schedule:** 7:10, 10:10, 13:10, 17:10, 20:10 IST (Asia/Kolkata)
- **One run = the next class** in `data/syllabus.json`. Progress moves forward only after a successful upload.
- If a run fails, **nothing is uploaded** and the **same class is tried again** at the next slot.

---

## 2. Daily check (2 minutes)

1. GitHub → **Actions** → there should be 5 green ✅ runs today.
2. YouTube Studio → 5 new videos.
3. Email → no failure mails from cron-job.org or GitHub.

---

## 3. Run it by hand

GitHub → **Actions** → **Azure Tamil Class** → **Run workflow**

| Option | Use |
|---|---|
| `mode = class` | Make the next class video |
| `mode = syllabus` | Create the course plan again (**only once**; normally never) |
| `dry_run` ✅ ticked | Preview only – video is made, **not uploaded**. Download it from the run's **Artifacts**. |

⚠️ `dry_run` is **OFF by default**. If you forget to tick it, the video **is uploaded**.

---

## 4. Things that expire / need attention

| What | When | What to do |
|---|---|---|
| Fine-grained token `cron-job-trigger-azure` | about **December 2027** | Make a new token (section 6), update the `Authorization` header in cron-job.org |
| Gemini model name | when Google retires a model | Set repo variable `GEMINI_MODEL` to a current model (Settings → Secrets and variables → Actions → Variables) |
| YouTube API quota | Uploads: own allowance of 100/day. Other calls: 10,000 units/day, each class ≈ 250 | Fine at the current schedule. If a run says `quotaExceeded`, wait for the reset (about 1:30 PM IST) |
| Voice speed | when the voice sounds too slow / too fast | Repo variable `TTS_RATE` (default `+40%`), e.g. `+35%` slower, `+45%` faster. No code change needed |

---

## 5. Problems and fixes

| Symptom | Likely cause | Fix |
|---|---|---|
| No new videos, no GitHub runs | cron-job.org job disabled or failing | cron-job.org → job → check it is **enabled** and the last result is **204** |
| cron-job.org shows **401** | Token wrong / expired / missing `Bearer ` | Make a new token (section 6), header must be `Bearer <token>` |
| cron-job.org shows **403** | Token lacks permission | Token needs **Actions: Read and write** on `azure-tamil-class` |
| cron-job.org shows **404** | URL typo or token has no access to the repo | Check URL (section 6) and token repository access |
| cron-job.org shows **422** | Request body typo | Body must be exactly as in section 6 |
| Videos at wrong times | Job timezone is UTC | cron-job.org → Settings **and** job → Advanced → Time zone = **Asia/Kolkata** |
| Run red: `Script not approved after 3 fixes` | Gemini script failed review | Nothing to do – next slot retries. If it repeats all day, ask for help |
| Run red: `BLOCKED: ...` | Safety gate (language / length) stopped it | Nothing uploaded. Next slot retries |
| Run red: `Gemini model ... not available` | Model retired | Change `GEMINI_MODEL` variable (section 4) |
| Run red: `503` / `UNAVAILABLE` / `429` many times | Gemini busy or free limit hit | Wait; next slot retries |
| Run red: `invalid_grant` during upload | YouTube login (refresh token) no longer valid | Create a new refresh token, update secret `YT_REFRESH_TOKEN` |
| Run red: `Missing environment variable / GitHub Secret: X` | A secret was deleted/renamed | Add secret `X` again (Settings → Secrets and variables → Actions) |
| A bad video got uploaded | – | YouTube Studio → set it **Private**. Then fix/rollback (section 7) |

When asking for help, copy the **last 30 red lines** of the GitHub run log.

---

## 6. cron-job.org settings (reference)

- **URL:** `https://api.github.com/repos/azuretamizha/azure-tamil-class/actions/workflows/class.yml/dispatches`
- **Schedule (crontab):** `10 7,10,13,17,20 * * *` · **Time zone:** Asia/Kolkata
- **Method:** POST
- **Headers:**
  - `Accept: application/vnd.github+json`
  - `Authorization: Bearer <token>`
  - `X-GitHub-Api-Version: 2022-11-28`
  - `Content-Type: application/json`
- **Body (real uploads):** `{"ref":"main","inputs":{"mode":"class","dry_run":"false"}}`
- **Body (safe test):** `{"ref":"main","inputs":{"mode":"class","dry_run":"true"}}` → expect **204**

**New token:** GitHub (azuretamizha) → Settings → Developer settings → Personal access tokens →
Fine-grained tokens → Generate new token → only repository `azure-tamil-class` →
Repository permissions → **Actions: Read and write** → copy it once → paste into the header.
Never put the token in this repo or in chat.

**Pause everything:** cron-job.org → job → toggle **off**.

---

## 7. Undo a bad change (rollback)

Every big change has a backup tag: `backup-before-phase1`, `backup-before-phase2`, `backup-before-phase3`, ...

```powershell
# Safe undo of the latest commit (keeps history)
git -C C:\Users\PASevuga\azure-tamil-class revert HEAD
git -C C:\Users\PASevuga\azure-tamil-class push origin main

# See recent commits and tags
git -C C:\Users\PASevuga\azure-tamil-class log --oneline -10
git -C C:\Users\PASevuga\azure-tamil-class tag
```

Before **any** change: create a tag first, e.g. `git tag backup-before-<name>` + `git push origin backup-before-<name>`.

---

## 8. Where things are

| Path | What |
|---|---|
| `.github/workflows/class.yml` | The GitHub Actions workflow |
| `src/main.py` | One run: script → review → voice → slides → video → upload |
| `src/lesson_gen.py` / `src/review.py` | Gemini class script + review |
| `src/slides.py` / `src/assemble.py` | Slides, zoom, packet animation, terminal typing, video |
| `src/docs_shots.py` | Portal screenshots from Microsoft Learn (CC BY 4.0) |
| `src/upload.py` | YouTube upload, SEO, playlist, next-class links |
| `data/syllabus.json` / `data/syllabus.md` | The course plan (47 lessons) |
| `data/progress.json` | Which class is next (auto-updated by the workflow) |
| `data/docs_articles.json` | Allowed Microsoft Learn articles for screenshots |

**Secrets** (GitHub → Settings → Secrets and variables → Actions): `GEMINI_API_KEY`, `YT_CLIENT_ID`,
`YT_CLIENT_SECRET`, `YT_REFRESH_TOKEN`. **Variables:** `GEMINI_MODEL`, `TTS_ENGINE`, `GEMINI_TTS_VOICE`, `TTS_RATE`.

---

## 9. Content rules (keep the channel safe)

- Portal screenshots **only** from `MicrosoftDocs/azure-docs` and `MicrosoftDocs/azure-compute-docs`
  (CC BY 4.0) – with credit on the slide and in the description. Never from random websites.
- Terminal commands: safe, read-only examples only.
- Tamil script only (other Indian scripts are blocked automatically).
- No exact prices or limits – "roughly / check the official page".
