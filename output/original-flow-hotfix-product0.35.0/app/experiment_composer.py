"""Atomic, explicit SI interventions using the existing guarded body editor.

This module changes initial conditions. Gravity and its integrator remain owned
by Session. Layers never become forces through this composition interface.
"""
import copy
import math
import sys
import uuid

from body_registry import digest, name, phases_si, valid_system
from physics import PHYSICAL_SCALE as UNITS

GUARD_KEYS = {'system_id', 'edit_token', 'revision', 'expected_time', 'frame'}
MAX_OPERATIONS = 16
MAX_EVENTS = 32


def finite(value, label):
    if type(value) not in (int, float) or not -sys.float_info.max <= value <= sys.float_info.max:
        raise ValueError(label + ' deve ser um número finito.')
    return value


def validate_steps(steps, bodies):
    if not isinstance(steps, list) or not 1 <= len(steps) <= MAX_OPERATIONS:
        raise ValueError('Combine de 1 a 16 alterações no mesmo instante.')
    for step in steps:
        if not isinstance(step, dict) or not isinstance(step.get('body_id'), str) or step['body_id'] not in bodies:
            raise ValueError('Escolha um corpo ativo para cada alteração.')
        if step.get('kind') == 'mass_factor' and set(step) == {'kind', 'body_id', 'factor'}:
            if not 0 < finite(step['factor'], 'O fator de massa') <= 1e6:
                raise ValueError('Escolha um fator positivo de até 1 milhão.')
        elif step.get('kind') == 'velocity_delta' and set(step) == {'kind', 'body_id', 'delta_m_s'}:
            delta = step['delta_m_s']
            if not isinstance(delta, list) or len(delta) != 3:
                raise ValueError('Informe Δvx, Δvy e Δvz em m/s.')
            for value in delta:
                finite(value, 'Cada componente do impulso')
        else:
            raise ValueError('Confira os campos do fator de massa ou do impulso.')


def plan(session, request):
    if not isinstance(request, dict) or set(request) != GUARD_KEYS | {'command', 'label', 'operations'}:
        raise ValueError('Informe a fase, o nome e a lista exata de alterações.')
    if request['command'] != 'compose_interventions':
        raise ValueError('Comando de composição inválido.')
    session._expect(request)
    label = name(request['label'])
    steps = request['operations']
    if session._cloud is not None or session._tides is not None:
        raise ValueError('Desative a nuvem de teste ou a maré material antes de alterar as fontes.')
    bodies = {b['id']: b for b in session.state()['bodies']}
    validate_steps(steps, bodies)
    proposed = {}
    for step in steps:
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
            target['mass_kg'] *= step['factor']
        else:
            target['velocity_m_s'] = [v + d for v, d in zip(target['velocity_m_s'], step['delta_m_s'], strict=True)]
        # The scientific editor's exact mass, position and velocity domain applies.
        phases_si(target)
    return label, copy.deepcopy(steps), proposed


def apply(session, request, *, scheduled_id=None):
    label, steps, proposed = plan(session, request)
    initial_revision = session.revision
    group = dict(id=scheduled_id or uuid.uuid4().hex, label=label, time=session.sim.t,
                 frame=session.contract()['frame'], operations=steps,
                 body_ids=list(proposed), revision_before=initial_revision,
                 revision_after=initial_revision + len(proposed))
    if scheduled_id:
        group['scheduled'] = True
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


def restore_schedule(events, registry, now, interventions):
    if not isinstance(events, list) or len(events) > MAX_EVENTS:
        raise ValueError('Agenda inválida no arquivo.')
    bodies = {body['id'] for body in registry}
    used = {row['experiment_group']['id'] for row in interventions if 'experiment_group' in row}
    previous = None
    for event in events:
        if not isinstance(event, dict) or set(event) != {'id', 'time', 'label', 'operations'}:
            raise ValueError('Evento incompleto no arquivo.')
        identifier = valid_system(event['id'])
        instant = finite(event['time'], 'O instante')
        if identifier in used or instant < now or (previous is not None and instant <= previous):
            raise ValueError('Evento repetido, vencido ou fora de ordem no arquivo.')
        if not math.isfinite(instant * UNITS['time_unit_s']) or name(event['label']) != event['label']:
            raise ValueError('Confira o nome e o instante do evento.')
        validate_steps(event['operations'], bodies)
        used.add(identifier)
        previous = instant
    return copy.deepcopy(events)


def change_schedule(session, request):
    session._expect(request)
    events = session.scheduled_events
    if request.get('expected_schedule') != digest(events):
        raise ValueError('A agenda mudou. Confira os eventos antes de tentar novamente.')
    common = GUARD_KEYS | {'command', 'expected_schedule'}
    if request['command'] == 'cancel_event':
        if set(request) != common | {'event_id'}:
            raise ValueError('Selecione o evento a cancelar.')
        for index, event in enumerate(events):
            if event['id'] == request['event_id']:
                return events.pop(index)
        raise ValueError('O evento já saiu da agenda.')
    if request['command'] != 'schedule_interventions' or set(request) != common | {'time_s', 'label', 'operations'}:
        raise ValueError('Informe o instante e a lista de alterações a agendar.')
    if len(events) >= MAX_EVENTS:
        raise ValueError('A agenda contém 32 eventos. Cancele um evento ou avance a evolução.')
    instant = finite(request['time_s'], 'O instante') / UNITS['time_unit_s']
    if instant <= session.sim.t:
        raise ValueError('Escolha um instante em segundos após o tempo atual do experimento.')
    if any(event['time'] == instant for event in events):
        raise ValueError('Já existe um evento nesse instante. Reúna as mudanças em uma única lista.')
    guard = {key: request[key] for key in GUARD_KEYS}
    label, steps, _ = plan(session, dict(guard, command='compose_interventions',
                                         label=request['label'], operations=request['operations']))
    event = dict(id=uuid.uuid4().hex, time=instant, label=label, operations=steps)
    session.scheduled_events = sorted([*events, event], key=lambda item: item['time'])
    return copy.deepcopy(event)


def advance(session, target, heartbeat=None):
    """Limit each presentation step to the next event, including interrupted steps."""
    if not session.scheduled_events:
        return session.integrate(target, heartbeat=heartbeat)
    event = session.scheduled_events[0]
    stop = min(target, event['time'])
    if session.sim.t < stop:
        session.integrate(stop, heartbeat=heartbeat)
    if session.sim.t < event['time']:
        return
    if session.sim.t != event['time']:
        raise ValueError('Evolução além do evento. Restaure o ponto de partida.')
    request = dict(command='compose_interventions', label=event['label'], operations=event['operations'],
                   system_id=session.system_id, edit_token=session.edit_token, revision=session.revision,
                   expected_time=event['time'], frame=session.contract()['frame'])
    try:
        apply(session, request, scheduled_id=event['id'])
    except (ValueError, TypeError, RuntimeError, OverflowError) as error:
        raise ValueError(f'Evento “{event["label"]}” pendente. Corrija a fase ou cancele o evento. {error}') from error
    session.scheduled_events.pop(0)


def summary(session):
    groups = {}
    for event in session.interventions:
        group = event.get('experiment_group')
        if isinstance(group, dict) and isinstance(group.get('id'), str):
            groups[group['id']] = group
    return dict(maximum_operations=MAX_OPERATIONS, groups=copy.deepcopy(list(groups.values())[-8:]),
                events=copy.deepcopy(session.scheduled_events), schedule_digest=digest(session.scheduled_events),
                maximum_events=MAX_EVENTS, scope='Intervenções externas no tempo decorrido do experimento.')
