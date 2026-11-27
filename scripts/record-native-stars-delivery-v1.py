"""Record reviewed native Gaia consultation; retain the original refused whole journey unchanged."""
from pathlib import Path
import hashlib
import json

ROOT=Path(__file__).resolve().parents[1]
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    out=ROOT/'evidence/c204-stars-delivery-20261127a.json';assert not out.exists()
    native_path=ROOT/'evidence/native-working-stars-20261127b.json';native=json.loads(native_path.read_text())
    prior_path=ROOT/'evidence/native-working-stars-20261127a.json';prior=json.loads(prior_path.read_text())
    entry_path=ROOT/'evidence/working-stars-entry-20261127b.json';entry=json.loads(entry_path.read_text())
    assert native['accepted'] and native['completed'] and not native['visual_accepted']
    assert entry['accepted'] and entry['session']==native['session']
    assert not prior['accepted'] and not prior['completed'] and len(prior['checks'])==5
    assert native['inherited_100_percent_checks']==prior['checks'] and len(native['checks'])==8
    assert native['inherited_100_percent_receipt_sha256']==sha(prior_path)
    assert all(sha(ROOT/n)==s for n,s in (native['source_sha256']|native['protected_sha256']).items())
    product=ROOT/'output/original-flow-hotfix-product0.31.1';manifest_path=product/'build-manifest.json'
    manifest=json.loads(manifest_path.read_text());assert manifest['candidate']=='0.31.1'
    assert manifest['scientific_python_unchanged']==146 and manifest['python_modules_unchanged']==149
    assert all(sha(product/n)==s for n,s in manifest['files_sha256'].items())
    choice=json.loads((ROOT/'config/local-working-product.json').read_text());assert choice['candidate']=='0.31.1'
    assert json.loads((ROOT/'output/session.json').read_text())==native['session']
    assert native['owner_phase_before']==native['owner_phase_after']
    reviewed=[
        ('output/native-working-stars-20261127a/1-source-ficha.png','100%:ID inteiro, medidas/unidades/época/limites legíveis; lista e ficha com rolagem própria.'),
        ('output/native-working-stars-20261127a/1-missing-package-error.png','100%:erro explica ausência; controle de nova tentativa visível; lista desabilitada e última ficha conservada.'),
        ('output/native-working-stars-20261127b/1-return-data-context.png','Retorno100%:pacote decaimentos renderiza cobertura textual/contagens, filtro/aba/rolagem conservados.'),
        ('output/native-working-stars-20261127b/1-5-source-ficha.png','150%:ID sem corte, botões/lista/paginação acessíveis e ficha legível sem rolagem horizontal.'),
        ('output/native-working-stars-20261127b/1-5-source-details.png','150%:qualidade/IDs/época e expansão de correlações legíveis, painel continua rolável.'),
        ('output/native-working-stars-20261127b/1-5-empty-query.png','150%:busca sem resultados informa conferir código ou limpar; contador/paginação coerentes; ficha selecionada conservada.'),
        ('output/native-working-stars-20261127b/1-5-missing-package-error.png','150%:erro e ação de recuperação cabem no painel; controles indisponíveis indicados.'),
        ('output/native-working-stars-20261127b/1-5-return-data-context.png','Retorno150%:cobertura decaimentos correta, aba/filtro/pacote/rolagem preservados e retorno ao universo disponível.'),
        ('output/native-working-stars-20261127b/1-5-owner-atlas-restored.png','Atlas restaurado em100%; nome do arquivo herda prefixo150 da iteração. Interface/seleção de referência preservadas.')]
    captures={row['path']:row for row in prior['captures']+native['captures']}
    visual=[]
    for name,note in reviewed:
        assert name in captures and sha(ROOT/name)==captures[name]['sha256']
        assert captures[name]['size']==[1440,900]
        visual.append(dict(path=name,sha256=sha(ROOT/name),review=note))
    sources={p.relative_to(ROOT).as_posix():sha(p) for p in [Path(__file__),native_path,prior_path,entry_path,manifest_path,
        ROOT/'evidence/c204-stars-audit-20261127a.json',ROOT/'evidence/c204-stars-content-ui-20261127a.json']}
    result=dict(accepted=True,completed=True,visual_accepted=True,candidate='0.31.1',rows=100000,
        native_checks_new=8,native_checks_inherited_same_gaia_bytes=5,visual_reviews=visual,source_sha256=sources,
        owner_phase=native['owner_phase_after'],session=native['session'],scientific_python_unchanged=146,
        publication=False,full_c204_accepted=False,
        scope='Local original cmd→Dados e fontes→GaiaDR3 data consultation accepted100/150%. Five completed100% groups retained only for byte-identical Gaia code/data; entire old journey remains refused. New corrected return100/150% and remaining150% journey accepted. No3D stellar travel/propagation, renderer benchmark, completeC2-04 or integratedC2-16/17 acceptance.')
    out.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps({k:v for k,v in result.items() if k not in ['source_sha256','visual_reviews','owner_phase','session']},ensure_ascii=False))


if __name__=='__main__':main()
