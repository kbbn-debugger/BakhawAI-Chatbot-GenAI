"""Keyword (BM25) search over knowledge/species/ (profiles) and knowledge/general/ (restoration notes)."""

import math
import re
from collections import Counter
from functools import lru_cache
from pathlib import Path

from tools.species import resolve

KNOWLEDGE = Path(__file__).resolve().parents[1] / "knowledge"
GENERAL = {"mangrove_general_guideline": "Restoration guideline", "mangrove_general_knowledge": "General knowledge"}
PASSAGE_CHARS = 1100
TOP = 3
STOP = set("a an and are as at be by can do does for from how i in is it my of on or should that the this to "
           "what when where which who why will with me about tell mangrove species plant".split())


def words(text):
    # Trim a plural "s" so "seedlings" matches "seedling".
    found = (w[:-1] if len(w) > 3 and w.endswith("s") else w for w in re.findall(r"[a-z0-9]+", text.lower()))
    return [w for w in found if w not in STOP]


def label_summaries(body):
    """Mark prose with no year in it, so the model does not attach an author to the team's own summary."""
    return "\n".join(
        f"[Research team summary, no citation] {line}"
        if len(line) > 80 and line[0].isalpha() and not re.search(r"\b(19|20)\d\d\b", line) else line
        for line in body.splitlines())


def split(body):
    """Cut a section at line breaks, repeating a table's header in each piece."""
    piece, header = [], []
    for line in body.splitlines():
        if not line.startswith("|"):
            header = []
        elif len(header) < 2:
            header.append(line)
        if piece and sum(map(len, piece)) + len(line) > PASSAGE_CHARS:
            yield "\n".join(piece).strip()
            piece = list(header) if line.startswith("|") and line not in header else []
        piece.append(line[:PASSAGE_CHARS])
    yield "\n".join(piece).strip()


@lru_cache(maxsize=1)
def passages():
    found = []
    for path in sorted(KNOWLEDGE.glob("*/*.md")):
        species = GENERAL.get(path.stem) or path.stem.replace("_", " ").replace("gymnorhiza", "gymnorrhiza")
        for block in re.split(r"^(?=##+ )", path.read_text(encoding="utf-8"), flags=re.M):
            heading, _, body = block.partition("\n")
            if not heading.startswith("##") or "References" in heading:
                continue
            section = heading.lstrip("# ")
            for text in split(label_summaries(body.replace("*", ""))):  # the chat shows asterisks as typed
                if text:
                    found.append({"species": species, "section": section, "text": text,
                                  "counts": Counter(words(f"{section} {text}"))})
    return found


def search(query, species=""):
    """Return up to three passages, or an empty list when nothing matches well enough."""
    chosen = resolve(f"{species} {query}")
    name_words = {w for name in chosen for w in words(name)} | set(words(species))
    terms = [t for t in dict.fromkeys(words(query)) if t not in name_words]
    everything = passages()
    pool = [p for p in everything if not chosen or p["species"] in chosen or p["species"] in GENERAL.values()]
    if not pool:
        return []
    if not terms:
        terms = ["introduction"] if chosen else []
    average = sum(p["counts"].total() for p in everything) / len(everything)
    idf = {t: math.log(1 + len(everything) / (1 + sum(t in p["counts"] for p in everything))) for t in terms}
    # One shared word is chance; ask for two unless the question only has one.
    needed = 1 if chosen else min(2, len(terms))
    scored = []
    for p in pool:
        hits = [t for t in terms if t in p["counts"]]
        if not hits or len(hits) < needed:
            continue
        length = 0.25 + 0.75 * p["counts"].total() / average
        scored.append((sum(idf[t] * p["counts"][t] * 2.2 / (p["counts"][t] + 1.2 * length) for t in hits), p))
    scored.sort(key=lambda item: item[0], reverse=True)
    best = [p for _, p in scored]
    general = [p for p in best if p["species"] in GENERAL.values()]
    if chosen:
        # A question about a species is answered by its profile; leave room for one general passage at most.
        best = [p for p in best if p not in general[1:]]
    else:
        # A general question goes to the general notes first; 30 look-alike profiles would otherwise crowd them out.
        best = general[:2] + [p for p in best if p not in general[:2]]
    return [{key: p[key] for key in ("species", "section", "text")} for p in best[:TOP]]


def search_knowledge(query, species=""):
    found = search(query, species)
    if not found:
        return {"status": "no_match", "detail": "The knowledge base has nothing relevant. Say so; do not guess."}
    return {"status": "ok", "passages": found}