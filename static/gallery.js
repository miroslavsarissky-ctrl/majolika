(() => {
  const data = JSON.parse(document.getElementById('data').textContent);
  const grid = document.getElementById('grid');
  const cards = Array.from(grid.children);
  const q = document.getElementById('q');
  const keys = ['era', 'obdobie', 'dekor', 'tvar', 'vyrobca', 'kategoria'];
  const sel = Object.fromEntries(keys.map(k => [k, document.getElementById('f-' + k)]));
  const tagbar = document.getElementById('tagbar');
  const empty = document.querySelector('.empty');
  const count = document.getElementById('count');
  let tag = '';

  const norm = s => (s || '').toString().toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '');

  // fill selects with values present in the data, with counts
  for (const k of keys) {
    if (k === 'era') continue;
    const counts = {};
    data.forEach(p => { if (p[k]) counts[p[k]] = (counts[p[k]] || 0) + 1; });
    Object.keys(counts).sort((a, b) => a.localeCompare(b, 'sk')).forEach(v => {
      const o = document.createElement('option');
      o.value = v;
      o.textContent = (k === 'obdobie' ? data.find(p => p.obdobie === v).obdobieL : v) + ' (' + counts[v] + ')';
      sel[k].appendChild(o);
    });
    if (!Object.keys(counts).length) sel[k].hidden = true;
  }

  // read state from URL
  const params = new URLSearchParams(location.search);
  keys.forEach(k => { if (params.get(k)) sel[k].value = params.get(k); });
  tag = params.get('tag') || '';
  q.value = params.get('q') || '';

  const hay = data.map(p => norm([p.n, p.t, p.d, p.obdobieL, p.dekor, p.tvar, p.vyrobca, p.kategoria, p.tags.join(' '), p.x].join(' ')));

  function apply(push) {
    const words = norm(q.value).split(/\s+/).filter(Boolean);
    let shown = 0;
    data.forEach((p, i) => {
      let ok = keys.every(k => !sel[k].value || p[k] === sel[k].value);
      if (ok && tag) ok = p.tags.some(t => norm(t) === norm(tag));
      if (ok && words.length) ok = words.every(w => hay[i].includes(w));
      cards[i].hidden = !ok;
      if (ok) shown++;
    });
    keys.forEach(k => sel[k].classList.toggle('on', !!sel[k].value));
    tagbar.hidden = !tag;
    tagbar.innerHTML = tag ? 'Tag: <a href="#" class="tag" id="cleartag"></a>' : '';
    if (tag) {
      const a = document.getElementById('cleartag');
      a.textContent = tag;
      a.onclick = ev => { ev.preventDefault(); tag = ''; apply(true); };
    }
    if (count) count.textContent = shown + ' ' + (shown === 1 ? 'kus' : shown >= 2 && shown <= 4 ? 'kusy' : 'kusov');
    if (empty && data.length) empty.hidden = shown > 0;
    if (push) {
      const p = new URLSearchParams();
      keys.forEach(k => sel[k].value && p.set(k, sel[k].value));
      if (tag) p.set('tag', tag);
      if (q.value) p.set('q', q.value);
      history.replaceState(null, '', p.toString() ? '?' + p : location.pathname);
    }
  }

  keys.forEach(k => sel[k].addEventListener('change', () => apply(true)));
  q.addEventListener('input', () => apply(true));
  const reset = () => { keys.forEach(k => sel[k].value = ''); q.value = ''; tag = ''; apply(true); };
  document.getElementById('reset').addEventListener('click', reset);
  const r2 = document.getElementById('reset2');
  if (r2) r2.addEventListener('click', reset);
  apply(false);
})();
