# recommend_species

Ranks the 30 Philippine mangrove species against a described site and returns up to five. It uses a fuzzy niche table, not the language model.

Code: `tools/species.py` (`recommend_species`), `tools/niche.py` (scoring). Schema: `SiteInput` in `tools/registry.py`.

## Inputs

All are optional, but at least one site condition is needed.

| Name | Type | Allowed values |
|---|---|---|
| `salinity_ppt` | number | 0 to 100 |
| `tidal_zone` | text | `low`, `mid`, `high` |
| `substrate` | text | `soft_mud`, `firm_mud`, `sandy`, `coral_rock` |
| `setting` | text | `riverine` (river bank), `estuarine` (river mouth), `fringe` (open coast), `interior` (back of forest) |
| `new_site` | true/false | True only when the user describes a different place. It clears the remembered site. |

Conditions given earlier in the conversation are filled in automatically (see [memory.md](../memory.md)).

## How the score works

1. Each condition gets a fit from 0 to 1 per species (`data/species_traits.csv`).
2. The score is a weighted geometric mean of the fits, with weights from `data/niche_weights.csv`. A fit of 0 gives a score of 0.
3. A wave exposure term is added when a setting is given.
4. Bands: `high` is 0.7 or more, `moderate` 0.4 or more, otherwise `low`.

The score is an ecological match. It is **not** a chance of survival.

## Output

```json
{
  "status": "ok",
  "site_used": {"salinity_ppt": 20, "tidal_zone": "low", "substrate": "soft_mud"},
  "not_given": ["setting"],
  "also_scored_as_high": [],
  "cautions": [],
  "species": [{
    "species": "Avicennia marina",
    "local_names": "bungalon, api-api, miapi, bayabason",
    "score": 1.0,
    "band": "high",
    "fit": {"tidal zone": 1.0, "salinity": 1.0, "substrate": 1.0},
    "weakest": null,
    "table_confidence": "high"
  }],
  "basis": "BakhawAI fuzzy species table (research prototype). ..."
}
```

`also_scored_as_high` lists species that tie with the last one shown but did not fit in the five.

| Status | Meaning |
|---|---|
| `ok` | Ranked list returned |
| `need_input` | No site condition given; the bot asks for one |
| `no_match` | No species scores above 0 |

## Example questions

- "My site is soft mud in the low tide zone, salinity 20 ppt. What should I plant?"
- "What if the salinity is 35?"

## Limits

- Ties are common when few conditions are given.
- It does not survey the site. Field checks and local office approval are still needed.
- `niche.evaluate()` expects `data/eval_cases.csv`, which is not in this repository. The app does not call it.
