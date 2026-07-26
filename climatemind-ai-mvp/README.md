# ClimateMind AI — Run & Deploy

Two pieces: `backend/` (FastAPI + LangGraph, does all the real work) and
`streamlit_app/` (thin UI, calls the backend over HTTP). Keeping them
separate means you can throw away the Streamlit UI for a Next.js one later
without touching agent logic.

## Option A — Run locally, no Docker (fastest for iterating)

Terminal 1 — backend:
```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # set GEMINI_API_KEY
uvicorn app.main:app --reload --port 8000
```

Terminal 2 — UI:
```bash
cd streamlit_app
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
BACKEND_URL=http://localhost:8000 streamlit run app.py
```

Open the URL Streamlit prints (usually `http://localhost:8501`).

## Option B — Docker Compose (matches what you'd deploy)

```bash
cp backend/.env.example backend/.env   # set GEMINI_API_KEY
docker compose up --build
```

Backend: `http://localhost:8000` · UI: `http://localhost:8501`

## Option C — Deploy to Google Cloud Run (recommended — same stack as the
Phase 1 architecture, and Google Cloud credits are part of the accelerator)

Two separate Cloud Run services, one per container, so they scale
independently:

```bash
# from repo root, once per service
gcloud run deploy climatemind-backend \
  --source backend \
  --region asia-southeast1 \
  --allow-unauthenticated \
  --set-env-vars GEMINI_API_KEY=<your-key>

# copy the backend's Service URL from the output above, then:
gcloud run deploy climatemind-ui \
  --source streamlit_app \
  --region asia-southeast1 \
  --allow-unauthenticated \
  --set-env-vars BACKEND_URL=<backend-service-url>
```

`asia-southeast1` (Singapore) matches where the accelerator's own bootcamp
and Demo Day are based — worth using the same region for latency and, if it
matters for the program, data residency optics.

Notes:
- `--source` builds from the Dockerfile in that directory automatically —
  no separate `docker build`/`push` step needed.
- Cloud Run injects `$PORT`; both Dockerfiles already respect it.
- Add `--min-instances=1` on the backend if you want to avoid cold-start lag
  during a live demo — Cloud Run scales to zero by default, and the first
  request after idle can take a few seconds.

## Option D — Streamlit Community Cloud (free, zero-infra UI hosting)

Good if you want the UI hosted somewhere shareable without touching Cloud
Run for it. The backend still needs to be reachable from the internet
(deploy it via Option C first), since Streamlit Cloud only hosts the UI:

1. Push this repo to GitHub.
2. On share.streamlit.io: New app → point at `streamlit_app/app.py`.
3. In the app's Settings → Secrets, or as an env var, set
   `BACKEND_URL=<your Cloud Run backend URL>`.
4. Deploy.

One adjustment needed for this path: Streamlit Cloud doesn't read the
`BACKEND_URL` env var the same way as Cloud Run — pull it from
`st.secrets` instead. If you go this route I can wire that in.

## Which to actually use for the accelerator

For iterating: Option A. For a link you can put in a follow-up email to
Google DeepMind or share with mentors before the bootcamp: Option C for the
backend + either C or D for the UI — C keeps everything in one place and one
region; D is faster to get a shareable link if you don't want to think about
Cloud Run for the frontend at all.
