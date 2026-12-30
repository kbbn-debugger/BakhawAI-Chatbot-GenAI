# Knowledge base and data

## Text (`knowledge/`)

| Folder | Content |
|---|---|
| `species/` | 30 species profiles. IUCN Red List detail is removed |
| `general/mangrove_general_knowledge.md` | What mangroves are, where they grow, zonation, functions, threats |
| `general/mangrove_general_guideline.md` | Restoration: why projects fail, site assessment, species, spacing, monitoring, law, climate |

Both are searched by [search_knowledge](tools/search_knowledge.md).

## Tables (`data/`)

| File | Used for |
|---|---|
| `species_traits.csv` | 30 species: local names and fit curves |
| `niche_weights.csv` | Weight of each site condition |
| `niche_parameters.csv` | Curves for derived inputs (elevation, distances, rainfall) |
| `planting_guidance.csv` | Planting points with study and page |
| `table_citations.csv` | Full citation for each study ID |

## Rebuilding

`prepare_knowledge.py` copies the publishable files from the BakhawAI research folder. It only reads from that folder.

```powershell
python prepare_knowledge.py "<path to the BakhawAI LLM folder>"
```

It overwrites `knowledge/` and the five CSVs here, removes IUCN detail and HTML comments, and turns citation codes such as `[@HOGARTH2015 p.28]` into `(Hogarth, 2015, p. 28)`. An unknown code stops it with an error; add it to `SOURCES`. Review the changes with `git diff` and run the tests afterwards.

No PDFs or extracted paper text are copied.
