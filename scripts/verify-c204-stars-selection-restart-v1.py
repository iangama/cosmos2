"""Check the newly identified marker-only restart case, without repeating prior lifecycle tests."""
from importlib.machinery import SourceFileLoader
from pathlib import Path
import hashlib
import json
import logging
import sqlite3
import tempfile
import traceback

ROOT=Path(__file__).resolve().parents[1]
base=SourceFileLoader('gaia_restart_fixtures',str(ROOT/'scripts/verify-c204-stars-selection-v1.py')).load_module()
path=ROOT/'output/c204-stars-selection-source-v2/star_selection.py'
module=SourceFileLoader('gaia_selection_restart_fix',str(path)).load_module()
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    out=ROOT/'evidence/c204-stars-selection-restart-20261128a.json';assert not out.exists()
    proof=dict(accepted=False,completed=False,checks=[],scope='Only marker-only return after backend restart and missing/mismatched native marker refusals. Fake native transport; no HTTP/UI or renderer acceptance.')
    paths=[Path(__file__),path,ROOT/'scripts/verify-c204-stars-selection-v1.py',ROOT/'evidence/c204-stars-selection-20261128a.json']
    proof['source_sha256']={p.relative_to(ROOT).as_posix():sha(p) for p in paths}
    try:
        previous=ROOT/'output/c204-stars-selection-source-v1/star_selection.py'
        old=previous.read_text();new=path.read_text()
        added="        if view is None:\n            if not self._position_matches(self._native(),saved['selected']):raise ValueError('A seleção anterior não está confirmada na cena. Use Recuperar vista e limpar seleção.')\n            self._write(saved['selected'],None)\n            return\n"
        assert new.count(added)==1 and new.replace(added,'        if view is None:return\n')==old
        proof['checks'].append('all_other_source_bytes_exactly_equal_to_accepted_selection_v1')
        connection=sqlite3.connect((base.STAGE/'data/stars-gaia-dr3/catalogue.sqlite3').resolve().as_uri()+'?mode=ro',uri=True)
        record=json.loads(connection.execute('SELECT payload FROM stars ORDER BY ordinal LIMIT 1').fetchone()[0]);connection.close()
        browser=base.Browser({record['id']:record})
        with tempfile.TemporaryDirectory(prefix='cosmos2-gaia-restart-') as tmp:
            for mode in ['existing','missing','wrong-label']:
                native=base.Native();layer=base.Layer();journal=Path(tmp)/(mode+'.json')
                selection=module.Selection(native,browser,layer,journal=journal,timeout=.12)
                selection.command(dict(action='select',id=record['id']));assert base.settled(selection)['phase']=='ready'
                if mode=='missing':native.exists=False
                if mode=='wrong-label':native.text='different marker'
                restarted=module.Selection(native,browser,layer,journal=journal,timeout=.12);assert restarted.status()['recovery_required']
                before=native.snapshot();restarted.command(dict(action='return'));state=base.settled(restarted)
                if mode=='existing':
                    assert state['phase']=='ready' and state['active'] and state['selected']['id']==record['id'] and not state['visiting'] and not state['recovery_required']
                    assert native.snapshot()==before
                else:assert state['phase']=='error' and state['recovery_required']
                restarted.command(dict(action='clear'));assert base.settled(restarted)['phase']=='idle' and not journal.exists() and not native.exists
                proof['checks'].append('marker_only_restart_'+mode)
        assert all(sha(ROOT/n)==s for n,s in proof['source_sha256'].items())
        proof.update(accepted=True,completed=True)
    except Exception:proof['failure']=traceback.format_exc()
    out.write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps({k:proof.get(k) for k in ['accepted','completed','checks','failure']}),flush=True)
    return 0 if proof['accepted'] else 1


if __name__=='__main__':
    logging.disable(logging.CRITICAL)
    raise SystemExit(main())
