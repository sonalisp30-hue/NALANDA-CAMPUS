// Panini, the campus assistant: a chatbot for visitors, students, faculty and admin.
// Questions go to /assistant on this server.
(function () {
  var openBtn = document.getElementById('chat-open');
  if (!openBtn) return;
  var panel = document.getElementById('chat-panel'), log = document.getElementById('chat-log');
  var chips = document.getElementById('chat-chips'), form = document.getElementById('chat-form');
  var input = document.getElementById('chat-input'), teaser = document.getElementById('chat-teaser');
  var avatar = panel.dataset.avatar, started = false;

  function add(text, who) {
    var el = document.createElement('div');
    el.className = 'msg ' + who;
    el.textContent = text;            // textContent keeps any markup in a reply from running
    if (who === 'bot') {
      var row = document.createElement('div'), img = document.createElement('img');
      row.className = 'row-bot'; img.src = avatar; img.alt = '';
      row.appendChild(img); row.appendChild(el); log.appendChild(row);
    } else { log.appendChild(el); }
    log.scrollTop = log.scrollHeight;
    return el;
  }
  function typing() {
    var el = add('', 'bot');
    el.classList.add('typing');
    for (var i = 0; i < 3; i++) el.appendChild(document.createElement('span'));
    return el;
  }
  function showChips(list) {
    chips.textContent = '';
    (list || []).forEach(function (t) {
      var b = document.createElement('button');
      b.type = 'button'; b.className = 'chip'; b.textContent = t;
      b.addEventListener('click', function () { send(t); });
      chips.appendChild(b);
    });
  }
  function send(text) {
    text = text.trim();
    if (!text) return;
    add(text, 'me'); input.value = ''; showChips([]);
    var wait = typing();
    fetch('/assistant', {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ message: text })
    }).then(function (r) { return r.json(); }).then(function (d) {
      wait.classList.remove('typing'); wait.textContent = d.reply; showChips(d.suggestions);
      log.scrollTop = log.scrollHeight;
    }).catch(function () {
      wait.classList.remove('typing');
      wait.textContent = 'Sorry, I could not reach the server. Check that the app is still running and try again.';
    });
  }
  function hideTeaser() { teaser.hidden = true; }
  function toggle(show) {
    hideTeaser();
    panel.hidden = !show; openBtn.hidden = show;
    openBtn.setAttribute('aria-expanded', String(show));
    if (show) {
      if (!started) {
        started = true;
        add(panel.dataset.greeting, 'bot');
        showChips(JSON.parse(panel.dataset.chips || '[]'));
      }
      input.focus();
    } else { openBtn.focus(); }
  }
  openBtn.addEventListener('click', function () { toggle(true); });
  teaser.addEventListener('click', function () { toggle(true); });
  document.getElementById('chat-close').addEventListener('click', function () { toggle(false); });
  panel.addEventListener('keydown', function (e) { if (e.key === 'Escape') toggle(false); });
  form.addEventListener('submit', function (e) { e.preventDefault(); send(input.value); });

  // A small hello bubble, once per visit, that goes away by itself.
  var seen = false;
  try { seen = sessionStorage.getItem('paniniHello') === '1'; sessionStorage.setItem('paniniHello', '1'); } catch (e) {}
  if (!seen) {
    setTimeout(function () { if (panel.hidden) teaser.hidden = false; }, 1500);
    setTimeout(hideTeaser, 10000);
  }
})();
