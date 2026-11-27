"""Same canonical Gaia selection with keyset pages within the fixed parallax bands."""
from pathlib import Path
import math
import c204_stars_recipe_v2 as previous

ROOT,COLUMNS,QUERY,LIMITS,sha,ENDPOINT,BANDS,BATCH_SIZE=(previous.ROOT,previous.COLUMNS,previous.QUERY,
    previous.LIMITS,previous.sha,previous.ENDPOINT,previous.BANDS,previous.BATCH_SIZE)
SELECT_PAGE=1000
full_query=previous.full_query


def selection_query(lower,upper,remaining,cursor=None):
    assert type(remaining) is int and 1<=remaining<=100000
    limit=min(SELECT_PAGE,remaining)
    text=previous.selection_query(lower,upper,limit)
    if cursor is not None:
        parallax,source=cursor['parallax'],cursor['source_id']
        assert math.isfinite(parallax) and lower<parallax and (upper is None or parallax<=upper)
        previous.full_query([source])
        value=format(parallax,'.17g')
        condition=f' AND parallax <= {value} AND (parallax < {value} OR (parallax = {value} AND source_id > {source}))'
        text=text.replace(' ORDER BY ',condition+' ORDER BY ')
    return text


def sources():
    return previous.sources() | {p.relative_to(ROOT).as_posix():sha(p) for p in
        [Path(__file__),ROOT/'C2-04-ESTRELAS-AQUISICAO-D-20261127.md']}
