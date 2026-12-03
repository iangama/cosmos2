"""Reversibly select the frozen layer candidate only after idle disk preservation."""
from importlib.machinery import SourceFileLoader
from pathlib import Path
import hashlib
import json
import shutil
import traceback

ROOT=Path(__file__).resolve().parents[1]
PARENT=ROOT/'output/original-flow-hotfix-product0.32.4'
PRODUCT=ROOT/'output/original-flow-hotfix-product0.32.5'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    out=ROOT/'evidence/working-product-switch-stars-layer-20261203d.json';assert not out.exists()
    report=dict(accepted=False,completed=False,copied=[],scope='Reversible local selection after idle disk preservation; no continuity of the closed process or native Gaia journey claimed.')
    names=['config/local-working-product.json','Iniciar-Cosmos2.cmd','Abrir-Planetas.cmd','Abrir-Planetas-e-Luas.cmd']
    saved_path=ROOT/'evidence/stars-layer-session-preservation-20261203d.json'
    try:
        preserve=SourceFileLoader('gaia_layer_idle',str(ROOT/'scripts/preserve-working-stars-layer-session-v1.py')).load_module()
        report['idle_before']=preserve.idle()
        saved=json.loads(saved_path.read_text());assert saved['accepted'] and saved['completed']
        assert all(sha(ROOT/r['source'])==sha(ROOT/r['preserved'])==r['sha256'] for r in saved['files'])
        manifest=json.loads((PRODUCT/'build-manifest.json').read_text());assert manifest['candidate']=='0.32.5'
        assert all(sha(PRODUCT/n)==s for n,s in manifest['files_sha256'].items())
        for row in saved['files']:
            source=ROOT/row['source']
            if source.is_relative_to(PARENT) and source.relative_to(PARENT).as_posix()!='build-manifest.json':
                destination=PRODUCT/source.relative_to(PARENT);assert not destination.exists()
                destination.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(ROOT/row['preserved'],destination)
                assert sha(destination)==row['sha256']
                report['copied'].append(dict(path=destination.relative_to(ROOT).as_posix(),sha256=sha(destination)))
        selection=dict(schema=1,product=PRODUCT.relative_to(ROOT).as_posix(),runtime='.runtime-is4-stream',candidate='0.32.5',browserGraphics='software',
            scope='Chromium software compositor/raster trial; app/data identical0322. Native flag and glyph confirmation pending.')
        entry=SourceFileLoader('gaia_layer_entry',str(ROOT/'scripts/open-working-cosmos2-v16.py')).load_module()
        checked,product,runtime=entry.selection(selection);assert type(checked) is dict and checked['candidate']=='0.32.5' and product==PRODUCT
        report['entry_before_sha256']={n:sha(ROOT/n) for n in names}
        temporary=ROOT/'config/local-working-product.tmp';temporary.write_text(json.dumps(selection,ensure_ascii=False,indent=2)+'\n',encoding='utf8');temporary.replace(ROOT/names[0])
        body='@echo off\ncd /d "%~dp0"\n"%~dp0.tooling\\python\\Scripts\\python.exe" -Xutf8 "%~dp0scripts\\open-working-cosmos2-v16.py"\nif errorlevel 1 (\n  pause\n  exit /b 1\n)\nexit /b 0\n'
        for name in names[1:]:(ROOT/name).write_text(body,encoding='utf8',newline='')
        report['entry_sha256']={n:sha(ROOT/n) for n in names}
        assert entry.selection()[0]['candidate']=='0.32.5'
        report['idle_after']=preserve.idle()
        assert all(sha(ROOT/r['source'])==r['sha256'] for r in saved['files'] if r['source'] not in names)
        report.update(accepted=True,completed=True,preservation_sha256=sha(saved_path),manifest_sha256=sha(PRODUCT/'build-manifest.json'),
            source_sha256={p.relative_to(ROOT).as_posix():sha(p) for p in [Path(__file__),ROOT/'scripts/open-working-cosmos2-v16.py',ROOT/'scripts/launch-working-cosmos2-v16.py']})
    except Exception:
        report['failure']=traceback.format_exc()
        if saved_path.exists():
            saved=json.loads(saved_path.read_text())
            if saved.get('accepted'):
                for name in names:
                    row=next(r for r in saved['files'] if r['source']==name)
                    source=ROOT/row['preserved'];assert sha(source)==row['sha256'];shutil.copy2(source,ROOT/name)
                report['entry_rollback_applied']=True
    out.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps({k:report.get(k) for k in ['accepted','completed','failure','entry_rollback_applied']}|dict(copied=len(report['copied'])),ensure_ascii=False),flush=True)
    return 0 if report['accepted'] else 1


if __name__=='__main__':raise SystemExit(main())
