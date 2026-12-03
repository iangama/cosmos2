"""Catalogue identity and double precision local anchor, with durable camera return."""
from pathlib import Path
import copy
import hashlib
import json
import logging
import math
import os
import re
import threading
import time

from star_catalogue import identifier
from star_scene_geometry import render_position, PARSEC_M
from star_layer import MANIFEST_SHA256

NODE='CosmosGaiaSelection2016'


def literal(value):
    if isinstance(value,str):return json.dumps(value,ensure_ascii=True)
    if type(value) is bool:return str(value).lower()
    if type(value) in (int,float) and math.isfinite(value):return format(value,'.17g')
    if isinstance(value,list):return '{'+','.join(literal(v) for v in value)+'}'
    if isinstance(value,dict) and all(re.fullmatch('[A-Za-z_][A-Za-z_0-9]*',k) for k in value):
        return '{'+','.join(k+'='+literal(v) for k,v in value.items())+'}'
    raise ValueError('Estado de posição inválido.')


def seal(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,ensure_ascii=True,allow_nan=False).encode()).hexdigest()


def vector(value):
    if isinstance(value,dict):value=[value[str(i)] for i in range(1,4)]
    if not isinstance(value,list) or len(value)!=3 or any(type(v) not in (int,float) or not math.isfinite(v) for v in value):
        raise ValueError('Posição ou orientação inválida.')
    return value


class Selection:
    def __init__(self,atlas,browser,layer,journal=None,timeout=25):
        self.atlas,self.browser,self.layer=atlas,browser,layer
        self.journal=Path(journal or Path(__file__).resolve().parents[1]/'star-selection-session.json')
        self.timeout=timeout;self.lock=threading.RLock();self.worker=None
        self.selected=None;self.view=None;self.distance_pc=None
        self.phase='idle';self.message='Selecione uma ficha Gaia para mostrar sua posição.'
        self.recovery_required=self.journal.exists()
        if self.recovery_required:
            self.phase='error';self.message='Há uma seleção anterior. Use Recuperar vista e limpar seleção antes de continuar.'

    def status(self):
        with self.lock:
            return dict(ok=True,phase=self.phase,message=self.message,busy=self.phase=='working',
                active=self.selected is not None or self.recovery_required,visiting=self.view is not None,
                recovery_required=self.recovery_required,selected=copy.deepcopy(self.selected),
                distance_pc=self.distance_pc,epoch='J2016.0 TCB',frame='GALACTIC')

    def _lua(self,code):
        with self.atlas.lock:return self.atlas._lua(code)

    def _native(self):
        value=self._lua('''local n=openspace.navigation.getNavigationState("Root");
          local r={navigation=n,et=openspace.time.currentTime(),utc=openspace.time.UTC(),
            paused=openspace.time.isPaused(),rate=openspace.time.deltaTime(),flying=openspace.navigation.isFlying(),
            follow=openspace.propertyValue("NavigationHandler.OrbitalNavigator.FollowAnchorNodeRotation"),
            exists=openspace.hasSceneGraphNode("CosmosGaiaSelection2016")};
          if r.exists then
            r.position=openspace.worldPosition("CosmosGaiaSelection2016");
            r.text=openspace.propertyValue("Scene.CosmosGaiaSelection2016.Renderable.Text");
          end;return r''')
        nav=value['navigation']
        for key in ['Position','Up']:nav[key]=vector(nav[key])
        return value

    def _wait(self,condition):
        end=time.monotonic()+self.timeout
        while True:
            native=self._native()
            if condition(native):return native
            if time.monotonic()>=end:raise TimeoutError('O Atlas ainda não confirmou a seleção ou a vista.')
            time.sleep(.06)

    def _write(self,selected,view):
        payload=dict(schema=1,node=NODE,selected=selected,view=view)
        envelope=dict(payload=payload,sha256=seal(payload))
        self.journal.parent.mkdir(parents=True,exist_ok=True);temporary=self.journal.with_suffix('.tmp')
        with temporary.open('w',encoding='utf8') as stream:
            json.dump(envelope,stream,ensure_ascii=True,allow_nan=False);stream.flush();os.fsync(stream.fileno())
        os.replace(temporary,self.journal)
        with self.lock:self.selected=copy.deepcopy(selected);self.view=copy.deepcopy(view)

    def _read(self):
        envelope=json.loads(self.journal.read_text(encoding='utf8'));payload=envelope['payload']
        if envelope['sha256']!=seal(payload) or set(payload)!={'schema','node','selected','view'} or payload['schema']!=1 or payload['node']!=NODE:
            raise ValueError('Registro de retorno da seleção incompatível.')
        selected=payload['selected'];self._validate_selected(selected)
        if payload['view'] is not None:self._validate_view(payload['view'])
        return payload

    def _validate_selected(self,value):
        if not isinstance(value,dict) or set(value)!={'id','designation','position_m','epoch','frame','origin'}:
            raise ValueError('Registro de seleção inválido.')
        source=value['id']
        if type(source) is not str or not source.startswith('gaia:dr3:') or 'gaia:dr3:'+identifier(source[9:])!=source:
            raise ValueError('Identificador de seleção inválido.')
        vector(value['position_m'])
        if type(value['designation']) is not str or not 1<=len(value['designation'])<=80 or value['epoch']!='J2016.0 TCB' or value['frame']!='GALACTIC' or value['origin']!='SSB':
            raise ValueError('Referencial ou rótulo da seleção incompatível.')

    def _validate_view(self,view):
        if not isinstance(view,dict) or set(view)!={'navigation','et','utc','paused','rate','follow'}:
            raise ValueError('Registro de vista inválido.')
        nav=view['navigation']
        if not isinstance(nav,dict) or set(nav)-{'Anchor','ReferenceFrame','Aim','Position','Up','Yaw','Pitch'} or nav.get('ReferenceFrame')!='Root':
            raise ValueError('Referencial da vista inválido.')
        if type(nav.get('Anchor')) is not str or not re.fullmatch('[A-Za-z][A-Za-z0-9_]*',nav['Anchor']) or nav['Anchor']==NODE:
            raise ValueError('Âncora de retorno inválida.')
        vector(nav['Position']);vector(nav['Up'])
        for key in ['Yaw','Pitch']:
            if key in nav and (type(nav[key]) not in (int,float) or not math.isfinite(nav[key])):raise ValueError('Orientação de retorno inválida.')
        for key in ['et','rate']:
            if type(view[key]) not in (int,float) or not math.isfinite(view[key]):raise ValueError('Relógio de retorno inválido.')
        if type(view['paused']) is not bool or type(view['follow']) is not bool or type(view['utc']) is not str:
            raise ValueError('Relógio ou acompanhamento de retorno inválido.')

    def _position_matches(self,native,selected):
        if not native.get('exists') or native.get('text')!='+ '+selected['designation']:return False
        actual=vector(native.get('position'));expected=selected['position_m']
        tolerance=max(.001,4*math.ulp(max(abs(v) for v in expected)))
        return math.dist(actual,expected)<=tolerance

    def _select(self,source):
        data=self.browser.get(source)
        if data is None:raise ValueError('Esta fonte não pertence ao recorte local Gaia.')
        raw=(self.layer.folder/'scene.json').read_bytes()
        if hashlib.sha256(raw).hexdigest()!=MANIFEST_SHA256:raise ValueError('Manifesto da cena Gaia alterado.')
        manifest=json.loads(raw);record=data['record']
        selected=dict(id=record['id'],designation=record['source_values']['designation'],
            position_m=render_position(record,manifest['rotation']),epoch='J2016.0 TCB',frame='GALACTIC',origin='SSB')
        self._validate_selected(selected)
        if selected['id']!=source:raise ValueError('O catálogo respondeu outra identidade.')
        state=self.layer.status()
        if not state['active']:
            self.layer.command(dict(action='load'))
            end=time.monotonic()+self.timeout+7
            while self.layer.status()['busy']:
                if time.monotonic()>end:raise TimeoutError('A camada Gaia ainda está carregando.')
                time.sleep(.08)
            state=self.layer.status()
        if state['phase']!='ready' or state['busy'] or state['recovery_required']:
            raise ValueError('Recupere a camada Gaia antes de selecionar uma posição.')
        native=self._native()
        if native['navigation']['Anchor']==NODE:raise ValueError('Recupere a vista antes de substituir a seleção.')
        if native['exists'] and not self.journal.exists():raise ValueError('Há uma seleção sem registro. Reabra o simulador antes de selecionar.')
        self._write(selected,None)
        code=''
        if native['exists']:
            code+='openspace.setPropertyValueSingle("Scene.'+NODE+'.Translation.Position",'+literal(selected['position_m'])+');'
            code+='openspace.setPropertyValueSingle("Scene.'+NODE+'.Renderable.Text",'+literal('+ '+selected['designation'])+');'
        else:
            node=dict(Identifier=NODE,Parent='Root',Transform=dict(Translation=dict(Type='StaticTranslation',Position=selected['position_m'])),
                Renderable=dict(Type='RenderableLabel',Text='+ '+selected['designation'],FontSize=36,Size=16,MinMaxSize=[14,20],
                    OrientationOption='Camera View Direction',EnableFading=False),
                GUI=dict(Name=selected['id'],Path='/Cosmos2/Estrelas',Focusable=False))
            code+='openspace.addSceneGraphNode('+literal(node)+');'
        self._lua(code+'return {queued=true}')
        self._wait(lambda n:self._position_matches(n,selected))

    def _visit(self,distance):
        saved=self._read();selected=saved['selected'];native=self._native()
        if not self._position_matches(native,selected):raise ValueError('A âncora não corresponde à fonte selecionada.')
        view=saved['view']
        if view is None:
            if native['flying']:raise ValueError('Conclua ou cancele a viagem atual antes de ver a posição Gaia.')
            view={k:copy.deepcopy(native[k]) for k in ['navigation','et','utc','paused','rate','follow']}
            self._validate_view(view);self._write(selected,view)
        nav=dict(Anchor=NODE,ReferenceFrame='Root',Position=[0,-distance*PARSEC_M,0],Up=[0,0,1],Yaw=0,Pitch=0)
        self._lua('openspace.pathnavigation.stopPath();openspace.time.setPause(true);openspace.time.setTime('+literal(view['et'])+');'
            'openspace.setPropertyValueSingle("NavigationHandler.OrbitalNavigator.FollowAnchorNodeRotation",false);'
            'openspace.navigation.setNavigationState('+literal(nav)+');return {queued=true}')
        self._wait(lambda n:n['navigation']['Anchor']==NODE and math.dist(n['navigation']['Position'],nav['Position'])<=distance*PARSEC_M*1e-12 and n['paused'] and abs(n['et']-view['et'])<=1e-6)
        with self.lock:self.distance_pc=distance

    def _return(self):
        saved=self._read();view=saved['view']
        if view is None:
            if not self._position_matches(self._native(),saved['selected']):raise ValueError('A seleção anterior não está confirmada na cena. Use Recuperar vista e limpar seleção.')
            self._write(saved['selected'],None)
            return
        nav=view['navigation']
        self._lua('openspace.pathnavigation.stopPath();openspace.time.setPause(true);openspace.time.setTime('+literal(view['et'])+');'
            'openspace.setPropertyValueSingle("NavigationHandler.OrbitalNavigator.FollowAnchorNodeRotation",'+literal(view['follow'])+');'
            'openspace.navigation.setNavigationState('+literal(nav)+');'
            'openspace.time.setDeltaTime('+literal(view['rate'])+');return {queued=true}')
        def confirmed(n):
            actual=n['navigation']
            return actual['Anchor']==nav['Anchor'] and actual.get('ReferenceFrame')==nav.get('ReferenceFrame') and actual.get('Aim')==nav.get('Aim') and abs(n['rate']-view['rate'])<=max(1e-12,abs(view['rate'])*1e-12) and math.dist(actual['Position'],nav['Position'])<=max(.01,math.hypot(*nav['Position'])*1e-12) and math.dist(actual['Up'],nav['Up'])<=1e-12 and all(abs(actual.get(k,0)-nav.get(k,0))<=1e-12 for k in ['Yaw','Pitch']) and abs(n['et']-view['et'])<=1e-6 and n['follow']==view['follow']
        self._wait(confirmed)
        self._lua('openspace.time.setPause('+literal(view['paused'])+');return {queued=true}')
        self._wait(lambda n:n['paused']==view['paused'])
        self._write(saved['selected'],None)
        with self.lock:self.distance_pc=None

    def _clear(self):
        owned=self.journal.exists()
        if owned:
            saved=self._read()
            if saved['view'] is not None:self._return()
        native=self._native()
        if native['exists'] and not owned:raise ValueError('Há uma seleção sem registro de propriedade. Reabra o simulador antes de limpar.')
        if native['navigation']['Anchor']==NODE:raise ValueError('A câmera ainda depende da seleção. Recupere a vista antes de limpar.')
        if native['exists']:
            self._lua('openspace.removeSceneGraphNode('+literal(NODE)+');return {queued=true}')
            self._wait(lambda n:not n['exists'])
        self.journal.unlink(missing_ok=True)
        with self.lock:self.selected=None;self.view=None;self.distance_pc=None

    def _run(self,action,request):
        try:
            if action=='select':self._select(request['id']);message='Posição selecionada e confirmada na cena. Use Pausar e ver posição para enquadrá-la.'
            elif action=='visit':self._visit(request['distance_pc']);message='Atlas pausado na posição Gaia · '+str(request['distance_pc']).replace('.',',')+' pc do marcador.'
            elif action=='return':self._return();message='Vista e relógio anteriores restaurados. A fonte permanece selecionada.'
            else:self._clear();message='Seleção removida; vista anterior recuperada.'
            with self.lock:self.phase='ready' if self.selected else 'idle';self.message=message;self.recovery_required=False
        except Exception:
            logging.exception('Falha na operação da seleção Gaia: %s',action)
            with self.lock:
                self.phase='error';self.recovery_required=self.journal.exists()
                self.message=('Não foi possível confirmar a alteração. Use Recuperar vista e limpar seleção antes de continuar.' if self.recovery_required else 'Não foi possível selecionar esta fonte. Confira o catálogo e a camada Gaia e tente novamente.')

    def command(self,request):
        action=request.get('action')
        expected=dict(select={'action','id'},visit={'action','distance_pc'},clear={'action'},**{'return':{'action'}})
        if type(action) is not str or action not in expected or set(request)!=expected[action]:raise ValueError('Comando da seleção Gaia inválido.')
        if action=='select':
            source=request['id']
            if type(source) is not str or not source.startswith('gaia:dr3:') or 'gaia:dr3:'+identifier(source[9:])!=source:raise ValueError('Use o identificador completo da ficha Gaia como texto.')
        if action=='visit' and (type(request['distance_pc']) not in (int,float) or request['distance_pc'] not in (1,.1,.01)):
            raise ValueError('Escolha um enquadramento de 1, 0,1 ou 0,01 pc.')
        with self.lock:
            if self.phase=='working' or self.layer.status()['busy']:raise ValueError('Aguarde a confirmação da seleção ou da camada Gaia.')
            if action in ('select','visit') and self.recovery_required:raise ValueError('Recupere a seleção anterior antes de continuar.')
            if action=='select' and self.view is not None:raise ValueError('Volte à vista anterior antes de selecionar outra fonte.')
            if action in ('visit','return') and self.selected is None and not self.recovery_required:raise ValueError('Selecione uma fonte Gaia primeiro.')
            self.phase='working';self.message='Preparando a posição e confirmando o estado do Atlas…'
            self.worker=threading.Thread(target=self._run,args=(action,copy.deepcopy(request)),daemon=True,name='gaia-selection')
            self.worker.start();return self.status()

    def close(self):
        if self.worker is not None:self.worker.join(timeout=self.timeout+10)
        if self.worker is not None and self.worker.is_alive():raise RuntimeError('Seleção Gaia ainda encerrando; registro de recuperação preservado.')
        if self.journal.exists():self._clear()
