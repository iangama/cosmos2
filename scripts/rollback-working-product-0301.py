"""Restore preserved selection and three owner entries only after normal app shutdown."""
from pathlib import Path
from importlib.machinery import SourceFileLoader
import hashlib
import json
import shutil

ROOT=Path(__file__).resolve().parents[1]


def main():
    preserve=SourceFileLoader('maps_preserve_rollback',str(ROOT/'scripts/preserve-working-maps-session-v1.py')).load_module()
    preserve.idle()
    saved=json.loads((ROOT/'evidence/maps-session-preservation-20261126b.json').read_text());assert saved['accepted']
    names=['config/local-working-product.json','Iniciar-Cosmos2.cmd','Abrir-Planetas.cmd','Abrir-Planetas-e-Luas.cmd']
    for n in names:
        row=next(r for r in saved['files'] if r['source']==n)
        source=ROOT/row['preserved'];assert hashlib.sha256(source.read_bytes()).hexdigest()==row['sha256']
        shutil.copy2(source,ROOT/n)
    print('Seleção e três entradas 0.30.0 restauradas; estados das duas versões preservados.')


if __name__=='__main__':main()
