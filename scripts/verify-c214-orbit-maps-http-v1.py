"""Freeze real private HTTP journeys for the new diagnostics without touching the owner server."""
from pathlib import Path
import copy
import hashlib
import json
import os
import socket
import subprocess
import sys
import time
import traceback
import urllib.error
import urllib.request
import zipfile

ROOT = Path(__file__).resolve().parents[1]
STAGE = ROOT/'output/c214-orbit-maps-service-staging-v1'
PARENT = ROOT/'output/original-flow-hotfix-product0.29.0'
FOLDER = ROOT/'output/c214-orbit-maps-http-20261126a'
OUT = ROOT/'evidence/c214-orbit-maps-http-20261126a.json'
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
digest = lambda v: hashlib.sha256(json.dumps(v, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()).hexdigest()
OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def main():
    assert not FOLDER.exists() and not OUT.exists(), 'Preserve original cohort'
    prepared = json.loads((STAGE/'preparation.json').read_text())
    assert prepared['accepted'] and all(sha(STAGE/n) == seal for n, seal in prepared['files_sha256'].items())
    sources = {(STAGE/n).relative_to(ROOT).as_posix(): seal for n, seal in prepared['files_sha256'].items()}
    for p in [Path(__file__), STAGE/'preparation.json', ROOT/'C2-14-MAPAS-SERVICO-20261126.md']:
        sources[p.relative_to(ROOT).as_posix()] = sha(p)
    protected = {p.relative_to(ROOT).as_posix(): sha(p) for p in
                 [ROOT/'output/session.json', ROOT/'config/local-working-product.json', PARENT/'build-manifest.json']}
    request = dict(scenario='timelike-orbits', parameters=dict(radial_cycles=1, eccentricity=.6, semi_latus_rectum_rs=10000.))
    FOLDER.mkdir()
    (FOLDER/'recipe-before-execution.json').write_text(json.dumps(dict(source_sha256=sources, protected_sha256=protected,
          request=request, interventions=['visible-off', 'orbital-off', 'clock-off', 'acting-off'],
          scope='Actual separate HTTP, no native UI or reprofile'), indent=2)+'\n', encoding='utf8')
    with zipfile.ZipFile(FOLDER/'executed-sources.zip', 'x', zipfile.ZIP_DEFLATED) as archive:
        for name in sources:
            archive.write(ROOT/name, name)
    proof = dict(accepted=False, completed=False, source_sha256=sources, protected_sha256=protected,
                 checks=[], refusals=[], server_exits=[],
                 scope='Separate loopback HTTP and private save/export/restart only; no original owner commands/UI/performance acceptance.')
    process = None
    port = None

    def call(path, value=None, raw=None):
        data = raw if raw is not None else None if value is None else json.dumps(value).encode()
        req = urllib.request.Request('http://127.0.0.1:'+str(port)+path, data=data, headers={'Content-Type': 'application/json'})
        with OPENER.open(req, timeout=35) as response:
            return json.load(response)

    def start(label):
        nonlocal process, port
        sock = socket.socket();sock.bind(('127.0.0.1', 0));port = sock.getsockname()[1];sock.close()
        env = os.environ.copy();env.update(COSMOS2_ROOT=str(ROOT), COSMOS2_STORAGE=str(FOLDER/'private-legacy-storage'))
        with (FOLDER/(label+'.log')).open('xb') as log:
            process = subprocess.Popen([sys.executable, '-u', '-Xutf8', str(STAGE/'app/server.py'), '--port', str(port)],
                                       cwd=ROOT, env=env, stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT)
        deadline = time.monotonic()+45
        while True:
            assert process.poll() is None, 'Isolated server exited before readiness'
            try:
                return call('/api/timelike/state')
            except OSError:
                assert time.monotonic() < deadline
                time.sleep(.05)

    def close(label):
        nonlocal process
        call('/api/shutdown', {})
        code = process.wait(timeout=25)
        proof['server_exits'].append(dict(label=label, code=code))
        assert code == 0
        process = None

    def idle():
        deadline = time.monotonic()+30
        while True:
            state = call('/api/timelike/state')
            if not state['busy']:
                return state
            assert time.monotonic() < deadline
            time.sleep(.02)

    def evaluate(controls=None):
        return call('/api/forces/evaluate', dict(request, controls=controls or {}))

    def refuse(name, path, value=None, raw=None):
        try:
            call(path, value, raw)
        except urllib.error.HTTPError as error:
            data = json.load(error)
            assert error.code == 400 and data['ok'] is False
            proof['refusals'].append(dict(name=name, error=data['error']))
        else:
            raise AssertionError('Malformed request accepted: '+name)

    saved_path = STAGE/'user/forces/latest.json'
    try:
        initial = start('first')
        catalog = call('/api/forces/catalog')
        assert 'timelike-orbits' in catalog['scenarios'] and 'point-lens' in catalog['scenarios']
        started = call('/api/timelike/command', dict(command='compute', configuration=request,
                      edit_token=initial['edit_token'], revision=initial['revision']))
        state = idle()
        assert state['phase'] == 'complete' and state['published_job_id'] == started['job_id']
        response = state['result'];mapped = response['result']['timelike']['diagnostic_maps']
        assert mapped['format'] == 'c214.orbit-maps/0.1.0' and len(mapped['static_probes']['points']) == 36
        assert len(mapped['numerical_diagnostics']['grid']) == 1025
        assert 'app/orbit_maps.py' in response['scientific_contract']['provenance']['code_sha256']
        assert response['scientific_contract']['quantities']['timelike.diagnostic_maps']['lineage'] == mapped['lineage']
        (FOLDER/'completed-result.json').write_text(json.dumps(response, allow_nan=False)+'\n', encoding='utf8')
        proof['checks'].append(dict(name='real-job-complete-diagnostics-and-source-provenance'))
        sys.path.insert(0, str(STAGE/'app'))
        import timelike_orbits, orbit_maps
        direct = timelike_orbits.experiment(response['result']['timelike']['configuration'])
        assert mapped == orbit_maps.build_maps(direct, response['result']['metric_probes'])
        code = "import sys,json;sys.path.insert(0,sys.argv[1]);import forces,science_contracts;v=forces.evaluate(json.loads(sys.argv[2]));print(json.dumps(dict(response=v,generation=science_contracts.scientific_generation('timelike-orbits')),allow_nan=False))"
        old = json.loads(subprocess.check_output([sys.executable, '-Xutf8', '-c', code, str(PARENT/'app'), json.dumps(request)], cwd=ROOT))
        trimmed = copy.deepcopy(response['result']);trimmed['timelike'].pop('diagnostic_maps')
        assert trimmed == old['response']['result']
        proof['checks'].append(dict(name='diagnostics-equal-pure-adapter-and-old-scientific-fields-unchanged'))
        hidden = evaluate(dict(gravity=dict(visible=False)))
        assert hidden['result'] == response['result'] and hidden['physics_sha256'] == response['physics_sha256']
        for name, controls in [('orbital-off', dict(effects=dict(orbital_acceleration=False))),
                               ('clock-off', dict(effects=dict(proper_clock_rate=False))), ('acting-off', dict(acting=False))]:
            value = evaluate(dict(gravity=controls));maps = value['result']['timelike']['diagnostic_maps']
            assert maps['context']['reference_only'] and maps['numerical_diagnostics'] == mapped['numerical_diagnostics']
            assert maps['static_probes'] == mapped['static_probes']
            (FOLDER/(name+'.json')).write_text(json.dumps(value, allow_nan=False)+'\n', encoding='utf8')
        proof['checks'].append(dict(name='visibility-and-reference-only-intervention-semantics'))
        long_request = dict(request, parameters=dict(radial_cycles=16, eccentricity=.8, semi_latus_rectum_rs=1e6))
        busy = call('/api/timelike/command', dict(command='compute', configuration=long_request,
                    edit_token=state['edit_token'], revision=state['revision']))
        call('/api/timelike/command', dict(command='cancel', job_id=busy['job_id'], edit_token=busy['edit_token'], revision=busy['revision']))
        stopped = idle()
        assert stopped['phase'] == 'cancelled' and stopped['result'] == response and stopped['published_job_id'] == state['published_job_id']
        proof['checks'].append(dict(name='cancellation-preserves-last-complete-map'))
        refuse('stale-token', '/api/timelike/command', dict(command='compute', configuration=request,
               edit_token=initial['edit_token'], revision=initial['revision']))
        refuse('fractional-cycles', '/api/timelike/command', dict(command='compute',
               configuration=dict(request, parameters=dict(radial_cycles=1.5)), edit_token=stopped['edit_token'], revision=stopped['revision']))
        refuse('non-object', '/api/timelike/command', raw=b'[]')
        refuse('nonfinite', '/api/forces/evaluate', dict(request, parameters=dict(eccentricity=float('nan'))))
        refuse('unknown-effect', '/api/forces/evaluate', dict(request, controls=dict(gravity=dict(effects=dict(unknown=True)))))
        proof['checks'].append(dict(name='invalid-inputs-refused'))
        saved = call('/api/forces/save', request)['saved']
        original = saved_path.read_bytes()
        assert call('/api/forces/load', {})['restoration']['status'] == 'same_generation'
        legacy = copy.deepcopy(saved);legacy['scientific_generation'] = old['generation']
        legacy['generation_sha256'] = digest(legacy['scientific_generation'])
        legacy['manifest_sha256'] = digest({k:v for k,v in legacy.items() if k != 'manifest_sha256'})
        saved_path.write_text(json.dumps(legacy)+'\n', encoding='utf8')
        loaded = call('/api/forces/load', {})
        assert loaded['restoration']['status'] == 'changed_generation'
        assert any(d['name'] == 'app/orbit_maps.py' for d in loaded['restoration']['differences'])
        saved_path.write_bytes(original)
        exported = call('/api/forces/export', request)
        artifact = Path(exported['export_file']).resolve()
        assert artifact.is_relative_to((STAGE/'user/exports').resolve())
        assert exported['result'] == response['result'] and json.loads(artifact.read_text()) == exported
        proof['checks'].append(dict(name='private-save-export-and-previous-generation-identified'))
        close('first');start('restart')
        loaded = call('/api/forces/load', {})
        assert loaded['restoration']['status'] == 'same_generation'
        assert call('/api/forces/evaluate', loaded['configuration'])['physics_sha256'] == response['physics_sha256']
        close('restart')
        proof['checks'].append(dict(name='restart-retains-complete-generation-and-maps'))
        assert all(sha(ROOT/n) == seal for n, seal in (sources|protected).items())
        proof.update(accepted=True, completed=True, export_sha256=sha(artifact))
    except Exception:
        proof['failure'] = traceback.format_exc()
    finally:
        if process and process.poll() is None:
            try:
                close('cleanup')
            except Exception:
                proof['cleanup_failure'] = traceback.format_exc()
        OUT.write_text(json.dumps(proof, ensure_ascii=False, indent=2, allow_nan=False)+'\n', encoding='utf8')
    print(json.dumps({k:proof.get(k) for k in ['accepted', 'completed', 'checks', 'refusals', 'server_exits', 'failure']}, ensure_ascii=False))
    return 0 if proof['accepted'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
