"""Presentation metadata for archived comparisons and frozen magnetic references."""
from functools import lru_cache
import json

import atlas
from body_registry import digest
from branch_store import IDENTITY
import earth_magnetism
import jupiter_magnetism


def comparison_names(storage, comparison):
    """Resolve names from the same two immutable manifests the worker compared."""
    for side in ('first', 'second'):
        record = comparison[side]
        identifier = record['id']
        if not IDENTITY.fullmatch(identifier):
            continue
        manifest_path = storage / 'branches' / identifier.split(':')[1] / 'latest.json'
        try:
            manifest = json.loads(manifest_path.read_bytes())
            saved_hash = manifest.pop('manifest_sha256')
            if saved_hash != record['checkpoint_manifest_sha256'] or digest(manifest) != saved_hash:
                continue
            names = {body['id']: body['name'] for body in manifest['registry']}
        except (OSError, ValueError, KeyError):
            continue
        for row in comparison['body_differences']:
            if row['id'] in names:
                row['name_in_' + side] = names[row['id']]


@lru_cache(maxsize=1)
def coverage():
    if earth_magnetism.sha(earth_magnetism.ACQUISITION) != earth_magnetism.ACQUISITION_SHA:
        raise ValueError('Não foi possível conferir a cobertura da orientação terrestre.')
    record = json.loads(earth_magnetism.ACQUISITION.read_bytes())['coverage']
    with atlas.LOCK:
        atlas.initialize()
        jovian = [atlas.SPICE.str2et(utc.removesuffix('Z')) for utc in jupiter_magnetism.APPLICATION_UTC]
    return {
        'IGRF14': (record['intervals_et_tdb_s'], record['intervals_utc']),
        'JRM33': ([jovian], [jupiter_magnetism.APPLICATION_UTC]),
    }


@lru_cache(maxsize=32)
def at_epoch(et):
    models = {name: {'compatible': any(start <= et <= end for start, end in intervals), 'intervals_utc': dates}
              for name, (intervals, dates) in coverage().items()}
    with atlas.LOCK:
        utc = atlas.SPICE.et2utc(et, 'ISOC', 6) + 'Z'
    return {'utc': utc, 'models': models, 'copy_utc': '2026-10-11T00:00:00Z'}


def layer_epoch(phase):
    if not phase or not phase['paused']:
        return None
    initial = phase.get('atlas_initial') or {}
    if initial.get('kind') != 'solar_four_physical_centers':
        return None
    et = initial['source']['epoch']['et_tdb_s'] + phase['time'] * phase['physical_scale']['time_unit_s']
    return {**at_epoch(et), 'system_id': phase['system_id'], 'revision': phase['revision'], 'time': phase['time']}
