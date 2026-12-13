"""Test the five independent examples through ordinary native input and the existing shortcuts."""
import argparse
from importlib.machinery import SourceFileLoader
import json
from pathlib import Path
import subprocess
import traceback

from cef_page_v3 import Page
from laboratory_input import atlas_clock

ROOT = Path(__file__).resolve().parents[1]
events = SourceFileLoader('native_events', str(ROOT/'scripts/verify-native-laboratory-events.py')).load_module()
read, sha, live = events.read, events.sha, events.live
SELECTION = ROOT/'evidence/laboratory-studies-selection-20261212b.json'
ARCHIVE = ROOT/'evidence/native-laboratory-empty-20261212c.json'


class StudyInput(events.LaboratoryInput):
    def fill(self,selector,value):
        super().fill(selector,value)
        self.page.wait_for_function('document.querySelector('+json.dumps(selector)+').value==='+json.dumps(value),timeout=5000)


def exercise(journey, scale):
    page = journey.page
    journey.select('#ui-scale',scale)
    journey.tab('build')
    journey.click('#workspace-studies',"!$('study-panel').hidden&&!$('study-controls').disabled")
    if page.evaluate("$('study-model').value!=='gravity'"):
        journey.select('#study-model','gravity')
    journey.click('#study-reset')
    journey.capture('modelos-'+scale)
    earth,sun=[next(b for b in journey.owner['bodies'] if b['name']==n) for n in ['Terra','Sol']]
    journey.click('#study-source summary', "$('study-source').open")
    journey.select('#study-body',earth['id'])
    journey.click('#study-read',"!$('study-controls').disabled&&$('study-sample').textContent.includes('fora da faixa')")
    journey.capture('fora-da-faixa-'+scale)
    journey.select('#study-body',sun['id'])
    journey.click('#study-read',"!$('study-controls').disabled&&$('study-sample').textContent.includes('Sol')")
    assert abs(page.evaluate("$('study-param-mass_solar').valueAsNumber")-sun['mass'])<1e-14
    journey.fill('#study-param-radius_au','0')
    journey.click('#study-calculate',"$('study-status').textContent.includes('fora da faixa')&&$('study-result').hidden")
    journey.fill('#study-param-radius_au','2')
    journey.click('#study-calculate',"!$('study-result').hidden&&!$('study-controls').disabled")
    assert '1 → 2' in page.evaluate("$('study-changes').innerText")
    actual = page.evaluate("$('study-measures').innerText")
    assert 'Aceleração aplicada' in actual and '→' in actual
    journey.capture('orbita-'+scale)
    journey.click('#study-visible', "$('study-plot').hidden")
    assert page.evaluate("$('study-measures').innerText")==actual
    journey.click('#study-visible', "!$('study-plot').hidden")
    journey.click('#study-play',"+$('study-time').value>0&&+$('study-time').value<240")
    journey.click('#study-play', "$('study-play').textContent.includes('Reproduzir')")
    assert 0 < page.evaluate("+$('study-time').value") < 240
    journey.capture('tempo-'+scale)
    assert journey.phase()==journey.owner
    journey.check('copia_solar_fora_da_faixa_correcao_reproducao_e_visibilidade_'+scale,measurements=actual)
    if scale=='1':
        journey.fill('#study-name','Orbita a 2 au')
        journey.click('#study-save',"$('study-storage-status').textContent.includes('guardada')&&!$('study-save').disabled")
        journey.proof['saved']=page.evaluate("$('study-versions').value")
        journey.capture('guardada-'+scale)
        journey.check('copia_guardada_sem_substituir_exemplo')
    for key,effect in [('electromagnetic','magnetic_deflection'),('strong','dt_fusion'),
                       ('weak','electron_capture'),('stellar','pp_fusion')]:
        journey.click('#study-edit')
        journey.select('#study-model',key)
        if key=='weak':
            journey.select('#study-param-species','be7')
        if key=='electromagnetic':
            journey.fill('#study-param-E_Vm','0.5')
        selector='#study-effect-'+effect
        journey.click(selector,'!document.querySelector('+json.dumps(selector)+').checked')
        journey.click('#study-calculate',"!$('study-controls').disabled&&!$('study-result').hidden&&$('study-changes').textContent.includes('Desligado')")
        fields=page.evaluate("({title:$('study-result-title').innerText,changes:$('study-changes').innerText,values:$('study-measures').innerText})")
        assert '→' in fields['values'] and journey.phase()==journey.owner
        journey.capture(key+'-'+scale)
        journey.check('copia_'+key+'_'+scale,**fields)
    journey.click('#study-edit')
    journey.click('#study-library summary', "$('study-library').open")
    journey.select('#study-versions',journey.proof['saved'])
    journey.click('#study-open', "!$('study-controls').disabled&&$('study-result-title').textContent.includes('Reaberta')")
    assert page.evaluate("$('study-model').value==='gravity'&&$('study-param-radius_au').value==='2'")
    assert page.evaluate("$('study-measures').innerText")==actual
    journey.capture('reaberta-'+scale)
    journey.click('#study-edit')
    journey.click('#study-reset', "$('study-param-radius_au').value==='1'&&$('study-result').hidden")
    journey.click('#study-close', "$('study-panel').hidden")
    assert journey.phase()==journey.owner and not live()['composition']['events']
    journey.check('reabertura_recalculo_restauracao_e_fechamento_'+scale)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--label',required=True)
    label = parser.parse_args().label
    assert label.isalnum()
    folder = ROOT/'output'/('native-laboratory-studies-'+label)
    out = ROOT/'evidence'/(folder.name+'.json')
    assert not out.exists()
    folder.mkdir()
    proof = dict(accepted=False,completed=False,entries=[],checks=[],captures=[],javascript_errors=[])
    try:
        selection, archive = read(SELECTION), read(ARCHIVE)
        assert selection['accepted'] and selection['candidate']=='0.36.0' and archive['accepted']
        product = ROOT/read(ROOT/'config/local-working-product.json')['product']
        assert sha(product/'build-manifest.json')==selection['manifest_sha256']
        proof['sources_sha256'] = {p.relative_to(ROOT).as_posix():sha(p) for p in
            (SELECTION,ARCHIVE,Path(__file__),ROOT/'scripts/laboratory_input.py',Path(events.__file__))}
        protected = {n:h for n,h in selection['copied'].items() if n.startswith('gravity-sessions/')}
        assert all(sha(product/n)==h for n,h in protected.items())
        for shortcut, value in selection['entries'].items():
            assert sha(ROOT/shortcut)==value
            subprocess.run(['cmd.exe','/d','/c',shortcut],cwd=ROOT,stdin=subprocess.DEVNULL,check=True,timeout=300)
            session = read(ROOT/'output/session.json')
            assert session['localProductVersion']=='0.36.0' and Path(session['serverScript'])==product/'app/server.py'
            proof['entries'].append(dict(shortcut=shortcut,app=session['app']))
        assert len({s['app'] for s in proof['entries']})==1
        with Page() as page:
            page.on('pageerror',lambda e:proof['javascript_errors'].append(e))
            journey = events.EventJourney(page,session['app'],folder,proof)
            journey.window = StudyInput(session['app'],page)
            proof['actions'] = journey.window.actions
            journey.wait("appState?.mode==='atlas'&&atlasState?.epoch&&!pending&&!atlasPending")
            proof['initial_zoom'] = page.evaluate("document.getElementById('ui-scale').value")
            proof['clock'] = atlas_clock()
            assert proof['clock']==archive['clock']
            journey.owner = archive['owner_phase_after']
            try:
                journey.click('#experiment',"!pending&&appState.mode==='experiment'")
                journey.load_saved()
                for scale in ('1','1.5'):
                    exercise(journey,scale)
            except Exception:
                proof['failure'] = traceback.format_exc()
                proof['failed_step'] = proof.get('step')
                journey.capture('interrupcao')
                raise
            finally:
                journey.return_to_owner()
                proof['owner_phase_after'] = journey.phase()
                journey.record()
        assert all(sha(product/n)==h for n,h in protected.items())
        assert not proof['javascript_errors']
        saved=product/'user/force-studies'/proof['saved']
        proof['study_files']={p.relative_to(product).as_posix():sha(p) for p in saved.iterdir()}
        assert len(proof['study_files'])==2
        proof.update(accepted=True,completed=True,step='complete',protected_files=len(protected))
    except Exception:
        proof['exception'] = traceback.format_exc()
    out.write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps({k:proof.get(k) for k in ('accepted','failed_step','exception')},ensure_ascii=False))
    return 0 if proof['accepted'] else 1


if __name__=='__main__':
    raise SystemExit(main())
