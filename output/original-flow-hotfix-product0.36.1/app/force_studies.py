"""Independent copies of guided experiments, with explicit conversion from a paused scene."""
from datetime import datetime, timezone
from collections import OrderedDict
from copy import deepcopy
from pathlib import Path
import hashlib
import json
import math
import re
import tempfile
import uuid

import forces


MODELS = ('gravity', 'electromagnetic', 'strong', 'weak', 'stellar')
ROOT = Path(__file__).resolve().parents[1] / 'user' / 'force-studies'
ID = re.compile('[0-9a-f]{32}')
# The command endpoint runs under the force job lock. Only readings issued by
# the simulator or checked against an archive can be attached to a new copy.
_samples = OrderedDict()


def remember(source):
    if source is None:
        return None
    token = uuid.uuid4().hex
    _samples[token] = deepcopy(source)
    if len(_samples) > 128:
        _samples.popitem(last=False)
    return dict(source, token=token)


def validate_sample(source, config):
    if (not isinstance(source,dict) or config['scenario']!='gravity' or
            source['mass_solar']!=config['parameters']['mass_solar'] or
            source['gm_m3_s2']/source['nominal_gm_m3_s2']!=source['mass_solar'] or
            source['nominal_gm_m3_s2']!=forces.GM_SUN or
            not isinstance(source['body_id'],str) or not isinstance(source['name'],str) or
            not isinstance(source['system_id'],str) or type(source['revision']) is not int or
            source['revision']<0 or not math.isfinite(source['time_s']) or source['time_s']<0):
        raise ValueError('A massa e sua origem não coincidem. Copie a massa de novo ou digite um valor.')


def checked(request):
    config = forces.normalize(request)
    if config['scenario'] not in MODELS:
        raise ValueError('Escolha um dos modelos disponíveis para cópia no laboratório.')
    return config


def sample_mass(request, state):
    p = state.get('physics')
    if state.get('mode') != 'experiment' or not p or not p.get('paused'):
        raise ValueError('Pause a cena no Laboratório para copiar a massa.')
    if any(request.get(k) != p[k] for k in ('system_id','edit_token','revision','time')):
        raise ValueError('A cena mudou. Confira o corpo e tente copiar de novo.')
    body = next((b for b in p['bodies'] if b['id']==request.get('body_id')), None)
    if not body:
        raise ValueError('Escolha um corpo presente na cena.')
    gm = body['mass'] * p['physical_scale']['nominal_GM_unit_m3_s2']
    ratio = gm / forces.GM_SUN
    _,low,high,_ = forces.SCENARIOS['gravity']['parameters']['mass_solar']
    if not math.isfinite(ratio) or not low <= ratio <= high:
        raise ValueError('Massa fora da faixa de 0,2 a 3 massas solares. Escolha outra fonte ou digite um valor.')
    epoch = (p.get('atlas_initial') or {}).get('source',{}).get('epoch',{}).get('utc')
    source = dict(mass_solar=ratio, body_id=body['id'], name=body['name'], gm_m3_s2=gm,
                  nominal_gm_m3_s2=forces.GM_SUN, initial_utc=epoch, system_id=p['system_id'],
                  revision=p['revision'], time_s=p['time']*p['physical_scale']['time_unit_s'])
    return dict(ok=True, **remember(source))


def calculate(config):
    trial = forces.evaluate(config)
    default = forces.normalize({'scenario':config['scenario']})
    example = trial if default == config else forces.evaluate(default)
    return dict(ok=True, example=example, trial=trial)


def title(value):
    if not isinstance(value,str) or not 1 <= len(value.strip()) <= 64 or not value.isprintable():
        raise ValueError('Use um nome de 1 a 64 caracteres, sem quebras de linha.')
    return value.strip()


def save(folder, request):
    config = checked(request.get('configuration'))
    source = None
    if request.get('sample_token') is not None:
        token = request['sample_token']
        if not isinstance(token,str) or token not in _samples:
            raise ValueError('A amostra expirou. Volte às condições e copie a massa de novo.')
        source = _samples[token]
        validate_sample(source,config)
    fingerprint = hashlib.sha256(json.dumps(config, sort_keys=True, allow_nan=False).encode()).hexdigest()
    if fingerprint != request.get('configuration_sha256'):
        raise ValueError('A configuração mudou. Calcule a cópia antes de guardar.')
    identifier = uuid.uuid4().hex
    item = dict(id=identifier, name=title(request.get('name')), scenario=config['scenario'],
                created_utc=datetime.now(timezone.utc).isoformat())
    folder.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=folder) as temporary:
        ready = Path(temporary)/'copy'
        record = forces.save_configuration(config, ready)
        manifest = dict(item, conditions_sha256=record['manifest_sha256'], source=source)
        manifest['sha256'] = forces._record_hash(manifest)
        (ready/'study.json').write_text(json.dumps(manifest,ensure_ascii=False),encoding='utf8')
        ready.rename(folder/identifier)
    return dict(ok=True, item=item)


def read(folder, identifier):
    if not isinstance(identifier,str) or not ID.fullmatch(identifier):
        raise ValueError('Escolha uma cópia guardada.')
    path = folder/identifier
    try:
        meta = json.loads((path/'study.json').read_bytes())
        saved = json.loads((path/'latest.json').read_bytes())
        if not isinstance(meta,dict) or not isinstance(saved,dict):
            raise ValueError
        signature = meta.pop('sha256')
        if (forces._record_hash(meta) != signature or meta['id']!=identifier or
                saved['schema']!=3 or saved['manifest_sha256']!=meta['conditions_sha256'] or
                saved['configuration']['scenario']!=meta['scenario'] or meta['scenario'] not in MODELS or
                not isinstance(meta['created_utc'],str) or title(meta['name'])!=meta['name']):
            raise ValueError
        loaded = forces.load_configuration_record(path)
        source = meta.pop('source',None)
        if source is not None:
            validate_sample(source,loaded['configuration'])
        loaded['source'] = source
        return meta, loaded
    except (ValueError,KeyError,TypeError,OSError,ArithmeticError) as error:
        raise ValueError('Esta cópia está incompleta ou incompatível. Abra outra ou use o exemplo original.') from error


def command(request, state, folder=ROOT):
    op = request.get('action')
    if op=='mass':
        return sample_mass(request,state())
    if op=='calculate':
        return calculate(checked(request.get('configuration')))
    if op=='save':
        return save(folder,request)
    if op=='open':
        meta, loaded = read(folder,request.get('id'))
        return dict(calculate(loaded['configuration']), item=meta, restoration=loaded['restoration']['status'],
                    sample=remember(loaded['source']))
    if op=='list':
        items, invalid = [], 0
        for path in folder.iterdir() if folder.exists() else ():
            if not ID.fullmatch(path.name):
                continue
            try:
                items.append(read(folder,path.name)[0])
            except ValueError:
                invalid += 1
        items.sort(key=lambda item:item['created_utc'],reverse=True)
        return dict(ok=True, items=items, invalid=invalid)
    raise ValueError('Ação desconhecida nas cópias do laboratório.')
