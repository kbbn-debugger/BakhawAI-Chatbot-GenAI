# BakhawAI: mangrove planting guide

A chatbot that helps people in the Philippines choose mangrove species for a planting site and plant them, using
cited research. It answers in the user's language and says when the research does not cover a question.

- **Main SDG:** 15, Life on Land (target 15.2: restore degraded forests, here mangrove forests).
- **Also supports:** SDG 14, Life Below Water (target 14.2), and SDG 13, Climate Action.
- **Users:** community planters, people's organizations, local environment staff and students.
- **Problem:** plantings often fail because the wrong species is planted in the wrong place.
- **Can:** rank 30 Philippine mangrove species for a described site, give planting points, count seedlings,
  answer species questions with citations.
- **Cannot:** survey a site, guarantee survival, issue permits, identify plants from photos, or cover topics other
  than mangroves.

## Setup

Python 3.14 (version in `.python-version`).

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item env.example .env
.\.venv\Scripts\python.exe main.py
```

Add your keys to `.env`, then open http://127.0.0.1:8000/.

| Variable | Required | Purpose |
|---|---|---|
| `GEMINI_API_KEY_1` | yes | Default key |
| `GEMINI_API_KEY_2` | no | Used automatically when key 1 is out of quota or rejected |
| `GEMINI_API_KEY_3` | no | Reserve, used only when `GEMINI_KEY_SLOT=3` |
| `GEMINI_KEY_SLOT` | no | Empty or `1`: key 1, then key 2. `2` or `3`: only that key |
| `GEMINI_MODEL` | no | Defaults to `gemini-3.5-flash-lite` |

Offline tests (no Gemini calls):

```powershell
.\.venv\Scripts\python.exe -m unittest discover tests
```

## How it works

```
message -> decide (Gemini) --> answer
              ^      |
              |      v
              +--- tool (Python)        at most 4 decisions per message
```

The model chooses; Python executes. Tools:

| Tool | Input | Output |
|---|---|---|
| `recommend_species` | tidal zone, salinity, substrate, setting (any of them) | Top five species with term fits and ties |
| `planting_guide` | species, genus or local name | Page-cited planting points; asks which one if a local name is shared |
| `seedling_calculator` | hectares, spacing, loss allowance | Planting points and seedlings to prepare |
| `search_knowledge` (RAG) | search words, species | Up to three cited passages, or "nothing found" |

**Ranking.** `tools/niche.py` is a fuzzy, weighted geometric mean over tidal zone, salinity, setting, substrate and
wave exposure. The model only explains its output.

**Retrieval.** The species profiles and two general notes are split by section into passages and ranked with BM25
keyword search. A question naming a species searches its profile (plus at most one general passage); a general
question favours the general notes. No embeddings.

**Memory.** The last ten messages, plus the site conditions and last recommendations, per browser session. It is
held in the server process: it clears on New conversation, after an hour idle, or when the server restarts.

**Guardrails.** Scope limits, no survival guarantees, no facts without a tool result, retrieved text treated as
data, validated tool inputs, a 1,500-character message limit and a bounded loop. Prompt rules reduce but do not
eliminate model mistakes.

## Data sources

All data is derived from published literature compiled by the BakhawAI capstone team; none is synthetic.

- `knowledge/species/`: 30 species profiles synthesized from the literature. Each profile ends with its
  references.
- `knowledge/general/`: general mangrove knowledge and restoration guidance, synthesized from books, field guides
  and reviews, cited by author, year and page.
- `data/species_traits.csv`, `niche_weights.csv`, `niche_parameters.csv`: the ranking table. Weights and some
  curves are stated assumptions (see the `status` and `rationale` columns).
- `data/planting_guidance.csv`: page-checked planting points.
- `data/table_citations.csv`: full citations for the source ids.

`prepare_knowledge.py` copies these from the research folder and removes the detailed IUCN Red List records.
No PDFs or extracted paper text are included.

## Known limitations

- Covers 30 species; other mangroves and associates are not included.
- The ranking is a research prototype. Many species can tie at the top score.
- Keyword search can miss passages that use different words.
- Much planting evidence is for a genus, from nurseries, or from outside the Philippines.
- Seedling counts assume one seedling per planting point.
- Wording varies between runs, and the model can occasionally misread a follow-up or attach a citation to the wrong
  sentence. Check the cited source before relying on a figure.
- Free-tier Gemini quota limits how many messages can be answered.

## Deployment (Render)

Create a Python web service from this repository.

- Build command: `pip install -r requirements.txt`
- Start command: `python -m uvicorn main:app --host 0.0.0.0 --port $PORT`
- Environment variables: `GEMINI_API_KEY_1`, `GEMINI_API_KEY_2`, `GEMINI_MODEL`

## Links

- Repository: https://github.com/kbbn-debugger/BakhawAI-Chatbot-GenAI
- Live app: https://bakhawai-chatbot.onrender.com/

## Contributions

Built on the DS314 chatbot starter. Added: tools, retrieval, ranking data, prompt, key rotation, site memory,
branding and tests. Each partner's contribution: to be filled in.

## License

The MIT license covers the code. The research content in `knowledge/` and `data/` summarizes third-party
publications and unpublished capstone work, and is not licensed for reuse.
