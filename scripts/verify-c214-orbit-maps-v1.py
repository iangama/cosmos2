"""Freeze and verify a new orbit-diagnostic adapter on unchanged accepted outputs."""
import argparse
import copy
from decimal import Decimal, localcontext
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import platform
import sys
import traceback
import zipfile

ROOT = Path(__file__).resolve().parents[1]
PRODUCT = ROOT/'output/original-flow-hotfix-product0.29.0/app'
MODULE = ROOT/'output/c214-orbit-maps-staging-v1/orbit_maps.py'
sha = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False)


def D(value):
    return Decimal.from_float(float(value))


def close(a, b, tolerance=2e-14):
    assert abs(D(a)-b) <= Decimal(str(tolerance))*max(abs(b), Decimal('1e-300')), (a, str(b))


def oracle_residual(configuration, constants, radius, radial):
    # Evaluate the original first integrals in Decimal80, not adapter helpers.
    with localcontext() as ctx:
        ctx.prec = 80
        r, u = radius, radial
        k, h, invariant, energy = [D(constants[n]) for n in ['kappa', 'angular_scaled', 'radial_invariant', 'energy_per_c2']]
        lapse = 1-k/r
        derivative = 1+k*(invariant/(energy+1)+1/r)/lapse
        radial_error = u*u/2+h*h/(2*r*r)-1/r-k*h*h/(2*r*r*r)-invariant
        norm = -lapse*derivative*derivative+k*u*u/(2*lapse)+k*h*h/(2*r*r)+1
        return radial_error, norm, derivative


def independent_checks(baseline, probes, mapped):
    largest = dict(static_relative=0., curvature_relative=0., radial_absolute=0., metric_absolute=0., vector_absolute_m=0.)
    with localcontext() as context:
        context.prec = 80
        rs, length = D(baseline['units']['schwarzschild_radius_m']), D(baseline['units']['length_m'])
        for original, point in zip(probes, mapped['static_probes']['points'], strict=True):
            r = D(original['radius_rs'])*rs
            rate = (1-rs/r).sqrt()
            curvature = 12*rs*rs/r**6
            deficit = (1-rate)*10**6
            close(point['static_clock_ratio'], rate)
            close(point['clock_deficit_ppm'], deficit)
            close(point['kretschmann_m_minus4'], curvature)
            largest['static_relative'] = max(largest['static_relative'], float(abs(D(point['static_clock_ratio'])/rate-1)))
            largest['curvature_relative'] = max(largest['curvature_relative'], float(abs(D(point['kretschmann_m_minus4'])/curvature-1)))
        for index, row in enumerate(mapped['numerical_diagnostics']['grid']):
            r = D(baseline['gr']['radius_scaled'][index])
            _, _, rate = oracle_residual(baseline['configuration'], baseline['constants'], r, Decimal(0))
            position = [D(v) for v in baseline['gr']['positions_scaled'][index]]
            velocity = [D(v) for v in baseline['gr']['velocities_coordinate_scaled'][index]]
            radial = sum(p*v for p, v in zip(position, velocity))/r*rate
            errors = oracle_residual(baseline['configuration'], baseline['constants'], r, radial)
            for channel, ref, key in [('radial_residual', errors[0], 'radial_absolute'), ('metric_residual', errors[1], 'metric_absolute')]:
                error = float(abs(D(row[channel])-ref))
                assert error <= 2e-15, (index, channel, error)
                largest[key] = max(largest[key], error)
            vector = mapped['physical_difference']['points'][index]
            other = [D(v) for v in baseline['newton']['positions_scaled'][index]]
            expected = [(p-n)*length for p, n in zip(position, other)]
            allowance = Decimal('2e-14')*max(length, sum(x*x for x in expected).sqrt())
            for got, wanted in zip(vector['gr_minus_newton_m'], expected, strict=True):
                error = abs(D(got)-wanted)
                assert error <= allowance, (index, float(error), float(allowance))
                largest['vector_absolute_m'] = max(largest['vector_absolute_m'], float(error))
            assert vector['coordinate_time_s'] == baseline['coordinate_time_scaled'][index]*baseline['units']['time_s']
        for original, row, s in zip(baseline['internal_nodes']['states_scaled'], mapped['numerical_diagnostics']['internal_nodes'],
                                     baseline['internal_nodes']['proper_time_scaled'], strict=True):
            assert row['state_scaled'] == original
            assert row['proper_time_s'] == s*baseline['units']['time_s']
            assert row['coordinate_time_s'] == (s+original[3])*baseline['units']['time_s']
            errors = oracle_residual(baseline['configuration'], baseline['constants'], D(original[0]), D(original[1]))
            for channel, ref, key in [('radial_residual', errors[0], 'radial_absolute'), ('metric_residual', errors[1], 'metric_absolute')]:
                error = float(abs(D(row[channel])-ref))
                assert error <= 2e-15, (channel, error)
                largest[key] = max(largest[key], error)
    for value in mapped['numerical_diagnostics']['summaries'].values():
        assert value['maximum_reconstruction_difference'] <= 1e-13
        assert value['combined']['maximum_absolute'] <= value['limit']
    for row in mapped['static_probes']['points']:
        assert all(0 <= row[key] <= 1 for key in ['clock_color01', 'curvature_color01'])
    for row in mapped['numerical_diagnostics']['grid']+mapped['numerical_diagnostics']['internal_nodes']:
        assert all(0 <= row[key] <= 1 for key in ['radial_color01', 'metric_color01'])
    assert mapped['physical_difference']['points'][0]['magnitude_m'] <= 1e-12*baseline['units']['length_m']
    return largest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--label', required=True)
    args = parser.parse_args()
    assert args.label and len(args.label) <= 20 and all(c in 'abcdefghijklmnopqrstuvwxyz0123456789-' for c in args.label)
    folder = ROOT/('output/c214-orbit-maps-offline-'+args.label)
    output = ROOT/('evidence/c214-orbit-maps-offline-'+args.label+'.json')
    assert not folder.exists() and not output.exists(), 'Preserve executed cohort'
    sources = [Path(__file__), MODULE, PRODUCT/'timelike_orbits.py', PRODUCT/'timelike_force_adapter.py',
               ROOT/'C2-14-MAPAS-CONTRATO-20261121.md', ROOT/'C2-14-MAPAS-RECEITA-20261126.md', ROOT/'C2-14-ORBITAS-CONTRATO-20261114.md']
    seals = {p.relative_to(ROOT).as_posix(): sha(p) for p in sources}
    assert sha(PRODUCT/'timelike_orbits.py') == 'fb742a77da5ea3c111987a8ebecad3c8a047aa7309a7b1c0e2707856405a8270'
    recipes = [dict(mu_m3_s2=1.3271244e20*10, semi_latus_rectum_rs=p, eccentricity=e,
                    source_radius_rs=1., radial_cycles=1, output_samples=257, orientation=direction)
               for e, p in [(0., 1e4), (.2, 1e3), (.6, 1e4), (.6, 1e8)] for direction in [1, -1]]
    recipes.append(dict(recipes[0], output_samples=4097))
    recipe = dict(source_sha256=seals, cases=recipes, joint_scales=[2., .5], decimal_precision=80,
                  bounds=dict(scalar_relative=2e-14, point_residual_absolute=2e-15, reconstruction_maximum=1e-13,
                              radial_residual=2e-10, metric_residual=2e-12, initial_separation_L=1e-12),
                  limits=dict(grid_points=4097, internal_nodes=200000, static_probes=36),
                  purpose='New pure adapter only; accepted solver, profiles and native journeys are not reaccepted by this cohort.')
    folder.mkdir()
    (folder/'recipe-before-execution.json').write_text(json.dumps(recipe, indent=2)+'\n', encoding='utf8')
    with zipfile.ZipFile(folder/'executed-sources.zip', 'x', zipfile.ZIP_DEFLATED) as archive:
        for p in sources:
            archive.write(p, p.relative_to(ROOT).as_posix())
    sys.path.insert(0, str(PRODUCT))
    import timelike_orbits as kernel
    import timelike_force_adapter as inherited
    spec = importlib.util.spec_from_file_location('orbit_maps_candidate_v1', MODULE)
    candidate = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(candidate)
    proof = dict(accepted=False, completed=False, source_sha256=seals,
                 source_archive_sha256=sha(folder/'executed-sources.zip'), recipe_sha256=sha(folder/'recipe-before-execution.json'),
                 runtime=dict(python=platform.python_version(), platform=sys.platform,
                              numpy=kernel.np.__version__, scipy=__import__('scipy').__version__), cases=[], checks=[], refusals=[],
                 scope='CPU diagnostics only; no service/UI/native/performance/milestone or original-launcher delivery acceptance.')

    def fixture(cfg):
        params = dict(mass_solar=cfg['mu_m3_s2']/inherited.GM_SUN_NOMINAL, semi_latus_rectum_rs=cfg['semi_latus_rectum_rs'],
                      orbit_kind='circular' if cfg['eccentricity'] == 0 else 'eccentric', eccentricity=cfg['eccentricity'],
                      radial_cycles=cfg['radial_cycles'], orientation='positive' if cfg['orientation'] == 1 else 'negative')
        controls = dict(gravity=dict(acting=True, effects=dict(orbital_acceleration=True, proper_clock_rate=True)))
        value = kernel.experiment(cfg)
        bench = inherited.experiment(params, controls)
        return value, bench['metric_probes']

    def refused(name, mutate, base, probes, *, mutate_probes=False, context=None):
        test, points = copy.deepcopy(base), copy.deepcopy(probes)
        mutate(points if mutate_probes else test)
        try:
            candidate.build_maps(test, points, context=context)
        except candidate.DomainError as error:
            proof['refusals'].append(dict(name=name, error=str(error)))
        else:
            raise AssertionError('Invalid diagnostic input accepted: '+name)

    try:
        fixtures = []
        for index, cfg in enumerate(recipes):
            base, probes = fixture(cfg)
            before = canonical([base, probes])
            mapped = candidate.build_maps(base, probes)
            error = independent_checks(base, probes, mapped)
            assert before == canonical([base, probes]), 'Inputs mutated'
            assert canonical(mapped) == canonical(candidate.build_maps(base, probes)), 'Nondeterministic output'
            if cfg['eccentricity'] == 0:
                assert all(scale['constant'] for scale in mapped['static_probes']['legends'].values())
                assert all(point['clock_color01'] == point['curvature_color01'] == .5 for point in mapped['static_probes']['points'])
            payload = dict(kernel_result=base, metric_probes=probes, diagnostics=mapped)
            raw = folder/('case-'+str(index).zfill(2)+'.json')
            raw.write_text(json.dumps(payload, allow_nan=False)+'\n', encoding='utf8')
            proof['cases'].append(dict(configuration=cfg, errors=error, grid_points=len(mapped['numerical_diagnostics']['grid']),
                                      internal_nodes=len(mapped['numerical_diagnostics']['internal_nodes']), raw_sha256=sha(raw)))
            fixtures.append((base, probes, mapped))
            print(json.dumps(dict(case=index, passed=True, errors=error)), flush=True)
        proof['checks'].append(dict(name='all-points-Decimal80-and-source-maxima', passed=True))
        base, probes, mapped = fixtures[4]
        for factor in recipe['joint_scales']:
            scaled, points = fixture(dict(base['configuration'], mu_m3_s2=base['configuration']['mu_m3_s2']*factor))
            other = candidate.build_maps(scaled, points)
            independent_checks(scaled, points, other)
            for old, new in zip(mapped['static_probes']['points'], other['static_probes']['points'], strict=True):
                close(new['static_clock_ratio'], D(old['static_clock_ratio']))
                close(new['kretschmann_m_minus4'], D(old['kretschmann_m_minus4'])/D(factor)**4)
            proof['checks'].append(dict(name='joint-scale', factor=factor, passed=True))
        for rotation in ['oblique', 'axis-permutation']:
            rotated = copy.deepcopy(probes)
            for point in rotated:
                x, y, z = point['position']
                point['position'] = [y, z, x] if rotation == 'axis-permutation' else [x*math.cos(.7)-y*math.sin(.7), x*math.sin(.7)+y*math.cos(.7), z]
            other = candidate.build_maps(base, rotated)
            assert mapped['static_probes']['legends'] == other['static_probes']['legends']
            for a, b in zip(mapped['static_probes']['points'], other['static_probes']['points'], strict=True):
                assert all(a[k] == b[k] for k in ['static_clock_ratio', 'clock_deficit_ppm', 'kretschmann_m_minus4', 'clock_color01', 'curvature_color01'])
            proof['checks'].append(dict(name='probe-rotation', rotation=rotation, passed=True))
        for orbit, clock in [(False, True), (True, False), (False, False)]:
            other = candidate.build_maps(base, probes, context=dict(orbit_effect_applied=orbit, clock_effect_applied=clock))
            assert other['context']['reference_only'] and other['numerical_diagnostics'] == mapped['numerical_diagnostics']
            assert other['context']['applied_trajectory_kind'] == ('schwarzschild_timelike_geodesic' if orbit else 'coordinate_straight_intervention_not_geodesic')
        proof['checks'].append(dict(name='interventions-mark-reference-only', passed=True))
        refused('incomplete', lambda b:b.update(completed=False), base, probes)
        refused('configuration-hash', lambda b:b.update(configuration_sha256='0'*64), base, probes)
        refused('nonfinite-grid', lambda b:b['gr']['positions_scaled'][1].__setitem__(0, float('nan')), base, probes)
        refused('nonfinite-internal', lambda b:b['internal_nodes']['states_scaled'][1].__setitem__(0, float('inf')), base, probes)
        refused('nonfinite-unplotted-field', lambda b:b['gr']['local_radial_speed_over_c'].__setitem__(0, float('nan')), base, probes)
        refused('bool-time', lambda b:b['coordinate_time_scaled'].__setitem__(1, True), base, probes)
        refused('missing-internal-time', lambda b:b['internal_nodes']['proper_time_scaled'].pop(), base, probes)
        refused('nonmonotone-internal-time', lambda b:b['internal_nodes']['proper_time_scaled'].__setitem__(1, -1.), base, probes)
        refused('corrupt-internal-radial-state', lambda b:b['internal_nodes']['states_scaled'][len(b['internal_nodes']['states_scaled'])//2].__setitem__(1, 10.), base, probes)
        refused('incoherent-grid-size', lambda b:b['newton']['positions_scaled'].pop(), base, probes)
        refused('nonmonotone-grid-time', lambda b:b['coordinate_time_scaled'].__setitem__(1, 0.), base, probes)
        refused('incoherent-grid-radius', lambda b:b['gr']['positions_scaled'][1].__setitem__(0, 100.), base, probes)
        refused('incoherent-unit', lambda b:b['units'].__setitem__('length_m', b['units']['length_m']*2), base, probes)
        refused('incoherent-constant', lambda b:b['constants'].__setitem__('angular_scaled', 2.), base, probes)
        refused('incoherent-original-maximum', lambda b:b['measurements'].__setitem__('maximum_radial_invariant_residual', 1e-11), base, probes)
        def excess_grid(b):
            b['configuration']['output_samples'] = 4098
            b['configuration_sha256'] = hashlib.sha256(canonical(b['configuration']).encode()).hexdigest()
        refused('grid-budget', excess_grid, base, probes)
        refused('internal-node-budget', lambda b:b['internal_nodes'].__setitem__('states_scaled', [b['internal_nodes']['states_scaled'][0]]*200001), base, probes)
        refused('probe-budget', lambda p:p.append(copy.deepcopy(p[0])), base, probes, mutate_probes=True)
        refused('probe-value', lambda p:p[0].__setitem__('kretschmann_m_minus4', 1.), base, probes, mutate_probes=True)
        refused('probe-position', lambda p:p[0].__setitem__('position', [100., 0., 0.]), base, probes, mutate_probes=True)
        refused('context-type', lambda b:None, base, probes, context=[])
        assert all(sha(ROOT/name) == seal for name, seal in seals.items()), 'Executed sources changed'
        proof.update(accepted=True, completed=True)
    except Exception:
        proof['failure'] = traceback.format_exc()
    output.write_text(json.dumps(proof, ensure_ascii=False, indent=2, allow_nan=False)+'\n', encoding='utf8')
    print(json.dumps({k:proof.get(k) for k in ['accepted', 'completed', 'checks', 'refusals', 'failure']}, ensure_ascii=False), flush=True)
    return 0 if proof['accepted'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
