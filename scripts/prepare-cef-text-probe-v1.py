"""Reduce Gaia text repaint to frozen original HTML/CSS without backend or engine code."""
from pathlib import Path
import hashlib
import json
import re

ROOT=Path(__file__).resolve().parents[1]
UI=ROOT/'output/original-flow-hotfix-product0.32.2/app/ui'
TARGET=ROOT/'output/cef-text-probe-source-v1'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    assert not TARGET.exists();TARGET.mkdir()
    source=UI/'index.html';html=source.read_text()
    html=re.sub(r'<script\b[^>]*>[\s\S]*?</script>','',html)
    paths=[source]
    def inline(match):
        path=UI/match[1];assert path.is_file();paths.append(path)
        return '<style>'+path.read_text()+'</style>'
    html=re.sub(r'<link rel="stylesheet" href="([^"]+)">',inline,html)
    html=html.replace('<title>Cosmos2 — Atlas</title>','<title>Diagnóstico isolado CEF127 — sem motor</title>')
    html=html.replace('ATLAS DO UNIVERSO','DIAGNÓSTICO CEF — SEM MOTOR')
    script='''
<script>
document.body.dataset.mode='atlas';
window.probe=function(scale,state,variant='original'){
 document.documentElement.style.setProperty('--ui-scale',scale);
 document.body.classList.toggle('large-ui',scale>1);
 const p=document.getElementById('gaia-layer-panel');p.open=true;
 const active=state!=='restored',visible=state==='visible'||state==='visible-again';
 document.getElementById('gaia-layer-badge').textContent=active?'· ativa · J2016.0':'· J2016.0';
 document.getElementById('gaia-layer-status').textContent=({visible:'100.000 posições Gaia confirmadas na cena · J2016.0 TCB.',hidden:'Camada Gaia oculta. O céu anterior será devolvido ao sair.','visible-again':'Camada Gaia visível.',restored:'Camada Gaia removida; as duas camadas anteriores do céu foram restauradas.'})[state];
 document.getElementById('gaia-layer-load').disabled=active;
 document.getElementById('gaia-layer-visible').disabled=!active;
 document.getElementById('gaia-layer-visible').checked=visible;
 document.getElementById('gaia-layer-restore').hidden=!active;
 let style=document.getElementById('probe-variant');
 if(!style){style=document.createElement('style');style.id='probe-variant';document.head.append(style);}
 style.textContent=({original:'',arial:'#gaia-layer-panel,#gaia-layer-panel *{font-family:Arial,sans-serif!important}',noShaping:'#gaia-layer-panel,#gaia-layer-panel *{font-kerning:none!important;font-variant-ligatures:none!important;text-rendering:geometricPrecision!important}',opaque:'body{background:#02090e!important}'})[variant];
 p.scrollIntoView({block:'start'});
 return {scale,state,variant,status:document.getElementById('gaia-layer-status').textContent};
};
probe(1.5,'visible');
</script>
'''
    assert '</body>' in html
    html=html.replace('</body>',script+'</body>')
    assert not re.search(r'src=".*\.js"|fetch\(|WebSocket\(',html)
    (TARGET/'probe.html').write_text(html,encoding='utf8')
    proof=dict(accepted=True,completed=True,source_sha256={p.relative_to(ROOT).as_posix():sha(p) for p in paths+[Path(__file__)]},
        generated_sha256=sha(TARGET/'probe.html'),scope='Isolated diagnostic document only: exact0322 HTML/CSS inlined, scripts removed, synchronous frozen layer-state rendering and optional font/opaque variants. No server, data, scientific state or product launcher connected; not native owner-flow acceptance.')
    (TARGET/'preparation.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps(dict(prepared=True,source_files=len(paths),product_modified=False)),flush=True)


if __name__=='__main__':main()
