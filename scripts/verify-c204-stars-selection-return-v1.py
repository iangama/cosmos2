"""Focused fake-transport return confirmation for rate and camera Aim; no engine connection."""
from importlib.machinery import SourceFileLoader
from pathlib import Path
import ast
import copy
import hashlib
import json
import logging
import re
import sqlite3
import sys
import tempfile
import threading
import time

ROOT=Path(__file__).resolve().parents[1]
STAGE=ROOT/'output/c204-stars-selection-staging-v1'
SOURCE=ROOT/'output/c204-stars-selection-source-v3/star_selection.py'
OUT=ROOT/'evidence/c204-stars-selection-return-20261203a.json'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
sys.path.insert(0,str(STAGE/'app'))
module=SourceFileLoader('gaia_selection_return_v3',str(SOURCE)).load_module()


def main():
    assert not OUT.exists()
    fixture=ROOT/'scripts/verify-c204-stars-selection-v1.py';tree=ast.parse(fixture.read_text())
    definitions=ast.Module(body=[n for n in tree.body if isinstance(n,ast.ClassDef) and n.name in ['Browser','Layer','Native']],type_ignores=[])
    env=dict(STAGE=STAGE,module=module,threading=threading,copy=copy,re=re,json=json)
    exec(compile(definitions,str(fixture),'exec'),env)
    class Transport(env['Native']):
        drop=None
        def _lua(self,code):
            value=super()._lua(code)
            if 'openspace.time.setDeltaTime(' in code:
                if self.drop=='rate':self.rate=13.
                elif self.drop=='aim':self.navigation.pop('Aim',None)
            return value
    def settled(selection):
        end=time.monotonic()+4
        while selection.status()['busy']:
            assert time.monotonic()<end;time.sleep(.005)
        return selection.status()
    protected={n:sha(ROOT/n) for n in ['config/local-working-product.json','output/session.json','output/original-flow-hotfix-product0.32.6/gravity-sessions/latest.json']}
    database=STAGE/'data/stars-gaia-dr3/catalogue.sqlite3'
    with sqlite3.connect(database.resolve().as_uri()+'?mode=ro',uri=True) as connection:
        record=json.loads(connection.execute('SELECT payload FROM stars WHERE ordinal=0').fetchone()[0])
    checks=[];logging.disable(logging.CRITICAL)
    with tempfile.TemporaryDirectory(prefix='cosmos2-selection-return-') as temporary:
        for failure in [None,'rate','aim']:
            transport=Transport(False);transport.navigation['Aim']='Moon';before=transport.snapshot()
            selection=module.Selection(transport,env['Browser']({record['id']:record}),env['Layer'](),journal=Path(temporary)/(str(failure)+'.json'),timeout=.15)
            selection.command(dict(action='select',id=record['id']));assert settled(selection)['phase']=='ready'
            selection.command(dict(action='visit',distance_pc=.01));assert settled(selection)['visiting']
            transport.drop=failure;selection.command(dict(action='return'));state=settled(selection)
            if failure:
                assert state['phase']=='error' and state['recovery_required'] and selection.journal.exists()
                assert selection._read()['view']['navigation']['Aim']=='Moon'
                assert selection._read()['view']['rate']==before['rate']
                transport.drop=None;selection.command(dict(action='return'));state=settled(selection)
            assert state['phase']=='ready' and not state['visiting']
            actual=transport.snapshot();assert all(actual[k]==before[k] for k in ['navigation','et','paused','rate','follow'])
            selection.command(dict(action='clear'));assert settled(selection)['phase']=='idle' and not selection.journal.exists()
            checks.append(dict(case=failure or 'normal',confirmed_full_return=True,recovery_retained_on_missing_property=bool(failure)))
    assert all(sha(ROOT/n)==s for n,s in protected.items())
    proof=dict(accepted=True,completed=True,checks=checks,protected_sha256=protected,
        source_sha256={p.relative_to(ROOT).as_posix():sha(p) for p in [Path(__file__),SOURCE,fixture]},
        scope='Only newly added rate/ReferenceFrame/Aim return confirmation: normal return plus successful fake acknowledgements that deliberately ignore rate or Aim, journal retention and explicit retry. Existing geometry/selection cases retained. No HTTP, GPU, actual native camera or owner UI acceptance.')
    OUT.write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(json.dumps(dict(accepted=True,checks=checks)),flush=True)


if __name__=='__main__':main()
