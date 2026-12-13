'use strict';
let branchComparison=null,branchSystem=null;
const branchOptions=new Map();
const branchChoices=['branch-first','branch-second'];
const selectedBranches=new Map();
const branchKey=value=>value.normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase().trim();
function filterBranches(id,rows){
  const field=$(id),query=branchKey($(id+'-filter').value);
  const matches=rows.filter(row=>branchKey(row.name).includes(query)||row.id.toLowerCase().includes(query));
  const previous=selectedBranches.get(id);
  field.replaceChildren(...matches.map(r=>new Option(r.name+' · '+r.id.slice(-6),r.id)));
  if(matches.some(row=>row.id===previous))field.value=previous;
  else if(id==='branch-second'&&matches.length>1&&field.value===$('branch-first').value)field.selectedIndex=1;
  if(field.value&&!query)selectedBranches.set(id,field.value);
  field.disabled=!matches.length;
  const count=$(id+'-count');
  count.hidden=!!matches.length&&!query;
  count.textContent=matches.length?(query?matches.length+' de '+rows.length+' ramos.':'')
    :rows.length?'Nenhum ramo encontrado. Limpe a busca para ver todos.':'Arquive uma fase para começar.';
}
for(const id of branchChoices){
  $(id+'-filter').addEventListener('input',()=>{if(appState?.physics)updateBranches(appState.physics);});
  $(id).addEventListener('change',()=>{
    selectedBranches.set(id,$(id).value);
    if(appState?.physics)updateBranches(appState.physics);
  });
}
function displayBodyDifferences(comparison){
  const list=$('branch-body-differences');
  const number=new Intl.NumberFormat('pt-BR',{maximumSignificantDigits:6});
  const scientific=new Intl.NumberFormat('pt-BR',{notation:'scientific',maximumSignificantDigits:6});
  const format=value=>(Math.abs(value)>=1e7||(value!==0&&Math.abs(value)<.001)?scientific:number).format(value);
  const entries=(comparison?.body_differences||[]).map(row=>{
    const item=document.createElement('li');
    const name=row.name_in_second||row.name_in_first||row.id;
    const title=row.name_in_first&&row.name_in_second&&row.name_in_first!==row.name_in_second
      ?row.name_in_first+' → '+row.name_in_second:name;
    const changes=[];
    if(!row.available_in_first)changes.push('presente só na segunda versão');
    else if(!row.available_in_second)changes.push('presente só na primeira versão');
    else if(!comparison.same_physical_instant)changes.push('presente nas duas versões em instantes diferentes');
    else {
      if(row.delta_mass_kg!==0)changes.push('Δmassa '+format(row.delta_mass_kg)+' kg');
      for(const [values,label,unit] of [[row.delta_position_m,'Δposição','m'],[row.delta_velocity_m_s,'Δvelocidade','m/s']]){
        if(values.some(v=>v!==0))changes.push(label+' (x, y, z) = ['+values.map(format).join(' / ')+'] '+unit);
      }
      if(!changes.length)changes.push('mesma massa, posição e velocidade');
    }
    item.textContent=title+' · '+changes.join(' · ');
    return item;
  });
  list.replaceChildren(...entries);
  list.hidden=entries.length===0;
  $('branch-results').hidden=list.hidden;
}
function updateBranches(p){
  const catalog=p.branches;if(!catalog)return;
  if(branchSystem!==p.system_id){branchSystem=p.system_id;branchComparison=null;displayBodyDifferences(null);$('branch-comparison-status').textContent='';drawBranchChart();}
  const catalogKey=JSON.stringify(catalog.branches.map(r=>[r.id,r.name,r.created_utc]));
  let rows;
  for(const id of branchChoices){
    const key=catalogKey+$(id+'-filter').value;
    if(branchOptions.get(id)===key)continue;
    rows??=catalog.branches.slice().sort((a,b)=>(b.created_utc||'').localeCompare(a.created_utc||''));
    filterBranches(id,rows);
    branchOptions.set(id,key);
  }
  const active=catalog.branches.find(r=>r.id===catalog.active_id);
  $('branch-status').textContent=catalog.error||catalog.branches.length+'/'+catalog.maximum_branches+' arquivos · '+(active?'Origem da evolução atual: '+active.name+' · '+active.id.slice(-6)+'.':'Nenhum arquivo selecionado como pai da evolução atual.');
  $('branch-create').disabled=pending||Boolean(catalog.error)||catalog.branches.length>=catalog.maximum_branches;
  const a=catalog.branches.find(r=>r.id===$('branch-first').value),b=catalog.branches.find(r=>r.id===$('branch-second').value);
  $('branch-load').disabled=pending||!a;
  if(branchComparison&&(a?.id!==branchComparison.first.id||b?.id!==branchComparison.second.id)){
    branchComparison=null;displayBodyDifferences(null);drawBranchChart();
    $('branch-comparison-status').textContent='Selecione os dois arquivos e confirme a comparação.';
  }
  $('branch-compare').disabled=pending||!a||!b||a.id===b.id;
  const status=$('branch-comparison-status');
  if(a&&b&&a.id===b.id){
    status.textContent='Escolha dois ramos diferentes para comparar.';
    status.dataset.duplicate='true';
  }else if(status.dataset.duplicate){
    status.textContent='';
    delete status.dataset.duplicate;
  }
  $('branch-export').disabled=pending||!branchComparison;
}
async function branchRequest(commandName,extra={}){
  const confirmed=await command({command:'pause'},'Evolução pausada para trabalhar com os arquivos.');
  const p=appState.physics;if(!confirmed||!p?.paused)return;
  return command({...editGuard(p),command:commandName,...extra},'Arquivo confirmado.');
}
$('branch-create').onclick=async()=>{
  const name=$('branch-name').value,result=await branchRequest('create_branch',{name});
  const id=result?.ack?.result?.id;
  if(id){
    $('branch-first-filter').value='';
    selectedBranches.set('branch-first',id);
    branchOptions.delete('branch-first');
    updateBranches(appState.physics);
  }
};
$('branch-load').onclick=()=>branchRequest('load_branch',{branch_id:$('branch-first').value});
$('branch-compare').onclick=async()=>{
  $('branch-comparison-status').textContent='Comparando os arquivos selecionados…';
  const result=await branchRequest('compare_branches',{first_id:$('branch-first').value,second_id:$('branch-second').value});
  const compared=result?.ack?.result;
  if(!compared){
    branchComparison=null;displayBodyDifferences(null);drawBranchChart();
    $('branch-comparison-status').textContent=$('notice').textContent+' Confira as duas versões e tente comparar novamente.';
    updateBranches(appState.physics);return;
  }
  branchComparison=compared;
  displayBodyDifferences(compared);
  const all=[...new Map([...compared.first_curves.samples,...compared.second_curves.samples].flatMap(r=>r.probes).map(p=>[p.id,p])).values()];
  $('branch-probe').replaceChildren(...all.map(p=>new Option(p.name+' · '+p.id.slice(-6),p.id)));
  const missing=compared.body_differences.filter(r=>!r.available_in_first||!r.available_in_second).length;
  $('branch-comparison-status').textContent=compared.frame+'\nInstantes finais: '+historyNumber(compared.first.time*appState.physics.physical_scale.time_unit_s)+' / '+historyNumber(compared.second.time*appState.physics.physical_scale.time_unit_s)+' s.\n'+(compared.same_physical_instant?'Diferenças dos estados finais calculadas no mesmo instante físico.':'Instantes finais diferentes; estados finais não são subtraídos.')+'\n'+missing+' identidades ausentes de um dos ramos; leituras indisponíveis ficam como lacunas.'+(compared.material_definition_changed?'\nModelos materiais distintos: spin, calor e parâmetros originais preservados em cada arquivo.':'')+(compared.gravity_definition_changed?'\nHipóteses J2 distintas: parâmetros e histórico originais preservados em cada arquivo.':'')+(compared.orbital_definition_changed?'\nDefinições orbitais distintas; cada curva usa seus IDs e plano originais.':'')+(compared.definition_variation_probe_ids.length?'\nAtenção: definições de sonda variam entre as janelas. Consulte posições e exclusões originais no histórico de cada ramo.':'');
  drawBranchChart();updateBranches(appState.physics);
  const results=$('branch-results');
  if(!results.hidden){
    results.focus({preventScroll:true});
    results.scrollIntoView({block:'start',inline:'nearest'});
  }
};
$('branch-export').onclick=async()=>{
  if(!branchComparison)return;
  const result=await branchRequest('export_branches',{first_id:branchComparison.first.id,second_id:branchComparison.second.id});
  if(result?.ack?.export_file)$('notice').textContent='Exportado: '+result.ack.export_file;
};
function drawBranchChart(){
  const canvas=$('branch-chart'),ctx=canvas.getContext('2d'),w=canvas.width,h=canvas.height;
  ctx.clearRect(0,0,w,h);ctx.fillStyle='#0b1925';ctx.fillRect(0,0,w,h);ctx.font='20px sans-serif';ctx.fillStyle='#b4d5df';
  if(!branchComparison){ctx.fillText('Selecione e compare dois arquivos',15,165);$('branch-chart-legend').textContent='';return;}
  const quantity=$('branch-quantity').value,probe=$('branch-probe').value,integral=['energy_J','energy_error'].includes(quantity);
  const orbital=quantity.startsWith('orbital_');$('branch-probe').disabled=orbital;
  const sources=orbital?[branchComparison.first_orbital_curves?.samples||[],branchComparison.second_orbital_curves?.samples||[]]:[branchComparison.first_curves.samples,branchComparison.second_curves.samples];
  const series=sources.map(rows=>rows.map(row=>({row,value:orbital?orbitalValue(row,quantity):integral?row.integrals[quantity]:row.probes.find(p=>p.id===probe&&p.available)?.[quantity]})));
  const valid=series.flat().filter(p=>Number.isFinite(p.value));
  if(!valid.length){ctx.fillText('Sem leituras disponíveis',15,165);$('branch-chart-legend').textContent=orbital?'Grave instrumentos orbitais e arquive a janela em cada ramo.':'Grave sondas durante a evolução e arquive a janela em cada ramo.';return;}
  let ymin=Math.min(...valid.map(p=>p.value)),ymax=Math.max(...valid.map(p=>p.value));
  if(ymin===ymax){const margin=Math.max(Math.abs(ymin)*.03,1e-30);ymin-=margin;ymax+=margin;}
  const offset=(ymax-ymin)<.01*Math.max(Math.abs(ymin),Math.abs(ymax))?(ymin+ymax)/2:0;
  const times=sources.flat().map(r=>r.time_s),xmin=Math.min(...times),xmax=Math.max(...times),left=112,right=w-16,top=35,bottom=h-60;
  const x=t=>left+(t-xmin)/(xmax===xmin?1:xmax-xmin)*(right-left),y=v=>bottom-(v-ymin)/(ymax-ymin)*(bottom-top);
  ctx.strokeStyle='#355264';ctx.lineWidth=1;
  for(let i=0;i<3;i++){const v=ymin+(ymax-ymin)*i/2,yy=y(v);ctx.beginPath();ctx.moveTo(left,yy);ctx.lineTo(right,yy);ctx.stroke();ctx.fillText((v-offset).toExponential(2),5,yy+6);}
  ctx.fillText(xmin.toExponential(2),left,bottom+32);ctx.textAlign='right';ctx.fillText(xmax.toExponential(2),right,bottom+32);ctx.textAlign='left';ctx.fillText('t (s)',(left+right)/2-18,h-7);
  series.forEach((points,k)=>{
    ctx.fillStyle=ctx.strokeStyle=k?'#ffb35a':'#79dbeb';ctx.lineWidth=3;let previous=null;
    const markers=[];let lastMarker=null;
    // Stroke each continuous path once: restarting a dash at every short
    // sample segment turns a dense128-record curve into an unbroken line.
    ctx.setLineDash(k?[10,7]:[]);ctx.beginPath();
    for(const point of points){
      if(!Number.isFinite(point.value)){previous=null;lastMarker=null;continue;}
      const current={x:x(point.row.time_s),y:y(point.value),value:point.value};
      if(previous&&!point.row.break_before.length&&!(quantity.startsWith('orbital_theta')&&Math.abs(current.value-previous.value)>180))ctx.lineTo(current.x,current.y);
      else{ctx.moveTo(current.x,current.y);lastMarker=null;}
      if(!lastMarker||Math.hypot(current.x-lastMarker.x,current.y-lastMarker.y)>=24){markers.push(current);lastMarker=current;}
      previous=current;
    }
    ctx.stroke();ctx.setLineDash([]);
    if(previous&&previous!==lastMarker)markers.push(previous);
    for(const current of markers){ctx.beginPath();ctx.arc(current.x,current.y,k?5:3.5,0,Math.PI*2);if(k)ctx.stroke();else ctx.fill();}
  });
  $('branch-chart-legend').textContent=historyQuantities[quantity]+'\nCiano, linha contínua: '+branchComparison.first.name+' · '+branchComparison.first.id.slice(-6)+'\nLaranja, tracejada e círculos: '+branchComparison.second.name+' · '+branchComparison.second.id.slice(-6)+(offset?'\nEixo vertical: diferença em relação a '+offset.toExponential(10)+' na unidade acima.':'')+'\nInstantes originais da mesma origem física. Sem interpolar ou alinhar índices; traços interrompem lacunas.';
}
for(const id of ['branch-probe','branch-quantity'])$(id).addEventListener('change',drawBranchChart);
