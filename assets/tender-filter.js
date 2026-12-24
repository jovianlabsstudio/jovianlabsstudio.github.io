/* Filtre des appels d'offres (mot ou acheteur, secteur, « 0 offre reçue ») : tout se passe dans la page.
   Adresse partageable : ?q=blanchisserie&s=travaux&z=1 */
(function () {
  var box = document.getElementById('tf');
  if (!box) return;
  var T = JSON.parse(box.getAttribute('data-t'));
  function norm(x) {
    return x.toLowerCase().replace(/ł/g, 'l').replace(/ß/g, 'ss').replace(/œ/g, 'oe').replace(/æ/g, 'ae').replace(/[’`]/g, "'").normalize('NFD').replace(/[\u0300-\u036f]/g, '');
  }
  var rows = [].map.call(document.querySelectorAll('main .card tbody tr'), function (tr) {
    var c = tr.querySelector('td[data-s]');
    return { tr: tr, text: norm(tr.textContent + ' ' + (tr.getAttribute('data-l') || '')), s: c ? c.getAttribute('data-s') : '', name: c ? c.textContent : '', z: !!tr.querySelector('.tag.zero') };
  });
  if (!rows.length) return;
  function el(tag, attrs, text) {
    var e = document.createElement(tag);
    for (var k in attrs) e.setAttribute(k, attrs[k]);
    if (text) e.textContent = text;
    return e;
  }
  var q = el('input', { type: 'search', placeholder: T.ph, 'aria-label': T.ph, maxlength: '100', autocomplete: 'off' });
  var sel = el('select', { 'aria-label': T.all });
  var zero = el('input', { type: 'checkbox' }), zl = el('label', {});
  var count = el('span', { 'class': 'small', 'aria-live': 'polite' });
  var mail = el('a', { 'class': 'btn' }, T.mail), none = el('p', { 'class': 'small', hidden: '' }, T.none);
  zl.appendChild(zero); zl.appendChild(document.createTextNode(' ' + T.zero));
  var names = {};
  rows.forEach(function (r) { if (r.s) (names[r.s] = names[r.s] || { name: r.name, n: 0 }).n++; });
  var keys = Object.keys(names).sort(function (a, b) { return names[a].name.localeCompare(names[b].name); });
  sel.appendChild(el('option', { value: '' }, T.all));
  keys.forEach(function (k) { sel.appendChild(el('option', { value: k }, names[k].name + ' (' + names[k].n + ')')); });
  var u = new URLSearchParams(location.search);
  q.value = (u.get('q') || '').slice(0, 100);
  if (names[u.get('s')]) sel.value = u.get('s');
  zero.checked = u.get('z') === '1';
  box.appendChild(q);
  if (keys.length > 1) box.appendChild(sel);
  if (rows.some(function (r) { return r.z; })) box.appendChild(zl);
  box.appendChild(count); box.appendChild(mail); box.parentNode.insertBefore(none, box.nextSibling);

  var cards = [].filter.call(document.querySelectorAll('main .card'), function (c) { return c.querySelector('tbody'); }).map(function (c) {
    var p = el('p', { 'class': 'small', hidden: '' }, T.empty);
    c.parentNode.insertBefore(p, c.nextSibling);
    return { card: c, empty: p };
  });

  function apply(first) {
    var words = norm(q.value).split(/\s+/).filter(Boolean), n = 0;
    rows.forEach(function (r) {
      var ok = (!sel.value || r.s === sel.value) && (!zero.checked || r.z) && words.every(function (w) { return r.text.indexOf(w) >= 0; });
      r.tr.hidden = !ok;
      if (ok) n++;
    });
    cards.forEach(function (c) {
      c.card.hidden = !c.card.querySelector('tbody tr:not([hidden])');
      c.empty.hidden = !c.card.hidden || !n;
    });
    count.textContent = T.n.replace('{n}', n).replace('{t}', rows.length);
    none.hidden = n > 0;
    var p = new URLSearchParams(), s = sel.value || T.s;
    p.set('c', T.c);
    if (s && s !== 'autres') p.set('s', s);
    if (q.value.trim()) p.set('k', q.value.trim());
    mail.href = T.path + '?' + p.toString();
    if (first) return;
    var h = new URLSearchParams();
    if (q.value.trim()) h.set('q', q.value.trim());
    if (sel.value) h.set('s', sel.value);
    if (zero.checked) h.set('z', '1');
    try { history.replaceState(null, '', location.pathname + (h.toString() ? '?' + h : '')); } catch (e) { /* page ouverte hors ligne */ }
  }
  q.addEventListener('input', function () { apply(); });
  sel.addEventListener('change', function () { apply(); });
  zero.addEventListener('change', function () { apply(); });
  apply(true);
})();
