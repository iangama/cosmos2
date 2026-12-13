"""Lazy integrity validation and thread-local read-only queries for the Gaia data browser."""
from pathlib import Path
import json
import sqlite3
import threading

from star_catalogue import Catalogue,identifier


class Unavailable(ValueError):
    pass


class Browser:
    def __init__(self,folder):
        self.folder=Path(folder).resolve()
        self.lock=threading.RLock()
        self.phase='idle';self.message='Catálogo aguardando consulta.';self.metadata=None;self.signature=None

    def _signature(self):
        return tuple((path.stat().st_size,path.stat().st_mtime_ns) for path in
                     [self.folder/'index.json',self.folder/'catalogue.sqlite3'])

    def _validate(self):
        catalogue=None
        try:
            before=self._signature();catalogue=Catalogue(self.folder);metadata=catalogue.manifest
            assert catalogue.connection.execute('SELECT COUNT(*) FROM stars').fetchone()[0]==100000
            catalogue.close();catalogue=None
            assert self._signature()==before
            with self.lock:
                self.metadata=metadata;self.signature=before;self.phase='ready';self.message='Catálogo GaiaDR3 disponível.'
        except FileNotFoundError:
            with self.lock:self.phase='error';self.message='O pacote de dados GaiaDR3 não está disponível nesta instalação.'
        except Exception:
            with self.lock:self.phase='error';self.message='Não foi possível conferir o pacote GaiaDR3. Restaure o pacote e tente carregar novamente.'
        finally:
            if catalogue is not None:catalogue.close()

    def state(self,reload=False):
        with self.lock:
            if self.phase=='idle' or (reload and self.phase!='loading'):
                self.phase='loading';self.message='Conferindo e preparando o catálogo GaiaDR3…'
                threading.Thread(target=self._validate,daemon=True,name='gaia-readonly-validation').start()
            return dict(phase=self.phase,message=self.message,records=100000 if self.phase=='ready' else None,
                        epoch=dict(julian_year=2016.0,scale='TCB'),frame='ICRS')

    def _connection(self):
        self.state()
        with self.lock:
            if self.phase!='ready':raise Unavailable(self.message)
            try:unchanged=self._signature()==self.signature
            except OSError:unchanged=False
            if not unchanged:
                self.phase='error';self.message='O pacote GaiaDR3 mudou desde a conferência. Carregue o catálogo novamente.'
                raise Unavailable(self.message)
        connection=sqlite3.connect((self.folder/'catalogue.sqlite3').as_uri()+'?mode=ro',uri=True)
        connection.execute('PRAGMA query_only=ON')
        return connection

    def page(self,query='',offset=0,limit=20):
        if type(query) is not str or len(query)>80 or type(offset) is not int or not 0<=offset<100000 or type(limit) is not int or not 1<=limit<=100:
            raise ValueError('Consulta inválida. Use até80caracteres e uma página do catálogo.')
        term=query.strip()
        if term.startswith('gaia:dr3:'):term=term[len('gaia:dr3:'):]
        where='';parameters=[]
        if term:
            prefix=term.replace('\\','\\\\').replace('%','\\%').replace('_','\\_')+'%'
            where=" WHERE source_id LIKE ? ESCAPE '\\' OR designation LIKE ? ESCAPE '\\'";parameters=[prefix,prefix]
        connection=self._connection()
        try:
            count=connection.execute('SELECT COUNT(*) FROM stars'+where,parameters).fetchone()[0]
            rows=connection.execute('SELECT payload FROM stars'+where+' ORDER BY ordinal LIMIT ? OFFSET ?',parameters+[limit,offset]).fetchall()
            records=[json.loads(row[0]) for row in rows]
            return dict(ok=True,total=count,offset=offset,limit=limit,rows=[dict(id=row['id'],source_id=row['source_values']['source_id'],
                designation=row['source_values']['designation'],distance_pc=row['position_estimate']['distance_pc'],
                formal_sigma_pc=row['position_estimate']['formal_radial_sigma_pc'],g_mag=row['source_values']['phot_g_mean_mag']) for row in records])
        finally:connection.close()

    def get(self,source):
        if isinstance(source,str) and source.startswith('gaia:dr3:'):source=source[len('gaia:dr3:'):]
        source=identifier(source)
        connection=self._connection()
        try:
            row=connection.execute('SELECT payload FROM stars WHERE source_id=?',(source,)).fetchone()
            if row is None:return None
            return dict(ok=True,record=json.loads(row[0]),epoch=self.metadata['epoch'],frame=self.metadata['frame'],
                units=self.metadata['units'],method=self.metadata['position_method'],sigma_method=self.metadata['sigma_method'],
                attribution=self.metadata['attribution'],source_urls=self.metadata['source_urls'])
        finally:connection.close()
