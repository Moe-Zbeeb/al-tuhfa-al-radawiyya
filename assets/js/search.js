(function () {
  var doc = document;
  var form = doc.getElementById('s-form'), input = doc.getElementById('s-input');
  var status = doc.getElementById('s-status'), list = doc.getElementById('s-results');
  var hint = doc.getElementById('s-hint'), moreWrap = doc.getElementById('s-more-wrap'), more = doc.getElementById('s-more');
  if (!form) return;
  var ar = TR.ar, norm = TR.norm, normMap = TR.normMap;
  var index = null, loading = null, found = [], shown = 0, PAGE = 20, current = '';

  function load() {
    if (index) return Promise.resolve(index);
    if (!loading) {
      status.textContent = 'جارٍ تحميل نصّ الكتاب…';
      loading = fetch('assets/search-index.json').then(function (r) {
        if (!r.ok) throw new Error(r.status);
        return r.json();
      }).then(function (docs) {
        index = docs.map(function (d) {
          var body = normMap(d.x);
          return { u: d.u, t: d.t, c: d.c, x: d.x, nt: ' ' + norm(d.t) + ' ', nx: body.n, map: body.map };
        });
        return index;
      });
    }
    return loading;
  }

  function countAll(hay, needle) {
    var n = 0, at = -1;
    while ((at = hay.indexOf(needle, at + 1)) > -1) n++;
    return n;
  }

  function search(query) {
    var phrase = norm(query);
    var words = phrase.split(' ').filter(function (w) { return w.length > 1; });
    if (!words.length && phrase) words = [phrase];
    var out = [];
    index.forEach(function (d) {
      var score = 0, first = -1, ok = true;
      for (var i = 0; i < words.length; i++) {
        var w = words[i];
        var inTitle = countAll(d.nt, w), inBody = countAll(d.nx, w);
        if (!inTitle && !inBody) { ok = false; break; }
        score += inTitle * 12 + Math.min(inBody, 12);
        var at = d.nx.indexOf(w);
        if (at > -1 && (first < 0 || at < first)) first = at;
      }
      if (!ok) return;
      if (words.length > 1) {
        var pt = d.nt.indexOf(phrase), pb = d.nx.indexOf(phrase);
        if (pt > -1) score += 60;
        if (pb > -1) { score += 30 + Math.min(countAll(d.nx, phrase), 10) * 3; first = pb; }
      }
      out.push({ d: d, score: score, at: first });
    });
    out.sort(function (a, b) { return b.score - a.score; });
    return { items: out, words: words, phrase: phrase };
  }

  function isMark(ch) {
    var c = ch.charCodeAt(0);
    return (c >= 0x064b && c <= 0x065f) || c === 0x0670 || c === 0x0640;
  }

  function fill(el, text, terms) {
    var nm = normMap(text), ranges = [];
    terms.forEach(function (term) {
      var from = 0, at;
      while ((at = nm.n.indexOf(term, from)) > -1) {
        var start = nm.map[at], end = nm.map[at + term.length - 1] + 1;
        while (end < text.length && isMark(text[end])) end++;
        ranges.push([start, end]);
        from = at + term.length;
      }
    });
    ranges.sort(function (a, b) { return a[0] - b[0]; });
    var pos = 0;
    ranges.forEach(function (r) {
      if (r[0] < pos) return;
      if (r[0] > pos) el.appendChild(doc.createTextNode(text.slice(pos, r[0])));
      var mark = doc.createElement('mark');
      mark.textContent = text.slice(r[0], r[1]);
      el.appendChild(mark);
      pos = r[1];
    });
    if (pos < text.length) el.appendChild(doc.createTextNode(text.slice(pos)));
  }

  function snippet(d, at) {
    if (at < 0) return d.x.slice(0, 220) + (d.x.length > 220 ? '…' : '');
    var centre = d.map[at];
    var start = Math.max(0, centre - 110), end = Math.min(d.x.length, centre + 190);
    if (start > 0) { var s = d.x.indexOf(' ', start); if (s > -1 && s < centre) start = s + 1; }
    if (end < d.x.length) { var e = d.x.lastIndexOf(' ', end); if (e > centre) end = e; }
    return (start > 0 ? '… ' : '') + d.x.slice(start, end) + (end < d.x.length ? ' …' : '');
  }

  function render(result) {
    var terms = result.words.slice();
    if (result.words.length > 1) terms.unshift(result.phrase);
    var upto = Math.min(found.length, shown + PAGE);
    for (var i = shown; i < upto; i++) {
      var hit = found[i];
      var a = doc.createElement('a');
      a.className = 'result';
      a.href = hit.d.u + '?hl=' + encodeURIComponent(current);
      var small = doc.createElement('small');
      small.textContent = hit.d.c;
      var h = doc.createElement('h3');
      fill(h, hit.d.t, result.words);
      var p = doc.createElement('p');
      fill(p, snippet(hit.d, hit.at), terms);
      a.appendChild(small);
      a.appendChild(h);
      a.appendChild(p);
      list.appendChild(a);
    }
    shown = upto;
    moreWrap.hidden = shown >= found.length;
  }

  function summary(n) {
    if (n === 1) return 'موضع واحد';
    if (n === 2) return 'موضعان';
    if (n <= 10) return ar(n) + ' مواضع';
    return ar(n) + ' موضعاً';
  }

  var last = null;
  function run(query, push) {
    current = query.trim();
    list.textContent = '';
    shown = 0;
    found = [];
    moreWrap.hidden = true;
    if (push) {
      var url = current ? '?q=' + encodeURIComponent(current) : location.pathname;
      history.replaceState(null, '', url);
    }
    if (norm(current).length < 2) {
      hint.hidden = false;
      status.textContent = current ? 'اكتب حرفين على الأقلّ' : '';
      return;
    }
    load().then(function () {
      if (query.trim() !== current) return;
      last = search(current);
      found = last.items;
      hint.hidden = found.length > 0;
      if (!found.length) {
        status.textContent = 'لا توجد نتائج لـ «' + current + '». جرّب كلمة أخرى أو جزءاً من الكلمة.';
        return;
      }
      status.textContent = 'وُجدت «' + current + '» في ' + summary(found.length) + ' من الكتاب';
      render(last);
    }).catch(function () {
      status.textContent = 'تعذّر تحميل فهرس البحث. تأكّد من الاتصال ثمّ أعد المحاولة.';
      loading = null;
    });
  }

  var timer;
  form.addEventListener('submit', function (e) { e.preventDefault(); clearTimeout(timer); run(input.value, true); });
  input.addEventListener('input', function () {
    clearTimeout(timer);
    timer = setTimeout(function () { run(input.value, true); }, 220);
  });
  more.addEventListener('click', function () { if (last) render(last); });
  hint.addEventListener('click', function (e) {
    var chip = e.target.closest('a');
    if (!chip) return;
    e.preventDefault();
    input.value = chip.textContent;
    run(input.value, true);
    input.focus();
  });

  var m = /[?&]q=([^&#]*)/.exec(location.search);
  if (m) {
    try { input.value = decodeURIComponent(m[1].replace(/\+/g, ' ')); } catch (e) { input.value = ''; }
    run(input.value, false);
  } else {
    input.focus({ preventScroll: true });
  }
})();
