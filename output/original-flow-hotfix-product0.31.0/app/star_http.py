"""Read-only GaiaDR3 routes; integrity work starts only when the catalogue is opened."""
from pathlib import Path
import re
import sqlite3
from urllib.parse import parse_qs

from star_browser import Browser,Unavailable


class Routes:
    def __init__(self,folder=None):
        self.browser=Browser(folder or Path(__file__).resolve().parents[1]/'data/stars-gaia-dr3')

    def query(self,parsed):
        if not parsed.path.startswith('/api/stars/'):
            return None
        try:
            fields=parse_qs(parsed.query,keep_blank_values=True,strict_parsing=True,max_num_fields=4)
            if any(len(values)!=1 for values in fields.values()):
                raise ValueError('Informe cada parâmetro da consulta apenas uma vez.')
            fields={name:values[0] for name,values in fields.items()}
            if parsed.path=='/api/stars/state':
                if set(fields)-{'reload'} or ('reload' in fields and fields['reload']!='1'):
                    raise ValueError('Pedido de carregamento inválido.')
                return self.browser.state(reload=fields.get('reload')=='1'),200
            if parsed.path=='/api/stars/search':
                if set(fields)-{'q','offset','limit'}:
                    raise ValueError('Use a busca por identificador ou designação Gaia DR3.')
                numbers={}
                for name,default in [('offset','0'),('limit','20')]:
                    value=fields.get(name,default)
                    if not re.fullmatch('0|[1-9][0-9]{0,5}',value):
                        raise ValueError('Número de página ou tamanho de consulta inválido.')
                    numbers[name]=int(value)
                return self.browser.page(fields.get('q',''),**numbers),200
            if parsed.path=='/api/stars/source':
                if set(fields)!={'id'}:
                    raise ValueError('Informe um identificador Gaia DR3 completo.')
                result=self.browser.get(fields['id'])
                if result is None:
                    return dict(ok=False,error='Fonte não encontrada neste recorte do Gaia DR3. Confira o identificador ou volte à lista.'),404
                return result,200
            return dict(ok=False,error='Consulta do catálogo não encontrada.'),404
        except Unavailable as error:
            return dict(ok=False,error=str(error)),503
        except ValueError as error:
            return dict(ok=False,error=str(error)),400
        except (OSError,sqlite3.Error):
            return dict(ok=False,error='Não foi possível ler o catálogo Gaia DR3. Carregue o catálogo novamente e repita a consulta.'),503

