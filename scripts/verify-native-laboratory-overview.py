"""Check the owner's solar view, a restored event queue, and automatic result visibility."""
import argparse
from importlib.machinery import SourceFileLoader
import json
from pathlib import Path
import subprocess
import traceback

from cef_page_v3 import Page
from laboratory_input import atlas_clock, visible_control

ROOT = Path(__file__).resolve().parents[1]
events = SourceFileLoader('native_events', str(ROOT/'scripts/verify-native-laboratory-events.py')).load_module()
read, sha, live = events.read, events.sha, events.live
SELECTION = ROOT/'evidence/laboratory-overview-selection-20261212a.json'
ARCHIVE = ROOT/'evidence/native-laboratory-events-20261212a.json'


def readable(page, selector):
    row = visible_control(page, selector)
    clip, box = row['clip'], row['box']
    assert row['point'] and clip['top'] <= box['top'] and clip['bottom'] >= box['bottom'], (selector, row)
    return row


def exercise(journey, scale, branch):
    page = journey.page
    journey.select('#ui-scale',scale)
    journey.tab('compare')
    if not page.evaluate("document.getElementById('simulation-branches').open"):
        journey.click('#simulation-branches summary')
    journey.select('#branch-first',branch)
    journey.click('#branch-load','!pending&&appState.physics.composition.events.length===2')
    assert journey.phase()==journey.owner
    before = live()['composition']['events']
    journey.capture('enquadramento-inicial-'+scale)
    journey.tab('observe')
    if not page.evaluate("document.getElementById('workspace-state-details').open"):
        journey.click('#workspace-state-details summary',"document.getElementById('workspace-state-details').open")
    journey.click('#lab-earth-moon')
    journey.capture('regiao-'+scale)
    journey.click('#lab-home',"""!pending&&document.getElementById('notice').textContent==='Sistema enquadrado.'""")
    journey.capture('sistema-'+scale)
    assert journey.phase()==journey.owner and live()['composition']['events']==before
    journey.check('regiao_e_retorno_ao_sistema_'+scale)
    journey.tab('build')
    journey.click('#workspace-events')
    journey.click('#composer-prepare',"!pending&&!document.getElementById('composer-fields').disabled")
    earth = next(b['id'] for b in journey.owner['bodies'] if b.get('reference_id')=='sol:naif:399')
    journey.add(earth,'mass_factor','0.9','Variação temporária')
    journey.schedule(10,3)
    journey.wait("document.activeElement.id==='event-feedback'")
    first = readable(page, '#event-list li:first-child')
    journey.capture('evento-novo-'+scale)
    journey.click('#event-list li:first-child button','!pending&&appState.physics.composition.events.length===2')
    assert live()['composition']['events']==before
    journey.click('#workspace-agenda',"document.activeElement.id==='event-feedback'")
    text_rows = page.evaluate("document.getElementById('event-list').innerText")
    assert '15 s' in text_rows and '25 s' in text_rows
    journey.capture('dois-eventos-'+scale)
    journey.check('agenda_automatica_cancelar_e_consultar_'+scale,first=first,rows=text_rows)
    journey.select('#rate','0.1')
    journey.click('#play','!pending&&!appState.physics.paused&&appState.physics.revision===2')
    journey.click('#play','!pending&&appState.physics.paused')
    journey.wait("document.getElementById('event-applied').children.length===2")
    journey.click('#workspace-agenda',"document.activeElement.id==='event-feedback'")
    visible = [readable(page,'#event-applied li:'+which+'-child') for which in ('first','last')]
    journey.capture('efeitos-'+scale)
    history = page.evaluate("document.getElementById('event-applied').innerText")
    assert '15 s' in history and 'Terra' in history and '25 s' in history and 'Lua' in history
    assert [e['experiment_group']['id'] for e in live()['interventions']]==[e['id'] for e in before]
    journey.check('dois_resultados_inteiros_'+scale,visible=visible,history=history)
    journey.load_saved()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--label',required=True)
    label = parser.parse_args().label
    assert label.isalnum()
    folder = ROOT/'output'/('native-laboratory-overview-'+label)
    out = ROOT/'evidence'/(folder.name+'.json')
    assert not out.exists()
    folder.mkdir()
    proof = dict(accepted=False,completed=False,entries=[],checks=[],captures=[],javascript_errors=[])
    try:
        selection, archive = read(SELECTION), read(ARCHIVE)
        assert selection['accepted'] and selection['candidate']=='0.34.1' and archive['accepted']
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
            assert session['localProductVersion']=='0.34.1' and Path(session['serverScript'])==product/'app/server.py'
            proof['entries'].append(dict(shortcut=shortcut,app=session['app']))
        assert len({s['app'] for s in proof['entries']})==1
        with Page() as page:
            page.on('pageerror',lambda e:proof['javascript_errors'].append(e))
            journey = events.EventJourney(page,session['app'],folder,proof)
            journey.wait("appState?.mode==='atlas'&&atlasState?.epoch&&!pending&&!atlasPending")
            proof['initial_zoom'] = page.evaluate("document.getElementById('ui-scale').value")
            proof['clock'] = atlas_clock()
            assert proof['clock']==archive['clock']
            journey.owner = archive['owner_phase_after']
            try:
                journey.click('#experiment',"!pending&&appState.mode==='experiment'")
                journey.load_saved()
                for scale in ('1','1.5'):
                    exercise(journey,scale,archive['scheduled_branch'])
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
        proof.update(accepted=True,completed=True,step='complete',protected_files=len(protected))
    except Exception:
        proof['exception'] = traceback.format_exc()
    out.write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps({k:proof.get(k) for k in ('accepted','failed_step','exception')},ensure_ascii=False))
    return 0 if proof['accepted'] else 1


if __name__=='__main__':
    raise SystemExit(main())
