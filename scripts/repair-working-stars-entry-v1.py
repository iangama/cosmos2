"""Finish the idle switch after refusing the v7 selector return-type error; keep the original refusal."""
from importlib.machinery import SourceFileLoader
from pathlib import Path
import hashlib
import json
import traceback

ROOT=Path(__file__).resolve().parents[1]
sha=lambda path:hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    out=ROOT/'evidence/working-product-switch-stars-20261127b.json';assert not out.exists()
    report=dict(accepted=False,completed=False,scope='Finish reversible local entry selection after v7 return-type refusal; no native delivery or milestone acceptance.')
    try:
        preserve=SourceFileLoader('stars_repair_idle',str(ROOT/'scripts/preserve-working-stars-session-v1.py')).load_module()
        report['idle_before']=preserve.idle()
        refusal_path=ROOT/'evidence/working-product-switch-stars-20261127a.json';refusal=json.loads(refusal_path.read_text())
        assert not refusal['accepted'] and 'TypeError: string indices must be integers' in refusal['failure']
        assert len(refusal['copied'])==145 and all(sha(ROOT/row['path'])==row['sha256'] for row in refusal['copied'])
        saved=json.loads((ROOT/'evidence/stars-session-preservation-20261127a.json').read_text());assert saved['accepted']
        assert all(sha(ROOT/row['preserved'])==row['sha256'] for row in saved['files'])
        protected={row['source']:row['sha256'] for row in saved['files'] if row['source'].startswith('user/') or row['source'].startswith('output/original-flow-hotfix-product0.30.1/')}
        assert all(sha(ROOT/name)==seal for name,seal in protected.items())
        entry=SourceFileLoader('stars_repaired_entry',str(ROOT/'scripts/open-working-cosmos2-v8.py')).load_module()
        choice,product,runtime=entry.selection();assert type(choice) is dict and choice['candidate']=='0.31.0'
        prepared=['scripts/open-working-cosmos2-v8.py','scripts/launch-working-cosmos2-v8.py',
            'scripts/rollback-working-product-0310.py','scripts/verify-working-stars-entry-v2.py','scripts/verify-native-working-stars-v1.py']
        report['prepared_sha256']={name:sha(ROOT/name) for name in prepared}
        names=['config/local-working-product.json','Iniciar-Cosmos2.cmd','Abrir-Planetas.cmd','Abrir-Planetas-e-Luas.cmd']
        report['entries_before_sha256']={name:sha(ROOT/name) for name in names}
        body='@echo off\ncd /d "%~dp0"\n"%~dp0.tooling\\python\\Scripts\\python.exe" -Xutf8 "%~dp0scripts\\open-working-cosmos2-v8.py"\nif errorlevel 1 (\n  pause\n  exit /b 1\n)\nexit /b 0\n'
        for name in names[1:]:(ROOT/name).write_text(body,encoding='utf8',newline='')
        report['entry_sha256']={name:sha(ROOT/name) for name in names}
        assert entry.selection()[0]['candidate']=='0.31.0'
        report.update(accepted=True,completed=True,parent_refusal_sha256=sha(refusal_path),
            script_sha256=sha(Path(__file__)),protected_sha256=protected,preserved_mutable_files=len(refusal['copied']))
    except Exception:report['failure']=traceback.format_exc()
    out.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps({name:report.get(name) for name in ['accepted','completed','failure','preserved_mutable_files']},ensure_ascii=False),flush=True)
    return 0 if report['accepted'] else 1


if __name__=='__main__':raise SystemExit(main())
