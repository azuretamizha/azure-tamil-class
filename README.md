# Azure Tamizha – Automatic Tamil Azure Classes

Channel: https://www.youtube.com/@AzureTamizha

Each run makes the **next class** of the course and uploads it:
1. `data/syllabus.json` – the full course plan (created once with mode = syllabus)
2. `data/progress.json` – which lesson/part is next, plus last class summary
3. Gemini writes the professor-style Tamil script → a review checks accuracy, coverage and language (with auto-fix)
4. Male Tamil voice (edge-tts `ta-IN-ValluvarNeural`)
5. Slides (HTML → headless Chrome) with architecture diagrams (Graphviz)
6. FFmpeg 1920x1080 video with Tamil subtitles
7. Upload + chapters + module playlist + thumbnail

## Secrets (Settings → Secrets and variables → Actions)
`GEMINI_API_KEY`, `YT_CLIENT_ID`, `YT_CLIENT_SECRET`, `YT_REFRESH_TOKEN`
(OAuth scope: `https://www.googleapis.com/auth/youtube`)

## Runs
- First time: Actions → Azure Tamil Class → Run workflow → mode **syllabus**. Then review `data/syllabus.md`.
- Test: mode **class** + tick **dry_run**, then download the video from Artifacts.
- Live: cron-job.org POST to
  `https://api.github.com/repos/azuretamizha/azure-tamil-class/actions/workflows/class.yml/dispatches`
  with body `{"ref":"main","inputs":{"mode":"class","dry_run":"false"}}`

## Limits
YouTube quota (checked Dec 2026): uploads (`videos.insert`) have their own allowance of 100 a day.
Everything else shares 10,000 units a day; one class uses about 250 (thumbnail 50, two playlist adds 100,
previous-video link 51, checks). The real limit is the Gemini free tier, not YouTube.
If a script is not approved after 3 fixes, nothing is uploaded and the same class is retried on the next run.
