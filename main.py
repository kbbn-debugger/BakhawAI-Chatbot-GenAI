"""Serve the chat page and connect browser requests to the agent.

Usage: python prepare_knowledge.py <path to the BakhawAI LLM folder>
Reads only. Copies the 30 species profiles (IUCN Red List detail removed), the two general notes
(citation codes written out) and the niche/planting CSVs.
No PDFs, extracted paper text or working files are copied.
"""

import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents
CSVS = ("species_traits.csv", "niche_weights.csv", "niche_parameters.csv",
        "planting_guidance.csv", "table_citations.csv")
# The general notes cite sources by code, e.g. [@HOGARTH2015 p.28].
SOURCES = {
    "CALUMPONG1997": ("Calumpong & Meñez", 1997), "GMA2023": ("Beeston et al.", 2023),
    "HOGARTH2015": ("Hogarth", 2015), "LOMA2017": ("Loma et al.", 2017), "LOVELOCK1993": ("Lovelock", 1993),
    "MELANA2000": ("Melana et al.", 2000), "METRAS2011": ("Metras", 2011),
    "PRIMAVERA2004": ("Primavera et al.", 2004), "PRIMAVERA2008": ("Primavera & Esteban", 2008),
    "PROSEA_BRUGUIERA": ("PROSEA", 2016), "SPALDING2010": ("Spalding et al.", 2010), "TEAS1984": ("Teas", 1984),
}


def clean(text):
    text = re.sub(r"<!-- IUCN:start -->.*?<!-- IUCN:end -->\n?", "", text, flags=re.S)
    text = re.sub(r"^- .*The IUCN Red List of Threatened Species.*\n?", "", text, flags=re.M)
    text = re.sub(r"<!--.*?-->\n?", "", text, flags=re.S)
    return re.sub(r"\n{3,}", "\n\n", text)


def expand_citations(text):
    """'[@HOGARTH2015 p.28]' -> '(Hogarth, 2015, p. 28)'. An unknown code raises KeyError."""
    def cited(match):
        author, year = SOURCES[match[1]]
        pages = match[2].split(",")
        return f"({author}, {year}, {'pp.' if len(pages) > 1 else 'p.'} {', '.join(pages)})"

    text = re.sub(r"Citations take the form .*?page of the source(?:\.|, and every)",
                  lambda m: "Citations give the author, year and PDF page of the source."
                  + (" Every" if m[0].endswith("every") else ""), text)
    text = text.replace(" in `../species/`", "").replace("`LLM/papers/done`", "the research library")
    text = re.sub(r"\[@([A-Z0-9_]+) p\.([\d,]+)\]", cited, text)
    for code, (author, year) in SOURCES.items():
        text = text.replace(f"({code})", f"({author}, {year})").replace(code, f"{author} ({year})")
    return text


def main(source):
    profiles = sorted((source / "knowledge" / "species").glob("*.md"))
    if not profiles:
        sys.exit(f"No species profiles found under {source}")
    out = ROOT / "knowledge" / "species"
    out.mkdir(parents=True, exist_ok=True)
    for path in profiles:
        (out / path.name).write_text(clean(path.read_text(encoding="utf-8")), encoding="utf-8")
    general = ROOT / "knowledge" / "general"
    general.mkdir(exist_ok=True)
    for path in sorted((source / "knowledge" / "general").glob("*.md")):
        (general / path.name).write_text(expand_citations(path.read_text(encoding="utf-8")), encoding="utf-8")
    (ROOT / "data").mkdir(exist_ok=True)
    for name in CSVS:
        shutil.copyfile(source / "data" / name, ROOT / "data" / name)
    print(f"Copied {len(profiles)} profiles and {len(CSVS)} CSV files.")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(Path(sys.argv[1]))