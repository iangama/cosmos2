"""Frozen Gaia DR3 subset; catalog identity and epoch remain explicit."""
from pathlib import Path
import hashlib

ROOT = Path(__file__).resolve().parents[1]
ENDPOINT = 'https://gaia.ari.uni-heidelberg.de/tap/sync'
COLUMNS = ['source_id','solution_id','designation','ref_epoch','ra','ra_error','dec','dec_error',
    'parallax','parallax_error','parallax_over_error','ruwe','astrometric_params_solved',
    'pmra','pmra_error','pmdec','pmdec_error','radial_velocity','radial_velocity_error',
    'phot_g_mean_mag','phot_bp_mean_mag','phot_rp_mean_mag','bp_rp',
    'ra_dec_corr','ra_parallax_corr','ra_pmra_corr','ra_pmdec_corr','dec_parallax_corr',
    'dec_pmra_corr','dec_pmdec_corr','parallax_pmra_corr','parallax_pmdec_corr','pmra_pmdec_corr']
QUERY = ('SELECT TOP 100000 '+','.join(COLUMNS)+' FROM gaiadr3.gaia_source '
    'WHERE parallax > 5 AND parallax_over_error >= 50 AND ruwe < 1.4 '
    'AND astrometric_params_solved IN (31,95) AND phot_g_mean_mag IS NOT NULL '
    'ORDER BY parallax DESC,source_id ASC')
PARAMETERS = dict(REQUEST='doQuery', LANG='ADQL', FORMAT='CSV', MAXREC='100001', QUERY=QUERY)
LIMITS = dict(rows=100000, response_bytes=96*2**20, raw_plus_index_bytes=256*2**20,
              reference_rows=64, relative_science_error=2e-14)
sha = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()


def sources():
    return {path.relative_to(ROOT).as_posix(): sha(path) for path in
            [Path(__file__), ROOT/'C2-04-ESTRELAS-CONTRATO-20261127.md']}
