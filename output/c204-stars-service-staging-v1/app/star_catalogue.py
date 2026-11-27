"""Gaia DR3 records at J2016.0 TCB; positions are labeled inverse-parallax estimates."""
from pathlib import Path
import csv
import hashlib
import json
import math
import re
import sqlite3

COLUMNS = ['source_id','solution_id','designation','ref_epoch','ra','ra_error','dec','dec_error',
    'parallax','parallax_error','parallax_over_error','ruwe','astrometric_params_solved',
    'pmra','pmra_error','pmdec','pmdec_error','radial_velocity','radial_velocity_error',
    'phot_g_mean_mag','phot_bp_mean_mag','phot_rp_mean_mag','bp_rp',
    'ra_dec_corr','ra_parallax_corr','ra_pmra_corr','ra_pmdec_corr','dec_parallax_corr',
    'dec_pmra_corr','dec_pmdec_corr','parallax_pmra_corr','parallax_pmdec_corr','pmra_pmdec_corr']
TEXT_IDS = {'source_id', 'solution_id'}
REQUIRED = {'ref_epoch','ra','ra_error','dec','dec_error','parallax','parallax_error',
            'parallax_over_error','ruwe','phot_g_mean_mag'}
FORMAT = 'c204.gaia-star-index/0.1.0'
UNITS = dict(angles='deg', parallax='mas', position='pc', proper_motion='mas/Julian_year', radial_velocity='km/s')
sha = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()


def identifier(value):
    if not isinstance(value, str) or not re.fullmatch('[1-9][0-9]{0,18}', value) or int(value) > 2**63-1:
        raise ValueError('Identificador Gaia deve ser texto decimal canônico de64bits.')
    return value


def number(value, required=False):
    if value == '':
        if required:
            raise ValueError('Dado obrigatório ausente.')
        return None
    result = float(value)
    if not math.isfinite(result):
        raise ValueError('Número não finito no catálogo.')
    return result


def parse_record(raw):
    if set(raw) != set(COLUMNS):
        raise ValueError('Colunas inesperadas ou incompletas.')
    values = {}
    for name, value in raw.items():
        if not isinstance(value, str):
            raise ValueError('Linha CSV incompleta.')
        if name in TEXT_IDS:
            values[name] = identifier(value)
        elif name == 'designation':
            values[name] = value
        elif name == 'astrometric_params_solved':
            if value not in {'31','95'}:
                raise ValueError('Solução astrométrica fora do recorte.')
            values[name] = int(value)
        else:
            values[name] = number(value, name in REQUIRED)
    if values['designation'] != 'Gaia DR3 '+values['source_id']:
        raise ValueError('Designação/release não corresponde ao identificador.')
    if values['ref_epoch'] != 2016.0:
        raise ValueError('Época diferente deJ2016.0 TCB.')
    ra, dec, parallax, error = (values[name] for name in ['ra','dec','parallax','parallax_error'])
    if not (0 <= ra < 360 and -90 <= dec <= 90 and parallax > 5 and error > 0 and
            values['parallax_over_error'] >= 50 and 0 < values['ruwe'] < 1.4):
        raise ValueError('Coordenadas, paralaxe ou qualidade fora do recorte.')
    if not math.isclose(parallax/error, values['parallax_over_error'], rel_tol=5e-7, abs_tol=2e-6):
        raise ValueError('Razão paralaxe/erro diverge dos dados publicados.')
    for name, value in values.items():
        if value is not None and name.endswith('_error') and name != 'parallax_over_error' and value < 0:
            raise ValueError('Incerteza negativa.')
        if value is not None and name.endswith('_corr') and not -1 <= value <= 1:
            raise ValueError('Correlação fora de[−1,1].')
    distance = 1000/parallax
    alpha, delta = math.radians(ra), math.radians(dec)
    position = [distance*math.cos(delta)*math.cos(alpha), distance*math.cos(delta)*math.sin(alpha), distance*math.sin(delta)]
    return dict(id='gaia:dr3:'+values['source_id'], source_values=values,
        position_estimate=dict(distance_pc=distance, formal_radial_sigma_pc=1000*error/parallax**2, icrs_pc=position))


def records(path, expected_rows=100000):
    seen = set()
    previous = None
    count = 0
    with Path(path).open(encoding='utf-8-sig', newline='') as stream:
        reader = csv.DictReader(stream, strict=True)
        if reader.fieldnames != COLUMNS:
            raise ValueError('Cabeçalho CSV difere da receita.')
        for count, raw in enumerate(reader, 1):
            if count > 100000:
                raise ValueError('Catálogo excede100mil fontes.')
            row = parse_record(raw)
            source_id = row['source_values']['source_id']
            if source_id in seen:
                raise ValueError('Identificador duplicado.')
            seen.add(source_id)
            key = (-row['source_values']['parallax'], int(source_id))
            if previous is not None and key < previous:
                raise ValueError('Ordem da consulta não foi preservada.')
            previous = key
            yield count-1, row
    if expected_rows is not None and count != expected_rows:
        raise ValueError('Quantidade de fontes difere da receita.')


class Catalogue:
    def __init__(self, folder):
        self.folder = Path(folder).resolve()
        self.manifest = json.loads((self.folder/'index.json').read_text(encoding='utf8'))
        if self.manifest['format'] != FORMAT or self.manifest['rows'] != 100000:
            raise ValueError('Geração do índice incompatível.')
        if (self.manifest['frame'] != 'ICRS' or self.manifest['epoch'] != dict(julian_year=2016.0, scale='TCB') or
                self.manifest['units'] != UNITS or self.manifest['position_method'] != 'inverse_parallax' or
                self.manifest['sigma_method'] != 'linearized_formal_parallax_only'):
            raise ValueError('Unidades, época, referencial ou estimador incompatíveis.')
        path = self.folder/'catalogue.sqlite3'
        if sha(path) != self.manifest['database_sha256'] or sha(Path(__file__)) != self.manifest['adapter_sha256']:
            raise ValueError('Índice ou adaptador não corresponde à geração salva.')
        self.connection = sqlite3.connect(path.as_uri()+'?mode=ro', uri=True)
        self.connection.execute('PRAGMA query_only=ON')

    def close(self):
        self.connection.close()

    def get(self, source_id):
        if isinstance(source_id, str) and source_id.startswith('gaia:dr3:'):
            source_id = source_id[len('gaia:dr3:'):]
        source_id = identifier(source_id)
        result = self.connection.execute('SELECT payload FROM stars WHERE source_id=?', (source_id,)).fetchone()
        return json.loads(result[0]) if result else None

    def search(self, text, limit=20):
        if not isinstance(text, str) or not 1 <= len(text.strip()) <= 80 or type(limit) is not int or not 1 <= limit <= 100:
            raise ValueError('Informe até80caracteres e limite entre1e100.')
        prefix = text.strip()
        if prefix.startswith('gaia:dr3:'):
            prefix = prefix[len('gaia:dr3:'):]
        escaped = prefix.replace('\\','\\\\').replace('%','\\%').replace('_','\\_')+'%'
        rows = self.connection.execute("SELECT payload FROM stars WHERE source_id LIKE ? ESCAPE '\\' OR designation LIKE ? ESCAPE '\\' ORDER BY ordinal LIMIT ?",
                                       (escaped, escaped, limit)).fetchall()
        return [json.loads(row[0]) for row in rows]
