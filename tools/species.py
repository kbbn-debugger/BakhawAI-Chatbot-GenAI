"""The three project tools: species recommender, planting guide and seedling calculator."""

import csv
import math
import re
from functools import lru_cache

from tools import niche

# DENR spacing reported for Philippine Rhizophora plantings (data/planting_guidance.csv, Samson & Rollon 2008, p. 7).
DEFAULT_SPACING_M = 1.0


def read_csv(name):
    with open(niche.DATA / name, encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def normalize(text):
    # "gymnorrhiza" and "gymnorhiza" are both used in the literature.
    return re.sub(r"\s+", " ", text.lower().replace("rrh", "rh")).strip()


@lru_cache(maxsize=1)
def names():
    """Every scientific, genus or local name -> the species it can mean."""
    found = {}
    for row in read_csv("species_traits.csv"):
        species = row["species"]
        genus, epithet = species.split()[:2]
        local = [part.split("(")[0] for part in re.split(r"[,;]", row["local_names"])]
        for name in [species, f"{genus[0]}. {epithet}", genus, *local]:
            if name.strip():
                found.setdefault(normalize(name), set()).add(species)
    return found


def resolve(text):
    """Species named anywhere in the text. A full species name wins over its genus."""
    text = normalize(text)
    hits = {name: species for name, species in names().items()
            if re.search(rf"(?<![\w-]){re.escape(name)}(?![\w-])", text)}
    keep = [name for name in hits if not any(name != other and name in other for other in hits)]
    return sorted({species for name in keep for species in hits[name]})


@lru_cache(maxsize=1)
def citations():
    return {row["source_id"]: row["citation"] for row in read_csv("table_citations.csv")}


def short_citation(source_id):
    """'Samson, M. S., & Rollon, R. N. (2008). ...' -> 'Samson & Rollon, 2008'."""
    full = citations().get(source_id, "")
    year = re.search(r"\((\d{4})\)", full)
    if not year:
        return source_id
    authors = re.findall(r"([^,&.]{2,}), (?:[A-Z]\.[ -]?)+", full[:year.start()])
    authors = [name.strip() for name in authors] or [full[:year.start()].strip(" .")]
    if len(authors) > 2:
        return f"{authors[0]} et al., {year[1]}"
    return f"{' & '.join(authors)}, {year[1]}"


def recommend_species(salinity_ppt=None, tidal_zone=None, substrate=None, setting=None):
    site = {"salinity_ppt": salinity_ppt, "tidal_zone": tidal_zone, "substrate": substrate, "setting": setting}
    given = {key: value for key, value in site.items() if value is not None}
    if not given:
        return {"status": "need_input", "detail": "Ask for tidal zone (low/mid/high) and salinity in ppt; "
                                                  "substrate and setting also help."}
    info, ranking = niche.rank(given)
    table = {row["species"]: row for row in read_csv("species_traits.csv")}
    top = []
    for row in ranking.head(5).to_dict("records"):
        if not row["score"] > 0:
            continue
        species = table[row["species"]]
        top.append({
            "species": row["species"],
            "local_names": species["local_names"],
            "score": round(row["score"], 2),
            "band": row["band"],
            "fit": {niche.TERM_LABEL[t]: round(float(row[t]), 2) for t in niche.TERMS
                    if t in row and row[t] is not None and not math.isnan(row[t])},
            "weakest": niche.TERM_LABEL.get(row["limiting_factor"]) if row["score"] < 0.995 else None,
            "table_confidence": row["confidence"],
        })
    if not top:
        return {"status": "no_match", "site_used": given, "detail": "No species in the table fits these conditions."}
    # Ties are common; say which equally good species the top five left out.
    shown = {item["species"] for item in top}
    lowest = top[-1]["score"]
    tied = [row.species for row in ranking.itertuples() if row.species not in shown and round(row.score, 2) >= lowest]
    return {
        "status": "ok",
        "also_scored_as_high": tied,
        "site_used": given,
        "not_given": [key for key, value in site.items() if value is None],
        "cautions": info["cautions"],
        "species": top,
        "basis": "BakhawAI fuzzy species table (research prototype). Score is ecological match, "
                 "not a chance of survival.",
    }


def planting_guide(species):
    matches = resolve(species)
    if not matches:
        return {"status": "not_found", "detail": "Not one of the 30 Philippine mangrove species covered."}
    genera = {name.split()[0] for name in matches}
    if len(matches) > 1 and species.strip().split()[0].title() not in genera:
        return {"status": "ambiguous", "detail": "That name can mean several species. Ask which one.",
                "candidates": matches}
    wanted = {normalize(name) for name in [*matches, *genera]}
    rows = [row for row in read_csv("planting_guidance.csv") if normalize(row["taxon"]) in wanted]
    if not rows:
        return {"status": "no_evidence", "species": matches,
                "detail": "No checked planting points for this species. Call search_knowledge now, before answering."}
    return {
        "status": "ok",
        "species": matches,
        "points": [{"for": row["taxon"], "point": row["point"], "applies_to": row["applies_to"],
                    "source": f"{short_citation(row['study_id'])}, p. {row['pdf_page']}"} for row in rows[:10]],
    }


def seedling_calculator(area_hectares, spacing_m=None, expected_loss_percent=0):
    spacing = spacing_m or DEFAULT_SPACING_M
    points = math.floor(area_hectares * 10_000 / spacing**2)
    total = points + math.ceil(points * expected_loss_percent / 100)
    return {
        "status": "ok",
        "area_hectares": area_hectares,
        "spacing_m": spacing,
        "spacing_source": "given by user" if spacing_m else
                          "1 m: DENR spacing reported for Rhizophora plantings (Samson & Rollon, 2008, p. 7)",
        "planting_points": points,
        "expected_loss_percent": expected_loss_percent,
        "seedlings_to_prepare": total,
        "note": "One seedling per point. Loss allowance is the user's assumption, not a research figure.",
    }