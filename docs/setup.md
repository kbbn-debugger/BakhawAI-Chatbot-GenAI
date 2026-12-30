# Setup, testing and deployment

## Run locally

Python 3.14 (see `.python-version`).

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item env.example .env
```

Put your Gemini key in `.env`, then:

```powershell
.\.venv\Scripts\python.exe main.py
```

Open http://127.0.0.1:8000/.

| Variable | Required | Purpose |
|---|---|---|
| `GEMINI_API_KEY_1` | yes | Default key |
| `GEMINI_API_KEY_2` | no | Backup |
| `GEMINI_API_KEY_3` | no | Reserve, only with `GEMINI_KEY_SLOT=3` |
| `GEMINI_KEY_SLOT` | no | Empty or `1`: key 1 then 2. `2` or `3`: only that key |
| `GEMINI_MODEL` | no | Model name |

Never commit `.env`.

## Test

```powershell
.\.venv\Scripts\python.exe -m unittest discover tests
```

The 12 tests run offline and make no Gemini calls.

## Deploy on Render

| Setting | Value |
|---|---|
| Build command | `pip install -r requirements.txt` |
| Start command | `uvicorn main:app --host 0.0.0.0 --port $PORT` |
| Environment | The same variables as `.env` |

Pushing to `main` redeploys. The free tier sleeps when idle, so the first load can be slow.

## Troubleshooting

| Symptom | Fix |
|---|---|
| `Attribute "app" not found in module "main"` | `main.py` was overwritten; it must contain `app = FastAPI(...)` |
| Page looks unstyled after an update | Old cached CSS: press Ctrl+F5 |
| "Add your Gemini key..." | Set `GEMINI_API_KEY_1`, then restart |
| "The model could not respond" | Often a rate limit or timeout; wait and retry, and check the logs |
