"""Atomic, explicit SI interventions using the existing guarded body editor.

This module changes initial conditions. Gravity and its integrator remain owned
by Session. Layers never become forces through this composition interface.
"""
import copy
import math
import uuid

from body_registry import name, phases_si
from physics import PHYSICAL_SCALE as UNITS

GUARD_KEYS = {'system_id', 'edit_token', 'revision', 'expected_time', 'frame'}
MAX_OPERATIONS = 16


def finite(value, label):
    if type(value) not in (int, float) or not math.isfinite(value):
        raise ValueError(label + ' deve ser um número finito.')
    return value


def plan(session, request):
    if not isinstance(request, dict) or set(request) != GUARD_KEYS | {'command', 'label', 'operations'}:
        raise ValueError('Informe a fase, o nome e a lista exata de alterações.')
    if request['command'] != 'compose_interventions':
        raise ValueError('Comando de composição inválido.')
    session._expect(request)
    label = name(request['label'])
    steps = request['operations']
    if not isinstance(steps, list) or not 1 <= len(steps) <= MAX_OPERATIONS:
        raise ValueError('Combine de1 a16 alterações no mesmo instante.')
    if session._cloud is not None or session._tides is not None:
        raise ValueError('Desative a nuvem de teste ou a maré material antes de alterar as fontes.')
    bodies = {b['id']: b for b in session.state()['bodies']}
    proposed = {}
    for step in steps:
        if not isinstance(step, dict) or step.get('body_id') not in bodies:
            raise ValueError('Escolha um corpo ativo para cada alteração.')
        identifier = step['body_id']
        body = bodies[identifier]
        if identifier not in proposed:
            proposed[identifier] = dict(
                body=identifier,
                mass_kg=body['mass'] * UNITS['mass_unit_kg'],
                position_m=[v * UNITS['length_unit_m'] for v in body['position']],
                velocity_m_s=[v * UNITS['velocity_unit_m_s'] for v in body['velocity']])
        target = proposed[identifier]
        if step.get('kind') == 'mass_factor':
            if set(step) != {'kind', 'body_id', 'factor'}:
                raise ValueError('A mudança de massa exige corpo e fator exatos.')
            factor = finite(step['factor'], 'O fator de massa')
            if not 0 < factor <= 1e6:
                raise ValueError('O fator de massa deve ser maior que zero e até1 milhão.')
            target['mass_kg'] *= factor
        elif step.get('kind') == 'velocity_delta':
            if set(step) != {'kind', 'body_id', 'delta_m_s'}:
                raise ValueError('O impulso exige corpo e três componentes de velocidade.')
            delta = step['delta_m_s']
            if not isinstance(delta, list) or len(delta) != 3:
                raise ValueError('Informe Δvx, Δvy e Δvz em m/s.')
            target['velocity_m_s'] = [v + finite(d, 'Cada componente do impulso')
                                      for v, d in zip(target['velocity_m_s'], delta, strict=True)]
        else:
            raise ValueError('Escolha fator de massa ou impulso de velocidade.')
        # The scientific editor's exact mass, position and velocity domain applies.
        phases_si(target)
    return label, copy.deepcopy(steps), proposed


def apply(session, request):
    label, steps, proposed = plan(session, request)
    initial_revision = session.revision
    group = dict(id=uuid.uuid4().hex, label=label, time=session.sim.t,
                 frame=session.contract()['frame'], operations=steps,
                 body_ids=list(proposed), revision_before=initial_revision,
                 revision_after=initial_revision + len(proposed))
    # set_body replaces its simulation and conservation reference. Only the
    # intervention list needs a private copy before invoking those methods.
    trial = copy.copy(session)
    trial.interventions = copy.deepcopy(session.interventions)
    for target in proposed.values():
        guard = dict(system_id=trial.system_id, edit_token=trial.edit_token,
                     revision=trial.revision, expected_time=trial.sim.t,
                     frame=trial.contract()['frame'])
        event = trial.set_body({**guard, **target})
        event['experiment_group'] = copy.deepcopy(group)
    # No live pointer/list/reference changes until every body has been admitted.
    for key in ('sim', 'initial_energy', 'revision', 'interventions', '_j2', 'conservation_reference'):
        setattr(session, key, getattr(trial, key))
    events = session.interventions[initial_revision:]
    return dict(group=group, changes=len(events),
                external_mass_delta_kg=sum(e['external_mass_delta_kg'] for e in events),
                external_energy_delta_J=sum(e['external_energy_delta_J'] for e in events),
                external_momentum_delta_kg_m_s=[sum(e['external_momentum_delta_kg_m_s'][k] for e in events) for k in range(3)],
                policy='Explicit simultaneous external interventions; fixed frame; reciprocal Newtonian evolution remains owned by Session.')


def summary(session):
    groups = {}
    for event in session.interventions:
        group = event.get('experiment_group')
        if isinstance(group, dict) and isinstance(group.get('id'), str):
            groups[group['id']] = group
    return dict(maximum_operations=MAX_OPERATIONS, groups=copy.deepcopy(list(groups.values())[-8:]),
                scope='Changes at the current paused instant; scheduled future events are not enabled.')
