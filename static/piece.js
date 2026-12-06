(() => {
  const main = document.getElementById('mainimg');
  const cap = document.getElementById('maincap');
  const link = main && main.parentElement;
  document.querySelectorAll('.thumbs button').forEach(b => {
    b.addEventListener('click', () => {
      main.src = b.dataset.src;
      link.href = b.dataset.src;
      cap.textContent = b.dataset.cap || '';
      document.querySelectorAll('.thumbs button').forEach(x => x.removeAttribute('aria-current'));
      b.setAttribute('aria-current', 'true');
    });
  });
  const dlg = document.getElementById('lightbox');
  if (link && dlg && dlg.showModal) {
    link.addEventListener('click', ev => {
      ev.preventDefault();
      dlg.querySelector('img').src = link.href;
      dlg.showModal();
    });
    dlg.addEventListener('click', () => dlg.close());
  }
})();
