"""Check the native laboratory instruments by way of the owner's launcher and controls."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import time
import traceback

from cef_page_v3 import Page
from ordinary_option_input_v4 import OptionInput


ROOT = Path(__file__).resolve().parents[1]
PHASE_KEYS = ('system_id', 'revision', 'time', 'paused', 'bodies', 'atlas_initial', 'interventions')


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


class Journey:
    def __init__(self, page, pid, folder, proof):
        self.page = page
        self.window = OptionInput(pid, page)
        self.folder = folder
        self.proof = proof
        self.owner = None

    def wait(self, expression, timeout=60000):
        self.page.wait_for_function(expression, timeout=timeout)

    def click(self, selector, result=None):
        self.proof['step'] = selector
        element = 'document.querySelector(' + json.dumps(selector) + ')'
        self.wait(element + "?.getBoundingClientRect().width>0&&!" + element + ".matches(':disabled')")
        self.window.focus()
        self.window.click(selector)
        if result:
            self.wait(result)

    def select(self, selector, value):
        self.proof['step'] = selector + ' → ' + value
        self.window.focus()
        self.window.select(selector, value)

    def tab(self, name):
        selector = '#workspace-tab-' + name
        self.click(selector, 'document.querySelector(' + json.dumps(selector) + ").getAttribute('aria-selected')==='true'")
        self.wait('!document.getElementById(' + json.dumps('workspace-' + name) + ').hidden')

    def phase(self):
        physics = self.page.evaluate('appState.physics')
        return {key: physics.get(key) for key in PHASE_KEYS}

    def capture(self, name):
        time.sleep(.4)
        path = self.folder / (name + '.png')
        self.window.focus()
        row = self.window.capture(path)
        row.update(path=path.relative_to(ROOT).as_posix(), sha256=digest(path))
        self.proof['captures'].append(row)

    def check(self, name, **readings):
        self.proof['checks'].append(dict(name=name, **readings))
        print(name, flush=True)

    def open_instrument(self, kind):
        self.tab('observe')
        self.click('#open-' + kind, '!document.getElementById(' + json.dumps(kind + '-panel') + ').hidden')

    def exercise(self, saved):
        self.wait("location.pathname==='/'&&appState.mode==='atlas'&&!pending&&window.creativeLaboratory")
        initial_zoom = self.page.evaluate("document.getElementById('ui-scale').value")
        self.proof['initial_zoom'] = initial_zoom
        self.select('#ui-scale', '1')
        self.click('#experiment', "!pending&&appState.mode==='experiment'")
        self.tab('build')
        owner_id = saved['system_id']
        self.click('#load', '!pending&&appState.physics.system_id===' + json.dumps(owner_id))
        self.owner = self.phase()
        assert self.owner['revision'] == saved['revision'] and len(self.owner['bodies']) == saved['body_count']
        self.proof['owner'] = {key: self.owner[key] for key in ('system_id', 'revision', 'time', 'paused')}
        owner_epoch = self.owner['atlas_initial']['source']['epoch']['utc']
        assert owner_epoch.startswith('1995-01-01'), owner_epoch
        self.open_instrument('layers')
        jupiter = next(b['id'] for b in self.owner['bodies'] if b.get('reference_id') == 'sol:naif:599')
        self.select('#layers-body', jupiter)
        self.click('#layers-create', "!layerInstrument.pending&&(layerInstrument.snapshot.active||Boolean(layerInstrument.error))")
        msg = self.page.evaluate("document.getElementById('layers-error').textContent")
        assert 'JRM33' in msg and '2000' in msg and not self.page.evaluate('layerInstrument.snapshot.active'), msg
        assert self.phase() == self.owner
        self.capture('epoca-1995')
        self.check('recusa_de_1995_conserva_fase', epoch=owner_epoch, message=msg)
        self.click('#atlas', "!pending&&appState.mode==='atlas'")
        self.wait("atlasState?.epoch?.utc.startsWith('2026-10-11')")
        self.click('#copy-solar', "!pending&&appState.mode==='experiment'&&appState.physics.atlas_initial?.source?.epoch?.utc.startsWith('2026-10-11')")
        copy = self.phase()
        assert copy['system_id'] != owner_id and copy['paused']
        jupiter = next(b['id'] for b in copy['bodies'] if b.get('reference_id') == 'sol:naif:599')
        self.check('copia_separada_do_Atlas', epoch=copy['atlas_initial']['source']['epoch']['utc'])
        for scale in ('1', '1.5'):
            self.select('#ui-scale', scale)
            self.open_instrument('layers')
            self.select('#layers-body', jupiter)
            self.click('#layers-create', '!layerInstrument.pending&&layerInstrument.snapshot.active')
            magnetic = self.page.evaluate("""({epoch:layerInstrument.snapshot.artifact.source.epoch.utc,
                model:layerInstrument.snapshot.artifact.magnetic.provenance.model,
                reading:document.getElementById('layers-magnetic-reading').textContent,
                visible:layerInstrument.snapshot.artifact.visible})""")
            assert magnetic['epoch'].startswith('2026-10-11') and 'JRM33' in magnetic['model']
            assert magnetic['visible']['magnetic'] and magnetic['visible']['spatial'] and self.phase() == copy
            self.capture('camadas-' + scale)
            self.click('#layers-magnetic-visible', '!layerInstrument.pending&&!layerInstrument.snapshot.artifact.visible.magnetic')
            assert self.phase() == copy
            self.click('#layers-magnetic-visible', '!layerInstrument.pending&&layerInstrument.snapshot.artifact.visible.magnetic')
            self.click('#workspace-edit', "!pending&&!layerInstrument.snapshot.active&&!document.getElementById('composer-prepare').disabled")
            assert self.phase() == copy
            self.check('campo_magnetico_e_malha_no_mesmo_painel_' + scale, **magnetic)
            self.open_instrument('spatial')
            self.select('#spatial-body', jupiter)
            self.click('#spatial-create', '!spatialInstrument.pending&&spatialInstrument.snapshot.active')
            self.capture('malha-' + scale)
            self.click('#spatial-visible', '!spatialInstrument.pending&&!spatialInstrument.snapshot.artifact.view.visible')
            assert self.phase() == copy
            if scale == '1':
                self.click('#workspace-edit', "!pending&&!spatialInstrument.snapshot.active&&!document.getElementById('composer-prepare').disabled")
                assert self.phase() == copy
            else:
                self.click('#workspace-resume', '!pending&&!spatialInstrument.snapshot.active&&!appState.physics.paused')
                self.click('#play', '!pending&&appState.physics.paused')
                assert self.phase()['time'] > copy['time']
            self.check('malha_ocultar_e_fechar_' + scale)

    def restore(self):
        if self.owner is None:
            return
        self.wait('!pending&&!layerInstrument.pending&&!spatialInstrument.pending')
        if self.page.evaluate("['spatial','layer'].some(k=>window[k+'Instrument'].snapshot?.active||window[k+'Instrument'].snapshot?.recovery_required)"):
            self.click('#workspace-edit', '!pending&&!layerInstrument.snapshot.active&&!spatialInstrument.snapshot.active')
        if self.phase() != self.owner:
            if self.page.evaluate("appState.mode!=='experiment'"):
                self.click('#experiment', "!pending&&appState.mode==='experiment'")
            self.tab('build')
            self.click('#load', '!pending&&appState.physics.system_id===' + json.dumps(self.owner['system_id']))
        assert self.phase() == self.owner
        self.select('#ui-scale', self.proof['initial_zoom'])
        if self.page.evaluate("appState.mode!=='atlas'"):
            self.click('#atlas', "!pending&&appState.mode==='atlas'")
        assert self.phase() == self.owner
        self.check('fase_original_restaurada_e_retorno_ao_Atlas')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--label', required=True)
    args = parser.parse_args()
    assert args.label.isalnum()
    name = 'laboratory-reference-journey-' + args.label
    folder, out = ROOT / 'output' / name, ROOT / 'evidence' / (name + '.json')
    assert not out.exists()
    folder.mkdir(exist_ok=False)
    proof = dict(accepted=False, completed=False, checks=[], captures=[], step='original launcher')
    try:
        entry = ROOT / 'Iniciar-Cosmos2.cmd'
        subprocess.run(['cmd.exe', '/d', '/c', entry.name], cwd=ROOT, stdin=subprocess.DEVNULL, check=True, timeout=300)
        session = read(ROOT / 'output/session.json')
        selected = read(ROOT / 'config/local-working-product.json')
        product = ROOT / selected['product']
        assert Path(session['serverScript']).resolve() == product / 'app/server.py'
        latest = product / 'gravity-sessions/latest.json'
        saved = read(latest)
        binary = latest.parent / saved['binary']
        protected = {p: digest(p) for p in (latest, binary, entry, product / 'build-manifest.json')}
        assert protected[binary] == saved['sha256']
        proof.update(version=session['localProductVersion'], session_started=session['started'])
        with Page() as page:
            journey = Journey(page, session['app'], folder, proof)
            try:
                journey.exercise(saved)
            except Exception:
                proof['failure'] = traceback.format_exc()
                proof['failed_step'] = proof['step']
                try:
                    journey.capture('interrupcao')
                except Exception:
                    proof['capture_failure'] = traceback.format_exc()
            finally:
                journey.restore()
                proof['actions'] = journey.window.actions
        assert all(digest(p) == h for p, h in protected.items())
        proof['protected_sha256'] = {p.relative_to(ROOT).as_posix(): h for p, h in protected.items()}
        proof['accepted'] = proof['completed'] = 'failure' not in proof
    except Exception:
        proof['exception'] = traceback.format_exc()
    finally:
        proof['script_sha256'] = digest(Path(__file__))
        out.write_text(json.dumps(proof, ensure_ascii=False, indent=2) + '\n', encoding='utf8')
    print(json.dumps({k: proof.get(k) for k in ('accepted', 'failed_step', 'failure', 'exception')}, ensure_ascii=False), flush=True)
    return 0 if proof['accepted'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
