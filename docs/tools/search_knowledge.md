# search_knowledge

Keyword (BM25) search over the cited species profiles and general notes. This is the app's RAG. It uses no embeddings or vector database.

Code: `tools/retrieval.py`. Data: `knowledge/`.

## Inputs

| Name | Type | Rule |
|---|---|---|
| `query` | text | 2 to 300 characters, in English |
| `species` | text | optional, up to 100 characters |

## How it works

1. Each `##` / `###` section is cut into passages of about 1,100 characters. Table headers are repeated, and "References" sections are skipped. This gives 901 passages.
2. Long prose lines with no year are tagged `[Research team summary, no citation]`, so the model does not attach an author to them.
3. If a species is named, only its profile and the general notes are searched.
4. Passages are scored with BM25. Without a named species, a passage must share at least two words with the query (one if the query has only one).
5. Up to three passages are returned:
   - species question: the profile, plus at most one general passage
   - general question: up to two general passages first

## Output

```json
{"status": "ok", "passages": [{"species": "Restoration guideline", "section": "3. Site assessment", "text": "..."}]}
```

| Status | Meaning |
|---|---|
| `ok` | One to three passages |
| `no_match` | Nothing relevant; the bot says so and does not guess |

## Limits

- It matches words, not meaning. Synonyms can be missed.
- The model writes the query in English, so Filipino or Cebuano questions depend on that translation.
