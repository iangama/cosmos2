"""Continue the same Windows journey using the two already created return points."""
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
SELECTION = ROOT/'evidence/laboratory-empty-selection-20261212a.json'
ARCHIVE = ROOT/'evidence/native-laboratory-overview-20261212b.json'


class SearchInput(events.LaboratoryInput):
    def fill(self,selector,value):
        super().fill(selector,value)
        self.page.wait_for_function('document.querySelector('+json.dumps(selector)+').value==='+json.dumps(value),timeout=4500)


def search(journey, baseline):
    page, window = journey.page, journey.window
    scale='1.5'
    journey.select('#ui-scale',scale)
    journey.tab('compare')
    catalog = live()['branches']
    assert baseline['id'] in {r['id'] for r in catalog['branches']}
    if not page.evaluate("document.getElementById('simulation-branches').open"):
        journey.click('#simulation-branches summary')
    journey.fill('#branch-first-filter','nenhumresultadopossivel')
    journey.wait("document.getElementById('branch-load').disabled&&document.getElementById('branch-compare').disabled")
    assert 'Limpe' in page.evaluate("document.getElementById('branch-first-count').innerText")
    journey.capture('sem-ramos-'+scale)
    journey.fill('#branch-first-filter',baseline['id'][-6:])
    journey.select('#branch-first',baseline['id'])
    other = next(r for r in catalog['branches'] if r['id']!=baseline['id'] and r['system_id']==baseline['system_id'])
    journey.fill('#branch-second-filter',other['id'][-6:])
    journey.select('#branch-second',other['id'])
    assert page.evaluate("document.getElementById('branch-first').value")==baseline['id']
    journey.wait("!document.getElementById('branch-compare').disabled")
    journey.capture('busca-'+scale)
    token = page.evaluate("appState.physics.edit_token")
    journey.click('#branch-load','!pending&&appState.physics.edit_token!=='+json.dumps(token))
    assert journey.phase()==journey.owner and live()['branches']['active_id']==baseline['id']
    for name in ('first','second'):
        field='#branch-'+name+'-filter'
        journey.click(field)
        window.key(65,ctrl=True)
        window.key(8)
        journey.wait('document.querySelector('+json.dumps(field)+").value===''")
    journey.check('buscas_independentes_e_reabertura_'+scale,first=baseline['id'],second=other['id'])
    journey.load_saved()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--label',required=True)
    label = parser.parse_args().label
    assert label.isalnum()
    folder = ROOT/'output'/('native-laboratory-empty-'+label)
    out = ROOT/'evidence'/(folder.name+'.json')
    assert not out.exists()
    folder.mkdir()
    proof = dict(accepted=False,completed=False,entries=[],checks=[],captures=[],javascript_errors=[])
    try:
        selection, archive = read(SELECTION), read(ARCHIVE)
        assert selection['accepted'] and selection['candidate']=='0.35.0' and archive['accepted']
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
            assert session['localProductVersion']=='0.35.0' and Path(session['serverScript'])==product/'app/server.py'
            proof['entries'].append(dict(shortcut=shortcut,app=session['app']))
        assert len({s['app'] for s in proof['entries']})==1
        prior_file = ROOT/'evidence/native-laboratory-empty-20261212a.json'
        prior = read(prior_file)
        assert not prior['accepted'] and prior['failed_step']=='fill #branch-second-filter'
        assert prior['entries']==proof['entries'] and prior['owner_phase_after']==archive['owner_phase_after']
        assert not prior['javascript_errors'] and prior['clock']==archive['clock']
        assert all(sha(ROOT/n)==h for n,h in prior['sources_sha256'].items())
        assert all(sha(ROOT/row['path'])==row['sha256'] for row in prior['captures'])
        assert [r['name'] for r in prior['checks']] == [
            'cancelamento_e_massa_invalida_1','primeiro_corpo_repouso_1','segundo_corpo_e_restauracao_1',
            'buscas_independentes_e_reabertura_1','cancelamento_e_massa_invalida_1.5',
            'primeiro_corpo_repouso_1.5','segundo_corpo_e_restauracao_1.5','fase_original_restaurada_e_retorno_ao_Atlas']
        proof['sources_sha256'][prior_file.relative_to(ROOT).as_posix()]=sha(prior_file)
        proof['prior_checks']=prior['checks']
        with Page() as page:
            page.on('pageerror',lambda e:proof['javascript_errors'].append(e))
            journey = events.EventJourney(page,session['app'],folder,proof)
            journey.window = SearchInput(session['app'],page)
            proof['actions'] = journey.window.actions
            journey.wait("appState?.mode==='atlas'&&atlasState?.epoch&&!pending&&!atlasPending")
            proof['initial_zoom'] = page.evaluate("document.getElementById('ui-scale').value")
            proof['clock'] = atlas_clock()
            assert proof['clock']==archive['clock']
            journey.owner = archive['owner_phase_after']
            try:
                journey.click('#experiment',"!pending&&appState.mode==='experiment'")
                journey.load_saved()
                search(journey,prior['checks'][5]['baseline'])
            except Exception:
                proof['failure'] = traceback.format_exc()
                proof['failed_step'] = proof.get('step')
                journey.capture('interrupcao')
                raise
            finally:
                if page.evaluate("document.getElementById('empty-scene').open"):
                    journey.click('#empty-cancel')
                journey.return_to_owner()
                proof['owner_phase_after'] = journey.phase()
                journey.record()
        assert all(sha(product/n)==h for n,h in protected.items())
        assert not proof['javascript_errors']
        proof.update(accepted=True,completed=True,step='complete',protected_files=len(protected))
    except Exception:
        proof['exception'] = traceback.format_exc()
    out.write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps({k:proof.get(k) for k in ('accepted','failed_step','exception')},ensure_ascii=False))
    return 0 if proof['accepted'] else 1


if __name__=='__main__':
    raise SystemExit(main())
