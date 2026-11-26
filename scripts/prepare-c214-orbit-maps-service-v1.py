"""Extend the accepted bench in a separate staging with the sealed pure diagnostics."""
from pathlib import Path
import hashlib
import json
import shutil

ROOT = Path(__file__).resolve().parents[1]
PARENT = ROOT/'output/original-flow-hotfix-product0.29.0'
TARGET = ROOT/'output/c214-orbit-maps-service-staging-v1'
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()


def replace(text, before, after):
    assert text.count(before) == 1, before
    return text.replace(before, after)


def main():
    assert not TARGET.exists(), 'Preserve prepared/executed staging'
    gate_path = ROOT/'evidence/c214-orbit-maps-offline-20261126a.json'
    gate = json.loads(gate_path.read_text())
    assert gate['accepted'] and gate['completed']
    assert all(sha(ROOT/n) == seal for n, seal in gate['source_sha256'].items())
    parent = json.loads((PARENT/'build-manifest.json').read_text())
    assert all(sha(PARENT/n) == seal for n, seal in parent['files_sha256'].items())
    for name in ['app', 'data']:
        shutil.copytree(PARENT/name, TARGET/name, ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
    shutil.copy2(ROOT/'output/c214-orbit-maps-staging-v1/orbit_maps.py', TARGET/'app/orbit_maps.py')
    p = TARGET/'app/timelike_force_adapter.py'
    text = p.read_text()
    before = '    check()\n    json.dumps(result, allow_nan=False)'
    after = '''    check()
    from orbit_maps import build_maps
    result['timelike']['diagnostic_maps'] = build_maps(baseline, probes,
        context=dict(orbit_effect_applied=orbit_on, clock_effect_applied=clock_on))
    check()
    json.dumps(result, allow_nan=False)'''
    p.write_text(replace(text, before, after), encoding='utf8')
    p = TARGET/'app/science_contracts.py'
    text = p.read_text()
    before = "['app/timelike_orbits.py','app/timelike_force_adapter.py','app/timelike_service.py']"
    text = replace(text, before, "['app/timelike_orbits.py','app/timelike_force_adapter.py','app/timelike_service.py','app/orbit_maps.py']")
    before = "'metric_probes':{'static_clock_ratio':'s/s relative to static infinity','kretschmann_m_minus4':'m^-4'}}"
    after = """'metric_probes':{'static_clock_ratio':'s/s relative to static infinity','kretschmann_m_minus4':'m^-4'},
                    'timelike.diagnostic_maps':{'format':result['timelike']['diagnostic_maps']['format'],
                        'static':'Clock deficit / ppm; Kretschmann / m^-4 and log10(K/(1m^-4)); sampled36positions',
                        'difference':'x_GR(t)-x_Newton(t) / m at common coordinate time; not numerical error or proper distance',
                        'residuals':'Signed dimensionless invariants at every grid sample and every original internal node',
                        'interventions':'Reference geodesic diagnostics only, never residuals of an intervention straight line',
                        'lineage':result['timelike']['diagnostic_maps']['lineage']}}"""
    p.write_text(replace(text, before, after), encoding='utf8')
    files = {p.relative_to(TARGET).as_posix(): sha(p) for folder in ['app', 'data']
             for p in (TARGET/folder).rglob('*') if p.is_file() and '__pycache__' not in p.parts}
    changed = sorted(n for n in parent['files_sha256'] if files[n] != parent['files_sha256'][n])
    added = sorted(set(files)-set(parent['files_sha256']))
    assert changed == ['app/science_contracts.py', 'app/timelike_force_adapter.py']
    assert added == ['app/orbit_maps.py']
    assert files['app/timelike_orbits.py'] == parent['files_sha256']['app/timelike_orbits.py']
    proof = dict(accepted=True, completed=True, installed=False, native_user_flow_accepted=False,
                 files_sha256=files, changed_app_files=changed, added_app_files=added,
                 parent_manifest_sha256=sha(PARENT/'build-manifest.json'),
                 preparation_script_sha256=sha(Path(__file__)), cpu_gate_sha256=sha(gate_path),
                 service_contract_sha256=sha(ROOT/'C2-14-MAPAS-SERVICO-20261126.md'),
                 scope='Separate full-server staging; accepted kernel and current owner product unchanged. No UI/native/performance acceptance.')
    (TARGET/'preparation.json').write_text(json.dumps(proof, ensure_ascii=False, indent=2)+'\n', encoding='utf8')
    print(json.dumps(dict(prepared=True, changed=changed, added=added, installed=False)))


if __name__ == '__main__':
    main()
