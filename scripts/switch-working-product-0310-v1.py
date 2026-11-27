"""Select the new Gaia consultation only from preserved idle0.30.1 state."""
from importlib.machinery import SourceFileLoader
from pathlib import Path
import hashlib
import json
import shutil
import traceback

ROOT=Path(__file__).resolve().parents[1]
OLD=ROOT/'output/original-flow-hotfix-product0.30.1'
NEW=ROOT/'output/original-flow-hotfix-product0.31.0'
OUT=ROOT/'evidence/working-product-switch-stars-20261127a.json'
sha=lambda path:hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    assert not OUT.exists()
    proof=dict(accepted=False,completed=False,copied=[],scope='Reversible local selection after idle disk preservation; no native data consultation or milestone acceptance yet.')
    try:
        preserve=SourceFileLoader('stars_switch_preserve',str(ROOT/'scripts/preserve-working-stars-session-v1.py')).load_module()
        proof['idle_before']=preserve.idle()
        path=ROOT/'evidence/stars-session-preservation-20261127a.json';saved=json.loads(path.read_text())
        assert saved['accepted'] and saved['completed']
        assert all(sha(ROOT/row['source'])==sha(ROOT/row['preserved'])==row['sha256'] for row in saved['files'])
        prepared=['scripts/open-working-cosmos2-v7.py','scripts/launch-working-cosmos2-v7.py',
            'scripts/rollback-working-product-0310.py','scripts/verify-working-stars-entry-v1.py','scripts/verify-native-working-stars-v1.py']
        proof['prepared_sha256']={name:sha(ROOT/name) for name in prepared}
        entry=SourceFileLoader('stars_switch_entry',str(ROOT/'scripts/open-working-cosmos2-v7.py')).load_module()
        choice,product,runtime=entry.selection();assert product==OLD
        proposed=dict(choice,product=NEW.relative_to(ROOT).as_posix(),candidate='0.31.0')
        entry.selection(proposed)
        for row in saved['files']:
            relative=Path(row['source'])
            if relative.is_relative_to(OLD.relative_to(ROOT)) and relative.name!='build-manifest.json':
                target=NEW/relative.relative_to(OLD.relative_to(ROOT));assert not target.exists(),str(target)
                target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(ROOT/row['preserved'],target)
                assert sha(target)==row['sha256'];proof['copied'].append(dict(path=target.relative_to(ROOT).as_posix(),sha256=row['sha256']))
        proposed['scope']='GaiaDR3 read-only data consultation; local native owner journey pending. No3D stellar exploration or milestone promotion.'
        proof['idle_before_selection']=preserve.idle()
        temporary=ROOT/'config/local-working-product-stars.tmp';temporary.write_text(json.dumps(proposed,indent=2)+'\n',encoding='utf8')
        temporary.replace(ROOT/'config/local-working-product.json')
        body='@echo off\ncd /d "%~dp0"\n"%~dp0.tooling\\python\\Scripts\\python.exe" -Xutf8 "%~dp0scripts\\open-working-cosmos2-v7.py"\nif errorlevel 1 (\n  pause\n  exit /b 1\n)\nexit /b 0\n'
        names=['config/local-working-product.json','Iniciar-Cosmos2.cmd','Abrir-Planetas.cmd','Abrir-Planetas-e-Luas.cmd']
        for name in names[1:]:(ROOT/name).write_text(body,encoding='utf8',newline='')
        proof['entry_sha256']={name:sha(ROOT/name) for name in names}
        assert entry.selection()[0]['candidate']=='0.31.0'
        assert all(sha(ROOT/row['preserved'])==row['sha256'] for row in saved['files'])
        proof.update(accepted=True,completed=True,script_sha256=sha(Path(__file__)),preservation_sha256=sha(path))
    except Exception:proof['failure']=traceback.format_exc()
    OUT.write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps({k:proof.get(k) for k in ['accepted','completed','failure']}|dict(copied=len(proof['copied'])),ensure_ascii=False),flush=True)
    return 0 if proof['accepted'] else 1


if __name__=='__main__':raise SystemExit(main())
