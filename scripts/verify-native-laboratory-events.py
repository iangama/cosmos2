"""Use the Windows launcher and laboratory controls to schedule real interventions."""
import argparse
import json
import math
from pathlib import Path
from importlib.machinery import SourceFileLoader
import subprocess
import traceback
import urllib.request

from cef_page_v3 import Page
from laboratory_input import LaboratoryInput, atlas_clock


ROOT = Path(__file__).resolve().parents[1]
reference = SourceFileLoader('event_reference', str(ROOT/'scripts/verify-laboratory-reference-journey.py')).load_module()
read, sha = reference.read, reference.digest
SELECTION = ROOT/'evidence/laboratory-events-selection-20261212a.json'
OWNER = ROOT/'evidence/native-creative-laboratory-20261212b.json'


def live():
    with urllib.request.urlopen('http://127.0.0.1:4700/api/state', timeout=15) as response:
        return json.load(response)['physics']


class EventJourney(reference.Journey):
    def __init__(self, page, pid, folder, proof):
        self.page, self.folder, self.proof = page, folder, proof
        self.window = LaboratoryInput(pid, page)
        self.owner = None
        self.proof['actions'] = self.window.actions
        self.out = ROOT/'evidence'/(folder.name+'.json')

    def record(self):
        self.out.write_text(json.dumps(self.proof, ensure_ascii=False, indent=2)+'\n', encoding='utf8')

    def click(self, selector, result=None):
        self.proof['step'] = selector
        self.record()
        super().click(selector, result)

    def fill(self, selector, value):
        self.proof['step'] = 'fill '+selector
        self.record()
        self.wait("!pending&&!document.querySelector("+json.dumps(selector)+").matches(':disabled')")
        self.window.focus()
        self.window.fill(selector, str(value))
        assert self.page.evaluate('document.querySelector('+json.dumps(selector)+').value') == str(value)

    def check(self, name, **data):
        super().check(name, **data)
        self.record()

    def load_saved(self):
        self.tab('build')
        token = self.page.evaluate('appState.physics.edit_token')
        self.click('#load','!pending&&appState.physics.edit_token!=='+json.dumps(token))
        assert self.phase() == self.owner and not live()['composition']['events']

    def return_to_owner(self):
        self.wait('!pending')
        if self.page.evaluate("appState.mode==='experiment'"):
            if not self.phase()['paused']:
                self.click('#play', '!pending&&appState.physics.paused')
            if self.phase() != self.owner or live()['composition']['events']:
                self.load_saved()
            if self.page.evaluate("document.getElementById('composer-list').children.length"):
                self.tab('build')
                self.click('#composer-clear')
        self.restore()
        self.wait("!atlasPending&&atlasState?.epoch?.utc==="+json.dumps(self.proof['clock']['utc']))
        assert atlas_clock() == self.proof['clock'] and not live()['composition']['events']
        assert self.phase() == self.owner
        self.capture('retorno-ao-atlas')

    def add(self, body, kind, value, label):
        self.select('#composer-body',body)
        self.select('#composer-kind',kind)
        self.fill('#composer-factor' if kind=='mass_factor' else '#composer-dvx',value)
        self.click('#composer-add',"document.getElementById('composer-list').children.length===1")
        self.fill('#composer-label',label)

    def schedule(self, seconds, count):
        self.fill('#event-time',seconds)
        self.click('#event-schedule-button',f"""!pending&&appState.physics.composition.events.length==={count}
                   &&document.getElementById('event-list').children.length==={count}
                   &&!document.getElementById('composer-list').children.length""")
        assert self.phase() == self.owner

    def save_baseline(self):
        self.tab('compare')
        self.fill('#workspace-baseline-name','Antes dos eventos')
        count = len(live()['branches']['branches'])
        self.click('#workspace-save-baseline',f"""!pending&&appState.physics.branches.branches.length==={count+1}
            &&!document.getElementById('workspace-restore-baseline').disabled""")
        self.proof['baseline'] = self.page.evaluate("JSON.parse(sessionStorage.getItem('cosmos2-creative-baseline'))")
        assert self.proof['baseline']['system_id']==self.owner['system_id']

    def exercise(self, scale):
        tag = '100' if scale=='1' else '150'
        self.select('#ui-scale',scale)
        self.tab('build')
        self.click('#workspace-events',"document.getElementById('composer-panel').open")
        self.click('#composer-prepare',"!pending&&!document.getElementById('composer-fields').disabled")
        ids = {body['reference_id']:body['id'] for body in self.owner['bodies']}
        earth, moon = ids['sol:naif:399'], ids['sol:naif:301']
        self.add(earth,'mass_factor','0.5','Teste de cancelamento')
        self.fill('#event-time','0')
        self.click('#event-schedule-button',"!document.getElementById('event-error').hidden")
        assert 'posterior' in self.page.evaluate("document.getElementById('event-error').innerText")
        assert not live()['composition']['events'] and self.phase()==self.owner
        self.capture('tempo-invalido-'+tag)
        self.schedule(30,1)
        self.click('#event-list button',"!pending&&!appState.physics.composition.events.length&&!document.getElementById('event-list').children.length")
        assert self.phase()==self.owner and not live()['composition']['events']
        self.check('recusa_de_instante_passado_e_cancelamento_'+tag)
        self.add(moon,'velocity_delta','10','Impulso na Lua')
        self.schedule(25,1)
        self.add(earth,'mass_factor','0.5','Massa da Terra')
        self.schedule(15,2)
        events = live()['composition']['events']
        self.window.click('#event-list li:first-child')
        self.capture('agenda-'+tag)
        rows = self.page.evaluate("[...document.querySelectorAll('#event-list li')].map(e=>e.innerText)")
        assert '15 s' in rows[0] and 'Terra' in rows[0] and '25 s' in rows[1] and 'Lua' in rows[1], rows
        assert [event['label'] for event in events]==['Massa da Terra','Impulso na Lua']
        self.check('agenda_ordenada_antes_de_iniciar_'+tag,rows=rows,events=events)
        if scale=='1':
            self.tab('compare')
            if not self.page.evaluate("document.getElementById('simulation-branches').open"):
                self.click('#simulation-branches summary')
            self.fill('#branch-name','Terra e Lua · eventos em 15 e 25 s')
            count = len(live()['branches']['branches'])
            self.click('#branch-create',f'!pending&&appState.physics.branches.branches.length==={count+1}')
            self.proof['scheduled_branch'] = live()['branches']['active_id']
            self.tab('build')
        self.select('#rate','0.1')
        self.click('#play','!pending&&!appState.physics.paused&&appState.physics.revision===2')
        self.click('#play','!pending&&appState.physics.paused')
        self.wait("document.getElementById('event-applied').children.length===2")
        current = live()
        assert not current['composition']['events'] and len(current['interventions'])==2
        first,second = current['interventions']
        units = current['physical_scale']
        assert first['body']==earth and second['body']==moon
        assert math.isclose(first['new']['mass'],first['old']['mass']*.5,rel_tol=1e-14)
        dv = (second['new']['velocity'][0]-second['old']['velocity'][0])*units['velocity_unit_m_s']
        assert math.isclose(dv,10.,abs_tol=1e-8)
        for change,planned,seconds in zip((first,second),events,(15,25),strict=True):
            assert change['time']==planned['time']==seconds/units['time_unit_s']
            assert change['experiment_group']['id']==planned['id'] and change['experiment_group']['scheduled']
        self.window.click('#event-applied li:last-child')
        self.capture('aplicados-'+tag)
        history = self.page.evaluate("document.getElementById('event-applied').innerText")
        assert '15 s' in history and '25 s' in history and 'Massa da Terra' in history and 'Impulso na Lua' in history
        self.check('instantes_e_alteracoes_confirmados_'+tag,delta_v_m_s=dv,history=history,revision=current['revision'])
        self.tab('compare')
        if scale=='1':
            self.select('#branch-first',self.proof['scheduled_branch'])
            self.click('#branch-load','!pending&&appState.physics.composition.events.length===2')
            assert live()['composition']['events']==events and self.phase()==self.owner
            self.check('restauracao_dos_dois_eventos_pendentes')
        self.click('#workspace-restore-baseline',"""!pending&&appState.physics.time===0&&appState.physics.revision===0
                   &&!appState.physics.composition.events.length&&!document.getElementById('workspace-restore-baseline').disabled""")
        assert self.phase()==self.owner and not live()['composition']['events']
        self.check('retorno_ao_ponto_de_partida_'+tag)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--label', required=True)
    args = parser.parse_args()
    assert args.label.isalnum()
    folder = ROOT/'output'/('native-laboratory-events-'+args.label)
    out = ROOT/'evidence'/(folder.name+'.json')
    assert not out.exists()
    folder.mkdir()
    proof = dict(accepted=False,completed=False,checks=[],entries=[],captures=[],javascript_errors=[])
    try:
        selection = read(SELECTION)
        product = ROOT/read(ROOT/'config/local-working-product.json')['product']
        assert selection['accepted'] and selection['candidate']=='0.34.0'
        assert sha(product/'build-manifest.json')==selection['manifest_sha256']
        saved = product/'gravity-sessions/latest.json'
        owner = read(OWNER)['owner_phase_after']
        assert read(saved)['system_id']==owner['system_id']
        paths = [saved,saved.parent/read(saved)['binary'],product/'build-manifest.json',ROOT/'config/local-working-product.json']
        proof['protected_sha256'] = {p.relative_to(ROOT).as_posix():sha(p) for p in paths}
        proof['sources_sha256'] = {p.relative_to(ROOT).as_posix():sha(p) for p in
                                   (SELECTION,OWNER,Path(__file__),ROOT/'scripts/laboratory_input.py')}
        for name,h in selection['entries'].items():
            assert sha(ROOT/name)==h
            subprocess.run(['cmd.exe','/d','/c',name],cwd=ROOT,check=True,timeout=300,stdin=subprocess.DEVNULL)
            session = read(ROOT/'output/session.json')
            assert session['localProductVersion']=='0.34.0' and Path(session['serverScript'])==product/'app/server.py'
            proof['entries'].append(dict(shortcut=name,app=session['app'],sha256=h))
        assert len({item['app'] for item in proof['entries']})==1
        with Page() as page:
            page.on('pageerror',lambda error:proof['javascript_errors'].append(error))
            journey = EventJourney(page,session['app'],folder,proof)
            journey.wait("appState?.mode==='atlas'&&!pending&&atlasState?.epoch&&!atlasPending")
            proof['initial_zoom'] = page.evaluate("document.getElementById('ui-scale').value")
            proof['clock'] = atlas_clock()
            assert proof['clock']==read(OWNER)['initial_clock']
            journey.owner = owner
            try:
                journey.click('#experiment',"!pending&&appState.mode==='experiment'")
                journey.load_saved()
                journey.save_baseline()
                for scale in ('1','1.5'):
                    journey.exercise(scale)
                proof['clock_before_return'] = atlas_clock()
                assert proof['clock_before_return']==proof['clock']
            except Exception:
                proof['failed_step'] = proof.get('step')
                proof['failure'] = traceback.format_exc()
                proof['ui'] = page.evaluate("""({notice:document.getElementById('notice').innerText,
                    error:document.getElementById('workspace-error').innerText,events:document.getElementById('event-feedback').innerText})""")
                journey.capture('interrupcao')
                raise
            finally:
                journey.return_to_owner()
                proof['owner_phase_after'] = journey.phase()
                journey.record()
        assert all(sha(ROOT/p)==h for p,h in proof['protected_sha256'].items())
        assert not proof['javascript_errors']
        proof.update(accepted=True,completed=True,step='complete')
    except Exception:
        proof['exception'] = traceback.format_exc()
    out.write_text(json.dumps(proof, ensure_ascii=False, indent=2)+'\n', encoding='utf8')
    print(json.dumps({k:proof.get(k) for k in ('accepted','failed_step','exception')},ensure_ascii=False))
    return 0 if proof['accepted'] else 1


if __name__=='__main__':
    raise SystemExit(main())
