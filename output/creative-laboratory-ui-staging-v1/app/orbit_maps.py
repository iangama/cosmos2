"""Pure diagnostics of an unchanged accepted timelike-orbit result; no new ODE."""
import hashlib
import json
import math
from pathlib import Path

VERSION = 'c214.orbit-maps/0.1.0'
KERNEL_VERSION = 'c214.bound-timelike/0.1.0'
KERNEL_SHA256 = 'fb742a77da5ea3c111987a8ebecad3c8a047aa7309a7b1c0e2707856405a8270'
ADAPTER_SHA256 = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
C = 299792458.0
LIMITS = dict(grid_points=4097, internal_nodes=200000, static_probes=36,
              radial_residual=2e-10, metric_residual=2e-12,
              maximum_reconstruction_difference=1e-13)


class DomainError(ValueError):
    pass


def require(condition, message):
    if not condition:
        raise DomainError(message)


def number(value, name):
    require(type(value) in (int, float) and math.isfinite(value), 'Número finito obrigatório: ' + name)
    return float(value)


def vector(value, size, name):
    require(type(value) is list and len(value) == size, 'Dimensão inválida: ' + name)
    return [number(x, name) for x in value]


def array(value, size, name):
    require(type(value) is list and len(value) == size, 'Grade inconsistente: ' + name)
    return value


def relative(a, b, tolerance=2e-14):
    return abs(a-b) <= tolerance * max(abs(b), 1e-300)


def scaled_close(a, b, tolerance=2e-13):
    return abs(a-b) <= tolerance * max(1., abs(b))


def encode(value):
    try:
        return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode('utf8')
    except (TypeError, ValueError, OverflowError) as error:
        raise DomainError('Dados incompatíveis com JSON estrito.') from error


def summary(values):
    return dict(minimum=min(values), maximum=max(values), maximum_absolute=max(abs(v) for v in values))


def legend(values, quantity, unit, *, signed=False):
    low, high = min(values), max(values)
    if signed:
        high = max(abs(low), abs(high))
        low = -high
    return dict(quantity=quantity, unit=unit, minimum=low, maximum=high,
                constant=low == high, constant_color01=.5 if low == high else None,
                normalization='signed symmetric linear' if signed else 'sampled linear',
                extent='sampled positions only; no volumetric interpolation')


def color(value, scale):
    return .5 if scale['constant'] else (value-scale['minimum'])/(scale['maximum']-scale['minimum'])


def build_maps(result, probes, *, context=None):
    """Return JSON-safe reference maps without mutating inputs or suppressing nodes."""
    require(type(result) is dict and result.get('completed') is True and result.get('format') == KERNEL_VERSION,
            'Resultado completo do núcleo aceito obrigatório.')
    cfg = result.get('configuration')
    keys = {'mu_m3_s2', 'semi_latus_rectum_rs', 'eccentricity', 'source_radius_rs',
            'radial_cycles', 'output_samples', 'orientation'}
    require(type(cfg) is dict and set(cfg) == keys, 'Configuração física inválida.')
    mu, p, e, source = [number(cfg[n], n) for n in ['mu_m3_s2', 'semi_latus_rectum_rs', 'eccentricity', 'source_radius_rs']]
    require(1e5 <= mu <= 1e32 and 1e3 <= p <= 1e8 and (e == 0 or .05 <= e <= .8), 'Fora do domínio aceito.')
    require(source >= 1 and p/(1+e) >= 1.001*source, 'Fora do exterior da fonte.')
    count, cycles, direction = [cfg[n] for n in ['output_samples', 'radial_cycles', 'orientation']]
    require(type(count) is int and 257 <= count <= LIMITS['grid_points'], 'Orçamento da grade excedido.')
    require(type(cycles) is int and 1 <= cycles <= 16 and type(direction) is int and direction in [-1, 1],
            'Ciclos ou orientação inválidos.')
    require(result.get('configuration_sha256') == hashlib.sha256(encode(cfg)).hexdigest(), 'Hash da configuração incoerente.')
    require(type(probes) is list and len(probes) == LIMITS['static_probes'], 'Exatamente36 sondas estáticas obrigatórias.')
    nodes = result.get('internal_nodes')
    require(type(nodes) is dict and type(nodes.get('states_scaled')) is list, 'Nós internos obrigatórios.')
    node_count = len(nodes['states_scaled'])
    require(2 <= node_count <= LIMITS['internal_nodes'], 'Orçamento de nós internos excedido.')
    node_times = array(nodes.get('proper_time_scaled'), node_count, 'tempos dos nós internos')
    tt = vector(result.get('coordinate_time_scaled'), count, 'tempo coordenado')
    ss = vector(result.get('proper_time_scaled'), count, 'tempo próprio')
    jj = vector(result.get('clock_lag_scaled'), count, 'atraso de relógio')
    require(tt[0] == ss[0] == jj[0] == 0 and tt[-1] > 0, 'Origem temporal incoerente.')
    require(all(b > a for a, b in zip(tt, tt[1:])) and all(b > a for a, b in zip(ss, ss[1:])),
            'A grade temporal deve ser estritamente crescente.')
    time_tolerance = 2e-11*max(1., tt[-1])
    require(all(abs(s+j-t) <= time_tolerance for t, s, j in zip(tt, ss, jj)), 'Correspondência entre tempos incoerente.')
    # Also reject non-finite values in fields retained by the accepted result but not plotted here.
    encode(result)
    encode(probes)
    units, constants = result.get('units'), result.get('constants')
    require(type(units) is dict and type(constants) is dict, 'Unidades e constantes obrigatórias.')
    length = number(units.get('length_m'), 'L')
    time_unit = number(units.get('time_s'), 'unidade de tempo')
    rs = number(units.get('schwarzschild_radius_m'), 'r_s')
    speed = number(units.get('speed_m_s'), 'unidade de velocidade')
    require(all(x > 0 for x in [length, time_unit, rs, speed]), 'Escalas físicas positivas obrigatórias.')
    require(relative(rs, 2*mu/C**2) and relative(length, p*rs) and relative(time_unit, length*math.sqrt(length/mu))
            and relative(speed, length/time_unit), 'Unidades incoerentes com a configuração.')
    require(relative(number(units.get('source_radius_m'), 'fronteira'), source*rs), 'Fronteira da fonte incoerente.')
    kappa, energy, angular, invariant = [number(constants.get(n), n) for n in
        ['kappa', 'energy_per_c2', 'angular_scaled', 'radial_invariant']]
    denominator = 1-(3+e*e)/(2*p)
    require(relative(kappa, 1/p) and relative(angular, direction/math.sqrt(denominator))
            and relative(energy, math.sqrt(((1-1/p)**2-(e/p)**2)/denominator))
            and relative(invariant, -(1-e*e)*(1-2/p)/(2*denominator)), 'Constantes incoerentes com a configuração.')
    require(context is None or type(context) is dict, 'Contexto de atuação deve ser um objeto.')
    ctx = dict(orbit_effect_applied=True, clock_effect_applied=True) if context is None else dict(context)
    require(set(ctx) == {'orbit_effect_applied', 'clock_effect_applied'} and all(type(v) is bool for v in ctx.values()),
            'Contexto de atuação inválido.')

    def residual(radius, radial):
        require(radius > source/p, 'Nó ou amostra fora do exterior da fonte.')
        lapse = 1-kappa/radius
        tdot = 1+kappa*(invariant/(energy+1)+1/radius)/lapse
        radial_error = radial*radial/2+angular*angular/(2*radius*radius)-1/radius-kappa*angular*angular/(2*radius**3)-invariant
        metric_error = -lapse*tdot*tdot+kappa*radial*radial/(2*lapse)+kappa*angular*angular/(2*radius*radius)+1
        require(all(math.isfinite(x) for x in [tdot, radial_error, metric_error]) and tdot > 0, 'Diagnóstico não finito.')
        return radial_error, metric_error, tdot

    gr, newton = result.get('gr'), result.get('newton')
    require(type(gr) is dict and type(newton) is dict, 'Duas trajetórias de referência obrigatórias.')
    gp = array(gr.get('positions_scaled'), count, 'posições GR')
    gv = array(gr.get('velocities_coordinate_scaled'), count, 'velocidades GR')
    radii = vector(gr.get('radius_scaled'), count, 'raios GR')
    phases = vector(gr.get('phi_rad'), count, 'fases GR')
    clock_rates = vector(gr.get('proper_clock_rate'), count, 'ritmos próprios GR')
    np_ = array(newton.get('positions_scaled'), count, 'posições Newton')
    nv = array(newton.get('velocities_coordinate_scaled'), count, 'velocidades Newton')
    newton_energy = number(newton.get('energy_scaled'), 'energia Newton')
    newton_angular = number(newton.get('angular_momentum_scaled'), 'momento Newton')
    grid, difference = [], []
    for index in range(count):
        position = vector(gp[index], 3, 'posição GR')
        velocity = vector(gv[index], 3, 'velocidade GR')
        other = vector(np_[index], 3, 'posição Newton')
        other_velocity = vector(nv[index], 3, 'velocidade Newton')
        radius, phi = radii[index], phases[index]
        require(radius > source/p and scaled_close(math.hypot(*position), radius), 'Raio e posição GR incoerentes.')
        expected_position = [radius*math.cos(phi), radius*math.sin(phi), 0.]
        require(max(abs(x-y) for x, y in zip(position, expected_position)) <= 2e-13*max(1., radius),
                'Posição e fase GR incoerentes.')
        _, _, tdot = residual(radius, 0.)
        radial = math.fsum(x*v for x, v in zip(position, velocity))/radius*tdot
        radial_error, metric_error, _ = residual(radius, radial)
        require(relative(clock_rates[index], 1/tdot) and
                scaled_close((position[0]*velocity[1]-position[1]*velocity[0])*tdot, angular, 2e-12),
                'Velocidade ou ritmo GR incoerente.')
        nr = math.hypot(*other)
        require(nr > 0 and abs(math.fsum(v*v for v in other_velocity)/2-1/nr-newton_energy) <= 2e-12
                and abs(other[0]*other_velocity[1]-other[1]*other_velocity[0]-newton_angular) <= 2e-12,
                'Estado Newton incoerente.')
        displacement = [(x-y)*length for x, y in zip(position, other)]
        if index == 0:
            require(math.hypot(*displacement) <= 1e-12*length and
                    math.dist(velocity, other_velocity) <= 2e-13, 'Estado inicial comum incoerente.')
        grid.append(dict(index=index, coordinate_time_s=tt[index]*time_unit, proper_time_s=ss[index]*time_unit,
                         position_scaled=list(position), radius_scaled=radius, reconstructed_U=radial,
                         radial_residual=radial_error, metric_residual=metric_error))
        difference.append(dict(index=index, coordinate_time_s=tt[index]*time_unit,
                               gr_position_m=[x*length for x in position], newton_position_m=[x*length for x in other],
                               gr_minus_newton_m=displacement, magnitude_m=math.hypot(*displacement)))

    internal = []
    previous_s, previous_t = -1., -1.
    for index, raw in enumerate(nodes['states_scaled']):
        state = vector(raw, 4, 'estado interno R,U,phi,J')
        s = number(node_times[index], 'tempo próprio do nó')
        radius, radial, phi, lag = state
        t = s+lag
        require(s > previous_s and t > previous_t and s >= 0 and lag >= -1e-14,
                'Nó sem tempo correspondente ou tempo não monotônico.')
        if index == 0:
            require(s == t == 0 and scaled_close(radius, radii[0]) and abs(radial) <= 2e-13 and phi == 0,
                    'Condição inicial interna incoerente.')
        if index == node_count-1:
            require(abs(s-ss[-1]) <= time_tolerance and abs(t-tt[-1]) <= time_tolerance
                    and scaled_close(radius, radii[-1]) and scaled_close(phi, phases[-1]), 'Nó final sem correspondência na grade.')
        radial_error, metric_error, _ = residual(radius, radial)
        internal.append(dict(index=index, proper_time_s=s*time_unit, coordinate_time_s=t*time_unit,
                             state_scaled=list(state), position_scaled=[radius*math.cos(phi), radius*math.sin(phi), 0.],
                             radial_residual=radial_error, metric_residual=metric_error))
        previous_s, previous_t = s, t

    metrics = result.get('measurements')
    require(type(metrics) is dict, 'Máximos originais obrigatórios.')
    diagnostics = {}
    diagnostic_legends = {}
    for channel, key, bound in [('radial_residual', 'maximum_radial_invariant_residual', LIMITS['radial_residual']),
                                ('metric_residual', 'maximum_metric_residual', LIMITS['metric_residual'])]:
        original = number(metrics.get(key), key)
        values = [row[channel] for row in grid+internal]
        combined = summary(values)
        require(original >= 0 and combined['maximum_absolute'] <= bound and original <= bound,
                'Resíduo geodésico excedeu o contrato: ' + channel)
        require(abs(combined['maximum_absolute']-original) <= LIMITS['maximum_reconstruction_difference'],
                'Máximo reconstruído difere dos nós/grade originais: ' + channel)
        diagnostics[channel] = dict(grid=summary([row[channel] for row in grid]),
                                    internal_nodes=summary([row[channel] for row in internal]), combined=combined,
                                    original_maximum_absolute=original,
                                    maximum_reconstruction_difference=abs(combined['maximum_absolute']-original), limit=bound)
        diagnostic_legends[channel] = legend(values, channel, '1', signed=True)
    for row in grid+internal:
        row['radial_color01'] = color(row['radial_residual'], diagnostic_legends['radial_residual'])
        row['metric_color01'] = color(row['metric_residual'], diagnostic_legends['metric_residual'])

    static = []
    shells = [1/(1+e), 1., 1/(1-e)]
    for index, probe in enumerate(probes):
        require(type(probe) is dict, 'Sonda estática inválida.')
        position = vector(probe.get('position'), 3, 'posição da sonda')
        radius_rs = number(probe.get('radius_rs'), 'raio areal da sonda/r_s')
        expected_radius = shells[index//12]
        require(relative(radius_rs, expected_radius*p, 2e-13) and scaled_close(math.hypot(*position), expected_radius),
                'Posição e casca da sonda incoerentes.')
        radius_m = radius_rs*rs
        require(radius_rs > source, 'Sonda fora do exterior da fonte.')
        rate = math.sqrt(1-rs/radius_m)
        curvature = 12*rs*rs/radius_m**6
        require(relative(number(probe.get('static_clock_ratio'), 'ritmo da sonda'), rate)
                and relative(number(probe.get('kretschmann_m_minus4'), 'curvatura da sonda'), curvature),
                'Valores herdados da sonda incoerentes.')
        static.append(dict(index=index, shell=index//12, position_scaled=list(position),
                           position_m=[x*length for x in position], radius_areal_m=radius_m,
                           static_clock_ratio=rate, clock_deficit_ppm=(rs/radius_m)/(1+rate)*1e6,
                           kretschmann_m_minus4=curvature, log10_k_per_m_minus4=math.log10(curvature)))
    static_legends = dict(clock_deficit_ppm=legend([r['clock_deficit_ppm'] for r in static], 'Déficit de ritmo estático', 'ppm'),
                          log10_k_per_m_minus4=legend([r['log10_k_per_m_minus4'] for r in static], 'log10(K / (1 m^-4))', '1'))
    for row in static:
        row['clock_color01'] = color(row['clock_deficit_ppm'], static_legends['clock_deficit_ppm'])
        row['curvature_color01'] = color(row['log10_k_per_m_minus4'], static_legends['log10_k_per_m_minus4'])
    consumed = {name: result[name] for name in ['format', 'configuration', 'configuration_sha256', 'units', 'constants',
                'coordinate_time_scaled', 'proper_time_scaled', 'clock_lag_scaled', 'gr', 'newton', 'internal_nodes', 'measurements']}
    lineage = dict(configuration_sha256=result['configuration_sha256'], kernel_sha256=KERNEL_SHA256,
                   adapter_sha256=ADAPTER_SHA256, input_sha256=hashlib.sha256(encode(dict(result=consumed, probes=probes, context=ctx))).hexdigest())
    answer = dict(format=VERSION, completed=True, lineage=lineage, configuration=dict(cfg), limits=dict(LIMITS),
                  units=dict(position='m', time='s', static_clock_ratio='s/s', clock_deficit='ppm', curvature='m^-4', residual='1'),
                  domain='Schwarzschild exterior esférico estático; partícula-teste no domínio fraco do resultado original.',
                  coordinate_geometry='Coordenadas com raio areal; separação e posições não são distâncias espaciais próprias.',
                  context=dict(**ctx, applied_trajectory_kind='schwarzschild_timelike_geodesic' if ctx['orbit_effect_applied'] else
                               'coordinate_straight_intervention_not_geodesic',
                               diagnostic_trajectory='baseline Schwarzschild geodesic; never the intervention straight line',
                               reference_only=not all(ctx.values())),
                  static_probes=dict(points=static, legends=static_legends),
                  physical_difference=dict(meaning='x_GR(t)-x_Newton(t), mesmo tempo coordenado; diferença física entre modelos, não erro numérico',
                                           points=difference, magnitude=summary([r['magnitude_m'] for r in difference])),
                  numerical_diagnostics=dict(grid=grid, internal_nodes=internal, summaries=diagnostics, legends=diagnostic_legends,
                    grid_origin='U reconstructed by coordinate radial-velocity projection multiplied by stable dT/ds; R from original result',
                    grid_reconstruction_tolerance=LIMITS['maximum_reconstruction_difference'],
                    internal_origin='Original R,U,phi,J and corresponding original proper-time nodes; no thinning or interpolation',
                    meaning='Signed dimensionless invariant residuals on the reference geodesic; no volumetric physical field'))
    encode(answer)
    return answer
