'use strict';
(()=>{
  const node=id=>document.getElementById(id),root=node('lab-panel');
  const state={tab:'build',collapsed:false,working:false,error:'',base:null,operations:[],applied:false,bodySignature:'',listSignature:'',baseline:null,result:''};
  const text=(element,value)=>{if(element.textContent!==value)element.textContent=value;};
  const fmt=value=>Number(value).toLocaleString('pt-BR',{maximumSignificantDigits:7});
  const phase=p=>p?{system_id:p.system_id,edit_token:p.edit_token,revision:p.revision,expected_time:p.time,frame:p.contract.frame}:null;
  const samePhase=(a,b)=>Boolean(a&&b&&Object.keys(a).every(key=>a[key]===b[key]));
  const move=(id,target)=>{const element=node(id);if(element)node(target).append(element);};
  const wrappers=['workspace-legacy-build','workspace-body-mount','workspace-legacy-additional','workspace-legacy-observe','workspace-details-mount','workspace-legacy-compare'];
  for(const id of wrappers){
    const old=node(id),field=document.createElement('fieldset');field.id=id;old.replaceWith(field);
  }
  // Keep the original controls and listeners. Each native instrument still owns
  // its transaction, recovery and scientific admission.
  const legacy=[...root.children].filter(element=>element.id!=='workspace-shell');
  for(const element of legacy){
    if(element.id==='lab-intro')node('workspace-intro').append(element);
    else if(['gravity-experiences','lab-controls'].includes(element.id))node('workspace-legacy-build').append(element);
    else if(element.id==='body-editor')node('workspace-body-mount').append(element);
    else if(element.id==='simulation-branches')node('workspace-legacy-compare').append(element);
    else if(element.id==='lab-origin'||element.classList.contains('scene-note'))node('workspace-source-mount').append(element);
    else if(['gravity-probe','gravity-instruments','gravity-fields','instrument-history','solar-panel'].includes(element.id))node('workspace-legacy-observe').append(element);
    else if(element.tagName==='DETAILS')node('workspace-legacy-additional').append(element);
    else element.remove();
  }
  for(const id of ['play','reset'])move(id,'workspace-transport');
  for(const id of ['open-spatial','open-layers'])move(id,'workspace-instruments');
  for(const id of ['spatial-panel','layers-panel'])move(id,'workspace-reference-mount');
  move('lab-details','workspace-details-mount');
  text(node('experiment'),'Laboratório');
  const enterLaboratory=node('experiment').onclick;
  node('experiment').onclick=()=>{if(appState?.mode==='experiment'){state.collapsed=false;render();}else enterLaboratory?.();};
  const reopen=document.createElement('button');reopen.id='workspace-reopen';reopen.type='button';reopen.hidden=true;
  reopen.textContent='Abrir laboratório';reopen.setAttribute('aria-controls','lab-panel');reopen.setAttribute('aria-expanded','false');document.body.append(reopen);
  try{state.baseline=JSON.parse(sessionStorage.getItem('cosmos2-creative-baseline')||'null');}catch{}

  function instruments(){
    const spatial=window.spatialInstrument,layer=window.layerInstrument;
    return [{kind:'spatial',state:spatial?.snapshot,pending:spatial?.pending},{kind:'layers',state:layer?.snapshot,pending:layer?.pending}];
  }
  function referenceLock(){return instruments().some(item=>item.pending||item.state?.active||item.state?.busy||item.state?.recovery_required);}
  function busy(){return state.working||pending||instruments().some(item=>item.pending||item.state?.busy);}
  function showTab(name,focus=false){
    if(!['build','observe','compare'].includes(name))return;
    state.tab=name;state.collapsed=false;
    for(const kind of ['build','observe','compare']){
      node('workspace-'+kind).hidden=kind!==name;
      const button=node('workspace-tab-'+kind);button.setAttribute('aria-selected',String(kind===name));button.tabIndex=kind===name?0:-1;
    }
    render();if(focus)node('workspace-tab-'+name).focus();
  }
  function reveal(id,tab){
    showTab(tab);const element=node(id);
    for(let parent=element;parent&&parent!==root;parent=parent.parentElement)if(parent.tagName==='DETAILS')parent.open=true;
    element.scrollIntoView({block:'start'});
    const focus=element.querySelector('summary,button,input,select');focus?.focus();
  }
  function openInstrument(kind){
    showTab('observe');
    for(const name of ['spatial','layers']){
      node(name+'-panel').hidden=name!==kind;
      node('open-'+name).setAttribute('aria-expanded',String(name===kind));
    }
    node(kind+'-panel').scrollIntoView({block:'start'});node(kind+'-panel-close').focus();
  }
  async function perform(request,message,path){
    const value=await command(request,message,path);
    if(!value)throw Error(node('notice').textContent||'A operação não foi confirmada.');
    return value;
  }
  async function action(task){
    if(busy())return;
    state.working=true;state.error='';render();
    try{return await task();}
    catch(error){state.error=error.message;text(node('notice'),error.message);}
    finally{state.working=false;render();}
  }
  async function closeReferences(){
    const before=await referencePanels.readJSON('/api/state');
    const protectedPhase=value=>JSON.stringify(Object.fromEntries(['system_id','revision','time','bodies','atlas_initial','interventions'].map(key=>[key,value.physics?.[key]])));
    for(const kind of ['layers','spatial']){
      const value=await referencePanels.readJSON('/api/'+kind+'/state');
      if(value.busy)throw Error('Aguarde a confirmação da referência antes de voltar à edição.');
      if(value.active||value.recovery_required){
        const restored=await referencePanels.readJSON('/api/'+kind+'/command',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({command:'leave',guard:value.guard})},120000);
        const instrument=kind==='layers'?window.layerInstrument:window.spatialInstrument;if(instrument&&restored[kind])instrument.snapshot=restored[kind];
      }
    }
    const after=await referencePanels.readJSON('/api/state');
    if(protectedPhase(before)!==protectedPhase(after))throw Error('A fase mudou durante a restauração. Confira a cena antes de continuar.');
    await updateState();
  }
  function rememberBaseline(record){
    state.baseline={id:record.id,name:record.name,system_id:record.system_id,time:record.time};
    sessionStorage.setItem('cosmos2-creative-baseline',JSON.stringify(state.baseline));
  }
  async function saveBaseline(name){
    if(referenceLock())await closeReferences();
    await perform({command:'pause'},'Experimento pausado para guardar uma versão.');
    const p=appState?.physics;if(!p?.paused)throw Error('A fase pausada ainda não foi confirmada.');
    const value=await perform({...phase(p),command:'create_branch',name},'Ponto de partida guardado.');
    const record=value.ack?.result;if(!record?.id)throw Error('O arquivo da versão não foi confirmado.');
    rememberBaseline(record);return record;
  }
  function describe(step,p){
    const name=p?.bodies.find(body=>body.id===step.body_id)?.name||'Corpo indisponível';
    return step.kind==='mass_factor'?name+' · massa ×'+fmt(step.factor):name+' · Δv = ['+step.delta_m_s.map(fmt).join('; ')+'] m/s';
  }
  let agendaSignature='';
  function showAgenda(){
    showTab('build');
    node('composer-panel').open=true;
    const start=node('event-feedback');
    start.focus({preventScroll:true});
    start.scrollIntoView({block:'start',inline:'nearest'});
  }
  node('workspace-agenda').onclick=showAgenda;
  function eventError(message){
    const error=node('event-error');
    error.hidden=!message;
    text(error,message);
    node('event-time').setAttribute('aria-invalid',String(Boolean(message)));
  }
  node('event-time').oninput=()=>eventError('');
  function renderSchedule(p,disabled,canSubmit){
    const schedule=p?.composition,events=schedule?.events||[];
    const seconds=time=>fmt(time*p.physical_scale.time_unit_s)+' s';
    node('event-time').disabled=disabled;
    node('event-schedule-button').disabled=!canSubmit||!schedule?.schedule_digest||events.length>=schedule.maximum_events;
    const notice=p?.integration_notice;
    const feedback=node('event-feedback');
    feedback.setAttribute('role',notice?'alert':'status');
    const description=events.length
      ?'Próximo evento em t = '+seconds(events[0].time)+(p.paused?' · evolução pausada.':' · em evolução.')
      :'Nenhum evento agendado.';
    const full=events.length===schedule?.maximum_events;
    text(feedback,notice||((full?'Agenda cheia. Cancele um evento ou avance a evolução. ':'')+description));
    const signature=JSON.stringify([p?.system_id,p?.edit_token,p?.revision,schedule?.schedule_digest,disabled,p?.paused]);
    if(signature===agendaSignature)return;
    agendaSignature=signature;
    function eventRow(event){
      const row=document.createElement('li');
      row.textContent='t = '+seconds(event.time)+' · '+event.label+'\n'+event.operations.map(step=>describe(step,p)).join('\n');
      return row;
    }
    const applied=(schedule?.groups||[]).filter(group=>group.scheduled);
    node('workspace-agenda').hidden=!events.length&&!applied.length;
    text(node('workspace-agenda'),events.length?'Ver agenda · '+events.length+(events.length===1?' evento':' eventos'):'Ver eventos aplicados');
    node('event-history').hidden=!applied.length;
    node('event-applied').replaceChildren(...applied.map(eventRow));
    node('event-list').replaceChildren(...events.map(event=>{
      const row=eventRow(event),cancel=document.createElement('button');
      cancel.type='button';
      cancel.textContent=p.paused?'Cancelar evento':'Pause para cancelar';
      cancel.disabled=disabled||!p.paused;
      cancel.setAttribute('aria-label',cancel.textContent+' · '+event.label+' em '+seconds(event.time));
      cancel.onclick=()=>action(async()=>{
        await perform({...phase(appState.physics),command:'cancel_event',event_id:event.id,
                       expected_schedule:schedule.schedule_digest},'Evento cancelado.');
        state.result='Evento cancelado.';
        eventError('');
      });
      row.append(cancel);
      return row;
    }));
  }
  node('event-form').onsubmit=event=>{
    event.preventDefault();
    if(node('event-schedule-button').disabled||!node('composer-label').reportValidity())return;
    const field=node('event-time'),p=appState.physics;
    if(!field.validity.valid||field.valueAsNumber<=p.time*p.physical_scale.time_unit_s){
      eventError('Escolha um instante posterior a '+fmt(p.time*p.physical_scale.time_unit_s)+' s.');
      field.focus();
      return;
    }
    eventError('');
    action(async()=>{
      const value=await perform({...state.base,command:'schedule_interventions',time_s:field.valueAsNumber,
        expected_schedule:p.composition.schedule_digest,label:node('composer-label').value,
        operations:structuredClone(state.operations)},'Evento agendado. Inicie a evolução para aplicá-lo.');
      if(!value.ack?.result?.id)throw Error('Confira a agenda antes de enviar a lista novamente.');
      state.operations=[];
      field.value='';
      state.result='';
      showAgenda();
    });
  };
  function render(){
    const p=appState?.physics,lab=appState?.mode==='experiment',locked=referenceLock(),waiting=busy();
    document.body.classList.toggle('creative-laboratory',lab);
    document.body.classList.toggle('workspace-collapsed',lab&&state.collapsed);
    node('experiment').setAttribute('aria-controls','lab-panel');node('experiment').setAttribute('aria-expanded',String(lab&&!state.collapsed));
    reopen.hidden=!lab||!state.collapsed;reopen.setAttribute('aria-expanded',String(!state.collapsed));
    text(node('workspace-state'),!p?'Conectando à cena…':p.bodies.length+(p.bodies.length===1?' corpo · ':' corpos · ')+(p.paused?'pausado':'em evolução')+'\nt = '+fmt(p.time*p.physical_scale.time_unit_s)+' s · revisão '+p.revision);
    node('workspace-transport').hidden=locked;node('play').hidden=locked;node('play').disabled=waiting;
    node('reset').disabled=waiting||locked;
    node('workspace-resume').hidden=!locked;node('workspace-resume').disabled=waiting;
    node('workspace-edit').hidden=!locked;node('workspace-edit').disabled=waiting;
    node('workspace-reference-state').hidden=!locked;
    text(node('workspace-reference-state'),instruments().some(item=>item.state?.recovery_required)?'Uma referência precisa de restauração. Volte à edição para recuperar a cena.':'Referências congeladas · fase pausada. Feche-as para editar ou iniciar.');
    text(node('workspace-error'),state.error);
    for(const id of wrappers)node(id).disabled=waiting||locked;
    for(const id of ['workspace-examples','workspace-studies','workspace-bodies','workspace-copy-solar','workspace-empty','workspace-save-baseline'])node(id).disabled=waiting||locked||!p;
    node('workspace-restore-baseline').disabled=waiting||!state.baseline||!p;
    text(node('workspace-baseline-state'),state.baseline?'Guardado: '+state.baseline.name+'\nUse Voltar ao ponto de partida para desfazer as alterações posteriores.':'Nenhum ponto de partida guardado neste percurso.');
    const current=samePhase(state.base,phase(p))&&p?.paused;
    node('composer-prepare').disabled=waiting||locked||!p;
    node('composer-fields').disabled=waiting||locked||!current||state.applied;
    node('composer-apply').disabled=waiting||locked||!current||!state.operations.length||state.applied;
    renderSchedule(p,waiting||locked||!p,!node('composer-apply').disabled);
    node('composer-clear').disabled=waiting||!state.operations.length;
    text(node('composer-phase'),!state.base?'Prepare a fase para montar sua combinação.':!current?'A cena mudou. Pause e prepare novamente; sua lista foi conservada.':state.applied?'Combinação aplicada. Prepare novamente para montar outra variação.':'Fase preparada · t = '+fmt(p.time*p.physical_scale.time_unit_s)+' s. As mudanças só serão aplicadas ao confirmar a lista.');
    const bodySignature=JSON.stringify((p?.bodies||[]).map(body=>[body.id,body.name]));
    if(state.bodySignature!==bodySignature){
      const selected=node('composer-body').value;node('composer-body').replaceChildren(...(p?.bodies||[]).map(body=>new Option(body.name,body.id)));
      if(p?.bodies.some(body=>body.id===selected))node('composer-body').value=selected;state.bodySignature=bodySignature;
    }
    const listSignature=JSON.stringify([state.operations,bodySignature,waiting]);
    if(state.listSignature!==listSignature){
      node('composer-list').replaceChildren(...state.operations.map((step,index)=>{
        const row=document.createElement('li'),label=document.createElement('span'),remove=document.createElement('button');
        label.textContent=describe(step,p);remove.type='button';remove.textContent='Remover alteração '+(index+1);remove.disabled=waiting;
        remove.onclick=()=>{state.operations.splice(index,1);state.applied=false;state.result='';render();};row.append(label,remove);return row;
      }));state.listSignature=listSignature;
    }
    node('composer-empty').hidden=state.operations.length>0;
    const last=p?.composition?.groups?.at(-1);
    const changes=last?.operations.length;
    const bodies=last?.body_ids.length;
    const summary=last&&!last.scheduled
      ?last.label+'\n'+changes+(changes===1?' alteração em ':' alterações em ')+bodies+(bodies===1?' corpo.':' corpos.')
      :'';
    text(node('composer-result'),state.result||summary);
  }
  for(const kind of ['build','observe','compare'])node('workspace-tab-'+kind).onclick=()=>showTab(kind);
  node('workspace-shell').querySelector('[role=tablist]').addEventListener('keydown',event=>{
    const keys=['build','observe','compare'],index=keys.indexOf(state.tab);
    if(!['ArrowLeft','ArrowRight','Home','End'].includes(event.key))return;
    event.preventDefault();showTab(event.key==='Home'?keys[0]:event.key==='End'?keys.at(-1):keys[(index+(event.key==='ArrowRight'?1:2))%3],true);
  });
  node('workspace-collapse').onclick=()=>{state.collapsed=true;render();reopen.focus();};
  reopen.onclick=()=>{state.collapsed=false;render();node('workspace-collapse').focus();};
  node('workspace-examples').onclick=()=>reveal('gravity-experiences','build');
  node('workspace-bodies').onclick=()=>reveal('body-editor','build');
  const draft=node('empty-scene');
  let originalPhase=null,originalSchedule=null,archived=false;
  node('workspace-empty').onclick=()=>action(async()=>{
    if(referenceLock())throw Error('Feche a referência para criar uma cena vazia.');
    await perform({command:'pause'},'Cena anterior pausada.');
    const p=appState.physics;
    if(!p?.paused)throw Error('Aguarde a confirmação da pausa.');
    originalPhase=phase(p);
    originalSchedule=p.composition?.schedule_digest;
    archived=false;
    node('empty-form').reset();
    node('empty-error').hidden=true;
    draft.showModal();
    node('empty-name').focus();
  });
  draft.oncancel=event=>{if(state.working)event.preventDefault();};
  node('empty-cancel').onclick=()=>draft.close();
  node('empty-form').onsubmit=event=>{
    event.preventDefault();
    const name=node('empty-name').value.trim(),mass=node('empty-mass').valueAsNumber;
    const error=node('empty-error');
    const showError=message=>{
      text(error,message);
      error.hidden=false;
      error.scrollIntoView({block:'nearest'});
    };
    const p=appState.physics,unit=p.physical_scale.mass_unit_kg;
    if(!name)return showError('Informe o nome do primeiro corpo.');
    if(!Number.isFinite(mass)||mass/unit<1e-12||mass/unit>100){
      const bound=value=>value.toExponential(5).replace('e+','e');
      return showError('Faixa aproximada de '+bound(1e-12*unit)+' a '+bound(100*unit)+' kg. Experimente 1e20.');
    }
    if(!samePhase(originalPhase,phase(p))||!p.paused||p.composition?.schedule_digest!==originalSchedule){
      return showError('A cena anterior mudou. Volte e abra um novo rascunho.');
    }
    action(async()=>{
      node('empty-create').disabled=node('empty-cancel').disabled=true;
      try{
        if(!archived){
          await saveBaseline('Antes da cena vazia');
          archived=true;
        }
        await perform({...originalPhase,command:'new_system',name,mass_kg:mass,position_m:[0,0,0],velocity_m_s:[0,0,0]},
                      'Primeiro corpo criado. Use Criar ou editar corpos para continuar.');
        state.base=null;
        state.operations=[];
        state.result='';
        state.applied=false;
        draft.close();
        reveal('body-editor','build');
      }catch(failure){
        showError(failure.message);
      }finally{
        node('empty-create').disabled=node('empty-cancel').disabled=false;
      }
    });
  };
  node('workspace-events').onclick=()=>reveal('composer-panel','build');
  node('workspace-edit').onclick=()=>action(async()=>{await closeReferences();showTab('build');text(node('notice'),'Referências fechadas; fase preservada para editar.');});
  node('workspace-resume').onclick=()=>action(async()=>{await closeReferences();await perform({command:'resume'},'Referências fechadas; evolução retomada.');});
  function copySolar(utc=null,reference=null,bodyReference=null){
    return action(async()=>{
      if(appState.mode==='atlas')await perform({command:'enter'},'Consultando o experimento que será guardado.');
      await saveBaseline(utc?'Antes da cópia de '+utc.slice(0,10):'Antes da cópia do Atlas');
      try{
        await perform({command:'atlas'},'Cena guardada. Abrindo o Atlas.');
        const epoch=utc||(await referencePanels.readJSON('/api/atlas/state')).epoch.utc;
        const request=utc?{utc:epoch,preserve_atlas_clock:true}:{utc:epoch};
        await perform(request,'Cópia pausada criada. Use Comparar para voltar à cena guardada.','/api/solar/experiment');
      }catch(error){
        throw Error(error.message+' A cena anterior está guardada. No Laboratório, abra Comparar e use Voltar ao ponto de partida.');
      }
      state.base=null;state.operations=[];state.result='';
      if(reference){
        openInstrument(reference);
        if(bodyReference)window.layerInstrument.selectReference(bodyReference);
      }else showTab('build');
    });
  }
  node('workspace-copy-solar').onclick=()=>copySolar();
  for(const kind of ['spatial','layers']){
    node(kind+'-copy').onclick=()=>copySolar(null,kind);
  }
  node('workspace-save-baseline').onclick=()=>{
    if(node('workspace-baseline-name').reportValidity())action(()=>saveBaseline(node('workspace-baseline-name').value));
  };
  node('workspace-restore-baseline').onclick=()=>action(async()=>{
    if(!state.baseline)return;
    if(referenceLock())await closeReferences();
    await perform({command:'pause'},'Experimento pausado para restaurar o ponto de partida.');
    await perform({...phase(appState.physics),command:'load_branch',branch_id:state.baseline.id},'Ponto de partida restaurado e pausado.');
    state.base=null;state.applied=false;state.result='Ponto de partida restaurado. Sua lista de alterações foi conservada para outra tentativa.';
  });
  node('composer-prepare').onclick=()=>action(async()=>{
    await perform({command:'pause'},'Experimento pausado para montar sua combinação.');
    if(!appState?.physics?.paused)throw Error('A fase pausada ainda não foi confirmada.');
    state.base=phase(appState.physics);state.applied=false;state.result='';
  });
  function chooseKind(){
    const impulse=node('composer-kind').value==='velocity_delta';node('composer-factor-field').hidden=impulse;node('composer-factor').disabled=impulse;
    node('composer-velocity-fields').hidden=!impulse;node('composer-velocity-fields').disabled=!impulse;
  }
  node('composer-kind').onchange=chooseKind;chooseKind();
  node('composer-form').onsubmit=event=>{
    event.preventDefault();if(node('composer-fields').disabled||!node('composer-form').reportValidity())return;
    if(state.operations.length>=16){state.error='Esta combinação permite até16 alterações.';render();return;}
    const body_id=node('composer-body').value,kind=node('composer-kind').value;
    state.operations.push(kind==='mass_factor'?{kind,body_id,factor:Number(node('composer-factor').value)}:{kind,body_id,delta_m_s:['x','y','z'].map(key=>Number(node('composer-dv'+key).value))});
    state.applied=false;state.result='';render();
  };
  node('composer-clear').onclick=()=>{state.operations=[];state.applied=false;state.result='Lista limpa; a fase física foi preservada.';render();};
  node('composer-apply').onclick=()=>{
    if(!node('composer-label').reportValidity()||node('composer-apply').disabled)return;
    action(async()=>{
      const value=await perform({...state.base,command:'compose_interventions',label:node('composer-label').value,operations:structuredClone(state.operations)},'Combinação aplicada no mesmo instante; experimento pausado.');
      const result=value.ack?.result;if(!result?.group)throw Error('A composição não foi confirmada pelo processo físico.');
      state.base=phase(appState.physics);state.applied=true;
      state.result=result.group.operations.length+' alterações aplicadas em '+result.changes+' corpos.\nΔM externo: '+fmt(result.external_mass_delta_kg)+' kg\nΔE externo: '+fmt(result.external_energy_delta_J)+' J\nInicie a evolução para observar a interação.';
    });
  };
  window.creativeLaboratory={openInstrument,showTab,render,copySolar};
  window.updateCreativeLaboratory=render;
  setInterval(render,300);render();
})();
