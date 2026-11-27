"""Select map candidate only after idle preservation, rollback and native driver exist."""
from pathlib import Path
from importlib.machinery import SourceFileLoader
import hashlib
import json
import shutil
import traceback

ROOT=Path(__file__).resolve().parents[1]
OLD=ROOT/'output/original-flow-hotfix-product0.29.0'
NEW=ROOT/'output/original-flow-hotfix-product0.30.0'
FOLDER=ROOT/'output/working-product-switch-20261126a'
OUT=ROOT/'evidence/working-product-switch-20261126a.json'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    assert not OUT.exists() and not FOLDER.exists();FOLDER.mkdir()
    proof=dict(accepted=False,completed=False,copied=[],scope='Reversible local selection after idle disk preservation; native owner journey remains pending, no scientific promotion.')
    try:
        preserve=SourceFileLoader('maps_preserve',str(ROOT/'scripts/preserve-working-maps-session-v1.py')).load_module()
        proof['idle']=preserve.idle()
        saved=json.loads((ROOT/'evidence/maps-session-preservation-20261126a.json').read_text())
        assert saved['accepted'] and saved['completed']
        assert all(sha(ROOT/r['source'])==sha(ROOT/r['preserved'])==r['sha256'] for r in saved['files'])
        readiness=json.loads((ROOT/'evidence/working-maps-readiness-20261126a.json').read_text())
        assert readiness['accepted'] and readiness['candidate_unselected']
        assert all(sha(ROOT/n)==s for n,s in readiness['source_sha256'].items())
        prepared=['scripts/rollback-working-product-0300.py','scripts/verify-native-working-maps-v1.py','scripts/verify-working-maps-entry-v1.py']
        proof['prepared_sha256']={n:sha(ROOT/n) for n in prepared}
        entry=SourceFileLoader('maps_entry',str(ROOT/'scripts/open-working-cosmos2-v5.py')).load_module()
        choice,product,runtime=entry.selection();assert product==OLD
        entry.selection(dict(choice,product=NEW.relative_to(ROOT).as_posix(),candidate='0.30.0'))
        for r in saved['files']:
            relative=Path(r['source'])
            if relative.is_relative_to(OLD.relative_to(ROOT)) and relative.name!='build-manifest.json':
                destination=NEW/relative.relative_to(OLD.relative_to(ROOT))
                assert not destination.exists(),str(destination)
                destination.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(ROOT/r['preserved'],destination)
                assert sha(destination)==r['sha256']
                proof['copied'].append(dict(path=destination.relative_to(ROOT).as_posix(),sha256=r['sha256']))
        for n in ['config/local-working-product.json','Iniciar-Cosmos2.cmd','Abrir-Planetas.cmd','Abrir-Planetas-e-Luas.cmd']:
            destination=FOLDER/'rollback'/n;destination.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(ROOT/n,destination)
        choice.update(product=NEW.relative_to(ROOT).as_posix(),candidate='0.30.0',scope='Quantitative orbit maps and numerical residuals; local native owner-path review pending, no milestone promotion.')
        temporary=ROOT/'config/local-working-product-maps.tmp'
        temporary.write_text(json.dumps(choice,indent=2)+'\n',encoding='utf8');temporary.replace(ROOT/'config/local-working-product.json')
        body='@echo off\ncd /d "%~dp0"\n"%~dp0.tooling\\python\\Scripts\\python.exe" -Xutf8 "%~dp0scripts\\open-working-cosmos2-v5.py"\nif errorlevel 1 (\n  pause\n  exit /b 1\n)\nexit /b 0\n'
        for n in ['Iniciar-Cosmos2.cmd','Abrir-Planetas.cmd','Abrir-Planetas-e-Luas.cmd']:(ROOT/n).write_text(body,encoding='utf8',newline='')
        proof['entry_sha256']={n:sha(ROOT/n) for n in ['config/local-working-product.json','Iniciar-Cosmos2.cmd','Abrir-Planetas.cmd','Abrir-Planetas-e-Luas.cmd']}
        assert entry.selection()[0]['candidate']=='0.30.0'
        proof['script_sha256']=sha(Path(__file__));proof['preservation_sha256']=sha(ROOT/'evidence/maps-session-preservation-20261126a.json')
        proof.update(accepted=True,completed=True)
    except Exception:proof['failure']=traceback.format_exc()
    OUT.write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps({k:proof.get(k) for k in ['accepted','completed','failure']}|dict(copied=len(proof['copied'])),ensure_ascii=False))
    return 0 if proof['accepted'] else 1


if __name__=='__main__':raise SystemExit(main())
