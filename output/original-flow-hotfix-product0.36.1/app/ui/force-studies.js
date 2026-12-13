'use strict';
(()=>{
  const el=name=>document.getElementById('study-'+name);
  const launcher=document.getElementById('workspace-studies');
  const models=['gravity','electromagnetic','strong','weak','stellar'];
  const names={gravity:'Gravidade · órbita',electromagnetic:'Carga em campos E e B',
    strong:'Força forte · fusão D + T',weak:'Força fraca · decaimento',stellar:'Rede estelar · pp-I'};
  const channelNames={pp:'p + p',dp:'D + p',he3he3:'³He + ³He'};
  const format=value=>new Intl.NumberFormat('pt-BR',{maximumSignificantDigits:6,
    notation:Math.abs(value)>=1e6||(value!==0&&Math.abs(value)<.001)?'scientific':'standard'}).format(value);
  function comparison(first,second){
    if(first===second)return format(first)+' (igual)';
    for(const digits of [6,10,13,17]){
      const number=new Intl.NumberFormat('pt-BR',{maximumSignificantDigits:digits,
        notation:[first,second].some(v=>Math.abs(v)>=1e6||(v!==0&&Math.abs(v)<.001))?'scientific':'standard'});
      const a=number.format(first),b=number.format(second);
      if(a!==b)return a+' → '+b;
    }
    return format(first)+' · diferença de '+format(second-first);
  }
  const precise=value=>value.toLocaleString('pt-BR',{maximumSignificantDigits:17,notation:'scientific'});
  const read=(action,data={})=>referencePanels.readJSON('/api/forces/studies',{
    method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({action,...data})},60000);
  let catalog=null, busy=false, pair=null, savedRequest=null, timer=null, bodiesKey='', ready=false, sample=null;
  function provenance(value){
    sample=value||null;
    el('provenance').open=false;
    el('provenance').hidden=!sample;
    el('origin').textContent=sample?[
      sample.name+' · amostra fixa, sem vínculo com a evolução.',
      'GM = '+precise(sample.gm_m3_s2)+' m³/s²',
      'GM solar nominal = '+precise(sample.nominal_gm_m3_s2)+' m³/s²',
      'Época inicial · '+(sample.initial_utc||'sem época absoluta'),
      'Tempo desde o início · '+format(sample.time_s)+' s, revisão '+sample.revision,
      'Corpo · '+sample.body_id,'Sistema · '+sample.system_id
    ].join('\n'):'';
    notice(sample?sample.name+' · massa copiada de t = '+format(sample.time_s)+' s, revisão '+sample.revision+
      '. Valor fixo de '+sample.mass_solar.toLocaleString('pt-BR',{maximumSignificantDigits:17})+' massas solares nominais.':'',false,'sample');
  }
  const model=()=>el('model').value;
  const spec=()=>catalog.scenarios[model()];
  function notice(message,error=false,where='status'){
    const p=el(where);
    p.textContent=message;
    p.classList.toggle('study-error',error);
    if(error&&!el('panel').hidden)p.scrollIntoView({block:'nearest'});
  }
  function reveal(name){
    if(el('panel').hidden||document.getElementById('workspace-build').hidden)return;
    el(name).focus({preventScroll:true});
    el(name).scrollIntoView({block:'start'});
  }
  function stop(){
    clearInterval(timer);timer=null;
    el('play').textContent='Reproduzir amostras';
  }
  function invalidate(){
    stop();pair=null;savedRequest=null;
    el('result').hidden=true;
    notice('Calcule para comparar as novas condições com o exemplo.');
    notice('',false,'storage-status');
  }
  async function run(task,where='status'){
    if(busy)return;
    busy=true;
    el('controls').disabled=el('save').disabled=el('retry').disabled=true;
    try{await task();}
    catch(error){notice(error.message,true,where);}
    finally{
      busy=false;
      el('controls').disabled=!ready;
      el('save').disabled=!pair;
      el('retry').disabled=false;
    }
  }
  function field(key,[initial,min,max,label],current){
    const choices=spec().choices?.[key]||(key==='charge_sign'?{'1':'Positiva','-1':'Negativa'}:null);
    const row=document.createElement('label'),input=document.createElement(choices?'select':'input');
    row.className='field';row.textContent=label;
    input.id='study-param-'+key;
    if(choices)input.replaceChildren(...Object.entries(choices).map(([value,name])=>new Option(name,value)));
    else{
      input.type='number';input.step='any';input.min=min;input.max=max;input.required=true;
      const limits=document.createElement('small');
      limits.textContent='De '+format(min)+' a '+format(max);
      row.append(limits);
    }
    input.value=current??initial;
    const edit=()=>{
      invalidate();
      if(key==='mass_solar')provenance(null);
      if(key==='species')effects();
    };
    input.addEventListener(choices?'change':'input',edit);
    row.append(input);
    return row;
  }
  function effects(config){
    const group=el('effects');
    group.querySelectorAll('label').forEach(row=>row.remove());
    const keys=model()==='weak'?{weak:[spec().effect_by_species[el('param-species').value]]}:spec().effect_keys;
    for(const [force,list] of Object.entries(keys))for(const key of list){
      const row=document.createElement('label'),box=document.createElement('input');
      row.className='study-check';box.type='checkbox';box.dataset.force=force;box.dataset.key=key;
      box.id='study-effect-'+key;
      box.checked=config?.controls[force].effects[key]??true;
      box.onchange=invalidate;
      row.append(box,document.createTextNode(catalog.effects[force][key]));group.append(row);
    }
  }
  function bodies(){
    const p=appState?.physics;
    if(!p||el('panel').hidden||model()!=='gravity')return;
    const key=JSON.stringify(p.bodies.map(b=>[b.id,b.name]));
    if(key===bodiesKey)return;
    bodiesKey=key;
    const previous=el('body').value;
    el('body').replaceChildren(...p.bodies.map(b=>new Option(b.name,b.id)));
    if(p.bodies.some(b=>b.id===previous))el('body').value=previous;
  }
  function edit(config=null){
    invalidate();
    if(config)el('model').value=config.scenario;
    el('parameters').replaceChildren(...Object.entries(spec().parameters).map(([key,args])=>field(key,args,config?.parameters[key])));
    el('source').hidden=model()!=='gravity';el('source').open=false;
    provenance(null);
    effects(config);bodies();
    el('name').value=names[model()];
    notice('Ajuste os valores e calcule. As condições originais continuam disponíveis.');
  }
  function request(){
    const parameters={},controls={};
    for(const key of Object.keys(spec().parameters)){
      const input=el('param-'+key);
      if(input.type==='number'&&(!Number.isFinite(input.valueAsNumber)||input.valueAsNumber<+input.min||input.valueAsNumber>+input.max)){
        throw Error(spec().parameters[key][3]+' fora da faixa. Use um valor entre '+format(+input.min)+' e '+format(+input.max)+'.');
      }
      parameters[key]=spec().choices?.[key]?input.value:Number(input.value);
    }
    for(const box of el('effects').querySelectorAll('input')){
      const row=controls[box.dataset.force]??={effects:{}};
      row.effects[box.dataset.key]=box.checked;
    }
    return {scenario:model(),parameters,controls};
  }
  function library(data){
    el('versions').replaceChildren(...data.items.map(r=>new Option(r.name+' · '+r.id.slice(-6),r.id)));
    el('versions').disabled=el('open').disabled=!data.items.length;
    el('library-status').textContent=(data.items.length?'As mais recentes aparecem primeiro.':'Calcule e guarde uma cópia para reabrir aqui.')+
      (data.invalid?' Cópias indisponíveis por erro de leitura: '+data.invalid+'.':'');
  }
  async function start(){
    reveal('title');
    if(ready)return;
    notice('Abrindo os modelos e as cópias locais…');
    el('retry').hidden=false;
    catalog=await referencePanels.readJSON('/api/forces/catalog');
    const items=await read('list');
    el('model').replaceChildren(...models.map(key=>new Option(names[key],key)));
    library(items);edit();ready=true;el('retry').hidden=true;
  }
  launcher.onclick=()=>{
    el('panel').hidden=false;launcher.setAttribute('aria-expanded','true');
    run(start);
  };
  el('retry').onclick=()=>run(start);
  el('close').onclick=()=>{
    stop();el('panel').hidden=true;launcher.setAttribute('aria-expanded','false');
    launcher.focus();launcher.scrollIntoView({block:'center'});
  };
  el('model').onchange=()=>edit();
  el('reset').onclick=()=>{edit();notice('Condições originais restauradas. Calcule para ver o exemplo.');reveal('title');};
  el('edit').onclick=()=>reveal('title');
  el('read').onclick=()=>run(async()=>{
    const p=appState.physics;
    const v=await read('mass',{system_id:p.system_id,edit_token:p.edit_token,time:p.time,revision:p.revision,body_id:el('body').value});
    invalidate();
    el('param-mass_solar').value=v.mass_solar;
    provenance(v);
    el('sample').scrollIntoView({block:'nearest'});
  },'sample');
  el('form').onsubmit=event=>{
    event.preventDefault();
    run(async()=>{
      const configuration=request();
      notice('Calculando exemplo e cópia…');
      const result=await read('calculate',{configuration});
      present(result,configuration);
    });
  };
  el('save').onclick=()=>run(async()=>{
    if(!pair||!savedRequest)return;
    notice('Guardando condições…',false,'storage-status');
    const saved=await read('save',{configuration:savedRequest,configuration_sha256:pair.trial.configuration_sha256,
      sample_token:sample?.token,name:el('name').value});
    const item=saved.item;
    el('versions').add(new Option(item.name+' · '+item.id.slice(-6),item.id),0);
    el('versions').value=item.id;el('versions').disabled=el('open').disabled=false;
    el('library-status').textContent='As mais recentes aparecem primeiro.';
    notice('Cópia guardada · '+item.id.slice(-6)+'. Para carregá-la, use Reabrir uma cópia guardada.',false,'storage-status');
    el('storage-status').scrollIntoView({block:'nearest'});
  },'storage-status');
  el('open').onclick=()=>run(async()=>{
    notice('Recalculando a versão guardada…',false,'library-status');
    const result=await read('open',{id:el('versions').value});
    edit(result.trial.configuration);
    provenance(result.sample);
    el('name').value=result.item.name;
    el('library').open=false;
    notice('As mais recentes aparecem primeiro.',false,'library-status');
    present(result,request());
  },'library-status');
  setInterval(bodies,450);

  function describe(config,example){
    const changes=[];
    for(const [key,value] of Object.entries(config.parameters)){
      const initial=example.parameters[key];
      if(value===initial)continue;
      const label=spec().parameters[key][3];
      const options=spec().choices?.[key];
      changes.push(label+' · '+(options?options[initial]+' → '+options[value]:comparison(initial,value)));
    }
    const r=pair.trial.result;
    for(const [key,on] of Object.entries(r.applied_effects)){
      const label=channelNames[key]||Object.values(catalog.effects).map(map=>map[key]).find(Boolean)||key;
      if(!on)changes.push('Desligado · '+label);
    }
    if(!changes.length)changes.push('Condições iguais às do exemplo.');
    if(r.network)changes.push('Canais ativos · '+(Object.keys(r.applied_effects).filter(k=>r.applied_effects[k]).map(k=>channelNames[k]).join(', ')||'nenhum'));
    return changes.join('\n');
  }
  function present(result,configuration){
    stop();
    pair=result;savedRequest=configuration;
    const current=pair.trial.result,original=pair.example.result;
    const restored=pair.item?'Reaberta · '+pair.item.name:names[model()];
    el('result-title').textContent=restored;
    const message=pair.restoration&&pair.restoration!=='same_generation'?'A versão científica mudou. As condições foram recalculadas com o modelo atual.\n':'';
    el('changes').textContent=message+describe(pair.trial.configuration,pair.example.configuration);
    el('duration').textContent='Duração em segundos · '+comparison(original.time_s.at(-1),current.time_s.at(-1))+
      '. Valores finais correspondem ao fim de cada cálculo.';
    el('measures').replaceChildren(...current.measurements.map(row=>{
      const other=original.measurements.find(item=>item.label===row.label&&item.unit===row.unit);
      const p=document.createElement('p'),numbers=document.createElement('strong');
      p.textContent=row.label;
      numbers.textContent=(other?comparison(other.value,row.value):'Só na cópia · '+format(row.value))+' '+row.unit;
      p.append(numbers);
      return p;
    }));
    el('domain').textContent=current.model+'\n'+current.domain+'\n'+(current.reference.channel_dependencies||'')+
      '\nTempo e grandezas independentes da evolução gravitacional da cena.';
    el('time').max=current.time_s.length-1;el('time').value=el('time').max;
    el('axis').textContent=current.positions?'Trajetórias projetadas no plano x, y em metros. O ponto marca a cópia.':
      (model()==='weak'?'Fração de núcleos iniciais restantes':current.curves[0].name)+' · tempo em segundos na horizontal, fração de 0 a 1 na vertical.';
    el('result').hidden=false;
    notice('Cálculo concluído. Veja a cópia e a comparação abaixo.');
    notice('',false,'storage-status');
    draw();
    reveal('result-title');
  }
  function draw(){
    if(!pair)return;
    const r=pair.trial.result,i=+el('time').value,canvas=el('chart'),ctx=canvas.getContext('2d');
    const series=data=>data.positions?data.positions.map(p=>p.map(v=>v*data.position_unit_m)):
      data.time_s.map((t,k)=>[t,data.curves[0].values[k]]);
    const points=series(r),original=series(pair.example.result),all=points.concat(original);
    const coords=Boolean(r.positions),xs=all.map(p=>p[0]),ys=all.map(p=>p[1]);
    const x0=Math.min(...xs),x1=Math.max(...xs),y0=coords?Math.min(...ys):0,y1=coords?Math.max(...ys):1;
    const sx=450/(x1-x0||1),sy=228/(y1-y0||1);
    const factor=coords?1/Math.max((x1-x0)/450,(y1-y0)/228,Number.EPSILON):null;
    const xy=([x,y])=>[350+(x-(x0+x1)/2)*(factor??sx),140-(y-(y0+y1)/2)*(factor??sy)];
    ctx.clearRect(0,0,600,312);
    ctx.strokeStyle='#284552';ctx.lineWidth=1.5;ctx.beginPath();
    for(let k=0;k<=4;k++){
      ctx.moveTo(125+k*112.5,26);ctx.lineTo(125+k*112.5,254);
      ctx.moveTo(125,26+k*57);ctx.lineTo(575,26+k*57);
    }
    ctx.stroke();
    const axis=v=>v===0?'0':Math.abs(v)>=1e4||Math.abs(v)<.01?v.toExponential(1).replace('e+','e'):String(+v.toPrecision(3));
    ctx.fillStyle='#b3cedb';ctx.font='21px sans-serif';ctx.textAlign='right';
    const cx=(x0+x1)/2,cy=(y0+y1)/2;
    ctx.fillText(axis(cy+114/(factor??sy)),112,33,105);
    ctx.fillText(axis(cy-114/(factor??sy)),112,261,105);
    ctx.fillText(axis(cx+225/(factor??sx)),575,294);
    ctx.textAlign='left';ctx.fillText(axis(cx-225/(factor??sx)),125,294);
    for(const [line,color,dash] of [[points,'#65d9d9',[]],[original,'#f4c28d',[13,10]]]){
      ctx.strokeStyle=color;ctx.lineWidth=4;ctx.setLineDash(dash);ctx.beginPath();
      line.forEach((p,k)=>k?ctx.lineTo(...xy(p)):ctx.moveTo(...xy(p)));ctx.stroke();
    }
    ctx.setLineDash([]);
    const point=xy(points[i]);ctx.fillStyle='#87ffff';ctx.beginPath();ctx.arc(...point,9,0,2*Math.PI);ctx.fill();
    el('reading').textContent='t = '+format(r.time_s[i])+' s\n'+(coords?'x, y, z · '+points[i].map(format).join(' / ')+' m':
      r.curves.map(curve=>curve.name+' · '+format(curve.values[i])).join('\n'));
    el('time').setAttribute('aria-valuetext',format(r.time_s[i])+' segundos');
  }
  el('visible').onchange=()=>{stop();el('plot').hidden=!el('visible').checked;};
  el('time').oninput=()=>{stop();draw();};
  el('play').onclick=()=>{
    if(timer)return stop();
    const slider=el('time');
    if(slider.value===slider.max)slider.value=0;
    el('play').textContent='Pausar reprodução';
    draw();
    timer=setInterval(()=>{
      if(!pair||!el('chart').getClientRects().length)return stop();
      slider.value=Math.min(+slider.max,+slider.value+Math.max(1,Math.round(+slider.max/200)));
      draw();
      if(slider.value===slider.max)stop();
    },45);
  };
})();
