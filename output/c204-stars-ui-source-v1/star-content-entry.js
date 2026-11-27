'use strict';
// Preserve the current data consultation without sending a simulation command.
document.getElementById('star-catalog-link').addEventListener('click',function(){
  const back=new URL('/content.html',location.origin),query=back.searchParams;
  query.set('body',document.getElementById('reference-body').value);
  query.set('view',document.getElementById('show-packages').getAttribute('aria-pressed')==='true'?'packages':'properties');
  if(selectedPackage)query.set('package',selectedPackage);
  if(document.getElementById('package-search').value)query.set('filter',document.getElementById('package-search').value);
  query.set('asideScroll',String(Math.round(document.querySelector('aside').scrollTop)));
  query.set('articleScroll',String(Math.round(document.querySelector('article').scrollTop)));
  this.href='/stars.html?'+new URLSearchParams({return:back.pathname+back.search});
});
