"""Create a separate map UI without modifying the measured service or active product."""
from pathlib import Path
import hashlib
import json
import shutil

ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/'output/c214-orbit-maps-service-staging-v1'
TARGET=ROOT/'output/c214-orbit-maps-ui-staging-v4'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()


def replace(text,before,after):
    assert text.count(before)==1,before
    return text.replace(before,after)


def main():
    assert not TARGET.exists()
    gate=json.loads((ROOT/'evidence/c214-orbit-maps-http-20261126a.json').read_text())
    assert gate['accepted'] and gate['completed'] and all(sha(ROOT/n)==s for n,s in gate['source_sha256'].items())
    prepared=json.loads((SOURCE/'preparation.json').read_text())
    assert all(sha(SOURCE/n)==s for n,s in prepared['files_sha256'].items())
    for folder in ['app','data']:shutil.copytree(SOURCE/folder,TARGET/folder,ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
    for ext in ['js','css']:shutil.copy2(ROOT/('scripts/orbit-map-view-v3.'+ext),TARGET/('app/ui/orbit-map-view.'+ext))
    p=TARGET/'app/ui/forces.html';text=p.read_text()
    text=replace(text,'<option value="clocks">Atraso dos relógios</option>',
      '<option value="clocks">Atraso dos relógios</option><option value="maps">Mapas e resíduos</option>')
    panel='''<section id="orbit-map-panel" hidden aria-label="Mapas quantitativos e resíduos"><div class="orbit-map-tools">
      <label>Grandeza<select id="orbit-map-quantity"><option value="clock">Déficit do relógio estático / ppm</option><option value="curvature">Curvatura log10(K / (1 m⁻⁴))</option><option value="difference">Separação GR − Newton / m</option><option value="radial">Resíduo radial / adimensional</option><option value="metric">Resíduo métrico / adimensional</option></select></label>
      <label id="orbit-map-sampling-label" hidden>Amostragem<select id="orbit-map-sampling"><option value="internal">Nós internos originais</option><option value="grid">Grade pública · U reconstruído</option></select></label>
      <label>Número do ponto<input id="orbit-map-index" type="number" min="1" max="36" step="1" value="1"></label>
      <button id="orbit-map-measure" type="button">Medir ponto</button><button id="orbit-map-restore-view" type="button">Restaurar vista</button></div>
      <p id="orbit-map-context"></p><p id="orbit-map-count"></p><p id="orbit-map-empty" role="status" hidden>Diagnósticos ausentes neste resultado. Recalcule com as condições confirmadas.</p>
      </section>
    '''
    text=replace(text,'    <div id="geomagnetic-controls"', '    '+panel+'<div id="geomagnetic-controls"')
    details='''<section id="orbit-map-details" hidden aria-label="Legenda e medição do mapa">      <div id="orbit-map-legend"><div id="orbit-map-legend-title"></div><div id="orbit-map-gradient" aria-hidden="true"></div><div class="orbit-map-bounds"><span id="orbit-map-low"></span><span id="orbit-map-high"></span></div><p id="orbit-map-legend-note"></p></div>
      <output id="orbit-map-reading" aria-live="polite">Selecione um ponto no mapa ou informe seu número e use Medir ponto.</output></section>
'''
    text=replace(text,'    <output id="point-lens-geometry"',details+'    <output id="point-lens-geometry"')

    text=replace(text,'<script src="timelike-view.js"></script>','<script src="orbit-map-view.js"></script><script src="timelike-view.js"></script>')
    text=replace(text,'<body>','<link rel="stylesheet" href="orbit-map-view.css"><body>')
    p.write_text(text,encoding='utf8')
    p=TARGET/'app/ui/timelike-view.js';text=p.read_text()
    text=replace(text,'function drawTimelike(r,index,w,h){','function drawTimelike(r,index,w,h){\n  updateOrbitMapControls(r);\n  if(byId("timelike-view").value==="maps"){drawOrbitMaps(r,index,w,h);return;}')
    p.write_text(text,encoding='utf8')
    p=TARGET/'app/ui/forces.js';text=p.read_text()
    text=replace(text,"  byId('timelike-controls').hidden=byId('timelike-readings').hidden=!r.timelike;",
      "  byId('timelike-controls').hidden=byId('timelike-readings').hidden=!r.timelike;\n  updateOrbitMapControls(r,true);")
    text=replace(text,'if(closest.pointLens){','if(closest.orbitMap){readOrbitMapProbe(closest.orbitMap);}else if(closest.pointLens){')
    text=replace(text,"byId('timelike-view').onchange=()=>{byId('probe').textContent='';draw();};",
      "byId('timelike-view').onchange=()=>{byId('probe').textContent='';draw();revealOrbitMap();};")
    p.write_text(text,encoding='utf8')
    files={p.relative_to(TARGET).as_posix():sha(p) for folder in ['app','data'] for p in (TARGET/folder).rglob('*') if p.is_file() and '__pycache__' not in p.parts}
    changed=sorted(n for n in prepared['files_sha256'] if files[n]!=prepared['files_sha256'][n])
    added=sorted(set(files)-set(prepared['files_sha256']))
    assert changed==['app/ui/forces.html','app/ui/forces.js','app/ui/timelike-view.js']
    assert added==['app/ui/orbit-map-view.css','app/ui/orbit-map-view.js']
    proof=dict(accepted=True,completed=True,installed=False,native_user_flow_accepted=False,files_sha256=files,
      changed_app_files=changed,added_app_files=added,backend_preparation_sha256=sha(SOURCE/'preparation.json'),
      preparation_script_sha256=sha(Path(__file__)),ui_contract_sha256=sha(ROOT/'C2-14-MAPAS-UI-20261126.md'),
      scope='Separate map visualization only; all measured backend/data files remain identical. Native owner journey pending.')
    (TARGET/'preparation.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps(dict(prepared=True,changed=changed,added=added,backend_unchanged=True,installed=False)))


if __name__=='__main__':main()
