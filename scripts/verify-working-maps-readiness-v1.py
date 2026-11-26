"""Read-only manifest/launcher checks; never select, open or promote the candidate."""
from pathlib import Path
from importlib.machinery import SourceFileLoader
import hashlib
import json

ROOT=Path(__file__).resolve().parents[1]
FOLDER=ROOT/'output/working-maps-readiness-20261126a'
OUT=ROOT/'evidence/working-maps-readiness-20261126a.json'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    assert not FOLDER.exists() and not OUT.exists();FOLDER.mkdir()
    protected={n:sha(ROOT/n) for n in ['config/local-working-product.json','Iniciar-Cosmos2.cmd','Abrir-Planetas.cmd','Abrir-Planetas-e-Luas.cmd','output/session.json']}
    names=['scripts/open-working-cosmos2-v5.py','scripts/launch-working-cosmos2-v5.py','scripts/verify-working-maps-readiness-v1.py',
      'scripts/prepare-working-product-v11.py','output/original-flow-hotfix-product0.30.0/build-manifest.json',
      'output/original-flow-hotfix-product0.29.0/build-manifest.json']
    sources={n:sha(ROOT/n) for n in names}
    choice=json.loads((ROOT/'config/local-working-product.json').read_text())
    candidate=dict(choice,product='output/original-flow-hotfix-product0.30.0',candidate='0.30.0')
    (FOLDER/'recipe-before-execution.json').write_text(json.dumps(dict(source_sha256=sources,protected_sha256=protected,
        candidate=candidate,checks=['current-selected-generation','new-unselected-generation','wrong-version-refused','outside-product-refused']),indent=2)+'\n',encoding='utf8')
    entry=SourceFileLoader('working_map_entry_candidate',str(ROOT/'scripts/open-working-cosmos2-v5.py')).load_module()
    current=entry.selection();new=entry.selection(candidate)
    assert current[0]['candidate']=='0.29.0' and new[0]['candidate']=='0.30.0'
    refused=[]
    for name,bad in [('wrong-version',dict(candidate,candidate='0.99.0')),('outside-product',dict(candidate,product='../outside-cosmos2'))]:
        try:entry.selection(bad)
        except AssertionError:refused.append(name)
        else:raise AssertionError('Invalid selection accepted: '+name)
    assert all(sha(ROOT/n)==s for n,s in (sources|protected).items())
    result=dict(accepted=True,completed=True,source_sha256=sources,protected_sha256=protected,
      source_version='0.29.0',candidate_version='0.30.0',candidate_unselected=True,refusals=refused,
      native_user_flow_accepted=False,scope='Read-only manifest and new launcher selection validation; no process, current shortcut, storage or selected-product changes.')
    OUT.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps({k:result[k] for k in ['accepted','candidate_unselected','refusals','native_user_flow_accepted']}))


if __name__=='__main__':main()
