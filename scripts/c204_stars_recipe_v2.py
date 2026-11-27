"""Equivalent canonical Gaia selection via bounded lite-ID bands and full-row lookups."""
from pathlib import Path
import re
import c204_stars_recipe_v1 as base

ROOT,COLUMNS,QUERY,LIMITS,sha=base.ROOT,base.COLUMNS,base.QUERY,base.LIMITS,base.sha
ENDPOINT=base.ENDPOINT
BANDS=[100,50,25,20,17.5,15,12.5,10,7.5,5]
BATCH_SIZE=1000
WHERE=QUERY.split(' WHERE ',1)[1].rsplit(' ORDER BY ',1)[0]


def selection_query(lower,upper,remaining):
    assert type(remaining) is int and 1<=remaining<=100000
    bounds=f' AND parallax > {lower:g}'+('' if upper is None else f' AND parallax <= {upper:g}')
    return f'SELECT TOP {remaining} source_id,parallax FROM gaiadr3.gaia_source_lite WHERE '+WHERE+bounds+' ORDER BY parallax DESC,source_id ASC'


def full_query(identifiers):
    assert 1<=len(identifiers)<=BATCH_SIZE and len(set(identifiers))==len(identifiers)
    assert all(type(value) is str and re.fullmatch('[1-9][0-9]{0,18}',value) and int(value)<2**63 for value in identifiers)
    return 'SELECT '+','.join(COLUMNS)+' FROM gaiadr3.gaia_source WHERE source_id IN ('+','.join(identifiers)+') ORDER BY source_id ASC'


def sources():
    return base.sources() | {p.relative_to(ROOT).as_posix():sha(p) for p in
        [Path(__file__),ROOT/'C2-04-ESTRELAS-AQUISICAO-C-20261127.md']}
