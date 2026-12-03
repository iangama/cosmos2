"""Expose the admitted selection backend in separate HTTP staging; no owner selection or UI."""
from pathlib import Path
import hashlib
import json
import shutil

ROOT=Path(__file__).resolve().parents[1]
PARENT=ROOT/'output/original-flow-hotfix-product0.32.6'
TARGET=ROOT/'output/c204-stars-selection-service-staging-v2'
SELECTION=ROOT/'output/c204-stars-selection-source-v3/star_selection.py'
GEOMETRY=ROOT/'output/c204-stars-scene-source-v1/star_scene_geometry.py'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    assert not TARGET.exists()
    gate=ROOT/'evidence/c204-stars-layer-delivery-20261203a.json';delivery=json.loads(gate.read_text());assert delivery['accepted'] and delivery['completed']
    return_gate=ROOT/'evidence/c204-stars-selection-return-20261203a.json';checked=json.loads(return_gate.read_text());assert checked['accepted'] and checked['completed']
    parent=json.loads((PARENT/'build-manifest.json').read_text());assert all(sha(PARENT/n)==s for n,s in parent['files_sha256'].items())
    for name in ['app','data']:shutil.copytree(PARENT/name,TARGET/name,ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
    for source,name in [(SELECTION,'star_selection.py'),(GEOMETRY,'star_scene_geometry.py')]:shutil.copy2(source,TARGET/'app'/name)
    server=TARGET/'app/server.py';text=server.read_text()
    def replace(old,new):
        nonlocal text
        assert text.count(old)==1,old;text=text.replace(old,new)
    replace('STAR_LAYER = StarLayer(ATLAS)','STAR_LAYER = StarLayer(ATLAS)\nfrom star_selection import Selection as StarSelection\nSTAR_SELECTION = StarSelection(ATLAS,STARS.browser,STAR_LAYER)')
    replace("        star_result = STARS.query(parsed)","        if parsed.path == '/api/star-selection/state':\n            if parsed.query:\n                return self.json_response({'ok':False,'error':'Consulta de seleção Gaia inválida.'},400)\n            return self.json_response(STAR_SELECTION.status())\n        star_result = STARS.query(parsed)")
    needle="            if self.path == '/api/star-layer/command':"
    branch="""            selection = STAR_SELECTION.status()
            if self.path == '/api/star-selection/command':
                components = [LAYERS.status(), SPATIAL.status(), SOLAR_ZONE.status(), PARTICLES.status()]
                if LAB.status()['mode'] != 'atlas' or any(s.get('active') or s.get('busy') or s.get('recovery_required') for s in components):
                    raise ValueError('Volte ao Atlas e feche os outros instrumentos antes de usar a posição Gaia.')
                return self.json_response(STAR_SELECTION.command(request))
            if selection['active'] or selection['busy'] or selection['recovery_required']:
                if self.path == '/api/star-layer/command' and (request.get('action') != 'visibility' or selection['busy'] or selection['recovery_required']):
                    raise ValueError('Use Voltar à vista anterior e Limpar seleção antes de sair da camada Gaia.')
                incompatible = self.path in ('/api/command','/api/particles/command','/api/solar-zone/command','/api/spatial/command','/api/layers/command','/api/layers/import-preview','/api/layers/import-commit','/api/spatial/import-preview','/api/spatial/import-commit') or self.path.startswith(('/api/solar/','/api/dynamics16/','/api/atlas/experiment'))
                camera_busy = (selection['busy'] or selection['visiting'] or selection['recovery_required']) and self.path.startswith(('/api/navigation/','/api/atlas/'))
                if incompatible or camera_busy:
                    raise ValueError('Volte à vista anterior e limpe a seleção Gaia antes de alterar a cena ou abrir outro instrumento.')
"""
    replace(needle,branch+needle)
    replace("[('star_layer',STAR_LAYER),", "[('star_selection',STAR_SELECTION),('star_layer',STAR_LAYER),")
    server.write_text(text,encoding='utf8');compile(text,str(server),'exec')
    files={p.relative_to(TARGET).as_posix():sha(p) for folder in ['app','data'] for p in (TARGET/folder).rglob('*') if p.is_file() and '__pycache__' not in p.parts}
    changed=sorted(n for n,s in parent['files_sha256'].items() if files[n]!=s);added=sorted(set(files)-set(parent['files_sha256']))
    assert changed==['app/server.py'] and added==['app/star_scene_geometry.py','app/star_selection.py']
    inherited={n:s for n,s in parent['files_sha256'].items() if n.endswith('.py') and n not in ['app/server.py','app/artifacts.py']}
    assert len(inherited)==150 and all(files[n]==s for n,s in inherited.items())
    proof=dict(accepted=True,completed=True,installed=False,http_accepted=False,native_user_flow_accepted=False,files_sha256=files,
        changed_app_files=changed,added_files=added,python_modules_unchanged=150,scientific_python_unchanged=146,
        source_sha256={p.relative_to(ROOT).as_posix():sha(p) for p in [Path(__file__),SELECTION,GEOMETRY,PARENT/'build-manifest.json',gate,return_gate]},
        scope='Separate HTTP selection routes and mutually exclusive instrument/layer/camera guards. Selection source-v3 with confirmed rate/frame/aim return and admitted geometry copied exactly;150 inherited Python modules/data/UI unchanged. HTTP boundary tests, UI and actual native selection still pending. Owner0326 stays selected.')
    (TARGET/'preparation.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps(dict(prepared=True,installed=False,changed=changed,added=added,old_python_unchanged=150)),flush=True)


if __name__=='__main__':main()
