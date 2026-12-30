# planting_guide

Returns checked planting and nursery points for a species or genus, each with author, year and page.

Code: `planting_guide`, `resolve` and `short_citation` in `tools/species.py`. Data: `data/planting_guidance.csv`, `data/table_citations.csv`.

## Input

| Name | Type | Rule |
|---|---|---|
| `species` | text | 3 to 100 characters: scientific name (`Avicennia marina`), short form (`A. marina`), genus (`Avicennia`) or local name (`bakhaw`) |

The spellings *gymnorrhiza* and *gymnorhiza* are treated as the same.

## Output

Up to 10 points:

```json
{
  "status": "ok",
  "species": ["Avicennia marina"],
  "points": [{
    "for": "Avicennia marina",
    "point": "Seafront survival is higher for nursery-reared seedlings than for propagules.",
    "applies_to": "seafront sites (Loma et al. 2017)",
    "source": "Loma et al., 2017, p. 17"
  }]
}
```

| Status | Meaning | What the bot does |
|---|---|---|
| `ok` | Points found (species or its genus) | Answers with citations |
| `ambiguous` | A local name fits several species (e.g. "bakhaw") | Asks which one; `candidates` lists them |
| `no_evidence` | Known species, no checked points | Calls [search_knowledge](search_knowledge.md) |
| `not_found` | Not one of the 30 species | Says it is not covered |

## Limits

- Coverage is small (about two dozen rows), so many species return `no_evidence`.
- The `show_when` and `site_types` columns in the CSV are not used by the tool.
