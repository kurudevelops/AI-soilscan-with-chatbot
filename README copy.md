# SoilScan + AgriBot-CAR

Photo-based NPK soil scanner with an embedded bilingual (English / Ilokano) soil assistant
and an online soil/agriculture lexicon for the Cordillera Administrative Region.

CSE 30 (NLP) outputs:
- **Electronic lexicon**: `nlp/lexicon/soil_lexicon.csv`, searchable online at `GET /api/v1/lexicon`
- **NLP tool**: AgriBot chat (`POST /api/v1/chat`), built into the Terra Scan mobile app

## Structure

```
backend/     FastAPI server: /api/v1/scan (3-model stack), /api/v1/chat, /api/v1/lexicon
nlp/
  agribot/   chatbot package: lexicon.py (normalize, detect language, glossary), engine.py, training.py
  data/      intents.json (annotated corpus), test_set.csv (held-out), unanswered.csv (live log)
  lexicon/   soil_lexicon.csv + schema/annotation guide
  scripts/   train.py, evaluate.py, triage_unanswered.py, lexicon_candidates.py,
             build_color_reference.py (soil colour percentiles from the scan dataset)
  reports/   eval.md (latest evaluation)
mobile/      Flutter app (scanner + chatbot feature in lib/features/chatbot)
research/    thesis experiments and results (run from repo root)
docs/        chatbot approach and dataset-growth plan
Dockerfile   builds backend + nlp, trains the chatbot at build time
```

## Run locally

```bash
pip install -r backend/requirements.txt
python nlp/scripts/train.py          # creates nlp/models/agribot.joblib
cd backend && uvicorn app:app --reload --port 8000
```

Try it:

```bash
curl -X POST localhost:8000/api/v1/chat -H "Content-Type: application/json" \
  -d '{"message": "Ania ti kayat a sawen ti resultak?", "scan": {"N": "L", "P": "M", "K": "H"}}'
curl "localhost:8000/api/v1/lexicon?q=abono"
```

Mobile: `cd mobile && flutter pub get && flutter run`, then set the server URL from the
top-right server icon. Chat is reachable from the app bar and from **Ask AgriBot** on
each analysed scan (that passes the scan's N/P/K and soil colour to the bot). Inside the
chat, the camera button scans a soil photo and AgriBot describes it.

## Soil description
`/api/v1/scan` now also returns `soil_profile` (median white-balanced CIELAB: `L`, `a`, `b`,
`chroma`, `hue_deg`). Asking "describe my soil" / "anong klaseng lupa ito?" makes AgriBot
name the colour (e.g. "dark reddish brown"), compare it with the scan training photos
(`nlp/data/soil_color_reference.json`), and explain what the colour usually indicates, plus
photo-quality warnings. It does **not** identify soil texture/type (sand, loam, clay): the
dataset has no texture labels. See `docs/CHATBOT_IMPROVEMENT.md` for how to add that.

## Chat API

`POST /api/v1/chat`
```json
{"message": "what fertilizer should I use", "lang": "auto", "scan": {"N": "L", "P": "M", "K": "H"}}
```
`lang` is `en`, `il`, or `auto` (detect from the message). `scan` is optional and may
also include the `soil_profile` values and `"qc"` (photo-quality flags).
Response: `{"reply", "intent", "confidence", "lang", "suggestions"}`. `intent` is `null`
when the bot fell back; those questions are logged to `nlp/data/unanswered.csv`.

## Improve the chatbot (the data loop)

```bash
python nlp/scripts/triage_unanswered.py           # -> nlp/data/to_label.csv; fill label + split
python nlp/scripts/triage_unanswered.py --merge   # adds them to intents.json / test_set.csv
python nlp/scripts/lexicon_candidates.py          # Ilokano words missing from the lexicon
python nlp/scripts/train.py && python nlp/scripts/evaluate.py
```

See `docs/CHATBOT_IMPROVEMENT.md` for the approach and the plan to grow the dataset,
and `nlp/REVIEW.md` for Ilokano text that needs a native speaker's check.

## Deploy (Render or any Docker host)

Build from the repo root with the root `Dockerfile`. Note: on Render the container
disk is wiped on redeploy, so `unanswered.csv` written in production is lost. Copy it
out regularly, or log to Supabase instead.
