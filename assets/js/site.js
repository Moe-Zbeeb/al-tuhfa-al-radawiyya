(function () {
  var doc = document, root = doc.documentElement;
  var DIGITS = '٠١٢٣٤٥٦٧٨٩';

  function ar(n) {
    return String(n).replace(/\d/g, function (d) { return DIGITS[d]; });
  }

  function mapChar(c) {
    var code = c.charCodeAt(0);
    if ((code >= 0x064b && code <= 0x065f) || code === 0x0670 || code === 0x0640) return '';
    if (c === 'أ' || c === 'إ' || c === 'آ' || c === 'ٱ') return 'ا';
    if (c === 'ى') return 'ي';
    if (c === 'ة') return 'ه';
    if (c === 'ؤ') return 'و';
    if (c === 'ئ') return 'ي';
    if (code >= 0x0660 && code <= 0x0669) return String(code - 0x0660);
    if ((code >= 0x0621 && code <= 0x064a) || (code >= 0x0671 && code <= 0x06d3) || (c >= '0' && c <= '9') || (c >= 'a' && c <= 'z')) return c;
    if (c >= 'A' && c <= 'Z') return c.toLowerCase();
    return ' ';
  }

  function normMap(text) {
    var out = '', map = [];
    for (var i = 0; i < text.length; i++) {
      var m = mapChar(text[i]);
      if (m === '') continue;
      if (m === ' ') {
        if (out.length && out[out.length - 1] !== ' ') { out += ' '; map.push(i); }
        continue;
      }
      out += m; map.push(i);
    }
    return { n: out, map: map };
  }

  function norm(text) {
    return normMap(text).n.trim();
  }

  function store(key, value) {
    try {
      if (value === undefined) return localStorage.getItem(key);
      localStorage.setItem(key, value);
    } catch (e) { return null; }
  }

  var toastEl;
  function toast(message) {
    if (!toastEl) {
      toastEl = doc.createElement('div');
      toastEl.className = 'toast';
      toastEl.setAttribute('role', 'status');
      doc.body.appendChild(toastEl);
    }
    toastEl.textContent = message;
    toastEl.classList.add('show');
    clearTimeout(toastEl.timer);
    toastEl.timer = setTimeout(function () { toastEl.classList.remove('show'); }, 2200);
  }

  function plural(n, one, two, few, acc, gen) {
    if (n === 1) return one;
    if (n === 2) return two;
    var r = n % 100;
    if (r >= 3 && r <= 10) return ar(n) + ' ' + few;
    if (r >= 11) return ar(n) + ' ' + acc;
    return ar(n) + ' ' + gen;
  }

  window.TR = { ar: ar, norm: norm, normMap: normMap, toast: toast, plural: plural };

  function initDrawer() {
    var open = doc.querySelector('[data-menu-open]'), drawer = doc.getElementById('drawer');
    if (!open || !drawer) return;
    function set(state) {
      drawer.hidden = !state;
      open.setAttribute('aria-expanded', state ? 'true' : 'false');
      doc.body.style.overflow = state ? 'hidden' : '';
      if (state) drawer.querySelector('[data-menu-close]').focus();
    }
    open.addEventListener('click', function () { set(true); });
    drawer.addEventListener('click', function (e) {
      if (e.target.closest('[data-menu-close]') || e.target.closest('a')) set(false);
    });
    doc.addEventListener('keydown', function (e) { if (e.key === 'Escape' && !drawer.hidden) set(false); });
  }

  function initReaderTools() {
    var sizes = [19, 21, 23, 25, 28, 31];
    function current() {
      var saved = parseInt(store('tr-fs'), 10);
      return sizes.indexOf(saved) > -1 ? saved : null;
    }
    function apply(size) {
      if (size) root.style.setProperty('--fs', size + 'px'); else root.style.removeProperty('--fs');
    }
    doc.addEventListener('click', function (e) {
      var fs = e.target.closest('[data-fs]');
      if (fs) {
        var prose = doc.querySelector('.prose');
        var now = current() || (prose ? parseFloat(getComputedStyle(prose).fontSize) : 23) || 23;
        var idx = 0;
        for (var i = 1; i < sizes.length; i++) {
          if (Math.abs(sizes[i] - now) < Math.abs(sizes[idx] - now)) idx = i;
        }
        idx = Math.max(0, Math.min(sizes.length - 1, idx + parseInt(fs.getAttribute('data-fs'), 10)));
        store('tr-fs', String(sizes[idx]));
        apply(sizes[idx]);
        return;
      }
      var paper = e.target.closest('[data-paper-toggle]');
      if (paper) {
        var night = root.getAttribute('data-paper') === 'night';
        if (night) root.removeAttribute('data-paper'); else root.setAttribute('data-paper', 'night');
        store('tr-paper', night ? 'day' : 'night');
        syncPaper();
        return;
      }
      var width = e.target.closest('[data-width-toggle]');
      if (width) {
        var narrow = root.getAttribute('data-width') === 'narrow';
        if (narrow) root.removeAttribute('data-width'); else root.setAttribute('data-width', 'narrow');
        store('tr-width', narrow ? 'wide' : 'narrow');
        syncPaper();
        return;
      }
      var copy = e.target.closest('[data-copy]');
      if (copy) {
        var url = location.href.split('#')[0].split('?')[0];
        if (navigator.clipboard && navigator.clipboard.writeText) {
          navigator.clipboard.writeText(url).then(function () { toast('نُسخ رابط الصفحة'); }, function () { toast(url); });
        } else {
          toast(url);
        }
      }
    });
    function syncPaper() {
      var night = root.getAttribute('data-paper') === 'night';
      [].forEach.call(doc.querySelectorAll('[data-paper-toggle]'), function (b) {
        b.setAttribute('aria-pressed', night ? 'true' : 'false');
      });
      var narrow = root.getAttribute('data-width') === 'narrow';
      [].forEach.call(doc.querySelectorAll('[data-width-toggle]'), function (b) {
        b.setAttribute('aria-pressed', narrow ? 'true' : 'false');
      });
    }
    syncPaper();
  }

  function initProgress() {
    var bar = doc.querySelector('.progress i'), article = doc.querySelector('.article');
    if (!bar || !article) return;
    var ticking = false;
    function update() {
      ticking = false;
      var rect = article.getBoundingClientRect();
      var total = rect.height - window.innerHeight * 0.6;
      var done = Math.min(1, Math.max(0, (-rect.top + 120) / (total > 0 ? total : 1)));
      bar.style.width = (done * 100).toFixed(1) + '%';
    }
    window.addEventListener('scroll', function () {
      if (!ticking) { ticking = true; requestAnimationFrame(update); }
    }, { passive: true });
    update();
  }

  function initTop() {
    var btn = doc.querySelector('[data-top]');
    if (!btn) return;
    var ticking = false;
    function update() {
      ticking = false;
      btn.hidden = window.scrollY < 900;
    }
    window.addEventListener('scroll', function () {
      if (!ticking) { ticking = true; requestAnimationFrame(update); }
    }, { passive: true });
    btn.addEventListener('click', function () { window.scrollTo({ top: 0 }); });
    update();
  }

  function initSide() {
    var cur = doc.querySelector('.side [aria-current]');
    if (cur) {
      var list = cur.closest('ol');
      list.scrollTop = cur.offsetTop - list.offsetTop - list.clientHeight / 2 + cur.clientHeight / 2;
    }
  }

  function initNotes() {
    var pop = null, owner = null;
    function close() {
      if (pop) { pop.remove(); pop = null; }
      if (owner) { owner.classList.remove('open'); owner = null; }
    }
    doc.addEventListener('click', function (e) {
      var link = e.target.closest('.ref a');
      if (link && !link.closest('.pop')) {
        var id = link.getAttribute('href').slice(1);
        var note = doc.getElementById(id);
        if (!note) return;
        e.preventDefault();
        var same = owner === link;
        close();
        if (same) return;
        owner = link;
        link.classList.add('open');
        pop = doc.createElement('div');
        pop.className = 'pop';
        pop.setAttribute('role', 'note');
        var head = doc.createElement('div');
        head.className = 'pop-head';
        var jump = doc.createElement('a');
        jump.href = '#' + id;
        jump.textContent = 'الهامش ' + link.textContent.trim();
        var x = doc.createElement('button');
        x.type = 'button';
        x.setAttribute('aria-label', 'إغلاق');
        x.textContent = '×';
        head.appendChild(jump);
        head.appendChild(x);
        pop.appendChild(head);
        var body = note.querySelector('.fn-body').cloneNode(true);
        [].forEach.call(body.querySelectorAll('[id]'), function (el) { el.removeAttribute('id'); });
        pop.appendChild(body);
        doc.body.appendChild(pop);
        var r = link.getBoundingClientRect();
        var width = pop.offsetWidth;
        var left = Math.max(16, Math.min(window.innerWidth - width - 16, r.left + r.width / 2 - width / 2));
        var top = r.bottom + window.scrollY + 10;
        if (r.bottom + pop.offsetHeight + 20 > window.innerHeight && r.top - pop.offsetHeight - 10 > 70) {
          top = r.top + window.scrollY - pop.offsetHeight - 10;
        }
        pop.style.left = (left + window.scrollX) + 'px';
        pop.style.top = top + 'px';
        x.addEventListener('click', close);
        jump.addEventListener('click', close);
        return;
      }
      if (pop && !e.target.closest('.pop')) close();
    });
    doc.addEventListener('keydown', function (e) { if (e.key === 'Escape') close(); });
    window.addEventListener('resize', close);
  }

  function initFilter() {
    var q = doc.getElementById('filter');
    if (!q) return;
    var hits = doc.getElementById('hits'), empty = doc.getElementById('empty');
    var panels = [].slice.call(doc.querySelectorAll('.panel'));
    var links = [].slice.call(doc.querySelectorAll('#rail a'));
    function count(n) {
      return plural(n, 'عنوان واحد مطابق', 'عنوانان مطابقان', 'عناوين مطابقة', 'عنواناً مطابقاً', 'عنوان مطابق');
    }
    function run() {
      var v = norm(q.value), n = 0;
      panels.forEach(function (p) {
        var any = false;
        [].forEach.call(p.querySelectorAll('.entries > .row'), function (r) {
          var own = !v || r.getAttribute('data-k').indexOf(v) > -1, child = false;
          [].forEach.call(r.querySelectorAll('.sub .row'), function (s) {
            var m = !v || own || s.getAttribute('data-k').indexOf(v) > -1;
            s.hidden = !m;
            if (m && !own) { child = true; n++; }
          });
          var birds = r.querySelector('.birds');
          if (birds) {
            var chip = false;
            if (v && !own) {
              [].forEach.call(birds.querySelectorAll('a'), function (c) {
                if (c.getAttribute('data-k').indexOf(v) > -1) { chip = true; n++; }
              });
            }
            if (chip) child = true;
            if (v || birds.hasAttribute('data-auto')) birds.open = chip;
            if (chip) birds.setAttribute('data-auto', ''); else birds.removeAttribute('data-auto');
          }
          var show = own || child;
          r.hidden = !show;
          if (show) { any = true; if (own) n++; }
        });
        p.hidden = !any;
      });
      empty.hidden = n > 0 || !v;
      hits.textContent = !v || !n ? '' : count(n);
    }
    q.addEventListener('input', run);
    if (q.value) run();
    if ('IntersectionObserver' in window) {
      var io = new IntersectionObserver(function (entries) {
        entries.forEach(function (e) {
          if (e.isIntersecting) {
            links.forEach(function (a) { a.classList.toggle('on', a.getAttribute('href') === '#' + e.target.id); });
          }
        });
      }, { rootMargin: '-20% 0px -70% 0px' });
      panels.forEach(function (p) { io.observe(p); });
    }
  }

  function initHighlight() {
    var prose = doc.querySelector('.prose');
    var m = /[?&]hl=([^&#]+)/.exec(location.search);
    if (!prose || !m) return;
    var query;
    try { query = decodeURIComponent(m[1].replace(/\+/g, ' ')); } catch (e) { return; }
    var phrase = norm(query);
    var words = phrase.split(' ').filter(function (w) { return w.length > 1; });
    if (!words.length) return;
    var walker = doc.createTreeWalker(prose, NodeFilter.SHOW_TEXT, null);
    var nodes = [], node;
    while ((node = walker.nextNode())) nodes.push(node);
    var marks = 0;
    function isMark(ch) {
      var c = ch.charCodeAt(0);
      return (c >= 0x064b && c <= 0x065f) || c === 0x0670 || c === 0x0640;
    }
    nodes.forEach(function (tn) {
      if (marks > 400) return;
      var text = tn.nodeValue;
      var nm = normMap(text);
      var ranges = [];
      function collect(term) {
        var from = 0, at;
        while ((at = nm.n.indexOf(term, from)) > -1) {
          var start = nm.map[at], end = nm.map[at + term.length - 1] + 1;
          while (end < text.length && isMark(text[end])) end++;
          ranges.push([start, end]);
          from = at + term.length;
        }
      }
      if (words.length > 1 && nm.n.indexOf(phrase) > -1) collect(phrase);
      else words.forEach(collect);
      if (!ranges.length) return;
      ranges.sort(function (a, b) { return a[0] - b[0]; });
      var merged = [ranges[0]];
      for (var i = 1; i < ranges.length; i++) {
        var last = merged[merged.length - 1];
        if (ranges[i][0] <= last[1]) last[1] = Math.max(last[1], ranges[i][1]); else merged.push(ranges[i]);
      }
      for (var j = merged.length - 1; j >= 0; j--) {
        var tail = tn.splitText(merged[j][1]);
        var mid = tn.splitText(merged[j][0]);
        var mark = doc.createElement('mark');
        mid.parentNode.replaceChild(mark, mid);
        mark.appendChild(mid);
        marks++;
      }
    });
    var firstMark = prose.querySelector('mark');
    if (firstMark) {
      setTimeout(function () { firstMark.scrollIntoView({ block: 'center' }); }, 60);
      toast(plural(marks, 'موضع واحد مطابق', 'موضعان مطابقان', 'مواضع مطابقة', 'موضعاً مطابقاً', 'موضع مطابق') + ' في هذه الصفحة');
    }
  }

  function initSearchForms() {
    [].forEach.call(doc.querySelectorAll('form[data-search]'), function (form) {
      form.addEventListener('submit', function (e) {
        var input = form.querySelector('input');
        if (!input.value.trim()) { e.preventDefault(); input.focus(); }
      });
    });
  }

  function init() {
    var size = parseInt(store('tr-fs'), 10);
    if (size) root.style.setProperty('--fs', size + 'px');
    initDrawer();
    initReaderTools();
    initProgress();
    initTop();
    initSide();
    initNotes();
    initFilter();
    initHighlight();
    initSearchForms();
  }

  if (doc.readyState === 'loading') doc.addEventListener('DOMContentLoaded', init); else init();
})();
