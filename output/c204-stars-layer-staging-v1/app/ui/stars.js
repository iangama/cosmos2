'use strict';
const $=id=>document.getElementById(id),params=new URLSearchParams(location.search);
let available=false,busy=false,sourceBusy=false,page=null,selected=null,requestedSource=null;
let intent={query:params.get('q')||'',offset:Math.max(0,Math.min(99980,Number(params.get('offset'))||0))};
const pageSize=20;
const node=(tag,text,className)=>{const element=document.createElement(tag);if(text!==undefined)element.textContent=text;if(className)element.className=className;return element;};
const format=value=>value===null||value===undefined?'Não disponível':Number(value).toLocaleString('pt-BR',{maximumSignificantDigits:10});
const measurement=(value,unit)=>value===null||value===undefined?'Não disponível':format(value)+' '+unit;
function scale(value){document.documentElement.style.setProperty('--ui-scale',String(value));document.body.classList.toggle('large',value>1);for(const n of [100,150])$('scale-'+n).setAttribute('aria-pressed',String(n===value*100));try{localStorage.setItem('cosmos2-ui-scale',String(value));}catch{}}
let initialScale=1;try{initialScale=Number(localStorage.getItem('cosmos2-ui-scale'))===1.5?1.5:1;}catch{}scale(initialScale);
$('scale-100').onclick=()=>scale(1);$('scale-150').onclick=()=>scale(1.5);
try{const target=new URL(params.get('return')||'/content.html',location.origin);if(target.origin===location.origin&&target.pathname==='/content.html')$('back-content').href=target.pathname+target.search;}catch{}
$('star-query').value=intent.query;
function urlState(){const query=new URLSearchParams(location.search);for(const [name,value]of [['q',page?.query||''],['offset',page?.offset||0],['source',selected||'']]){if(value)query.set(name,String(value));else query.delete(name);}history.replaceState(null,'',location.pathname+(query.size?'?'+query:''));}
function controls(){for(const id of ['star-query','search-stars','clear-search'])$(id).disabled=!available||busy;$('previous-page').disabled=!available||busy||!page||page.offset===0;$('next-page').disabled=!available||busy||!page||page.offset+pageSize>=page.total;document.querySelectorAll('.star-row').forEach(button=>button.disabled=!available||busy||sourceBusy);$('star-list').setAttribute('aria-busy',String(busy||!available));}
function status(message,error=false){$('catalog-status').textContent=message;$('catalog-status').classList.toggle('error',error);}
async function api(path){const controller=new AbortController(),timer=setTimeout(()=>controller.abort(),15000);try{const response=await fetch(path,{signal:controller.signal}),data=await response.json();if(!response.ok||data.ok===false){const error=Error(data.error||'Consulta indisponível.');error.status=response.status;throw error;}return data;}catch(error){if(error.name==='AbortError')throw Error('A consulta demorou mais que o esperado. Tente carregar novamente.');if(error instanceof TypeError)throw Error('Não foi possível acessar o catálogo local. Confira se o simulador está aberto e tente novamente.');throw error;}finally{clearTimeout(timer);}}
async function catalogue(reload=false){
  if(busy)return;busy=true;available=false;controls();$('reload-catalog').hidden=true;status('Conferindo e preparando o catálogo Gaia DR3…');
  try{let state=await api('/api/stars/state'+(reload?'?reload=1':''));const deadline=Date.now()+35000;while(state.phase==='loading'){if(Date.now()>deadline)throw Error('A preparação ainda não terminou. Tente carregar novamente.');status(state.message);await new Promise(resolve=>setTimeout(resolve,180));state=await api('/api/stars/state');}if(state.phase!=='ready')throw Error(state.message);available=true;status('100 mil fontes disponíveis · ICRS · J2016.0 TCB');}
  catch(error){status(error.message,true);$('reload-catalog').hidden=false;}
  finally{busy=false;controls();}
  if(available){await loadPage(intent.query,intent.offset);const source=params.get('source');if(source&&!selected)await openSource(source);}
}
async function loadPage(query,offset){
  if(busy||!available)return;intent={query:query.trim(),offset};busy=true;controls();status('Consultando fontes…');
  try{const result=await api('/api/stars/search?'+new URLSearchParams({q:intent.query,offset:String(offset),limit:String(pageSize)}));page={...result,query:intent.query};renderList();urlState();status('100 mil fontes disponíveis · ICRS · J2016.0 TCB');}
  catch(error){available=false;status(error.message+(page?' A lista conserva a última consulta concluída.':''),true);$('reload-catalog').hidden=false;}
  finally{busy=false;controls();}
}
function renderList(){
  $('star-list').replaceChildren();$('empty-results').hidden=page.total!==0;
  $('result-count').textContent=page.total?`${(page.offset+1).toLocaleString('pt-BR')}–${Math.min(page.offset+pageSize,page.total).toLocaleString('pt-BR')} de ${page.total.toLocaleString('pt-BR')} · paralaxe decrescente`:'0 resultados';
  $('page-number').textContent=page.total?`${Math.floor(page.offset/pageSize)+1} / ${Math.ceil(page.total/pageSize).toLocaleString('pt-BR')}`:'0 / 0';
  for(const row of page.rows){const li=node('li'),button=node('button',undefined,'star-row');button.type='button';button.dataset.sourceId=row.source_id;button.setAttribute('aria-current',String(row.id===selected));button.append(node('strong',row.designation),node('small',measurement(row.distance_pc,'pc')+' · estimativa · G '+format(row.g_mag)));button.onclick=()=>openSource(row.id);li.append(button);$('star-list').append(li);}
  $('star-list').scrollTop=0;
}
function addSection(parent,title,pairs){const section=node('section',undefined,'source-section');section.append(node('h3',title));const list=node('dl');for(const [label,value]of pairs)list.append(node('dt',label),node('dd',value));section.append(list);parent.append(section);return section;}
function addReading(parent,label,value,note){const card=node('div',undefined,'reading');card.append(node('small',label),node('strong',value));if(note)card.append(node('em',note));parent.append(card);}
function renderSource(data){
  const record=data.record,v=record.source_values,position=record.position_estimate,root=$('source-card');root.replaceChildren();
  root.append(node('p','ASTROMETRIA CATALOGADA · ICRS · J2016.0 TCB','eyebrow'),node('h2',v.designation),node('code',record.id,'source-id'));
  const readings=node('div',undefined,'readings');addReading(readings,'Distância estimada · paralaxe inversa',measurement(position.distance_pc,'pc'),'σ radial formal: '+measurement(position.formal_radial_sigma_pc,'pc'));addReading(readings,'Paralaxe catalogada',measurement(v.parallax,'mas'),'Erro formal: '+measurement(v.parallax_error,'mas'));root.append(readings);
  const note=node('div',undefined,'scope-note');note.append(node('b','Estimativa de posição, com limites explícitos'),node('p','Distância = 1000 / paralaxe (mas). O sigma radial usa apenas o erro formal da paralaxe. Sem correção de ponto zero, prior bayesiano, sistemáticas ou propagação das covariâncias em 3D. Este recorte de qualidade não é um censo completo de estrelas próximas.'));root.append(note);
  addSection(root,'Coordenadas e movimento catalogados',[
    ['Ascensão reta · ICRS',measurement(v.ra,'°')],['Erro formal da ascensão reta',measurement(v.ra_error,'mas')],
    ['Declinação · ICRS',measurement(v.dec,'°')],['Erro formal da declinação',measurement(v.dec_error,'mas')],
    ['Movimento próprio μα* = μα cos δ',measurement(v.pmra,'mas/ano juliano')],['Erro formal de μα*',measurement(v.pmra_error,'mas/ano juliano')],
    ['Movimento próprio μδ',measurement(v.pmdec,'mas/ano juliano')],['Erro formal de μδ',measurement(v.pmdec_error,'mas/ano juliano')],
    ['Velocidade radial média catalogada',measurement(v.radial_velocity,'km/s')],['Erro da velocidade radial',measurement(v.radial_velocity_error,'km/s')]]);
  root.append(node('p','Astrometria na época J2016.0 TCB. A velocidade radial é a média publicada no catálogo. A consulta não propaga posições nem preenche velocidades ausentes.','muted'));
  addSection(root,'Fotometria média catalogada',[[ 'Banda G',measurement(v.phot_g_mean_mag,'mag')],['Banda BP',measurement(v.phot_bp_mean_mag,'mag')],['Banda RP',measurement(v.phot_rp_mean_mag,'mag')],['Cor BP − RP',measurement(v.bp_rp,'mag')]]);
  root.append(node('p','Incertezas fotométricas não incluídas neste recorte. “Não disponível” conserva um valor ausente no catálogo.','muted'));
  addSection(root,'Qualidade e identificação',[[ 'Código Gaia DR3',v.source_id],['Identificador da solução',v.solution_id],['Paralaxe / erro formal',format(v.parallax_over_error)],['RUWE',format(v.ruwe)],['Parâmetros astrométricos resolvidos',String(v.astrometric_params_solved)],['Época / escala','J2016.0 · TCB']]);
  root.append(node('p','Seleção: paralaxe > 5 mas; paralaxe/erro ≥ 50; 0 < RUWE < 1,4; solução astrométrica 31 ou 95; magnitude G presente. As 100 mil fontes seguem paralaxe decrescente e código crescente nos empates.','muted'));
  const correlations=node('details');correlations.append(node('summary','Correlações astrométricas e posição estimada'));
  const dl=node('dl'),labels={ra_dec_corr:'α / δ',ra_parallax_corr:'α / paralaxe',ra_pmra_corr:'α / μα*',ra_pmdec_corr:'α / μδ',dec_parallax_corr:'δ / paralaxe',dec_pmra_corr:'δ / μα*',dec_pmdec_corr:'δ / μδ',parallax_pmra_corr:'paralaxe / μα*',parallax_pmdec_corr:'paralaxe / μδ',pmra_pmdec_corr:'μα* / μδ'};
  for(const [key,label]of Object.entries(labels))dl.append(node('dt','Correlação '+label),node('dd',format(v[key])));
  position.icrs_pc.forEach((value,index)=>dl.append(node('dt','Posição estimada ICRS · '+['x','y','z'][index]),node('dd',measurement(value,'pc'))));correlations.append(dl,node('p','Correlações catalogadas, adimensionais. Os eixos cartesianos têm origem no baricentro do Sistema Solar e orientação ICRS. Não foi calculada a matriz de covariância cartesiana.'));root.append(correlations);
  const sources=addSection(root,'Procedência',[]);sources.append(node('p',data.attribution));const links=node('div',undefined,'source-links');const names=['Serviço ARI Gaia','Metadados Gaia DR3','Crédito ESA/Gaia/DPAC'];data.source_urls.forEach((url,index)=>{const link=node('a',names[index]||'Fonte do catálogo');link.href=url;link.target='_blank';link.rel='noopener';links.append(link);});sources.append(links);
  root.hidden=false;$('source-empty').hidden=true;$('source-panel').scrollTop=0;
}
async function openSource(id){
  if(sourceBusy)return;sourceBusy=true;requestedSource=id;controls();$('source-status').hidden=false;$('source-status').className='';$('source-status').textContent='Abrindo ficha da fonte…';$('retry-source').hidden=true;
  try{const data=await api('/api/stars/source?'+new URLSearchParams({id}));selected=data.record.id;renderSource(data);$('source-status').hidden=true;document.querySelectorAll('.star-row').forEach(button=>button.setAttribute('aria-current',String('gaia:dr3:'+button.dataset.sourceId===selected)));urlState();}
  catch(error){$('source-status').textContent=error.message;$('source-status').className='error';$('source-card').hidden=true;$('source-empty').hidden=true;$('retry-source').hidden=false;}
  finally{sourceBusy=false;controls();}
}
$('search-form').onsubmit=event=>{event.preventDefault();loadPage($('star-query').value,0);};
$('clear-search').onclick=()=>{$('star-query').value='';loadPage('',0);$('star-query').focus();};
$('previous-page').onclick=()=>loadPage(page.query,Math.max(0,page.offset-pageSize));$('next-page').onclick=()=>loadPage(page.query,page.offset+pageSize);
$('reload-catalog').onclick=()=>catalogue(true);$('retry-source').onclick=()=>openSource(requestedSource);
catalogue();
