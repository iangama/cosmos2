"""Same100k canonical selection; finer unacquired bands and immutable prefix recovery."""
from pathlib import Path
import c204_stars_recipe_v3 as previous

ROOT,COLUMNS,QUERY,LIMITS,sha,ENDPOINT,BATCH_SIZE,SELECT_PAGE=(previous.ROOT,previous.COLUMNS,previous.QUERY,
    previous.LIMITS,previous.sha,previous.ENDPOINT,previous.BATCH_SIZE,previous.SELECT_PAGE)
BANDS=previous.BANDS[:6]+[value/4 for value in range(59,19,-1)]
full_query=previous.full_query
selection_query=previous.selection_query


def sources():
    return previous.sources() | {p.relative_to(ROOT).as_posix():sha(p) for p in
        [Path(__file__),ROOT/'C2-04-ESTRELAS-AQUISICAO-E-20261127.md']}
