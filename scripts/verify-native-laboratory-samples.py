"""Check archives and mass provenance through the existing shortcuts."""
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
SELECTION = ROOT/'evidence/laboratory-samples-selection-20261212a.json'
ARCHIVE = ROOT/'evidence/native-laboratory-studies-20261212a.json'


class StudyInput(events.LaboratoryInput):
    def fill(self,selector,value):
        super().fill(selector,value)
        self.page.wait_for_function('document.querySelector('+json.dumps(selector)+').value==='+json.dumps(value),timeout=5000)


def exercise(journey, scale, older):
    page=journey.page
    journey.select('#ui-scale',scale)
    journey.tab('build')
    journey.click('#workspace-studies',"!$('study-panel').hidden&&!$('study-controls').disabled")
    journey.click('#study-reset')
    journey.click('#study-library summary',"$('study-library').open")
    journey.select('#study-versions',older)
    journey.click('#study-open',"""!$('study-controls').disabled&&$('study-result-title').textContent.includes('Reaberta')
        &&$('study-param-radius_au').value==='2'""")
    assert page.evaluate("$('study-provenance').hidden")
    changes=page.evaluate("$('study-changes').innerText")
    assert '1 → 1,0000000003' in changes and '1 → 2' in changes
    journey.capture('precisao-'+scale)
    journey.check('arquivo_antigo_sem_origem_inventada_'+scale,changes=changes)
    journey.click('#study-edit')
    sun=next(b for b in journey.owner['bodies'] if b['name']=='Sol')
    if scale=='1':
        journey.click('#study-source summary',"$('study-source').open")
        journey.select('#study-body',sun['id'])
        journey.click('#study-read',"!$('study-controls').disabled&&$('study-sample').textContent.includes('Sol')")
        journey.click('#study-calculate',"!$('study-result').hidden&&!$('study-controls').disabled")
        journey.fill('#study-name','Sol de 1995 a 2 au')
        journey.click('#study-save',"$('study-storage-status').textContent.includes('guardada')&&!$('study-save').disabled")
        journey.proof['saved']=page.evaluate("$('study-versions').value")
        assert journey.proof['saved']!=older
        journey.click('#study-edit')
    journey.click('#study-library summary',"$('study-library').open")
    journey.select('#study-versions',journey.proof['saved'])
    journey.click('#study-open',"!$('study-controls').disabled&&!$('study-provenance').hidden")
    journey.click('#study-provenance summary',"$('study-provenance').open")
    text=page.evaluate("$('study-origin').innerText")
    assert '1995-01-01' in text and 'GM solar nominal' in text and sun['id'] in text and journey.owner['system_id'] in text
    journey.capture('procedencia-'+scale)
    journey.check('origem_da_massa_reaberta_'+scale,reading=text)
    journey.click('#study-edit')
    journey.fill('#study-param-mass_solar','1.1')
    journey.click('#study-calculate',"!$('study-result').hidden&&!$('study-controls').disabled")
    assert page.evaluate("$('study-provenance').hidden&&$('study-changes').innerText.includes('1 → 1,1')")
    journey.capture('manual-'+scale)
    journey.click('#study-reset',"$('study-param-radius_au').value==='1'")
    journey.click('#study-close',"$('study-panel').hidden")
    assert journey.phase()==journey.owner
    journey.check('edicao_manual_desvincula_amostra_'+scale)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--label',required=True)
    label = parser.parse_args().label
    assert label.isalnum()
    folder = ROOT/'output'/('native-laboratory-samples-'+label)
    out = ROOT/'evidence'/(folder.name+'.json')
    assert not out.exists()
    folder.mkdir()
    proof = dict(accepted=False,completed=False,entries=[],checks=[],captures=[],javascript_errors=[])
    try:
        selection, archive = read(SELECTION), read(ARCHIVE)
        assert selection['accepted'] and selection['candidate']=='0.36.1' and archive['accepted']
        product = ROOT/read(ROOT/'config/local-working-product.json')['product']
        assert sha(product/'build-manifest.json')==selection['manifest_sha256']
        proof['sources_sha256'] = {p.relative_to(ROOT).as_posix():sha(p) for p in
            (SELECTION,ARCHIVE,Path(__file__),ROOT/'scripts/laboratory_input.py',Path(events.__file__))}
        protected = {n:h for n,h in selection['copied'].items() if n.startswith(('gravity-sessions/','user/force-studies/'))}
        assert all(sha(product/n)==h for n,h in protected.items())
        for shortcut, value in selection['entries'].items():
            assert sha(ROOT/shortcut)==value
            subprocess.run(['cmd.exe','/d','/c',shortcut],cwd=ROOT,stdin=subprocess.DEVNULL,check=True,timeout=300)
            session = read(ROOT/'output/session.json')
            assert session['localProductVersion']=='0.36.1' and Path(session['serverScript'])==product/'app/server.py'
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
                    exercise(journey,scale,archive['saved'])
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
