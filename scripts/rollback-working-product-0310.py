"""Restore the preserved0.30.1 selection and original entries only while idle."""
from importlib.machinery import SourceFileLoader
from pathlib import Path
import hashlib
import json
import shutil

ROOT=Path(__file__).resolve().parents[1]


def main():
    preserve=SourceFileLoader('stars_idle_rollback',str(ROOT/'scripts/preserve-working-stars-session-v1.py')).load_module()
    preserve.idle()
    saved=json.loads((ROOT/'evidence/stars-session-preservation-20261127a.json').read_text())
    assert saved['accepted'] and saved['completed']
    names=['config/local-working-product.json','Iniciar-Cosmos2.cmd','Abrir-Planetas.cmd','Abrir-Planetas-e-Luas.cmd']
    for name in names:
        record=next(row for row in saved['files'] if row['source']==name)
        source=ROOT/record['preserved'];assert hashlib.sha256(source.read_bytes()).hexdigest()==record['sha256']
        shutil.copy2(source,ROOT/name)
    print('Seleção e três entradas0.30.1 restauradas; estados das versões preservados.')


if __name__=='__main__':main()
