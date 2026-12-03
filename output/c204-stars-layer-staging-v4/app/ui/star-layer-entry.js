'use strict';
(() => {
  const link = document.getElementById('show-gaia-layer');
  function context() {link.href = '/?' + new URLSearchParams({gaia:'1',fromStars:location.pathname + location.search});}
  context();link.addEventListener('pointerdown',context);link.addEventListener('focus',context);link.addEventListener('click',context);
})();
