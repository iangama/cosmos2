'use strict';
// Headless UI/HTTP fixtures only. Native owner-launcher admission is separate.
const fs=require('node:fs'),path=require('node:path'),http=require('node:http'),crypto=require('node:crypto'),assert=require('node:assert/strict');
const root=path.resolve(__dirname,'..'),args=Object.fromEntries(process.argv.slice(2).map(s=>s.split('=')));
const label=args['--label'];assert(/^[a-z0-9-]+$/.test(label||''));
const product=path.resolve(root,args['--product']||'output/creative-laboratory-samples-staging'),ui=path.join(product,'app/ui');
const out=path.join(root,`evidence/creative-laboratory-ui-${label}.json`),folder=path.join(root,`output/creative-laboratory-ui-${label}`);
assert(!fs.existsSync(out)&&!fs.existsSync(folder));fs.mkdirSync(folder);
const clone=v=>JSON.parse(JSON.stringify(v)),sha=p=>crypto.createHash('sha256').update(fs.readFileSync(p)).digest('hex');
const units={...JSON.parse(fs.readFileSync(path.join(root,'data/science/canonical-units.json'),'utf8'))};
units.time_unit_s=Math.sqrt(units.length_unit_m**3/units.nominal_GM_unit_m3_s2);units.mass_unit_kg=units.nominal_GM_unit_m3_s2/units.G_m3_kg_s2;units.velocity_unit_m_s=units.length_unit_m/units.time_unit_s;
const bodies=[['sun','Sol','10',1],['earth','Terra','399',3e-6],['moon','Lua','301',3.7e-8],['jupiter','Júpiter','599',.00095]].map(([id,name,code,mass],i)=>({id,name,reference_id:'sol:naif:'+code,mass,position:[i,0,0],velocity:[0,i*.1,0],attributes:{radius_m:100}}));
const empty=kind=>({guard:{session_id:'fixture-'+kind,artifact_id:null,revision:0},active:false,busy:false,recovery_required:false,error:null,artifact:null,checkpoint_available:false,branches:[],import_preview:null});
let fixture;
function reset(){fixture={app:{mode:'experiment',checkpoint_available:false,physics:{system_id:'source',edit_token:'token',revision:0,time:0,paused:true,bodies:clone(bodies),physical_scale:units,contract:{frame:'initial_barycenter_inertial'},composition:{groups:[]},branches:{branches:[]}}},snapshots:{spatial:empty('spatial'),layers:empty('layers')},posts:[],archives:{},serial:0,slow:false,changeOnLeave:false};}
reset();
const sources=['index.html','laboratory.js','laboratory.css','branches.js','force-studies.js','reference-panels.js','is6-spatial.js','is6-layers.js','option-controls.js'];
const proof={accepted:false,completed:false,installed:false,native_user_flow_accepted:false,checks:[],captures:[],
  sources_sha256:Object.fromEntries([__filename,path.join(root,'scripts/verify-laboratory-samples.py'),...sources.map(n=>path.join(ui,n))].map(p=>[path.relative(root,p),sha(p)])),
  scope:'Isolated Chromium with actual prepared UI and controlled HTTP phase/reference fixtures. Force examples use the staged Python models in a temporary folder. No native scene, original shortcut or delivered-product acceptance.'};
function reply(res,status,value,type='application/json'){res.writeHead(status,{'Content-Type':type,'Cache-Control':'no-store'});res.end(type==='application/json'?JSON.stringify(value):value);}
const bootstrap=()=>`let appState=${JSON.stringify(fixture.app)},pending=false,atlasPending=false,atlasState={epoch:{utc:'2026-12-03T00:00:00'}};
const $=id=>document.getElementById(id);
function mode(){document.getElementById('lab-panel').hidden=appState.mode!=='experiment';document.getElementById('atlas-panel').hidden=appState.mode==='experiment';document.getElementById('lab-details').hidden=appState.mode!=='experiment';}
function editGuard(p){return {edit_token:p.edit_token,system_id:p.system_id,revision:p.revision,expected_time:p.time,frame:p.contract.frame};}
async function updateState(){appState=await(await fetch('/api/state')).json();mode();if(window.updateCreativeLaboratory)updateCreativeLaboratory();updateBranches(appState.physics);}
async function command(request,message,path='/api/command'){
 if(pending)return;pending=true;
 try{const response=await fetch(path,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(request)});const value=await response.json();if(!response.ok||value.ok===false)throw Error(value.error);await updateState();document.getElementById('notice').textContent=message;return value;}
 catch(error){document.getElementById('notice').textContent=error.message;}
 finally{pending=false;updateBranches(appState.physics);}
}
document.getElementById('play').onclick=()=>command({command:appState.physics.paused?'resume':'pause'},'Evolução confirmada.');
document.getElementById('reset').onclick=()=>command({command:'reset'},'Reiniciado.');
document.getElementById('experiment').onclick=()=>command({command:'enter'},'Laboratório aberto.');
mode();`;
const worker=require('node:child_process').spawn(path.join(root,'.tooling/python/Scripts/python.exe'),['-Xutf8','-u','scripts/verify-laboratory-samples.py','--pipe'],{cwd:root,stdio:['pipe','pipe','inherit']});
const queue=[];
require('node:readline').createInterface({input:worker.stdout}).on('line',line=>queue.shift()(JSON.parse(line)));
worker.on('exit',()=>{while(queue.length)queue.shift()({ok:false,error:'Processo de teste indisponível.'});});
function simulate(route,request){
  return new Promise(resolve=>{queue.push(resolve);worker.stdin.write(JSON.stringify({route,request,state:fixture.app})+'\n');});
}
const server=http.createServer(async(req,res)=>{
  const route=new URL(req.url,'http://localhost').pathname;
  if(route==='/api/forces/catalog')return reply(res,200,await simulate('catalog',{}));
  if(route==='/api/forces/studies'){
    let raw='';for await(const chunk of req)raw+=chunk;
    const result=await simulate('command',JSON.parse(raw));
    return reply(res,result.ok?200:400,result);
  }
  if(route==='/api/state')return reply(res,200,fixture.app);
  if(route==='/api/atlas/state')return reply(res,200,{epoch:{utc:'2026-12-03T00:00:00'}});
  const instrument=route.match(/^\/api\/(spatial|layers)\/(state|command)$/);
  if(instrument){
    const [,kind,action]=instrument;if(action==='state')return reply(res,200,fixture.snapshots[kind]);
    let raw='';for await(const chunk of req)raw+=chunk;const body=JSON.parse(raw);fixture.posts.push({route,body});
    const value=fixture.snapshots[kind];
    if(body.command==='leave'){value.active=false;value.recovery_required=false;value.guard.revision++;if(fixture.changeOnLeave)fixture.app.physics.revision++;}
    return reply(res,200,{ok:true,[kind]:value});
  }
  if(route==='/api/command'||route==='/api/solar/experiment'){
    let raw='';for await(const chunk of req)raw+=chunk;const body=JSON.parse(raw);fixture.posts.push({route,body:clone(body)});
    if(fixture.slow&&body.command==='compose_interventions')await new Promise(resolve=>setTimeout(resolve,450));
    let result={},p=fixture.app.physics;
    if(body.command==='pause')p.paused=true;
    if(body.command==='resume'){p.paused=false;p.time+=.01;}
    if(body.command==='atlas')fixture.app.mode='atlas';
    if(body.command==='enter')fixture.app.mode='experiment';
    if(body.command==='new_system'){
      if(fixture.failNextCreation){fixture.failNextCreation=false;return reply(res,400,{ok:false,error:'Criação interrompida'});}
      assert.equal(body.system_id,p.system_id);
      assert.equal(body.edit_token,p.edit_token);
      assert.deepEqual(body.position_m,[0,0,0]);
      assert.deepEqual(body.velocity_m_s,[0,0,0]);
      p.system_id='created';
      p.edit_token='new-scene';
      p.bodies=[{id:'first',name:body.name,mass:body.mass_kg/units.mass_unit_kg}];
    }
    if(['schedule_interventions','cancel_event'].includes(body.command)){
      const schedule=p.composition;
      if(!p.paused||body.expected_schedule!==schedule.schedule_digest)return reply(res,400,{ok:false,error:'A agenda mudou.'});
      if(body.command==='schedule_interventions'){
        result={id:'event-'+fixture.serial,label:body.label,operations:body.operations,time:body.time_s/units.time_unit_s};
        schedule.events.push(result);
      }else{
        schedule.events=schedule.events.filter(event=>event.id!==body.event_id);
      }
      schedule.schedule_digest=String(++fixture.serial);
    }
    if(body.command==='create_branch'){
      const id='branch:'+String(++fixture.serial).padStart(32,'0');fixture.archives[id]=clone(p);
      result={id,name:body.name,system_id:p.system_id,time:p.time};p.branches.branches.push(result);
    }
    if(body.command==='load_branch'){
      const archived=fixture.archives[body.branch_id];if(!archived)return reply(res,400,{ok:false,error:'Versão indisponível.'});
      fixture.app.physics=clone(archived);fixture.app.physics.edit_token='restored-'+fixture.serial;
    }
    if(route==='/api/solar/experiment'){fixture.app.mode='experiment';fixture.app.physics=clone(fixture.app.physics);fixture.app.physics.system_id='copy-solar';}
    if(body.command==='compose_interventions'){
      if(body.system_id!==p.system_id||body.revision!==p.revision||body.expected_time!==p.time)return reply(res,400,{ok:false,error:'A fase mudou.'});
      const trial=clone(p),ids=[];
      for(const step of body.operations){
        const b=trial.bodies.find(b=>b.id===step.body_id);if(!b)return reply(res,400,{ok:false,error:'Corpo indisponível.'});
        if(!ids.includes(b.id))ids.push(b.id);
        if(step.kind==='mass_factor')b.mass*=step.factor;
        else b.velocity=b.velocity.map((v,k)=>v+step.delta_m_s[k]/units.velocity_unit_m_s);
        if(b.mass<1e-12||b.mass>100)return reply(res,400,{ok:false,error:'Massa fora do domínio do editor.'});
      }
      const group={id:'fixture-group',label:body.label,operations:body.operations,body_ids:ids,time:p.time};
      trial.revision+=ids.length;trial.composition.groups.push(group);fixture.app.physics=trial;
      result={group,changes:ids.length,external_mass_delta_kg:1,external_energy_delta_J:2};
    }
    return reply(res,200,{ok:true,ack:{result}});
  }
  if(route==='/'){
    let html=fs.readFileSync(path.join(ui,'index.html'),'utf8').replace(/<script\b[^>]*>[\s\S]*?<\/script>/gi,'');
    html=html.replace('</body>',`<script>${bootstrap()}</script><script src="reference-panels.js"></script><script src="is6-spatial.js"></script><script src="is6-layers.js"></script><script src="option-controls.js"></script><script src="branches.js"></script><script>updateBranches(appState.physics)</script><script src="laboratory.js"></script><script src="force-studies.js"></script></body>`);
    return reply(res,200,html,'text/html; charset=utf-8');
  }
  if(/^\/[a-z0-9.-]+\.(js|css)$/.test(route)){
    const file=path.join(ui,route.slice(1));if(fs.existsSync(file))return reply(res,200,fs.readFileSync(file),route.endsWith('js')?'text/javascript':'text/css');
  }
  reply(res,404,{});
});
let browser,origin;
const wait=async(page,fn)=>page.waitForFunction(fn,null,{timeout:5000});
const choose=async(page,id,value)=>{await page.locator('#'+id+'-choice').click();await page.locator('[role=option][data-choice-value="'+value+'"]').click();};
async function prepare(page){await page.locator('#composer-prepare').click();await wait(page,()=>!document.getElementById('composer-fields').disabled);}
async function addFactor(page,body,factor){await choose(page,'composer-body',body);await choose(page,'composer-kind','mass_factor');await page.locator('#composer-factor').fill(String(factor));await page.locator('#composer-add').click();}
async function test(name,run,setup,scale=1){
  reset();if(setup)setup();const page=await browser.newPage({viewport:{width:1440,height:900}});page.setDefaultTimeout(4000);const errors=[];page.on('pageerror',e=>errors.push(e.message));
  await page.addInitScript(scale=>{document.addEventListener('DOMContentLoaded',()=>{document.documentElement.style.setProperty('--ui-scale',String(scale));document.body.classList.toggle('large-ui',scale>1);});},scale);
  try{
    await page.goto(origin);await wait(page,()=>window.creativeLaboratory&&window.spatialInstrument.online&&window.layerInstrument.online);
    await run(page);assert.deepEqual(errors,[]);proof.checks.push({name,passed:true});
  }catch(error){proof.checks.push({name,passed:false,error:error.message,stack:error.stack,page_errors:errors});const png=path.join(folder,name+'-failure.png');await page.screenshot({path:png});proof.captures.push({path:path.relative(root,png),sha256:sha(png)});}
  finally{await page.close();}
}
async function main(){
  await new Promise(resolve=>server.listen(0,'127.0.0.1',resolve));origin='http://127.0.0.1:'+server.address().port;
  const {chromium}=require('/home/an/.npm/_npx/e41f203b7505f1fb/node_modules/playwright');browser=await chromium.launch({headless:true});
  for(const scale of [1,1.5]){
    await test('copias-reais-cinco-modelos-'+scale,async page=>{
      const original=clone(fixture.app);
      const id=name=>page.locator('#study-'+name);
      const capture=async name=>{
        const png=path.join(folder,name+'-'+scale+'.png');
        await page.screenshot({path:png});
        proof.captures.push({path:path.relative(root,png),sha256:sha(png)});
      };
      const compare=async()=>{
        await id('calculate').click();
        await id('result').waitFor({timeout:15000});
        assert(await id('measures').locator('strong').count()>=3);
        assert(await id('chart').isVisible());
      };
      await page.locator('#workspace-studies').click();
      await wait(page,()=>!document.getElementById('study-controls').disabled);
      await id('source').locator('summary').click();
      await choose(page,'study-body','earth');
      await id('read').click();
      await wait(page,()=>document.getElementById('study-sample').textContent.includes('fora da faixa'));
      await choose(page,'study-body','sun');
      await id('read').click();
      await wait(page,()=>document.getElementById('study-sample').textContent.includes('Sol'));
      await id('param-radius_au').fill('0');
      await id('calculate').click();
      await wait(page,()=>document.getElementById('study-status').textContent.includes('fora da faixa'));
      await id('param-radius_au').fill('2');
      await compare();
      await capture('orbita');
      const title=await id('changes').textContent();
      assert.match(title,/1 → 2/);
      assert.match(title,/1 → 1,0000000003/);
      assert(await id('provenance').isVisible());
      const origin=await id('origin').textContent();
      assert.match(origin,/Sol · amostra fixa/);
      await id('play').click();
      await wait(page,()=>+document.getElementById('study-time').value>0&&+document.getElementById('study-time').value<239);
      await id('play').click();
      await id('visible').click();
      assert(await id('chart').isHidden());
      await id('visible').click();
      await id('name').fill('Órbita teste');
      await id('save').click();
      await wait(page,()=>document.getElementById('study-storage-status').textContent.includes('guardada'));
      const saved=await id('versions').inputValue();
      for(const [model,key] of [['electromagnetic','magnetic_deflection'],['strong','dt_fusion'],['weak','electron_capture'],['stellar','pp_fusion']]){
        await choose(page,'study-model',model);
        if(model==='weak')await choose(page,'study-param-species','be7');
        if(model==='electromagnetic')await id('param-E_Vm').fill('0.5');
        await id('effect-'+key).click();
        await compare();
        assert.match(await id('changes').textContent(),/Desligado/);
        if(model==='stellar')await capture('rede');
        await id('edit').click();
      }
      await id('library').locator('summary').click();
      await choose(page,'study-versions',saved);
      await id('open').click();
      await wait(page,()=>document.getElementById('study-result-title').textContent.includes('Reaberta'));
      assert.equal(await id('model').inputValue(),'gravity');
      assert.equal(await id('changes').textContent(),title);
      await id('provenance').locator('summary').click();
      assert.equal(await id('origin').textContent(),origin);
      await capture('origem');
      await id('param-mass_solar').fill('1.1');
      await compare();
      assert(await id('provenance').isHidden());
      await id('reset').click();
      assert.equal(await id('param-radius_au').inputValue(),'1');
      assert(await id('result').isHidden());
      await id('close').click();
      assert(await id('panel').isHidden());
      assert.deepEqual(fixture.app,original);
    },()=>{fixture.app.physics.bodies[0].mass=1.0000000003108473;},scale);
    await test('busca-independente-e-recuperacao-'+scale,async page=>{
      await page.locator('#workspace-tab-compare').click();
      await page.locator('#simulation-branches summary').click();
      const first=page.locator('#branch-first'),second=page.locator('#branch-second');
      const filter=page.locator('#branch-first-filter');
      assert.equal(await first.inputValue(),'branch:ccffff');
      assert.equal(await second.inputValue(),'branch:bbaaaa');
      await filter.fill('jupiter');
      assert.equal(await first.inputValue(),'branch:aacccc');
      await page.locator('#branch-second-filter').fill('FFFF');
      assert.equal(await second.inputValue(),'branch:ccffff');
      await filter.fill('inexistente');
      assert(await first.isDisabled()&&await page.locator('#branch-load').isDisabled());
      assert(await page.locator('#branch-compare').isDisabled());
      assert.match(await page.locator('#branch-first-count').textContent(),/Limpe/);
      await filter.fill('');
      assert.equal(await second.inputValue(),'branch:ccffff');
      assert(await page.locator('#branch-compare').isDisabled());
      await choose(page,'branch-first','branch:bbaaaa');
      assert(await page.locator('#branch-compare').isEnabled());
      await filter.fill('lua');
      await page.locator('#branch-create').click();
      await wait(page,()=>document.getElementById('branch-first').value.endsWith('000001'));
      assert.equal(await filter.inputValue(),'');
      assert.equal(await second.inputValue(),'branch:ccffff');
    },()=>{
      fixture.app.physics.branches={maximum_branches:128,branches:[
        {id:'branch:aacccc',name:'Júpiter',created_utc:'2026-10-01'},
        {id:'branch:ccffff',name:'Terra',created_utc:'2026-12-01'},
        {id:'branch:bbaaaa',name:'Lua',created_utc:'2026-11-01'}]};
    },scale);
    await test('nova-tentativa-sem-duplicar-arquivo-'+scale,async page=>{
      await page.locator('#workspace-empty').click();
      await page.locator('#empty-create').click();
      await wait(page,()=>document.getElementById('empty-error').textContent.includes('interrompida'));
      assert.equal(fixture.app.physics.system_id,'source');
      await page.locator('#empty-create').click();
      await page.locator('#empty-scene').waitFor({state:'hidden'});
      assert.equal(fixture.app.physics.system_id,'created');
      assert.equal(Object.keys(fixture.archives).length,1);
      assert.match(await page.locator('#workspace-state').textContent(),/^1 corpo ·/);
    },()=>{fixture.failNextCreation=true;},scale);
    await test('cena-vazia-cancelar-criar-e-restaurar-'+scale,async page=>{
      const original=clone(fixture.app.physics);
      const open=page.locator('#workspace-empty');
      await open.click();
      await page.locator('#empty-scene').waitFor();
      await page.keyboard.press('Escape');
      await page.locator('#empty-scene').waitFor({state:'hidden'});
      assert.deepEqual(fixture.app.physics,original);
      await open.click();
      await page.locator('#empty-name').fill('Corpo A');
      await page.locator('#empty-mass').fill('0');
      await page.locator('#empty-create').click();
      await page.locator('#empty-error').waitFor();
      assert.equal(Object.keys(fixture.archives).length,0);
      const png=path.join(folder,'vazia-'+scale+'.png');
      await page.screenshot({path:png});
      proof.captures.push({path:path.relative(root,png),sha256:sha(png)});
      await page.locator('#empty-mass').fill('1e24');
      await page.locator('#empty-create').click();
      await page.locator('#empty-scene').waitFor({state:'hidden'});
      assert.equal(fixture.app.physics.bodies.length,1);
      assert.equal(fixture.app.physics.bodies[0].name,'Corpo A');
      assert.equal(Object.keys(fixture.archives).length,1);
      await page.locator('#workspace-tab-compare').click();
      await page.locator('#workspace-restore-baseline').click();
      await wait(page,()=>appState.physics.system_id==='source');
      assert.deepEqual(fixture.app.physics.bodies,original.bodies);
    },null,scale);
    await test('agendar-e-cancelar-'+scale,async page=>{
      await page.locator('#workspace-events').click();
      assert(await page.locator('#composer-panel').evaluate(panel=>panel.open));
      await prepare(page);
      await addFactor(page,'earth',.5);
      const input=page.locator('#event-time');
      const submit=page.locator('#event-schedule-button');
      await input.fill('0');
      await submit.click();
      assert.match(await page.locator('#event-error').innerText(),/posterior a 0 s/);
      assert(!fixture.posts.some(row=>row.body.command==='schedule_interventions'));
      await input.fill('15');
      await submit.click();
      await page.locator('#event-list li').waitFor();
      assert(await page.locator('#event-error').isHidden());
      assert.match(await page.locator('#event-list').innerText(),/15 s.*Minha combinação[\s\S]*Terra.*0,5/);
      assert.equal(fixture.app.physics.revision,0);
      assert.equal(fixture.app.physics.bodies[1].mass,3e-6);
      assert.equal(await page.locator('#composer-list li').count(),0);
      const button=page.locator('#event-list button');
      await button.scrollIntoViewIfNeeded();
      const png=path.join(folder,'agenda-'+scale+'.png');
      await page.screenshot({path:png});
      proof.captures.push({path:path.relative(root,png),sha256:sha(png)});
      await button.click();
      await wait(page,()=>document.getElementById('event-feedback').textContent.includes('Nenhum evento'));
      assert.deepEqual(fixture.app.physics.composition.events,[]);
      assert.equal(fixture.app.physics.time,0);
    },()=>Object.assign(fixture.app.physics.composition,{events:[],schedule_digest:'0',maximum_events:32}),scale);
    await test('compose-mass-and-impulse-'+scale,async page=>{
      assert.equal(await page.locator('#experiment').textContent(),'Laboratório');
      await prepare(page);await addFactor(page,'earth',.5);await choose(page,'composer-body','moon');await choose(page,'composer-kind','velocity_delta');
      await page.locator('#composer-dvx').fill('50');await page.locator('#composer-add').click();
      assert.equal(await page.locator('#composer-list li').count(),2);await page.locator('#composer-apply').click();
      await wait(page,()=>document.getElementById('composer-result').textContent.includes('2 alterações aplicadas'));
      assert.equal(fixture.app.physics.bodies[1].mass,1.5e-6);assert.equal(fixture.app.physics.revision,2);assert(fixture.app.physics.paused);
      assert(await page.locator('#composer-apply').isDisabled());assert.equal(fixture.posts.filter(r=>r.body.command==='compose_interventions').length,1);
      await page.locator('#play').click();await wait(page,()=>!appState.physics.paused);await wait(page,()=>document.getElementById('composer-phase').textContent.includes('mudou'));
      const png=path.join(folder,'composed-'+scale+'.png');await page.screenshot({path:png});proof.captures.push({path:path.relative(root,png),sha256:sha(png)});
    },null,scale);
    await test('panel-layout-collapse-keyboard-and-reference-route-'+scale,async page=>{
      assert.equal(await page.locator('header #open-spatial').count(),0);
      await page.locator('#workspace-collapse').click();assert(await page.locator('#lab-panel').isHidden());await page.locator('#workspace-reopen').click();assert(await page.locator('#lab-panel').isVisible());
      await page.locator('#workspace-tab-build').focus();await page.keyboard.press('ArrowRight');assert.equal(await page.locator('#workspace-tab-observe').getAttribute('aria-selected'),'true');
      await page.locator('#open-layers').click();assert(await page.locator('#lab-panel #layers-panel').isVisible());assert(await page.locator('#lab-panel #spatial-panel').isHidden());
      await page.locator('#layers-panel-close').click();await page.locator('#open-spatial').click();assert(await page.locator('#lab-panel #spatial-panel').isVisible());
      const layout=await page.evaluate(()=>({panel:document.getElementById('lab-panel').getBoundingClientRect().toJSON(),page:document.getElementById('workspace-observe').getBoundingClientRect().toJSON(),width:innerWidth,height:innerHeight}));
      assert(layout.page.height>80,JSON.stringify(layout));assert(layout.panel.right<layout.width&&layout.panel.bottom<layout.height,JSON.stringify(layout));
      assert.equal(await page.locator('#lab-panel').count(),1);const png=path.join(folder,'references-'+scale+'.png');await page.screenshot({path:png});proof.captures.push({path:path.relative(root,png),sha256:sha(png)});
    },null,scale);
  }
  await test('frozen-reference-restoration-remains-scrollable-at150',async page=>{
    await wait(page,()=>document.getElementById('workspace-resume').hidden===false);
    await page.locator('#workspace-tab-observe').click();await page.locator('#open-layers').click();
    const area=await page.locator('#workspace-observe').boundingBox();assert(area.height>80,JSON.stringify(area));
    await page.locator('#workspace-edit').click();await wait(page,()=>!window.layerInstrument.snapshot.recovery_required&&document.getElementById('workspace-tab-build').getAttribute('aria-selected')==='true'&&!document.getElementById('composer-prepare').disabled);
    assert.equal(await page.locator('#workspace-tab-build').getAttribute('aria-selected'),'true');assert(await page.locator('#composer-prepare').isEnabled());
  },()=>{fixture.snapshots.layers.recovery_required=true;},1.5);
  await test('domain-error-retains-list-and-recovers',async page=>{
    await prepare(page);await addFactor(page,'sun',1000000);const before=clone(fixture.app.physics);await page.locator('#composer-apply').click();await wait(page,()=>document.getElementById('workspace-error').textContent.includes('Massa fora'));
    assert.deepEqual(fixture.app.physics,before);assert.equal(await page.locator('#composer-list li').count(),1);
    await page.locator('#composer-clear').click();await addFactor(page,'sun',.5);await page.locator('#composer-apply').click();await wait(page,()=>document.getElementById('composer-result').textContent.includes('1 alterações aplicadas'));
    assert.equal(await page.locator('#workspace-error').textContent(),'');assert.equal(fixture.app.physics.bodies[0].mass,.5);
  });
  await test('saved-starting-point-restores-scene-and-retains-draft',async page=>{
    const initial=clone(fixture.app.physics);await page.locator('#workspace-tab-compare').click();await page.locator('#workspace-save-baseline').click();await wait(page,()=>!document.getElementById('workspace-restore-baseline').disabled);
    await page.locator('#workspace-tab-build').click();await prepare(page);await addFactor(page,'earth',.5);await page.locator('#composer-apply').click();await wait(page,()=>appState.physics.revision===1);
    await page.locator('#workspace-tab-compare').click();await page.locator('#workspace-restore-baseline').click();await wait(page,()=>appState.physics.edit_token.startsWith('restored'));
    assert.deepEqual(fixture.app.physics.bodies,initial.bodies);assert.equal(fixture.app.physics.revision,0);assert(fixture.app.physics.paused);
    await page.locator('#workspace-tab-build').click();assert.equal(await page.locator('#composer-list li').count(),1);assert(await page.locator('#composer-apply').isDisabled());
  });
  await test('frozen-reference-close-preserves-phase-before-resume',async page=>{
    await wait(page,()=>document.getElementById('workspace-resume').hidden===false);assert(await page.locator('#composer-prepare').isDisabled());
    const before=clone(fixture.app.physics);await page.locator('#workspace-resume').click();await wait(page,()=>!appState.physics.paused);
    const leave=fixture.posts.findIndex(r=>r.route==='/api/layers/command'),resume=fixture.posts.findIndex(r=>r.body.command==='resume');assert(leave>=0&&resume>leave);
    assert.deepEqual(fixture.app.physics.bodies,before.bodies);assert.equal(fixture.app.physics.revision,before.revision);
    assert(await page.locator('#lab-panel').isVisible());
  },()=>{fixture.snapshots.layers.recovery_required=true;});
  await test('reference-restoration-change-stops-resume-and-explains-recovery',async page=>{
    await wait(page,()=>document.getElementById('workspace-resume').hidden===false);await page.locator('#workspace-resume').click();await wait(page,()=>document.getElementById('workspace-error').textContent.includes('fase mudou'));
    assert(!fixture.posts.some(r=>r.body.command==='resume'));assert(fixture.app.physics.paused);
  },()=>{fixture.snapshots.layers.recovery_required=true;fixture.changeOnLeave=true;});
  await test('in-flight-composition-disables-repeat-but-tabs-remain-usable',async page=>{
    await prepare(page);await addFactor(page,'earth',.5);await page.locator('#composer-apply').click();assert(await page.locator('#composer-apply').isDisabled());assert(await page.locator('#composer-add').isDisabled());
    await page.locator('#workspace-tab-observe').click();await wait(page,()=>appState.physics.revision===1);assert.equal(fixture.posts.filter(r=>r.body.command==='compose_interventions').length,1);
  },()=>{fixture.slow=true;});
  await test('atlas-copy-saves-current-scene-before-replacement',async page=>{
    await page.locator('#workspace-copy-solar').click();await wait(page,()=>appState.physics.system_id==='copy-solar');
    assert.deepEqual(fixture.posts.map(r=>r.body.command||r.route),['pause','create_branch','atlas','/api/solar/experiment']);assert.equal(Object.keys(fixture.archives).length,1);assert.equal(Object.values(fixture.archives)[0].system_id,'source');
  });
  proof.completed=true;proof.accepted=proof.checks.every(check=>check.passed);
}
main().catch(error=>proof.failure=error.stack).finally(async()=>{if(browser)await browser.close();worker.stdin.end();await new Promise(resolve=>server.close(resolve));fs.writeFileSync(out,JSON.stringify(proof,null,2)+'\n');console.log(JSON.stringify({accepted:proof.accepted,checks:proof.checks,failure:proof.failure}));process.exitCode=proof.accepted?0:1;});
