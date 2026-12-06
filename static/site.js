(function () {
  'use strict';
  var reduced = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  var io = 'IntersectionObserver' in window;

  /* Featured pieces: bottom-up reveal */
  var cards = document.querySelectorAll('#featuredGrid .piece-card');
  if (cards.length && !reduced && io) {
    document.documentElement.classList.add('js-ready');
    var co = new IntersectionObserver(function (entries, obs) {
      entries.forEach(function (en) {
        if (en.isIntersecting) { en.target.classList.add('is-revealed'); obs.unobserve(en.target); }
      });
    }, { threshold: 0.15 });
    cards.forEach(function (c) { co.observe(c); });
  }

  /* Hero orbit parallax */
  var orbit = document.getElementById('orbitLayer');
  if (orbit && !reduced) {
    var ticking = false;
    window.addEventListener('scroll', function () {
      if (ticking) return;
      ticking = true;
      requestAnimationFrame(function () {
        ticking = false;
        var y = window.scrollY || 0;
        if (y < 1400) orbit.style.transform = 'translate3d(0,' + (y * 0.1).toFixed(1) + 'px,0)';
      });
    }, { passive: true });
  }

  /* Timeline: plates turn as the strip scrolls; drag to scroll on desktop */
  var strip = document.getElementById('timelineStrip');
  if (strip) {
    var rot = strip.querySelectorAll('.period-disc-rotator');
    if (!reduced) {
      strip.addEventListener('scroll', function () {
        var max = strip.scrollWidth - strip.clientWidth;
        var a = (max > 0 ? strip.scrollLeft / max : 0) * 12;
        rot.forEach(function (el) { el.style.transform = 'rotate(' + a.toFixed(2) + 'deg)'; });
      }, { passive: true });
    }
    var down = false, sx = 0, ss = 0, moved = false;
    strip.addEventListener('mousedown', function (ev) { down = true; moved = false; sx = ev.pageX; ss = strip.scrollLeft; ev.preventDefault(); });
    window.addEventListener('mouseup', function () { down = false; });
    strip.addEventListener('mousemove', function (ev) {
      if (!down) return;
      var walk = ev.pageX - sx;
      if (Math.abs(walk) > 4) moved = true;
      strip.scrollLeft = ss - walk;
    });
    strip.addEventListener('click', function (ev) { if (moved) { ev.preventDefault(); moved = false; } }, true);
  }

  /* Footer vlnka paints itself */
  var path = document.querySelector('.vlnka-path');
  var band = document.querySelector('.vlnka-band');
  if (path && band && !reduced && io) {
    var len = path.getTotalLength();
    path.style.strokeDasharray = len;
    path.style.strokeDashoffset = len;
    var wo = new IntersectionObserver(function (entries, obs) {
      entries.forEach(function (en) {
        if (en.isIntersecting) {
          path.style.transition = 'stroke-dashoffset 1200ms cubic-bezier(0.22, 1, 0.36, 1)';
          path.style.strokeDashoffset = '0';
          obs.unobserve(en.target);
        }
      });
    }, { threshold: 0.2 });
    wo.observe(band);
  }
})();
