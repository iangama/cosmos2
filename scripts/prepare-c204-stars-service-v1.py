"""Derive an unselected GaiaDR3 read-only HTTP candidate from the working product."""
from pathlib import Path
import hashlib
import json
import shutil

ROOT=Path(__file__).resolve().parents[1]
PARENT=ROOT/'output/original-flow-hotfix-product0.30.1'
TARGET=ROOT/'output/c204-stars-service-staging-v1'
INDEX=ROOT/'output/c204-stars-index-20261127a'
sha=lambda path:hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    assert not TARGET.exists()
    parent=json.loads((PARENT/'build-manifest.json').read_text())
    assert all(sha(PARENT/name)==value for name,value in parent['files_sha256'].items())
    gates=[ROOT/'evidence/c204-stars-audit-20261127a.json',ROOT/'evidence/c204-stars-browser-20261127a.json']
    for path in gates:
        gate=json.loads(path.read_text());assert gate['accepted'] and gate['completed']
        assert all(sha(ROOT/name)==value for name,value in gate['source_sha256'].items())
    manifest=json.loads((INDEX/'index.json').read_text())
    assert sha(INDEX/'catalogue.sqlite3')==manifest['database_sha256']
    for folder in ['app','data']:
        shutil.copytree(PARENT/folder,TARGET/folder,ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
    for name in ['star_catalogue.py','star_browser.py']:
        shutil.copy2(ROOT/'output/c204-stars-staging-v1/app'/name,TARGET/'app'/name)
    shutil.copy2(ROOT/'output/c204-stars-http-source-v1/star_http.py',TARGET/'app/star_http.py')
    data=TARGET/'data/stars-gaia-dr3';data.mkdir()
    for name in ['index.json','catalogue.sqlite3']:shutil.copy2(INDEX/name,data/name)
    path=TARGET/'app/server.py';text=path.read_text()
    before='TIMELIKE = TimelikeLaboratory()\n'
    assert text.count(before)==1
    text=text.replace(before,before+'from star_http import Routes as StarRoutes\nSTARS = StarRoutes()\n')
    before='        parsed = urlsplit(self.path)\n';assert text.count(before)==1
    text=text.replace(before,before+'        star_result = STARS.query(parsed)\n        if star_result is not None:\n            return self.json_response(*star_result)\n')
    path.write_text(text,encoding='utf8')
    files={p.relative_to(TARGET).as_posix():sha(p) for folder in ['app','data']
        for p in (TARGET/folder).rglob('*') if p.is_file() and '__pycache__' not in p.parts}
    changed=sorted(name for name,value in parent['files_sha256'].items() if files[name]!=value)
    added=sorted(set(files)-set(parent['files_sha256']))
    assert changed==['app/server.py']
    assert added==['app/star_browser.py','app/star_catalogue.py','app/star_http.py',
        'data/stars-gaia-dr3/catalogue.sqlite3','data/stars-gaia-dr3/index.json']
    scientific=[name for name in parent['files_sha256'] if name.endswith('.py') and name not in ['app/server.py','app/artifacts.py']]
    assert len(scientific)==146 and all(files[name]==parent['files_sha256'][name] for name in scientific)
    proof=dict(accepted=True,completed=True,installed=False,native_user_flow_accepted=False,
        parent_product=PARENT.relative_to(ROOT).as_posix(),files_sha256=files,
        scientific_python_unchanged=146,changed_app_files=changed,added_files=added,
        source_sha256={p.relative_to(ROOT).as_posix():sha(p) for p in gates+[Path(__file__),
            PARENT/'build-manifest.json',ROOT/'C2-04-ESTRELAS-CONSULTA-CONTRATO-20261127.md',
            ROOT/'output/c204-stars-http-source-v1/star_http.py']},
        scope='Separate lazy read-only GaiaDR3 HTTP candidate only. No owner selection, native journey or milestone acceptance.')
    (TARGET/'preparation.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps(dict(prepared=True,changed=changed,added=added,scientific_python_unchanged=146,installed=False)))


if __name__=='__main__':main()
