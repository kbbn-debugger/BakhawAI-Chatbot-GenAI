# Server API and web page

## Endpoints (`main.py`)

| Method | Path | Purpose |
|---|---|---|
| GET | `/` | The chat page |
| GET | `/api/session` | `{configured, messages, site}` |
| POST | `/api/reset` | Start a new conversation |
| POST | `/api/chat` | Send `{"message": "..."}` (1 to 1,500 characters) |

`/api/chat` returns:

```json
{"answer": "...", "tools": ["planting_guide"], "site": {}}
```

A second message sent while the first is still running gets HTTP 409. API responses are not cached. The cookie is HTTP-only and SameSite strict, and secure on HTTPS.

## Page (`web/`)

| File | Content |
|---|---|
| `index.html` | Header with SDG badges, sidebar, chat area, footer |
| `style.css` | Dark-green theme; single column below 45rem |
| `chat.js` | Sending, rendering, sidebar, species search |
| `logo.png` | BakhawAI icon |

Behaviour:

- Enter sends; Shift+Enter adds a new line.
- Each reply shows "Used: ..." for the tools that ran.
- The remembered site is shown above the input.
- Clicking an example question or species fills the box; it does not send.
- The species list in `chat.js` must match `knowledge/species/`; a test checks this.
