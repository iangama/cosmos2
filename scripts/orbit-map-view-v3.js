'use strict';
let orbitMapSelection=null;

function orbitMapColor(value,signed=false){
  const stops=signed?[[89,161,239],[222,231,237],[246,159,86]]:[[49,93,153],[67,185,174],[250,219,101]];
  const i=value<=.5?0:1,f=i===0?value*2:(value-.5)*2;
  return `rgb(${stops[i].map((v,k)=>Math.round(v+(stops[i+1][k]-v)*f)).join(',')})`;
}
function orbitMapLayer(r){
  const maps=r.timelike?.diagnostic_maps;if(!maps?.completed)return null;
  const kind=byId('orbit-map-quantity').value;
  const common={kind,maps};
  if(kind==='clock'||kind==='curvature'){
    const clock=kind==='clock',key=clock?'clock_deficit_ppm':'log10_k_per_m_minus4';
    return {...common,rows:maps.static_probes.points,scale:maps.static_probes.legends[key],key,
      colorKey:clock?'clock_color01':'curvature_color01',position:row=>row.position_scaled,
      label:clock?'Déficit do relógio estático':'log10(K / (1 m⁻⁴))',unit:clock?'ppm':'adimensional',sample:'static'};
  }
  if(kind==='difference'){
    const span=maps.physical_difference.magnitude;
    return {...common,rows:maps.physical_difference.points,scale:{minimum:span.minimum,maximum:span.maximum,constant:span.minimum===span.maximum},
      key:'magnitude_m',position:row=>row.gr_position_m.map(v=>v/r.position_unit_m),
      label:'Separação coordenada GR − Newton',unit:'m',sample:'grid'};
  }
  const sample=byId('orbit-map-sampling').value,key=kind==='radial'?'radial_residual':'metric_residual';
  return {...common,rows:sample==='internal'?maps.numerical_diagnostics.internal_nodes:maps.numerical_diagnostics.grid,
    scale:maps.numerical_diagnostics.legends[key],key,colorKey:kind==='radial'?'radial_color01':'metric_color01',
    position:row=>row.position_scaled,label:kind==='radial'?'Resíduo do invariante radial':'Resíduo da norma métrica',
    unit:'adimensional',sample,signed:true};
}
function resetOrbitMapSelection(){
  orbitMapSelection=null;
  byId('orbit-map-reading').textContent='Selecione um ponto no mapa ou informe seu número e use Medir ponto.';
}
function updateOrbitMapControls(r,reset=false){
  const show=Boolean(r.timelike)&&byId('timelike-view').value==='maps';
  byId('orbit-map-panel').hidden=!show;
  byId('orbit-map-details').hidden=!show;
  if(reset)resetOrbitMapSelection();
  if(!show)return;
  const layer=orbitMapLayer(r),visible=Boolean(config.controls.gravity.visible);
  byId('orbit-map-empty').hidden=Boolean(layer);
  byId('orbit-map-legend').hidden=!layer||!visible;
  for(const id of ['orbit-map-measure','orbit-map-index'])byId(id).disabled=!layer||!visible;
  byId('orbit-map-sampling-label').hidden=!['radial','metric'].includes(byId('orbit-map-quantity').value);
  if(!layer){byId('orbit-map-context').textContent='Este resultado não contém os diagnósticos. Use as condições do resultado e calcule novamente.';return;}
  const intervention=layer.maps.context.reference_only;
  byId('orbit-map-context').textContent=!visible?'Referência oculta. Ligue Visível na gravidade para ver os pontos e medir.':
    intervention?'Diagnósticos da geodésica de referência. A trajetória ou o relógio aplicado têm uma intervenção; os resíduos não avaliam a reta ou o relógio de ritmo 1.':
    'Referência Schwarzschild. As cores das sondas e os resíduos da trajetória representam grandezas distintas; resíduos não formam um campo no volume.';
  byId('orbit-map-index').max=String(layer.rows.length);
  if(Number(byId('orbit-map-index').value)>layer.rows.length)byId('orbit-map-index').value='1';
  byId('orbit-map-count').textContent=`${layer.rows.length} ${layer.sample==='static'?'sondas em três cascas':layer.sample==='internal'?'nós internos originais':'amostras na mesma grade de tempo coordenado'}`;
  const scale=layer.scale;
  byId('orbit-map-legend-title').textContent=layer.label+' / '+layer.unit;
  byId('orbit-map-gradient').style.background=scale.constant?orbitMapColor(.5,layer.signed):
    `linear-gradient(90deg,${orbitMapColor(0,layer.signed)},${orbitMapColor(.5,layer.signed)},${orbitMapColor(1,layer.signed)})`;
  byId('orbit-map-low').textContent=format(scale.minimum);
  byId('orbit-map-high').textContent=format(scale.maximum);
  byId('orbit-map-legend-note').textContent=scale.constant?'Valor constante nesta amostragem; todos os pontos têm a mesma cor.':
    layer.signed?'Escala simétrica em torno de zero; valores assinados, sem clipping.':'Extremos desta amostragem; a cor varia linearmente na grandeza indicada.';
}
function writeOrbitMapReading(layer,index){
  const row=layer.rows[index];if(!row)return;
  const title=layer.sample==='static'?'Sonda estática':layer.sample==='internal'?'Nó interno original':'Amostra da grade pública';
  let text=`${title} ${index+1} de ${layer.rows.length}\n`;
  if(layer.sample==='static')text+=`Raio areal: ${format(row.radius_areal_m)} m\nRitmo estático / infinito: ${format(row.static_clock_ratio)} s/s\nDéficit de ritmo: ${format(row.clock_deficit_ppm)} ppm\nKretschmann K: ${format(row.kretschmann_m_minus4)} m⁻⁴\nlog10(K / (1 m⁻⁴)): ${format(row.log10_k_per_m_minus4)}`;
  else if(layer.kind==='difference')text+=`Mesmo tempo coordenado t: ${format(row.coordinate_time_s)} s\nVetor GR − Newton: ${row.gr_minus_newton_m.map(format).join(', ')} m\nMódulo: ${format(row.magnitude_m)} m\nDiferença entre modelos em coordenadas; não é erro numérico ou distância própria.`;
  else{
    const signed=value=>(value>0?'+':'')+format(value);
    text+=`Tempo coordenado t: ${format(row.coordinate_time_s)} s\nTempo próprio τ: ${format(row.proper_time_s)} s\nResíduo radial: ${signed(row.radial_residual)} · adimensional\nResíduo métrico: ${signed(row.metric_residual)} · adimensional\n${layer.sample==='internal'?'Estado original do integrador, com seu tempo correspondente.':'Velocidade radial reconstruída a partir da velocidade coordenada.'}`;
  }
  byId('orbit-map-reading').textContent=text;
}
function readOrbitMapProbe(hit){
  const layer=orbitMapLayer(response.result);if(!layer||!config.controls.gravity.visible)return;
  orbitMapSelection={kind:layer.kind,sample:layer.sample,index:hit.index};
  byId('orbit-map-index').value=String(hit.index+1);writeOrbitMapReading(layer,hit.index);draw();byId('orbit-map-reading').scrollIntoView({block:'nearest'});
}
function drawOrbitMaps(r,index,w,h){
  updateOrbitMapControls(r);
  projectedArrows=[];byId('axis-control').hidden=true;byId('curve-legend').hidden=true;byId('framing-control').hidden=true;
  byId('reference-entry').hidden=true;byId('viewport').dataset.mode='spatial';
  const layer=orbitMapLayer(r),visible=config.controls.gravity.visible;
  byId('time-label').textContent=`Tempo coordenado t = ${format(r.time_s[index])} s`;
  byId('timelike-readings').textContent='Posições em coordenadas com raio areal. A distância entre pontos desenhados não é uma distância espacial própria.';
  byId('scale-label').textContent=`1 unidade = ${format(r.position_unit_m)} m · coordenadas de raio areal`;
  byId('view-help').textContent=layer&&visible?'Arraste para orbitar · roda para aproximar · clique nos pontos ou use Medir ponto':'A visualização aguarda diagnósticos disponíveis e referência visível.';
  if(!layer)return;
  const paths=[r.timelike.baseline_gr_positions,r.reference_positions],extent=Math.max(1.5,...paths.flat().map(p=>Math.hypot(...p)));
  const scale=zoom*Math.min(w,h)*.36/extent;
  function point(v){const[x,y,z]=v,a=Math.cos(azimuth)*x-Math.sin(azimuth)*y,b=Math.sin(azimuth)*x+Math.cos(azimuth)*y;return[w/2+a*scale,h/2+(Math.sin(elevation)*b-Math.cos(elevation)*z)*scale];}
  function curve(values,color,dashed=false){context.strokeStyle=color;context.lineWidth=1.2;context.setLineDash(dashed?[5,4]:[]);context.beginPath();values.forEach((v,i)=>{const p=point(v);i?context.lineTo(...p):context.moveTo(...p);});context.stroke();context.setLineDash([]);}
  if(visible){curve(paths[0],'#607b91');if(layer.kind==='difference')curve(paths[1],'#b5a3db',true);}
  const origin=point([0,0,0]);context.fillStyle='#f2d49c';context.beginPath();context.arc(...origin,5,0,Math.PI*2);context.fill();
  if(!visible)return;
  layer.rows.forEach((row,i)=>{
    const p=point(layer.position(row)),value=layer.colorKey?row[layer.colorKey]:layer.scale.constant ? .5 : (row[layer.key]-layer.scale.minimum)/(layer.scale.maximum-layer.scale.minimum);
    context.fillStyle=orbitMapColor(value,layer.signed);context.beginPath();context.arc(...p,layer.sample==='static'?4.5:2.2,0,Math.PI*2);context.fill();
    projectedArrows.push({x:p[0],y:p[1],orbitMap:{index:i}});
  });
  if(layer.kind==='difference'){
    const row=layer.rows[index],a=point(row.gr_position_m.map(v=>v/r.position_unit_m)),b=point(row.newton_position_m.map(v=>v/r.position_unit_m));
    context.strokeStyle='#f3d6a0';context.lineWidth=2;context.beginPath();context.moveTo(...a);context.lineTo(...b);context.stroke();
  }
  const current=point(r.timelike.baseline_gr_positions[index]);context.strokeStyle='#fff';context.lineWidth=1.4;context.beginPath();context.arc(...current,6,0,Math.PI*2);context.stroke();
  if(orbitMapSelection?.kind===layer.kind&&orbitMapSelection.sample===layer.sample){
    const row=layer.rows[orbitMapSelection.index];if(row){const p=point(layer.position(row));context.strokeStyle='#fff';context.lineWidth=2;context.beginPath();context.arc(...p,8,0,Math.PI*2);context.stroke();writeOrbitMapReading(layer,orbitMapSelection.index);}
  }
}
document.addEventListener('DOMContentLoaded',()=>{
  for(const id of ['orbit-map-quantity','orbit-map-sampling'])byId(id).onchange=()=>{resetOrbitMapSelection();byId('orbit-map-index').value='1';draw();revealOrbitMap();};
  byId('orbit-map-measure').onclick=()=>{
    const layer=orbitMapLayer(response.result),index=Number(byId('orbit-map-index').value)-1;
    if(!layer||!Number.isInteger(index)||index<0||index>=layer.rows.length){byId('orbit-map-reading').textContent='Escolha um número inteiro dentro da faixa de pontos indicada.';return;}
    readOrbitMapProbe({index});
  };
  byId('orbit-map-restore-view').onclick=()=>{azimuth=.5;elevation=.35;zoom=1;resetOrbitMapSelection();byId('probe').textContent='';draw();revealOrbitMap();};
});

function revealOrbitMap(){
  if(!response?.result.timelike||byId('timelike-view').value!=='maps')return;
  const target=orbitMapLayer(response.result)&&config.controls.gravity.visible?canvas:byId('orbit-map-context');
  target.scrollIntoView({block:'nearest'});
}
