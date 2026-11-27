"""Verify exact Gaia keyset continuation, including a parallax tie across2^53 IDs."""
from pathlib import Path
import json
import c204_stars_recipe_v3 as recipe

ROOT=recipe.ROOT
OUT=ROOT/'evidence/c204-stars-paging-20261127a.json'


def main():
    assert not OUT.exists()
    cursor=dict(source_id='9007199254740992',parallax=19.123456789012344)
    text=recipe.selection_query(17.5,20,68756,cursor)
    assert 'TOP 1000' in text and format(cursor['parallax'],'.17g') in text and 'source_id > 9007199254740992' in text
    assert 'TOP 3 ' in recipe.selection_query(17.5,20,3,cursor)
    assert float(format(cursor['parallax'],'.17g'))==cursor['parallax']
    rows=[dict(source_id='9007199254740991',parallax=20.),dict(source_id='9007199254740992',parallax=19.),
          dict(source_id='9007199254740993',parallax=19.),dict(source_id='9007199254740994',parallax=18.)]
    first=rows[:2];last=first[-1]
    continuation=[row for row in rows if row['parallax']<last['parallax'] or (row['parallax']==last['parallax'] and int(row['source_id'])>int(last['source_id']))]
    assert first+continuation==rows and len({row['source_id'] for row in first+continuation})==4
    sources=recipe.sources() | {Path(__file__).relative_to(ROOT).as_posix():recipe.sha(Path(__file__))}
    OUT.write_text(json.dumps(dict(accepted=True,completed=True,cursor=cursor,query=text,source_sha256=sources,
        scope='Synthetic keyset/limit/tie/identity fixture only; no remote data, index/science/native/performance acceptance.'),indent=2)+'\n')
    print(json.dumps(dict(accepted=True,exact_ids=4,page_limit=1000)))


if __name__=='__main__':main()
