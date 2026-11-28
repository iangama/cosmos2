"""Prepare an unselected layer candidate, keeping every accepted parent science module."""
from pathlib import Path
import hashlib
import json
import shutil

ROOT = Path(__file__).resolve().parents[1]
PARENT = ROOT / 'output/original-flow-hotfix-product0.31.1'
TARGET = ROOT / 'output/c204-stars-layer-staging-v1'
SOURCE = ROOT / 'output/c204-stars-layer-source-v1'
SCENE = ROOT / 'output/c204-stars-scene-20261127a'
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()


def replace(text, old, new):
    assert text.count(old) == 1, old
    return text.replace(old, new)


def main():
    assert not TARGET.exists()
    previous = json.loads((PARENT / 'build-manifest.json').read_text())
    assert all(sha(PARENT / name) == seal for name, seal in previous['files_sha256'].items())
    gates = [ROOT / 'evidence' / name for name in ['c204-stars-scene-audit-20261127a.json',
             'c204-stars-cpp-parser-20261127a.json', 'c204-stars-scene-preflight-20261127c.json']]
    for path in gates:
        gate = json.loads(path.read_text());assert gate['accepted'] and gate['completed']
        assert all(sha(ROOT / n) == s for n, s in gate['source_sha256'].items())
    for name in ['app', 'data']:
        shutil.copytree(PARENT / name, TARGET / name, ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
    for name in ['star_layer.py']:
        shutil.copy2(SOURCE / name, TARGET / 'app' / name)
    for name in ['star-layer.js', 'star-layer.css', 'star-layer-entry.js']:
        shutil.copy2(SOURCE / name, TARGET / 'app/ui' / name)
    data = TARGET / 'data/stars-gaia-scene';data.mkdir()
    for name in ['scene.json', 'stars.csv', 'gaia-fixed.asset']:
        shutil.copy2(SCENE / name, data / name);assert sha(SCENE / name) == sha(data / name)
    path = TARGET / 'app/ui/index.html';text = path.read_text()
    text = replace(text, '<link rel="stylesheet" href="option-controls.css">', '<link rel="stylesheet" href="option-controls.css">\n<link rel="stylesheet" href="star-layer.css">')
    text = replace(text, '    <label class="search">', (SOURCE / 'star-layer-panel.html').read_text() + '\n    <label class="search">')
    text = replace(text, '</body></html>', '<script src="star-layer.js"></script>\n</body></html>')
    path.write_text(text, encoding='utf8')
    path = TARGET / 'app/ui/stars.html';text = path.read_text()
    text = replace(text, '  <script src="stars.js" defer></script>', '  <script src="stars.js" defer></script>\n  <script src="star-layer-entry.js" defer></script>')
    text = replace(text, '    <form id="search-form">', '    <a id="show-gaia-layer" href="/?gaia=1" style="display:block;margin:0 0 12px;font-size:12px">Mostrar camada no Atlas ↗</a>\n    <form id="search-form">')
    path.write_text(text, encoding='utf8')
    path = TARGET / 'app/server.py';text = path.read_text()
    text = replace(text, 'STARS = StarRoutes()\n', 'STARS = StarRoutes()\nfrom star_layer import Layer as StarLayer\nSTAR_LAYER = StarLayer(ATLAS)\n')
    text = replace(text, '        star_result = STARS.query(parsed)\n', "        if parsed.path == '/api/star-layer/state':\n            if parsed.query:\n                return self.json_response({'ok':False,'error':'Consulta de estado Gaia inválida.'},400)\n            return self.json_response(STAR_LAYER.status())\n        star_result = STARS.query(parsed)\n")
    text = replace(text, '            if import_command or spatial_import_command:\n', '''            if self.path == '/api/star-layer/command':
                components = [LAYERS.status(), SPATIAL.status(), SOLAR_ZONE.status(), PARTICLES.status()]
                if LAB.status()['mode'] != 'atlas' or any(s.get('active') or s.get('busy') or s.get('recovery_required') for s in components):
                    raise ValueError('Volte ao Atlas e feche os outros instrumentos antes de usar a camada Gaia.')
                return self.json_response(STAR_LAYER.command(request))
            gaia = STAR_LAYER.status()
            if gaia['active'] or gaia['busy']:
                if self.path in ('/api/command','/api/particles/command','/api/solar-zone/command','/api/spatial/command','/api/layers/command','/api/layers/import-preview','/api/layers/import-commit','/api/spatial/import-preview','/api/spatial/import-commit','/api/navigation/display') or self.path.startswith(('/api/solar/','/api/dynamics16/','/api/atlas/experiment')):
                    raise ValueError('Use Sair e restaurar céu na camada Gaia antes de abrir outro instrumento ou mudar o céu de fundo.')
            if import_command or spatial_import_command:
''')
    text = replace(text, "for name, component in [('timelike',TIMELIKE)", "for name, component in [('star_layer',STAR_LAYER),('timelike',TIMELIKE)")
    path.write_text(text, encoding='utf8')
    files = {p.relative_to(TARGET).as_posix(): sha(p) for folder in ['app','data'] for p in (TARGET / folder).rglob('*') if p.is_file() and '__pycache__' not in p.parts}
    changed = sorted(n for n, s in previous['files_sha256'].items() if files[n] != s)
    added = sorted(set(files) - set(previous['files_sha256']))
    assert changed == ['app/server.py','app/ui/index.html','app/ui/stars.html']
    modules = [n for n in previous['files_sha256'] if n.endswith('.py') and n not in ['app/server.py','app/artifacts.py']]
    assert len(modules) == 149 and all(files[n] == previous['files_sha256'][n] for n in modules)
    sources = [Path(__file__),PARENT/'build-manifest.json',ROOT/'C2-04-ESTRELAS-CAMADA-CONTRATO-20261128.md'] + gates + list(SOURCE.iterdir())
    proof = dict(accepted=True, completed=True, installed=False, native_user_flow_accepted=False,
        files_sha256=files, changed_app_files=changed, added_files=added,
        inherited_python_modules=149, python_modules_unchanged=149, scientific_python_unchanged=146,
        source_sha256={p.relative_to(ROOT).as_posix():sha(p) for p in sources},
        scope='Separate explicit recoverable Gaia layer candidate. No native load, selection, performance or milestone acceptance.')
    (TARGET/'preparation.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps(dict(prepared=True,changed=changed,added=added,installed=False)))


if __name__ == '__main__':main()
