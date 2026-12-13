"""Check the two archives from the failed journey using ordinary Windows input."""
import argparse
import hashlib
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import subprocess
import traceback

from cef_page_v3 import Page


ROOT = Path(__file__).resolve().parents[1]
source = spec_from_file_location("reference_journey", ROOT / "scripts/verify-laboratory-reference-journey.py")
reference = module_from_spec(source)
source.loader.exec_module(reference)


def read(path):
    return json.loads(path.read_bytes())


def selection(page):
    return page.evaluate("""(() => ({
        first: document.getElementById('branch-first').value,
        second: document.getElementById('branch-second').value,
        disabled: document.getElementById('branch-compare').disabled,
        focused: document.activeElement?.id,
        notice: document.getElementById('notice').textContent,
        result: document.getElementById('branch-comparison-status').innerText,
        error: document.getElementById('workspace-error').innerText,
        pending,
        comparedFirst: branchComparison?.first?.id,
        comparedSecond: branchComparison?.second?.id
    }))()""")


def command_requests(page, start):
    return [request.get('postData') for event in page.events[start:]
            if event.get('method') == 'Network.requestWillBeSent'
            for request in [event['params']['request']]
            if request['url'].endswith('/api/command') and request['method'] == 'POST']


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--label', required=True)
    args = parser.parse_args()
    assert args.label.isalnum()
    name = 'laboratory-archived-comparison-' + args.label
    folder, report = ROOT / 'output' / name, ROOT / 'evidence' / (name + '.json')
    assert not report.exists()
    folder.mkdir()
    proof = dict(accepted=False, completed=False, checks=[], captures=[], attempts=[])
    product = ROOT / read(ROOT / 'config/local-working-product.json')['product']
    save = product / 'gravity-sessions/latest.json'
    protected = [save, save.parent / read(save)['binary']]
    hashes = {p: hashlib.sha256(p.read_bytes()).hexdigest() for p in protected}
    try:
        subprocess.run(['cmd.exe', '/d', '/c', 'Iniciar-Cosmos2.cmd'], cwd=ROOT,
                       stdin=subprocess.DEVNULL, check=True, timeout=300)
        session = read(ROOT / 'output/session.json')
        assert Path(session['serverScript']) == product / 'app/server.py'
        with Page() as page:
            journey = reference.Journey(page, session['app'], folder, proof)
            try:
                journey.wait("location.pathname==='/'&&appState&&!pending")
                proof['initial_zoom'] = page.evaluate("document.getElementById('ui-scale').value")
                journey.click('#experiment', "appState.mode==='experiment'&&!pending")
                journey.tab('build')
                journey.click('#load', 'appState.physics.system_id===' + json.dumps(read(save)['system_id']) + '&&!pending')
                journey.owner = journey.phase()
                journey.select('#ui-scale', '1')
                journey.tab('compare')
                if not page.evaluate("document.getElementById('simulation-branches').open"):
                    journey.click('#simulation-branches summary')
                receipt = read(ROOT / 'evidence/native-creative-laboratory-20261204f.json')
                first, second = [action['target'].split('"')[1] for action in receipt['actions']
                                 if action.get('action') == 'click' and
                                 action.get('target', '').startswith('[role=option][data-choice-value="branch:')][-2:]
                journey.select('#branch-first', first)
                journey.select('#branch-second', second)
                proof['selected'] = selection(page)
                assert (proof['selected']['first'], proof['selected']['second']) == (first, second)
                for attempt in range(2):
                    start = len(page.events)
                    journey.click('#branch-compare')
                    try:
                        journey.wait('!pending&&branchComparison?.second?.id===' + json.dumps(second), timeout=8500)
                    except TimeoutError:
                        pass
                    observed = selection(page)
                    proof['attempts'].append(dict(ui=observed, requests=command_requests(page, start)))
                    journey.capture('comparacao-' + str(attempt + 1))
                    if observed.get('comparedFirst') == first and observed.get('comparedSecond') == second:
                        break
                else:
                    raise AssertionError('O painel não confirmou a comparação entre os arquivos selecionados.')
                result = page.evaluate('({same:branchComparison.same_physical_instant,rows:branchComparison.body_differences})')
                rows = result['rows']
                assert result['same'] and len(rows) == 5
                assert sum(r['available_in_first'] and r['available_in_second'] for r in rows) == 4
                assert sum(not r['available_in_first'] and r['available_in_second'] for r in rows) == 1
                assert sum(r.get('delta_mass_kg', 0) < 0 for r in rows) == 2
                assert journey.phase() == journey.owner
                journey.check('comparacao_de_quatro_e_cinco_corpos_no_mesmo_instante', rows=rows)
            finally:
                journey.restore()
                proof['actions'] = journey.window.actions
        assert all(hashlib.sha256(p.read_bytes()).hexdigest() == h for p, h in hashes.items())
        proof['protected_sha256'] = {p.relative_to(ROOT).as_posix(): h for p, h in hashes.items()}
        proof.update(accepted=True, completed=True)
    except Exception:
        proof['failure'] = traceback.format_exc()
    report.write_text(json.dumps(proof, ensure_ascii=False, indent=2) + '\n', encoding='utf8')
    print(json.dumps({k: proof.get(k) for k in ('accepted', 'step', 'failure')}, ensure_ascii=False), flush=True)
    return 0 if proof['accepted'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
