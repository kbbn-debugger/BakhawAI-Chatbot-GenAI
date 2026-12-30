# Memory

Code: `agent/memory.py`.

Each browser gets a random session cookie (`ds314_session`). The server keeps, in RAM:

| Stored | Detail |
|---|---|
| Messages | Last 10 (user and assistant). Replies are cut to 1,500 characters |
| Site | Salinity, tidal zone, substrate, setting |
| `last_recommended` | Species from the last ranking, so "the first one" works |

The site is kept even after old messages drop out of the last 10.

## When it is cleared

- the **New conversation** button
- 1 hour with no activity
- more than 100 sessions (the oldest is dropped)
- a server restart or redeploy

There is no database, so nothing persists. Messages are sent to Google Gemini, so users should not type personal information.
