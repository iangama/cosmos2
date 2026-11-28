"""Restore0.31.1 selection and three original entries, only with no live app/server."""
from importlib.machinery import SourceFileLoader
from pathlib import Path
import hashlib
import json
import shutil

ROOT=Path(__file__).resolve().parents[1]


def main():
    preserve=SourceFileLoader('gaia_layer_rollback_idle',str(ROOT/'scripts/preserve-working-stars-layer-session-v1.py')).load_module()
    preserve.idle()
    saved=json.loads((ROOT/'evidence/stars-layer-session-preservation-20261128a.json').read_text())
    assert saved['accepted'] and saved['completed']
    for name in ['config/local-working-product.json','Iniciar-Cosmos2.cmd','Abrir-Planetas.cmd','Abrir-Planetas-e-Luas.cmd']:
        row=next(r for r in saved['files'] if r['source']==name);source=ROOT/row['preserved']
        assert hashlib.sha256(source.read_bytes()).hexdigest()==row['sha256'];shutil.copy2(source,ROOT/name)
    print('Seleção e três entradas0.31.1 restauradas; arquivos de ambas as versões preservados.')


if __name__=='__main__':main()
