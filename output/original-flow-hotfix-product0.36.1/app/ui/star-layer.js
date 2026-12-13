'use strict';
(() => {
  const element = id => document.getElementById(id);
  const panel = element('gaia-layer-panel');
  const query = new URLSearchParams(location.search);
  let state = null, sending = false, reading = false, problem = null;
  try {
    const back = new URL(query.get('fromStars') || '/stars.html', location.origin);
    if (back.origin === location.origin && back.pathname === '/stars.html') {
      element('gaia-layer-catalogue').href = back.pathname + back.search;
    }
  } catch {}
  if (query.get('gaia') === '1') {
    panel.open = true;
    requestAnimationFrame(() => panel.scrollIntoView({block:'start'}));
  }
  function text(id,value) {const e=element(id);if(e.textContent!==value)e.textContent=value;}
  function render() {
    const busy = sending || !state || state.busy;
    element('gaia-layer-load').disabled = busy || state.active;
    text('gaia-layer-load', state?.phase === 'error' && !state.active ? 'Tentar carregar Gaia novamente' : 'Carregar camada Gaia');
    element('gaia-layer-visible').disabled = busy || state.phase !== 'ready' || state.recovery_required;
    element('gaia-layer-visible').checked = Boolean(state?.visible);
    element('gaia-layer-restore').hidden = !state?.active;
    element('gaia-layer-restore').disabled = busy;
    text('gaia-layer-badge', state?.busy ? '· aguardando' : state?.active ? '· ativa · J2016.0' : '· J2016.0');
    if (state) {
      text('gaia-layer-status',problem || state.message);
      element('gaia-layer-status').classList.toggle('error',Boolean(problem) || state.phase === 'error');
    }
  }
  async function request(path, body) {
    const controller = new AbortController(), timer = setTimeout(() => controller.abort(),8000);
    try {
      const response = await fetch(path,{signal:controller.signal,...(body ? {method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)} : {})});
      const result = await response.json();
      if (!response.ok || result.ok === false) throw Error(result.error || 'A camada Gaia está indisponível.');
      return result;
    } catch (error) {
      if (error.name === 'AbortError' || error instanceof TypeError) throw Error('Não foi possível confirmar a camada. Mantenha o simulador aberto e use Atualizar estado para conferir.');
      throw error;
    } finally {clearTimeout(timer);}
  }
  async function refresh() {
    if (reading || sending) return;
    reading = true;
    try {const next = await request('/api/star-layer/state');if(JSON.stringify(next)!==JSON.stringify(state)||problem){state=next;problem=null;render();}element('gaia-layer-refresh').hidden = true;}
    catch (error) {element('gaia-layer-status').textContent = error.message;element('gaia-layer-status').classList.add('error');element('gaia-layer-refresh').hidden = false;}
    finally {reading = false;}
  }
  async function act(body) {
    if (sending || state?.busy) return;
    sending = true;problem = null;render();
    try {state = await request('/api/star-layer/command',body);render();}
    catch (error) {problem = error.message;element('gaia-layer-status').textContent = problem;element('gaia-layer-status').classList.add('error');element('gaia-layer-refresh').hidden = false;}
    finally {sending = false;render();}
  }
  const refreshButton = document.createElement('button');
  refreshButton.id = 'gaia-layer-refresh';refreshButton.className = 'wide';refreshButton.textContent = 'Atualizar estado';refreshButton.hidden = true;
  element('gaia-layer-status').after(refreshButton);refreshButton.onclick = refresh;
  element('gaia-layer-load').onclick = () => act({action:'load'});
  element('gaia-layer-visible').onchange = event => act({action:'visibility',visible:event.target.checked});
  element('gaia-layer-restore').onclick = () => act({action:'restore'});
  panel.addEventListener('toggle',() => {if(panel.open)refresh();});
  setInterval(() => {if(panel.open || state?.active || state?.busy)refresh();},400);
  refresh();
})();
