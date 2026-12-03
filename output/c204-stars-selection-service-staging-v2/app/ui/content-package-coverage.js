'use strict';
function packageCoverageText(coverage){
  const c=coverage||{},range=value=>Array.isArray(value)&&value.length?value.join('–'):null;
  if(Array.isArray(c.application_utc))return (Array.isArray(c.object_ids)?c.object_ids.join(', '):'Atlas')+' · '+c.application_utc.join(' a ');
  if(Array.isArray(c.years)){const altitude=range(c.application_altitude_km);return c.years.join(' a ')+(altitude?' · altitude '+altitude+' km':'');}
  if(typeof c.states==='number'){
    const intervals=['N','Z','A'].map(name=>range(c[name])?name+' '+range(c[name]):null).filter(Boolean);
    return c.states.toLocaleString('pt-BR')+' estados'+(intervals.length?'; '+intervals.join(', '):'');
  }
  if(typeof c.states==='string'){
    const counts=[typeof c.parents==='number'?c.parents.toLocaleString('pt-BR')+' núcleos pais':null,
      typeof c.channels==='number'?c.channels.toLocaleString('pt-BR')+' canais':null].filter(Boolean);
    return (counts.length?counts.join(' · ')+' · ':'')+c.states;
  }
  if(typeof c.extent==='string')return c.extent;
  if(Array.isArray(c.objects))return c.objects.join(', ');
  if(typeof c.objects==='string')return c.objects;
  if(typeof c.model==='string')return c.model;
  if(Array.isArray(c.mixtures))return 'Misturas: '+c.mixtures.join(', ')+(range(c.temperature_K)?' · temperatura '+range(c.temperature_K)+' K':'');
  return 'Não cadastrada';
}
