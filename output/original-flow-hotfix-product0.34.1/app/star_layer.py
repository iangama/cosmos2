"""Explicit, recoverable Gaia scene layer; never changes camera, clock or physics."""
from pathlib import Path
import copy
import hashlib
import json
import logging
import os
import threading
import time

NODE = 'CosmosGaiaDR3Fixed2016'
ORIGINALS = ('CatalogStars', 'MilkyWaySky')
MANIFEST_SHA256 = 'b03589152f7ebbd5e6b2acb76243f0839ca14b57f1b79d34e946d77e08367e5c'


def literal(value):
    if isinstance(value, str):
        return json.dumps(value, ensure_ascii=True)
    if type(value) is bool:
        return str(value).lower()
    raise ValueError('Valor de controle inválido.')


class Layer:
    def __init__(self, atlas, folder=None, journal=None, timeout=25):
        product = Path(__file__).resolve().parents[1]
        self.atlas = atlas
        self.folder = Path(folder or product / 'data/stars-gaia-scene').resolve()
        self.journal = Path(journal or product / 'star-layer-session.json')
        self.timeout = timeout
        self.lock = threading.RLock()
        self.worker = None
        self.saved = None
        self.phase = 'idle'
        self.message = 'A camada Gaia ainda não foi carregada.'
        self.count = None
        self.visible = False
        self.recovery_required = self.journal.exists()
        if self.recovery_required:
            self.phase = 'error'
            self.message = 'Há uma camada de uma sessão anterior. Use Sair e restaurar céu antes de carregar novamente.'

    def status(self):
        with self.lock:
            return dict(ok=True, phase=self.phase, message=self.message,
                        busy=self.phase in ('loading', 'restoring', 'updating'),
                        active=self.saved is not None or self.recovery_required,
                        recovery_required=self.recovery_required, count=self.count,
                        visible=self.visible, epoch='J2016.0 TCB', frame='GALACTIC',
                        origin='Baricentro do Sistema Solar', unit='m')

    def _lua(self, code):
        with self.atlas.lock:
            return self.atlas._lua(code)

    def _native(self):
        return self._lua('''local r={originals={}};
          for _,name in ipairs({"CatalogStars","MilkyWaySky"}) do
            if not openspace.hasSceneGraphNode(name) then error("Camada original ausente") end;
            r.originals[name]=openspace.propertyValue("Scene."..name..".Renderable.Enabled");
          end;
          r.exists=openspace.hasSceneGraphNode("CosmosGaiaDR3Fixed2016");
          if r.exists then
            r.visible=openspace.propertyValue("Scene.CosmosGaiaDR3Fixed2016.Renderable.Enabled");
            local ok,n=pcall(openspace.propertyValue,"Scene.CosmosGaiaDR3Fixed2016.Renderable.NumberOfDataPoints");
            if ok then r.count=n end;
          end;
          return r''')

    def _check_originals(self, originals):
        if not isinstance(originals, dict) or set(originals) != set(ORIGINALS) or any(type(v) is not bool for v in originals.values()):
            raise ValueError('Não foi possível conferir as camadas anteriores do céu.')

    def _validate(self):
        raw = (self.folder / 'scene.json').read_bytes()
        if hashlib.sha256(raw).hexdigest() != MANIFEST_SHA256:
            raise ValueError('Manifesto de posições Gaia alterado.')
        manifest = json.loads(raw)
        expected = dict(rows=100000, frame='GALACTIC', origin='Solar System Barycenter',
                        epoch=dict(julian_year=2016.0, scale='TCB'), unit='m',
                        file='stars.csv', asset='gaia-fixed.asset')
        if any(manifest.get(k) != v for k, v in expected.items()):
            raise ValueError('Pacote de posições Gaia incompatível.')
        for name, field in [('stars.csv', 'file_sha256'), ('gaia-fixed.asset', 'asset_sha256')]:
            if hashlib.sha256((self.folder / name).read_bytes()).hexdigest() != manifest.get(field):
                raise ValueError('Pacote de posições Gaia alterado.')

    def _write_journal(self, originals):
        self._check_originals(originals)
        value = dict(schema=1, node=NODE, originals=originals,
                     asset=(self.folder / 'gaia-fixed.asset').as_posix())
        self.journal.parent.mkdir(parents=True, exist_ok=True)
        temporary = self.journal.with_suffix('.tmp')
        with temporary.open('w', encoding='utf8') as stream:
            json.dump(value, stream, ensure_ascii=True, allow_nan=False)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, self.journal)
        with self.lock:
            self.saved = copy.deepcopy(originals)

    def _read_journal(self):
        value = json.loads(self.journal.read_text(encoding='utf8'))
        if set(value) != {'schema', 'node', 'originals', 'asset'} or value['schema'] != 1 or value['node'] != NODE or value['asset'] != (self.folder / 'gaia-fixed.asset').as_posix():
            raise ValueError('O registro de restauração da camada é incompatível.')
        self._check_originals(value['originals'])
        return value['originals']

    def _wait(self, condition):
        deadline = time.monotonic() + self.timeout
        while True:
            native = self._native()
            if condition(native):
                return native
            if time.monotonic() >= deadline:
                raise TimeoutError('O renderizador ainda não confirmou a camada Gaia.')
            time.sleep(.07)

    def _restore(self):
        originals = self._read_journal()
        code = 'openspace.asset.remove(' + literal((self.folder / 'gaia-fixed.asset').as_posix()) + ');'
        for name, enabled in originals.items():
            code += 'openspace.setPropertyValueSingle(' + literal('Scene.' + name + '.Renderable.Enabled') + ',' + literal(enabled) + ');'
        self._lua(code + 'return {queued=true}')
        self._wait(lambda n: not n['exists'] and n['originals'] == originals)
        self.journal.unlink()
        with self.lock:
            self.saved = None
            self.recovery_required = False
            self.count = None
            self.visible = False

    def _load(self):
        self._validate()
        before = self._native()
        self._check_originals(before['originals'])
        if before['exists']:
            raise ValueError('Já existe uma camada Gaia sem registro de restauração. Feche e reabra o simulador.')
        self._write_journal(before['originals'])
        self._lua('openspace.asset.add(' + literal((self.folder / 'gaia-fixed.asset').as_posix()) + ');return {queued=true}')
        self._wait(lambda n: n['exists'] and n.get('count') == 100000 and not n.get('visible'))
        # Fixed angular display cap; no stellar radius or photometric encoding.
        code = 'openspace.setPropertyValueSingle("Scene.' + NODE + '.Renderable.Sizing.EnableMaxSizeControl",true);'
        code += 'openspace.setPropertyValueSingle("Scene.' + NODE + '.Renderable.Sizing.MaxSize",0.06);'
        code += 'openspace.setPropertyValueSingle("Scene.' + NODE + '.Renderable.Sizing.ScaleExponent",18);'
        code += 'openspace.setPropertyValueSingle("Scene.' + NODE + '.Renderable.Enabled",true);'
        for name in ORIGINALS:
            code += 'openspace.setPropertyValueSingle("Scene.' + name + '.Renderable.Enabled",false);'
        self._lua(code + 'return {queued=true}')
        self._wait(lambda n: n['exists'] and n.get('count') == 100000 and n.get('visible') is True and n['originals'] == dict.fromkeys(ORIGINALS, False))
        with self.lock:
            self.count = 100000
            self.visible = True

    def _visibility(self, visible):
        self._lua('openspace.setPropertyValueSingle("Scene.' + NODE + '.Renderable.Enabled",' + literal(visible) + ');return {queued=true}')
        self._wait(lambda n: n['exists'] and n.get('count') == 100000 and n.get('visible') is visible and n['originals'] == dict.fromkeys(ORIGINALS, False))
        with self.lock:
            self.visible = visible

    def _run(self, action, visible):
        try:
            if action == 'load':
                self._load()
                phase, message = 'ready', '100.000 posições Gaia confirmadas na cena · J2016.0 TCB.'
            elif action == 'visibility':
                self._visibility(visible)
                phase, message = 'ready', 'Camada Gaia visível.' if visible else 'Camada Gaia oculta. O céu anterior será devolvido ao sair.'
            else:
                self._restore()
                phase, message = 'idle', 'Camada Gaia removida; as duas camadas anteriores do céu foram restauradas.'
            with self.lock:
                self.phase, self.message = phase, message
        except Exception:
            logging.exception('Falha na operação da camada Gaia: %s', action)
            recovered = False
            if action == 'load' and self.journal.exists():
                try:
                    self._restore()
                    recovered = True
                except Exception:
                    pass
            with self.lock:
                self.recovery_required = self.journal.exists()
                self.phase = 'error'
                if self.recovery_required:
                    self.message = 'Não foi possível confirmar a camada. Use Sair e restaurar céu; mantenha o simulador aberto durante a recuperação.'
                elif action == 'load':
                    self.message = 'Não foi possível carregar as posições Gaia. ' + ('O céu anterior foi restaurado. ' if recovered else '') + 'Confira o pacote de dados e tente carregar novamente.'
                else:
                    self.message = 'Não foi possível confirmar a alteração. Confira a conexão com o simulador e tente novamente.'

    def command(self, request):
        action = request.get('action')
        if action not in ('load', 'visibility', 'restore') or set(request) != ({'action', 'visible'} if action == 'visibility' else {'action'}):
            raise ValueError('Comando da camada Gaia inválido.')
        if action == 'visibility' and type(request['visible']) is not bool:
            raise ValueError('Escolha se a camada Gaia deve ficar visível.')
        with self.lock:
            state = self.status()
            if state['busy']:
                raise ValueError('Aguarde a confirmação da camada Gaia.')
            if action == 'load' and state['active']:
                raise ValueError('Saia da camada atual e restaure o céu antes de carregar novamente.')
            if action == 'visibility' and (self.phase != 'ready' or self.recovery_required):
                raise ValueError('Carregue a camada Gaia antes de mudar sua visibilidade.')
            if action == 'restore' and not state['active']:
                return state
            self.phase = dict(load='loading', visibility='updating', restore='restoring')[action]
            self.message = dict(load='Conferindo e carregando 100 mil posições Gaia…', visibility='Confirmando a visibilidade da camada…', restore='Removendo Gaia e restaurando o céu anterior…')[action]
            self.worker = threading.Thread(target=self._run, args=(action, request.get('visible')), daemon=True, name='gaia-scene-layer')
            self.worker.start()
            return self.status()

    def close(self):
        if self.worker is not None:
            self.worker.join(timeout=self.timeout + 7)
        if self.worker is not None and self.worker.is_alive():
            raise RuntimeError('A camada Gaia ainda está encerrando; registro de recuperação preservado.')
        if self.journal.exists():
            self._restore()
