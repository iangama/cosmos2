"""Independently audit original PNG text using Windows OCR, capture hashes and pixels."""
from pathlib import Path
import hashlib
import json
import subprocess
import unicodedata

from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'evidence/native-text-review-audit-20261203a.json'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()


def normalized(value):
    return ''.join(c for c in unicodedata.normalize('NFKD',value).casefold() if c.isalnum())


def main():
    assert not OUT.exists()
    cases=[
        ('output/native-stars-local-scale-20261203b/1-5-restored-native-before.png','evidence/native-stars-local-scale-20261203b.json','a','Camada Gaia removida'),
        ('output/native-stars-software-20261203a/1-5-visible-again-cef.png','evidence/native-stars-software-20261203a.json','b','Camada Gaia visível'),
        ('output/cef-text-ordinary-mouse-20261203g/restored.png','evidence/cef-text-ordinary-mouse-20261203g.json','c','Camada Gaia removida'),
        ('output/cef-text-ordinary-mouse-20261203a/restored.png','evidence/cef-text-ordinary-mouse-20261203a.json','d','Camada Gaia removida'),
        ('output/native-stars-layer-paint-20261128c/1-5-restored-after-2s.png','evidence/native-stars-layer-paint-20261128c.json','e','Camada Gaia removida'),
        ('output/native-stars-layer-paint-20261128c/1-5-visible-again-after-2s.png','evidence/native-stars-layer-paint-20261128c.json','f','Camada Gaia visível')]
    protected={n:sha(ROOT/n) for n in ['config/local-working-product.json','output/session.json','output/original-flow-hotfix-product0.31.1/gravity-sessions/latest.json','output/original-flow-hotfix-product0.31.1/navigation/favorites.json']}
    proof=dict(accepted=False,completed=False,cases=[],protected_sha256=protected,
        scope='Read original unedited PNG files, verify hashes against capture receipts, run independent Windows.Media.Ocr and compare raw pixels. Audits specific prior claims of missing text; no product/code/renderer change, no new owner journey or scientific acceptance.')
    for source_name,receipt_name,label,message in cases:
        source=ROOT/source_name;receipt=ROOT/receipt_name;original=json.loads(receipt.read_text())
        row=next(c for c in original['captures'] if Path(c['path']).name==source.name)
        assert sha(source)==row['sha256'],'Original capture changed: '+source_name
        ocr_path=ROOT/f'evidence/screenshot-ocr-20261203{label}.json'
        if not ocr_path.exists():
            result=subprocess.run(['powershell.exe','-MTA','-NoProfile','-File',str(ROOT/'scripts/read-native-screenshot-text-v3.ps1'),
                '-ImagePath',str(source),'-OutputPath',str(ocr_path)],cwd=ROOT,capture_output=True,text=True,encoding='utf8',timeout=45)
            assert result.returncode==0,result.stdout+result.stderr
        ocr=json.loads(ocr_path.read_text(encoding='utf8'));assert ocr['SHA256']==sha(source)
        expected=['Estrelas Gaia DR3',message,'Exibir posições Gaia','Capturar imagem']
        missing=[s for s in expected if normalized(s) not in normalized(ocr['Text'])]
        proof['cases'].append(dict(image=source_name,sha256=sha(source),original_receipt=receipt_name,
            ocr_receipt=ocr_path.relative_to(ROOT).as_posix(),ocr_sha256=sha(ocr_path),expected=expected,unconfirmed=missing,text_complete=not missing))
        print(json.dumps(dict(image=source_name,text_complete=not missing,unconfirmed=missing),ensure_ascii=False),flush=True)
    folder=ROOT/'output/cef-text-ordinary-mouse-20261203g'
    with Image.open(folder/'hidden.png') as a,Image.open(folder/'restored.png') as b:
        box=(93,223,248,247)
        pixels_a=list(a.convert('RGB').crop(box).get_flattened_data());pixels_b=list(b.convert('RGB').crop(box).get_flattened_data())
        proof['summary_name_pixels']=dict(box=box,hidden_image_sha256=sha(folder/'hidden.png'),restored_image_sha256=sha(folder/'restored.png'),
            identical=pixels_a==pixels_b,bright_pixels=sum(max(p)>110 for p in pixels_b))
        assert pixels_a==pixels_b and proof['summary_name_pixels']['bright_pixels']>700
    assert all(sha(ROOT/n)==s for n,s in protected.items())
    proof.update(completed=True,accepted=all(c['text_complete'] for c in proof['cases']),
        source_sha256={p.relative_to(ROOT).as_posix():sha(p) for p in [Path(__file__),ROOT/'scripts/read-native-screenshot-text-v3.ps1']},
        finding='Original PNG text presence is independently measurable; prior visual interpretations must yield to these specific OCR/hash/pixel results. Matching summary-name pixels cannot establish disappearance in restored frame. Broader visual/functional acceptance still requires the original product journey.')
    OUT.write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps(dict(accepted=proof['accepted'],completed=True,cases=len(proof['cases']),summary_pixels_identical=proof['summary_name_pixels']['identical'])),flush=True)
    return 0 if proof['accepted'] else 1


if __name__=='__main__':raise SystemExit(main())
