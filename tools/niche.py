"""Fuzzy species niche table: site inputs -> fuzzy niche -> ranked species. No LLM.

Data (LLM/data, see SPECIES_TABLE.md): species_traits.csv (membership curves per species, sources as
repository study ids), niche_weights.csv (rank-order-centroid weights), niche_parameters.csv (curves that
turn GIS distances, elevation and rainfall into fuzzy sets).

Score = weighted geometric mean of the available terms (a zero term gives zero: limiting factor).
Terms from proxies (tidal zone from elevation, inferred salinity) count at half weight.
Same method and numbers as the earlier LLM_src/fuzzy.py (old_scrap); test_offline.py checks this.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, fields
from pathlib import Path

import numpy as np
import pandas as pd

DATA = Path(__file__).resolve().parents[1] / "data"
TIDAL = ("low", "mid", "high")
SETTINGS = ("riverine", "estuarine", "fringe", "interior")
SUBSTRATES = ("soft_mud", "firm_mud", "sandy", "coral_rock")
TERMS = ("tidal_position", "salinity", "geomorphic_setting", "substrate", "wave_exposure")
TERM_LABEL = dict(zip(TERMS, ("tidal zone", "salinity", "setting", "substrate", "wave exposure")))
SALINITY_BANDS = ((2.5, "fresh"), (15, "brackish"), (37, "saline"), (55, "hypersaline"), (math.inf, "extreme"))
FIT = 0.8           # a term at or above this counts as a fit


def curve(text: str) -> tuple[np.ndarray, np.ndarray]:
    """'x1:y1;x2:y2' -> sorted (xs, ys)."""
    pts = sorted((float(a), float(b)) for a, b in (p.split(":") for p in str(text).split(";") if p.strip()))
    return np.array([p[0] for p in pts]), np.array([p[1] for p in pts])


def at(x: float, points: str) -> float:
    return float(np.interp(x, *curve(points)))


def possibility(site: dict, species: dict) -> float:
    return max((min(v, species[k]) for k, v in site.items() if k in species), default=0.0)


def band(score: float) -> str:
    return "high" if score >= 0.7 else "moderate" if score >= 0.4 else "low"


def main(memb: dict | None) -> list[str]:
    """Keys sharing the top membership (> 0)."""
    if not memb:
        return []
    top = max(memb.values())
    return [k for k, v in memb.items() if v >= top - 1e-9 and v > 0]


def _list(v) -> list[str]:
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return []
    return [s.strip() for s in v.replace(",", ";").split(";") if s.strip()] if isinstance(v, str) else list(v)


def _num(v):
    try:
        f = float(v)
    except (TypeError, ValueError):
        return None
    return None if math.isnan(f) else f


@dataclass
class Site:
    salinity_ppt: float | None = None      # refractometer pore-water ppt (user)
    tidal_zone: str | list | None = None   # low / mid / high (observed)
    substrate: str | list | None = None    # soft_mud / firm_mud / sandy / coral_rock (observed)
    setting: str | list | None = None      # riverine / estuarine / fringe / interior (observed)
    elevation: float | None = None         # m (GIS)
    ph: float | None = None                # caution only
    ec: float | None = None                # caution only
    coast_distance: float | None = None    # m (GIS)
    river_distance: float | None = None
    river_mouth_distance: float | None = None
    bio12: float | None = None             # mm/year
    bio15: float | None = None             # CV %

    @classmethod
    def of(cls, d) -> "Site":
        return d if isinstance(d, Site) else cls(**{f.name: d[f.name] for f in fields(cls) if f.name in d})


class Table:
    def __init__(self, folder: Path = DATA):
        self.traits = pd.read_csv(folder / "species_traits.csv")
        self.weights = dict(pd.read_csv(folder / "niche_weights.csv")[["term", "weight_roc"]].values)
        self.params = dict(pd.read_csv(folder / "niche_parameters.csv")[["parameter", "points"]].values)
        self.by_species = self.traits.set_index("species")


def site_niche(site: Site, table: Table) -> dict:
    """Fuzzy memberships of the site, how each was obtained (basis) and site cautions."""
    P, out = table.params, {"cautions": [], "basis": {}}
    d = {k: _num(getattr(site, k)) for k in ("coast_distance", "river_distance", "river_mouth_distance")}
    seen = [s for s in _list(site.setting) if s in SETTINGS]
    if seen:
        setting, out["basis"]["setting"] = {s: float(s in seen) for s in SETTINGS}, "observed"
    elif None not in d.values():
        nr, nm, nc = (at(d[k], P[p]) for k, p in (("river_distance", "near_river"),
                                                   ("river_mouth_distance", "near_mouth"),
                                                   ("coast_distance", "near_coast")))
        setting = {"riverine": min(nr, 1 - nc), "estuarine": min(nm, max(nr, nc)),
                   "fringe": min(nc, 1 - nm), "interior": min(1 - nc, 1 - nr)}
        out["basis"]["setting"] = "GIS distances"
    else:
        setting = None
    out["setting"], out["exposure"] = setting, setting["fringe"] if setting else None

    zones, elev = [z for z in _list(site.tidal_zone) if z in TIDAL], _num(site.elevation)
    if zones:
        out["tidal"], out["basis"]["tidal"] = {z: float(z in zones) for z in TIDAL}, "observed"
    elif elev is not None:
        q = at(elev, P["elevation_rank"])
        out["tidal"], out["basis"]["tidal"] = {z: at(q, P[f"tidal_{z}"]) for z in TIDAL}, "elevation"
        if q >= 0.99:
            out["cautions"].append(f"elevation {elev:.1f} m is above 99% of mapped mangrove cells; check it is "
                                   "still tidal")
    else:
        out["tidal"] = None

    sal = _num(site.salinity_ppt)
    if sal is not None:
        out["basis"]["salinity"] = "measured"
    elif setting is not None:
        b12, b15 = _num(site.bio12), _num(site.bio15)
        wet = at(b12, P["wet"]) if b12 is not None else 0.5
        seasonal = at(b15, P["seasonal"]) if b15 is not None else 0.5
        fresh = max(setting["riverine"], 0.6 * setting["estuarine"]) * (0.5 + 0.5 * wet)
        sal = 34 * (1 - 0.8 * fresh) + 10 * setting["interior"] * seasonal
        out["basis"]["salinity"] = "inferred"
    out["salinity_ppt"] = sal
    if sal is not None:
        out["salinity_band"] = next(n for cut, n in SALINITY_BANDS if sal < cut)
        if out["salinity_band"] in ("hypersaline", "extreme"):
            out["cautions"].append(f"salinity {sal:.0f} ppt is {out['salinity_band']}: few species establish")

    subs = [s for s in _list(site.substrate) if s in SUBSTRATES]
    out["substrate"] = {s: float(s in subs) for s in SUBSTRATES} if subs else None
    ph = _num(site.ph)
    if ph is not None and not 5.0 <= ph <= 8.5:
        out["cautions"].append(f"soil pH {ph:g} is outside 5.0-8.5 (site caution, not a species term)")
    return out


def score(niche: dict, table: Table, proxy_weight: float = 0.5) -> pd.DataFrame:
    """One row per species: term values, score, band, limiting term, coverage; best first."""
    half = {"tidal_position": niche["basis"].get("tidal") == "elevation",
            "salinity": niche["basis"].get("salinity") == "inferred"}
    total_w, rows = sum(table.weights.values()), []
    for _, sp in table.traits.iterrows():
        t = {}
        if niche["tidal"]:
            t["tidal_position"] = possibility(niche["tidal"], {z: sp[f"tidal_{z}"] for z in TIDAL})
        if niche["salinity_ppt"] is not None:
            t["salinity"] = at(niche["salinity_ppt"], sp.salinity_points_ppt)
        if niche["setting"]:
            t["geomorphic_setting"] = possibility(niche["setting"], {s: sp[f"set_{s}"] for s in SETTINGS})
        if niche["substrate"]:
            t["substrate"] = possibility(niche["substrate"], {s: sp[f"sub_{s}"] for s in SUBSTRATES})
        if niche["exposure"] is not None:
            t["wave_exposure"] = 1 - niche["exposure"] * (1 - float(sp.wave_tolerance))
        w = {k: table.weights[k] * (proxy_weight if half.get(k) else 1.0) for k in t}
        tot = sum(w.values())
        mean = sum(w[k] * t[k] for k in t) / tot if tot else float("nan")
        s = (float("nan") if not tot else 0.0 if min(t.values()) <= 0 else
             math.exp(sum(w[k] * math.log(t[k]) for k in t) / tot))
        rows.append({"species": sp.species, "score": s, "mean_score": mean,
                     "band": band(s) if t else "no data", "limiting_factor": min(t, key=t.get) if t else None,
                     "coverage": tot / total_w, "confidence": sp.confidence, **{k: t.get(k) for k in TERMS}})
    return pd.DataFrame(rows).sort_values(["score", "mean_score"], ascending=False, ignore_index=True)


def rank(site, table: Table | None = None) -> tuple[dict, pd.DataFrame]:
    table = table or Table()
    niche = site_niche(Site.of(site), table)
    return niche, score(niche, table)


def evaluate(table: Table | None = None) -> pd.DataFrame:
    """Field-study cases (data/eval_cases.csv): rank of the observed species. Report only; never tune on it."""
    table = table or Table()
    cases = pd.read_csv(DATA / "eval_cases.csv")
    out = []
    for c in cases.itertuples():
        _, r = rank({k: getattr(c, k) for k in ("salinity_ppt", "tidal_zone", "setting", "substrate")}, table)
        obs = set(c.observed_species.split(";"))
        r["pos"] = np.arange(1, len(r) + 1)          # r is sorted best first; ties share the average rank
        r["rank"] = r.groupby(["score", "mean_score"], dropna=False)["pos"].transform("mean")
        pos, neg = r[r.species.isin(obs)], r[~r.species.isin(obs)]
        auc = np.mean([(p > n) + 0.5 * (p == n) for p in -pos["rank"] for n in -neg["rank"]])
        out.append({"case_id": c.case_id, "n_observed": len(pos), "hit@3": bool((pos["rank"] <= 3).any()),
                    "best_rank": pos["rank"].min(), "auc": auc})
    return pd.DataFrame(out)