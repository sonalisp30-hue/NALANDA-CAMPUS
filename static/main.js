// Ask before any form that has a data-confirm message is submitted.
document.querySelectorAll('form[data-confirm]').forEach(function (form) {
  form.addEventListener('submit', function (e) {
    if (!confirm(form.dataset.confirm)) e.preventDefault();
  });
});

// Menu: burger button on small screens, tap-to-open dropdowns for touch screens.
(function () {
  var burger = document.getElementById('nav-toggle'), nav = document.getElementById('site-nav');
  if (burger && nav) burger.addEventListener('click', function () {
    var open = nav.classList.toggle('open');
    burger.setAttribute('aria-expanded', String(open));
    burger.setAttribute('aria-label', open ? 'Close menu' : 'Open menu');
  });
  function closeAll() {
    document.querySelectorAll('.dd.open').forEach(function (d) {
      d.classList.remove('open'); d.querySelector('.ddb').setAttribute('aria-expanded', 'false');
    });
  }
  document.querySelectorAll('.ddb').forEach(function (b) {
    b.addEventListener('click', function (e) {
      var dd = b.parentNode, was = dd.classList.contains('open');
      closeAll();
      if (!was) { dd.classList.add('open'); b.setAttribute('aria-expanded', 'true'); }
      e.stopPropagation();
    });
  });
  document.addEventListener('click', closeAll);
  document.addEventListener('keydown', function (e) { if (e.key === 'Escape') closeAll(); });
})();
