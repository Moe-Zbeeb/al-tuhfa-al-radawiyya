import html
import json
import re
import shutil
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE_URL = 'https://zbib.net/al-tuhfa-al-radawiyya/'
BOOK = json.loads((ROOT / 'data' / 'book.json').read_text(encoding='utf-8'))
SITE = 'التحفة الرضويّة'
FULL = 'التحفة الرضويّة في مجرّبات الإماميّة'
AUTHOR = BOOK['author']
DIGITS = str.maketrans('0123456789', '٠١٢٣٤٥٦٧٨٩')
MARKS = re.compile(r'[ً-ٰٟـ]')
NONTEXT = ('r', 'br', 'x', 'f')
FIG_DIR = ROOT / 'assets' / 'img' / 'kitab'
FIG_ALT = {
    1: 'صورة الطلسم المرقوم',
    2: 'صور الطلسمات الثلاث',
    3: 'مربّع من تسع خانات كُتب في زواياه ٤٠٦ و٩٧ و٣٠٩ و٣٠٠ وفي وسطه ١٠٣',
    4: 'مربّع كُتبت فيه البسملة وفي وسطه «حرّ النار»',
    5: 'صورة الطلسم',
    6: 'الشكل المرسوم: خطّان متقاطعان في أطرافهما ووسطهما نقط',
    7: 'صورة ما يُكتب',
    8: 'جدول حروف من ستّ عشرة خانة',
    9: 'صورة الاسم المكتوب',
    10: 'مربّعان أحدهما في جوف الآخر وفي وسطهما خطّ',
    11: 'جدول حروف أبجد وقيمها بحساب الجُمَّل من الواحد إلى الألف',
    12: 'جدول الحروف',
    13: 'جدول البروج الاثني عشر',
    14: 'دوائر الخيرة والبيوت التسعة المعدّة للقرعة',
    15: 'دوائر الخيرة والدائرة العظيمة بأسماء الطير',
    16: 'صورة الطلسمات',
    17: 'صورة الاسم الشريف',
    18: 'صورة النقش',
    19: 'جدول مثلّث من تسع خانات فيه الأعداد من ١ إلى ٩',
    20: 'صورة الأحرف المكتوبة',
}
CARD_TEXT = [
    'آيات كريمة وأدعية وصلوات وأذكار مأثورة ومجرّبة للسعة في الرزق',
    'بالقرآن والأدعية والأدوية: الحمّى، الصداع، وجع العين والأسنان وغيرها',
    'للانتصار عليهم والحفظ من شرّهم، ومن الجنّ والإنس والشياطين',
    'والخلاص من السجن والشدائد، ولبلوغ الغايات ونيل المقاصد',
    'فوائد جمّة وأمور مهمّة: الاستخارة، المنام، السفر، الحمل والولادة',
]
PHOTOS = [
    ('courtyard', 'Imam Reza Holy Shrine (2021-8).jpg', 'Shiasun', 'https://commons.wikimedia.org/wiki/File:Imam_Reza_Holy_Shrine_(2021-8).jpg', 'صحن الحرم الرضوي ليلاً'),
    ('pool', 'Imam Reza shrine (2017) 02.jpg', 'Lstfllw203', 'https://commons.wikimedia.org/wiki/File:Imam_Reza_shrine_(2017)_02.jpg', 'الإيوان الذهبي وحوض الصحن'),
    ('dome', 'Imam Reza Holy Shrine (2021-4).jpg', 'Shiasun', 'https://commons.wikimedia.org/wiki/File:Imam_Reza_Holy_Shrine_(2021-4).jpg', 'القبّة الذهبيّة والمنارة'),
]

SPRITE = '''<svg class="sprite" aria-hidden="true"><defs>
<symbol id="star8" viewBox="0 0 64 64"><g fill="none" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round"><rect x="12" y="12" width="40" height="40"/><rect x="12" y="12" width="40" height="40" transform="rotate(45 32 32)"/></g></symbol>
<symbol id="star8f" viewBox="0 0 64 64"><g fill="currentColor"><rect x="14" y="14" width="36" height="36"/><rect x="14" y="14" width="36" height="36" transform="rotate(45 32 32)"/></g></symbol>
<symbol id="arrow" viewBox="0 0 24 24"><path fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" d="M19 12H5m6-6-6 6 6 6"/></symbol>
<symbol id="search" viewBox="0 0 24 24"><circle cx="11" cy="11" r="7" fill="none" stroke="currentColor" stroke-width="2"/><path d="m20 20-3.5-3.5" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></symbol>
<symbol id="menu" viewBox="0 0 24 24"><path d="M4 7h16M4 12h16M4 17h16" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></symbol>
<symbol id="close" viewBox="0 0 24 24"><path d="M6 6l12 12M18 6L6 18" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></symbol>
<symbol id="moon" viewBox="0 0 24 24"><path fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round" d="M20 14.5A8 8 0 0 1 9.5 4 8 8 0 1 0 20 14.5z"/></symbol>
<symbol id="link" viewBox="0 0 24 24"><path fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" d="M10 14a4 4 0 0 0 5.7 0l3-3a4 4 0 0 0-5.7-5.7l-1 1M14 10a4 4 0 0 0-5.7 0l-3 3a4 4 0 0 0 5.7 5.7l1-1"/></symbol>
<symbol id="list" viewBox="0 0 24 24"><path d="M9 6h11M9 12h11M9 18h11" stroke="currentColor" stroke-width="2" stroke-linecap="round"/><circle cx="4.5" cy="6" r="1.4" fill="currentColor"/><circle cx="4.5" cy="12" r="1.4" fill="currentColor"/><circle cx="4.5" cy="18" r="1.4" fill="currentColor"/></symbol>
<symbol id="width" viewBox="0 0 24 24"><path fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" d="M4 5v14M20 5v14M8 12h8m-2.5-3 3 3-3 3M10.5 9l-3 3 3 3"/></symbol>
<symbol id="frame" viewBox="0 0 24 24"><rect x="3.5" y="4.5" width="17" height="15" rx="2" fill="none" stroke="currentColor" stroke-width="1.6"/><path d="m6 16 4-4 3 3 2-2 3 3" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round"/></symbol>
</defs></svg>'''


def ar(value):
    return str(value).translate(DIGITS)


def esc(text):
    return html.escape(text, quote=False)


def attr(text):
    return html.escape(text, quote=True)


def text_html(text):
    return esc(text).translate(DIGITS)


def norm(text):
    text = MARKS.sub('', text)
    text = re.sub('[أإآٱ]', 'ا', text)
    text = text.replace('ى', 'ي').replace('ة', 'ه').replace('ؤ', 'و').replace('ئ', 'ي')
    text = text.translate(str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')).lower()
    text = re.sub(r'[^ء-يٱ-ۓ0-9a-z]+', ' ', text)
    return text.strip()


def letters(text):
    return len(re.sub(r'[^ء-ي]', '', text))


def count_word(n, one, two, few, many):
    if n == 1:
        return one
    if n == 2:
        return two
    if 3 <= n % 100 <= 10:
        return ar(n) + ' ' + few
    return ar(n) + ' ' + many


def babs(n):
    return count_word(n, 'باب واحد', 'بابان', 'أبواب', 'باباً')


def use(name):
    return f'<svg aria-hidden="true"><use href="#{name}"/></svg>'


def img(name, cls, alt, sizes='100vw', eager=False):
    extra = ' fetchpriority="high"' if eager else ' loading="lazy"'
    return (f'<img class="{cls}" src="{{rel}}assets/img/{name}-1920.jpg" '
            f'srcset="{{rel}}assets/img/{name}-1280.jpg 1280w, {{rel}}assets/img/{name}-1920.jpg 1920w, {{rel}}assets/img/{name}-3840.jpg 3840w" '
            f'sizes="{sizes}" alt="{attr(alt)}" decoding="async"{extra}>')


def png_size(path):
    with open(path, 'rb') as f:
        return struct.unpack('>II', f.read(24)[16:24])


def figure_img(n, cls=''):
    w, h = png_size(FIG_DIR / f'shakl-{n:02d}.png')
    alt = FIG_ALT[n] + '، كما في الكتاب المطبوع'
    return (f'<img{cls} src="{{rel}}assets/img/kitab/shakl-{n:02d}.png" width="{w}" height="{h}" style="--w:{w}px" '
            f'alt="{attr(alt)}" loading="lazy" decoding="async">'), w, h


def figure_block(n):
    tag, w, h = figure_img(n)
    size = ' wide' if w >= 400 else ''
    return f'<figure class="shakl{size}">{tag}</figure>'


def figure_inline(n):
    tag, w, h = figure_img(n)
    if h <= 32:
        return tag.replace('<img', '<img class="shakl-in"', 1)
    return f'<span class="shakl-mid">{tag}</span>'


def sec_url(c, s):
    return f'fasl-{c}/bab-{s:02d}.html'


def chap_url(c):
    return f'fasl-{c}/index.html'


def front_url(key):
    return f'muqaddimat/{key}.html'


START = front_url('tasdir')
APPENDIX_URL = 'mulhaq/muallafat.html'
NAV = [
    ('chapters', 'فصول الكتاب', 'index.html#chapters'),
    ('intro', 'المقدّمة', front_url('muqaddima')),
    ('fihris', 'الفهرس', 'fihris.html'),
    ('about', 'عن الكتاب', 'an-al-kitab.html'),
]


def layout(url, title, desc, body, mode='bar', active='', scripts=()):
    rel = '../' * url.count('/')
    links = ''.join(
        f'<li><a href="{rel}{href}"{" aria-current=\"page\"" if key == active else ""}>{label}</a></li>'
        for key, label, href in NAV)
    drawer = ''.join(f'<a class="dl" href="{rel}{href}">{label}{use("arrow")}</a>' for _, label, href in
                     [('', 'الرئيسيّة', 'index.html')] + NAV + [('', 'البحث في الكتاب', 'bahth.html')])
    page_title = title if title == FULL else f'{title} — {SITE}'
    extra = ''.join(f'<script src="{rel}{s}" defer></script>' for s in scripts)
    out = f'''<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(page_title)}</title>
<meta name="description" content="{attr(desc)}">
<meta property="og:type" content="book">
<meta property="og:site_name" content="{attr(FULL)}">
<meta property="og:title" content="{attr(page_title)}">
<meta property="og:description" content="{attr(desc)}">
<meta property="og:image" content="{SITE_URL}assets/img/og.jpg">
<meta property="og:locale" content="ar_AR">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#060b18">
<link rel="icon" href="{rel}assets/img/favicon.svg" type="image/svg+xml">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Amiri:ital,wght@0,400;0,700;1,400&family=Amiri+Quran&family=Aref+Ruqaa:wght@400;700&family=IBM+Plex+Sans+Arabic:wght@400;500;600&display=swap" rel="stylesheet">
<link rel="stylesheet" href="{rel}assets/css/site.css">
<script>try{{if(localStorage.getItem('tr-paper')==='night')document.documentElement.setAttribute('data-paper','night');if(localStorage.getItem('tr-width')==='narrow')document.documentElement.setAttribute('data-width','narrow')}}catch(e){{}}</script>
</head>
<body>
<a class="skip" href="#main">انتقل إلى المحتوى</a>
{SPRITE}
<header class="site-head {mode}">
  <nav class="nav" aria-label="التنقّل الرئيسي">
    <a class="brand" href="{rel}index.html">{use('star8')}التحفة الرضوية</a>
    <ul class="nav-links">{links}</ul>
    <div class="nav-actions">
      <a class="icon-btn" href="{rel}bahth.html" aria-label="البحث في الكتاب" title="البحث في الكتاب">{use('search')}</a>
      <a class="btn btn-line" href="{rel}{START}">ابدأ القراءة</a>
      <button class="icon-btn menu-btn" type="button" data-menu-open aria-label="القائمة" aria-expanded="false" aria-controls="drawer">{use('menu')}</button>
    </div>
  </nav>
</header>
<div class="drawer" id="drawer" hidden>
  <div class="drawer-top"><a class="brand" href="{rel}index.html">{use('star8')}التحفة الرضوية</a><button class="icon-btn" type="button" data-menu-close aria-label="إغلاق القائمة">{use('close')}</button></div>
  {drawer}
  <a class="btn btn-gold" href="{rel}{START}">ابدأ القراءة</a>
</div>
{body}
<button class="to-top" type="button" data-top hidden aria-label="العودة إلى أعلى الصفحة" title="إلى أعلى الصفحة">{use('arrow')}</button>
<footer class="site-foot">
  <a class="brand" href="{rel}index.html">{use('star8')}التحفة الرضوية</a>
  <div class="foot-links"><a href="{rel}index.html">الرئيسيّة</a><a href="{rel}fihris.html">الفهرس</a><a href="{rel}bahth.html">البحث</a><a href="{rel}an-al-kitab.html">عن الكتاب</a></div>
  <div class="credit">تأليف {AUTHOR} · نصّ الكتاب عن شبكة رافد للتنمية الثقافيّة</div>
  <div class="credit">صور الحرم الرضوي من ويكيميديا كومنز برخصة <bdi dir="ltr">CC BY-SA 4.0</bdi> · <a href="{rel}an-al-kitab.html#credits">تفاصيل الحقوق</a></div>
</footer>
<script src="{rel}assets/js/site.js" defer></script>
{extra}
</body>
</html>
'''
    out = out.replace('{rel}', rel)
    path = ROOT / url
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(out, encoding='utf-8')


class Ctx:
    def __init__(self):
        self.refs = {}

    def ref(self, n):
        self.refs[n] = self.refs.get(n, 0) + 1
        return self.refs[n]


def runs_html(runs, ctx, small_plain=False):
    out = []
    for kind, value in runs:
        if kind == 'r':
            k = ctx.ref(value)
            out.append(f'<sup class="ref"><a href="#fn-{value}" id="fr-{value}-{k}" aria-label="الهامش {ar(value)}">{ar(value)}</a></sup>')
        elif kind == 'x':
            out.append(f'<sup class="ref dead">{text_html(value)}</sup>')
        elif kind == 'br':
            out.append('<br>')
        elif kind == 'q':
            out.append(f'<span class="q">﴿{text_html(value.strip())}﴾</span>')
        elif kind == 'd':
            out.append(f'<b class="d">{text_html(value)}</b>')
        elif kind == 'b':
            out.append(f'<b>{text_html(value)}</b>')
        elif kind == 'n':
            out.append(f'<span class="n">{text_html(value)}</span>')
        elif kind == 'f':
            out.append(figure_inline(value))
        elif kind == 'e':
            out.append(f'<em class="ed">{text_html(value)}</em>')
        elif small_plain:
            out.append(f'<span class="pl">{text_html(value)}</span>')
        else:
            out.append(text_html(value))
    return ''.join(out)


def para_html(runs, ctx, rizvi=False):
    runs = [list(r) for r in runs]
    classes, lead = [], ''
    if runs and runs[0][0] in ('', 'd', 'b'):
        m = re.match(r'^(\d+)\s*ـ\s*', runs[0][1])
        if m:
            lead = f'<span class="it">{ar(m.group(1))}</span>'
            runs[0][1] = runs[0][1][m.end():]
            classes.append('item')
        elif runs[0][1].startswith('•'):
            runs[0][1] = runs[0][1][1:].lstrip()
            classes.append('bullet')
    if rizvi and runs:
        m = re.match(r'^(الرضوي)\s*:?\s*', runs[0][1])
        if m:
            lead += '<span class="rz">الرضوي:</span> '
            runs[0][1] = runs[0][1][m.end():]
            if runs[0][0] == 'd':
                runs[0][0] = ''
        classes.append('rizvi')
    runs = [r for r in runs if r[0] in NONTEXT or r[1]]
    cls = f' class="{" ".join(classes)}"' if classes else ''
    return f'<p{cls}>{lead}{runs_html(runs, ctx)}</p>'


def split_lead(runs, main):
    cut = 0
    for i, r in enumerate(runs):
        if r[0] == main:
            cut = i
            break
    else:
        return [], runs
    lead = runs[:cut]
    if sum(letters(r[1]) for r in lead if r[0] not in NONTEXT) >= 12:
        return lead, runs[cut:]
    return [], runs


def blocks_html(blocks, ctx):
    out = []
    for b in blocks:
        t = b['t']
        if t == 'p':
            out.append(para_html(b['r'], ctx, b.get('k') == 'rizvi'))
        elif t == 'ayah':
            lead, rest = split_lead(b['r'], 'q')
            if lead:
                out.append(para_html(lead, ctx))
            out.append(f'<p class="ayah">{runs_html(rest, ctx, small_plain=True)}</p>')
        elif t == 'dua':
            lead, rest = ([], b['r'])
            if b['r'] and b['r'][0][0] == 'n':
                lead, rest = split_lead(b['r'], '')
            if lead:
                out.append(para_html([['' if k == 'n' else k, v] for k, v in lead], ctx))
            out.append(f'<p class="dua">{runs_html(rest, ctx)}</p>')
        elif t == 'poem':
            lines = []
            for halves in b['lines']:
                if len(halves) > 2:
                    halves = [halves[0], [r for h in halves[1:] for r in h]]
                cls = 'bayt' if len(halves) == 2 else 'bayt single'
                lines.append(f'<div class="{cls}">' + ''.join(f'<span>{runs_html(h, ctx)}</span>' for h in halves) + '</div>')
            out.append(f'<div class="poem">{"".join(lines)}</div>')
        elif t == 'display':
            out.append(f'<p class="display">{runs_html(b["r"], ctx)}</p>')
        elif t == 'center':
            out.append(f'<p class="centered">{runs_html(b["r"], ctx)}</p>')
        elif t == 'sign':
            runs = [list(r) for r in b['r']]
            if runs and runs[0][0] not in ('r', 'br', 'x'):
                runs[0][1] = runs[0][1].lstrip('* ')
            if runs and runs[-1][0] not in ('r', 'br', 'x'):
                runs[-1][1] = runs[-1][1].rstrip('* ')
            out.append(f'<p class="sign">{runs_html(runs, ctx)}</p>')
        elif t == 'h':
            out.append(f'<h2 class="subh" id="{b["id"]}">{runs_html(b["r"], ctx)}</h2>')
        elif t == 'fig':
            out.append(figure_block(b['n']))
    return '\n'.join(out)


def plain(blocks):
    parts = []
    for b in blocks:
        if b['t'] == 'poem':
            for halves in b['lines']:
                parts.append(' '.join(''.join(r[1] for r in h if r[0] not in NONTEXT) for h in halves))
        elif 'r' in b:
            parts.append(''.join(' ' if r[0] == 'br' else r[1] for r in b['r'] if r[0] not in ('r', 'x', 'f')))
    return re.sub(r'\s+', ' ', ' '.join(parts)).strip()


def is_editorial(note):
    return len(note) == 1 and 'r' in note[0] and note[0]['r'] and note[0]['r'][0][0] == 'e'


def article_html(unit, toc_label='محتويات هذا الباب'):
    ctx = Ctx()
    title_refs = ''
    if unit.get('title_runs'):
        title_refs = runs_html([r for r in unit['title_runs'] if r[0] == 'r'], ctx)
    body = blocks_html(unit['blocks'], ctx)
    subs = unit.get('subs') or []
    inpage = ''
    if subs:
        items = ''.join(
            f'<li><a href="#{s["id"]}">{(ar(s["n"]) + " ـ ") if s.get("n") else ""}{text_html(s["title"])}</a></li>' for s in subs)
        inpage = f'<details class="inpage"><summary>{toc_label} ({ar(len(subs))})</summary><ol>{items}</ol></details>\n'
    notes = ''
    if unit['notes']:
        bodies = [blocks_html(n, ctx) for n in unit['notes']]
        items = []
        for i, nb in enumerate(bodies, 1):
            no = f'<a href="#fr-{i}-1" aria-label="العودة إلى موضع الهامش {ar(i)}">{ar(i)}</a>' if ctx.refs.get(i) else ar(i)
            if not ctx.refs.get(i):
                nb += '<p class="loose">لا رقم لهذا الهامش في متن الأصل، وموضعه هذا الباب.</p>'
            items.append(f'<li id="fn-{i}"><span class="fn-no">{no}</span><div class="fn-body">{nb}</div></li>')
        notes = f'\n<section class="notes" aria-labelledby="notes-h"><h2 id="notes-h">الهوامش</h2><ol>{"".join(items)}</ol></section>'
    return inpage + body + notes, title_refs


def pager_html(prev, nxt, rel):
    out = '<nav class="pager" aria-label="التنقّل بين الصفحات">'
    if prev:
        out += f'<a class="prev" href="{rel}{prev["url"]}" rel="prev"><small>{use("arrow")}السابق</small><b>{text_html(prev["nav"])}</b></a>'
    if nxt:
        cls = 'next' if prev else 'next lone'
        out += f'<a class="{cls}" href="{rel}{nxt["url"]}" rel="next"><small>{use("arrow")}التالي</small><b>{text_html(nxt["nav"])}</b></a>'
    return out + '</nav>'


def side_html(head_label, head_href, head_note, items, current, rel):
    rows = ''.join(
        f'<li><a href="{rel}{url}"{" aria-current=\"page\"" if url == current else ""}><i>{mark}</i><span>{text_html(title)}</span></a></li>'
        for mark, title, url in items)
    return (f'<aside class="side" aria-label="{attr(head_label)}"><div class="side-head"><a href="{rel}{head_href}">{head_label}</a>'
            f'<span>{head_note}</span></div><ol>{rows}</ol></aside>')


def tools_html(rel):
    return f'''<div class="tools" role="toolbar" aria-label="أدوات القراءة">
  <div class="group">
    <a class="tool" href="{rel}fihris.html" title="فهرس الكتاب">{use('list')}<span>الفهرس</span></a>
    <button class="tool" type="button" data-copy title="نسخ رابط الصفحة">{use('link')}<span>نسخ الرابط</span></button>
  </div>
  <div class="group">
    <button class="tool sm" type="button" data-fs="-1" aria-label="تصغير الخطّ" title="تصغير الخطّ"><b>ع</b></button>
    <button class="tool" type="button" data-fs="1" aria-label="تكبير الخطّ" title="تكبير الخطّ"><b>ع</b></button>
    <button class="tool" type="button" data-paper-toggle aria-pressed="false" aria-label="القراءة الليليّة" title="القراءة الليليّة">{use('moon')}</button>
    <button class="tool wide-only" type="button" data-width-toggle aria-pressed="false" aria-label="تضييق عمود القراءة" title="تضييق عمود القراءة">{use('width')}</button>
  </div>
</div>'''


def reader_page(page, prev, nxt, side):
    rel = '../'
    unit = page['unit']
    article, title_refs = article_html(unit, page.get('toc_label', 'محتويات هذا الباب'))
    crumbs = f'<a href="{rel}index.html">الرئيسيّة</a><span aria-hidden="true">‹</span>'
    for label, href in page['crumbs']:
        crumbs += f'<a href="{rel}{href}">{label}</a><span aria-hidden="true">‹</span>'
    crumbs += f'<span>{page["here"]}</span>'
    meta = []
    if unit.get('page'):
        meta.append(f'<span>الصفحة {ar(unit["page"])} من الكتاب المطبوع</span>')
    real_notes = sum(1 for n in unit['notes'] if not is_editorial(n))
    if real_notes:
        meta.append('<span>' + count_word(real_notes, 'هامش واحد', 'هامشان', 'هوامش', 'هامشاً') + '</span>')
    meta_html = f'<div class="read-meta">{"".join(meta)}</div>' if meta else ''
    body = f'''<div class="progress" aria-hidden="true"><i></i></div>
<section class="read-head pattern">
  <div class="wrap">
    <nav class="crumb" aria-label="مسار الصفحة">{crumbs}</nav>
    <div class="kicker">{page['kicker']}</div>
    <h1>{text_html(page['title'])}{title_refs}</h1>
    {meta_html}
  </div>
</section>
<main class="pattern" id="main">
  <div class="reader{'' if side else ' solo'}">
    {side}
    <div class="main-col">
      {tools_html(rel)}
      <article class="paper article prose">
{article}
      </article>
      {pager_html(prev, nxt, rel)}
      <div class="back-index"><a class="btn btn-line" href="{rel}fihris.html">{use('list')}العودة إلى الفهرس</a></div>
    </div>
  </div>
</main>'''
    desc = plain(unit['blocks'])[:170] or page['title']
    layout(page['url'], page['title'], desc, body, active=page.get('active', ''))


def entry_row(no, title, page, href, extra=''):
    pg = f'<span class="pg">{ar(page)}</span>' if page else '<span class="pg"></span>'
    num = f'<span class="no">{no}</span>' if no else '<span class="no dot"></span>'
    return (f'<li class="row" data-k="{attr(norm(title))}"><a href="{href}">{num}'
            f'<span class="t">{text_html(title)}</span><span class="dots"></span>{pg}</a>{extra}</li>')


def chapter_rows(c, rel):
    rows = []
    for s in c['sections']:
        url = rel + sec_url(c['n'], s['n'])
        extra = ''
        if s['subs']:
            if s['subs'][0].get('n'):
                subs = ''.join(entry_row(ar(x['n']), x['title'], x.get('page'), f'{url}#{x["id"]}') for x in s['subs'])
                extra = f'<ol class="sub">{subs}</ol>'
            else:
                chips = ''.join(f'<a href="{url}#{x["id"]}" data-k="{attr(norm(x["title"]))}">{text_html(x["title"])}</a>' for x in s['subs'])
                extra = f'<details class="birds"><summary>عرض الطيور ({ar(len(s["subs"]))})</summary><div class="chipset">{chips}</div></details>'
        rows.append(entry_row(ar(s['n']), s['title'], s['page'], url, extra))
    return ''.join(rows)


def chapter_panel(c, rel, link_title=True, cta=False):
    label = f'<a href="{rel}{chap_url(c["n"])}">{c["label"]}</a>' if link_title else c['label']
    first_page = c['sections'][0]['page']
    extra = ''
    if cta:
        extra = (f'<div class="panel-cta"><a class="btn btn-gold" href="{rel}{sec_url(c["n"], 1)}">ابدأ قراءة الفصل{use("arrow")}</a>'
                 f'<a class="btn btn-line" href="{rel}fihris.html">{use("list")}الفهرس الكامل</a></div>')
    return f'''<section class="panel paper" id="ch{c['n']}">
  <header class="ph"><div class="medal">{use('star8')}<b>{ar(c['n'])}</b></div>
    <div><div class="plabel">{label}</div><h2>{text_html(c['title'])}</h2></div>
    <div class="meta">{babs(len(c['sections']))}<br>من ص {ar(first_page)}</div></header>
  <ol class="entries">{chapter_rows(c, rel)}</ol>{extra}
</section>'''


def build_home(stats):
    front = {u['id']: u for u in BOOK['front']}
    ihda = front['ihda']['blocks']
    salute = plain([ihda[0]])
    dedication = plain([ihda[1]])
    cards = [f'''<a class="card" href="{front_url('muqaddima')}">
          <div class="card-top"><div class="medal">{use('star8')}<b>۞</b></div><div class="label">المقدّمة</div></div>
          <h3>في الدعاء والداعي</h3>
          <p>فضل الدعاء وآدابه، وما يُعتبر في الداعي لتُستجاب دعوته</p>
          <div class="card-foot"><span class="count">تمهيد الكتاب</span><span class="go">اقرأ {use('arrow')}</span></div>
        </a>''']
    for c, text in zip(BOOK['chapters'], CARD_TEXT):
        cards.append(f'''<a class="card" href="{chap_url(c['n'])}">
          <div class="card-top"><div class="medal">{use('star8')}<b>{ar(c['n'])}</b></div><div class="label">{c['label']}</div></div>
          <h3>{c['short']}</h3>
          <p>{text}</p>
          <div class="card-foot"><span class="count">{babs(len(c['sections']))}</span><span class="go">اقرأ {use('arrow')}</span></div>
        </a>''')
    body = f'''<header class="hero">
  {img('courtyard', 'hero-img', 'صحن حرم الإمام عليّ بن موسى الرضا عليه السلام في مشهد المقدّسة ليلاً', '130vw', True)}
  <div class="hero-inner">
    <div class="hero-text">
      <div class="bism">بِسْمِ اللهِ الرَّحْمٰنِ الرَّحِيمِ</div>
      <h1 class="title gold-text">التحفة الرضويّة</h1>
      <div class="subtitle">في مُجَرَّباتِ الإماميَّة</div>
      <div class="author">تأليف {AUTHOR}</div>
      <div class="rule"><i></i>{use('star8f')}<i></i></div>
      <form class="search" action="bahth.html" method="get" role="search" data-search>
        {use('search')}
        <input type="search" name="q" placeholder="ابحث في نصّ الكتاب وهوامشه…" aria-label="ابحث في الكتاب" autocomplete="off">
        <button type="submit">ابحث</button>
      </form>
      <div class="chips"><a href="{chap_url(1)}">سعة الرزق</a><a href="{chap_url(2)}">الشفاء</a><a href="{chap_url(3)}">دفع الأعداء</a><a href="{chap_url(4)}">قضاء الحاجات</a><a href="bahth.html?q=%D8%AE%D9%8A%D8%B1%D8%A9">الاستخارة</a></div>
    </div>
  </div>
</header>
<main class="pattern" id="main">
  <div class="wrap">
    <div class="stats">
      <div class="stat"><b>{ar(len(BOOK['chapters']))}</b><span>فصول</span></div>
      <div class="stat"><b>{ar(stats['sections'])}</b><span>باباً من المجرّبات</span></div>
      <div class="stat"><b>{ar(stats['notes'])}</b><span>هامشاً وتعليقاً</span></div>
      <div class="stat"><b>{ar(BOOK['pages'])}</b><span>صفحة في المطبوع</span></div>
    </div>
  </div>
  <section class="section">
    <div class="wrap">
      <div class="paper dedication">
        <svg class="corner c1" aria-hidden="true"><use href="#star8"/></svg><svg class="corner c2" aria-hidden="true"><use href="#star8"/></svg><svg class="corner c3" aria-hidden="true"><use href="#star8"/></svg><svg class="corner c4" aria-hidden="true"><use href="#star8"/></svg>
        <h3><a href="{front_url('ihda')}">إهداء الكتاب</a></h3>
        <div class="salute">{text_html(salute)}</div>
        <p>{text_html(dedication)}</p>
        <div class="sign">الرضوي</div>
      </div>
    </div>
  </section>
  <section class="section" id="chapters" style="padding-top:20px">
    <div class="wrap">
      <div class="head">
        <div class="eyebrow">محتويات الكتاب</div>
        <h2>فصول الكتاب</h2>
        <p>مقدّمة وخمسة فصول في مجرّبات مأثورة وغير مأثورة</p>
      </div>
      <div class="grid">
        {''.join(cards)}
      </div>
    </div>
  </section>
  <section class="band">
    {img('pool', 'band-img', 'الإيوان الذهبي في حرم الإمام الرضا عليه السلام منعكساً على حوض الصحن')}
    <div>
      <blockquote class="gold-text">«حِفْظُ التَّجارِبِ رَأْسُ العَقْل»</blockquote>
      <div class="more">«مَن حَفِظَ التَّجارِبَ أصابَت أفعالُه»</div>
      <cite>أمير المؤمنين عليّ بن أبي طالب عليه السلام</cite>
    </div>
  </section>
  <section class="section">
    <div class="wrap notice">
      <div>
        <div class="eyebrow"><a href="{front_url('tanbih')}">تنبيه لقرّاء الكتاب</a></div>
        <h2>إنّما ينتفع به أهل اليقين</h2>
        <div class="hadith">«إنّما ينفع الله بهذا أهلَ الإيمان به، والتصديق برسوله، ولا ينتفع به أهلُ النفاق، ومن أخذه على غير تصديقٍ منه للرسول».</div>
        <div class="src">الإمام جعفر بن محمّد الصادق عليه السلام</div>
      </div>
      <div class="cta">
        <h3>ابدأ من حيث شئت</h3>
        <p>اقرأ الكتاب من أوّله، أو اذهب مباشرة إلى الباب الذي تحتاجه</p>
        <a class="btn btn-gold" href="{START}">ابدأ القراءة من أوّل الكتاب</a>
        <a class="btn btn-line" href="fihris.html">تصفّح الفهرس الكامل</a>
      </div>
    </div>
  </section>
</main>'''
    desc = f'{FULL}، تأليف {AUTHOR}: مقدّمة وخمسة فصول في {ar(stats["sections"])} باباً من المجرّبات المأثورة وغير المأثورة، للقراءة والبحث.'
    layout('index.html', FULL, desc, body, mode='over', active='')


def build_fihris(stats):
    rail = [f'<li><a href="#front" class="on"><span>بين يدي الكتاب</span><b>{ar(len(BOOK["front"]))}</b></a></li>']
    front_rows = ''.join(entry_row('', u['title'], u['page'], front_url(u['id'])) for u in BOOK['front'])
    panels = [f'''<section class="panel paper" id="front">
  <header class="ph"><div class="medal">{use('star8')}<b>۞</b></div>
    <div><div class="plabel">المقدّمات</div><h2>بين يدي الكتاب</h2></div>
    <div class="meta">من ص {ar(1)}</div></header>
  <ol class="entries one">{front_rows}</ol>
</section>''']
    for c in BOOK['chapters']:
        rail.append(f'<li><a href="#ch{c["n"]}"><span><i>{ar(c["n"])}</i>{c["short"]}</span><b>{ar(len(c["sections"]))}</b></a></li>')
        panels.append(chapter_panel(c, ''))
    if BOOK.get('appendix'):
        ap = BOOK['appendix']
        rail.append(f'<li><a href="#mulhaq"><span>ملحق الكتاب</span><b>{ar(1)}</b></a></li>')
        panels.append(f'''<section class="panel paper" id="mulhaq">
  <header class="ph"><div class="medal">{use('star8')}<b>۞</b></div>
    <div><div class="plabel">الملحق</div><h2>في آخر الكتاب</h2></div>
    <div class="meta">{count_word(len(ap['subs']), 'كتاب واحد', 'كتابان', 'كتب', 'كتاباً')}</div></header>
  <ol class="entries one">{entry_row('', ap['title'], None, APPENDIX_URL)}</ol>
</section>''')
    body = f'''<header class="phero">
  {img('dome', '', 'القبّة الذهبيّة والمنارة في حرم الإمام الرضا عليه السلام ليلاً', '100vw', True)}
  <div class="phero-text">
    <nav class="crumb" aria-label="مسار الصفحة"><a href="index.html">الرئيسيّة</a><span aria-hidden="true">‹</span><span>الفهرس</span></nav>
    <h1 class="gold-text">فهرس الكتاب</h1>
    <p>مقدّمة وخمسة فصول، في {ar(stats['sections'])} باباً من المجرّبات</p>
  </div>
</header>
<main class="pattern" id="main">
  <div class="layout">
    <aside class="rail" aria-label="أقسام الكتاب">
      <label class="filter">{use('search')}<span class="sr">ابحث في العناوين</span>
        <input id="filter" type="search" placeholder="ابحث في العناوين…" autocomplete="off">
      </label>
      <div class="hits" id="hits" role="status"></div>
      <h3>أقسام الكتاب</h3>
      <ul id="rail">{''.join(rail)}</ul>
      <div class="total">{ar(stats['sections'])} باباً في {ar(BOOK['pages'])} صفحة</div>
    </aside>
    <div class="content">
      {''.join(panels)}
      <div class="empty" id="empty" hidden>لا يوجد عنوان يطابق بحثك</div>
    </div>
  </div>
</main>'''
    desc = f'فهرس {FULL}: المقدّمات والفصول الخمسة بأبوابها الـ{ar(stats["sections"])} وأرقام صفحاتها.'
    layout('fihris.html', 'فهرس الكتاب', desc, body, mode='over', active='fihris')


def build_reading():
    for old in [ROOT / 'muqaddimat', ROOT / 'mulhaq'] + [ROOT / f'fasl-{c["n"]}' for c in BOOK['chapters']]:
        if old.exists():
            shutil.rmtree(old)
    pages = []
    front_side = [('◆', u['title'], front_url(u['id'])) for u in BOOK['front']]
    for u in BOOK['front']:
        pages.append({'kind': 'read', 'url': front_url(u['id']), 'title': u['title'], 'nav': u['title'], 'unit': u,
                      'kicker': 'بين يدي الكتاب', 'crumbs': [('الفهرس', 'fihris.html#front')], 'here': u['title'],
                      'active': 'intro' if u['id'] == 'muqaddima' else '',
                      'side': ('المقدّمات', 'fihris.html#front', 'بين يدي الكتاب', front_side)})
    for c in BOOK['chapters']:
        pages.append({'kind': 'chapter', 'url': chap_url(c['n']), 'title': f'{c["label"]}: {c["short"]}',
                      'nav': f'{c["label"]}: {c["short"]}', 'chapter': c})
        side_items = [(ar(s['n']), s['title'], sec_url(c['n'], s['n'])) for s in c['sections']]
        for s in c['sections']:
            page = {'kind': 'read', 'url': sec_url(c['n'], s['n']), 'title': s['title'], 'nav': s['title'], 'unit': s,
                    'kicker': f'{c["label"]} · الباب {ar(s["n"])}',
                    'crumbs': [(c['label'], chap_url(c['n']))], 'here': f'الباب {ar(s["n"])}',
                    'side': (c['label'], chap_url(c['n']), f'{c["short"]} · {babs(len(c["sections"]))}', side_items)}
            pages.append(page)
    ap = BOOK.get('appendix')
    if ap:
        pages.append({'kind': 'read', 'url': APPENDIX_URL, 'title': ap['title'], 'nav': ap['title'], 'unit': ap,
                      'kicker': 'ملحق الكتاب', 'crumbs': [('الفهرس', 'fihris.html#mulhaq')], 'here': 'الملحق',
                      'toc_label': 'الكتب المذكورة', 'side': None})
    for i, page in enumerate(pages):
        prev = pages[i - 1] if i else None
        nxt = pages[i + 1] if i + 1 < len(pages) else None
        if page['kind'] == 'read':
            side = ''
            if page['side']:
                label, href, note, items = page['side']
                side = side_html(label, href, note, items, page['url'], '../')
            reader_page(page, prev, nxt, side)
        else:
            chapter_page(page, prev, nxt)
    return pages


def chapter_page(page, prev, nxt):
    c = page['chapter']
    rel = '../'
    body = f'''<header class="phero small">
  {img('pool', '', 'الإيوان الذهبي في حرم الإمام الرضا عليه السلام ليلاً', '100vw', True)}
  <div class="phero-text">
    <nav class="crumb" aria-label="مسار الصفحة"><a href="{rel}index.html">الرئيسيّة</a><span aria-hidden="true">‹</span><a href="{rel}fihris.html#ch{c['n']}">الفهرس</a><span aria-hidden="true">‹</span><span>{c['label']}</span></nav>
    <h1 class="gold-text">{c['label']}</h1>
    <p>{c['short']}</p>
  </div>
</header>
<main class="pattern" id="main">
  <div class="chapter-page">
    {chapter_panel(c, rel, link_title=False, cta=True)}
    {pager_html(prev, nxt, rel)}
  </div>
</main>'''
    desc = f'{c["label"]} من {FULL}: {c["title"]} — {babs(len(c["sections"]))}.'
    layout(page['url'], page['title'], desc, body, mode='over', active='chapters')


def build_search(pages):
    docs = []
    for p in pages:
        if p['kind'] != 'read':
            continue
        unit = p['unit']
        text = plain(unit['blocks'])
        notes = ' '.join(plain(n) for n in unit['notes'])
        docs.append({'u': p['url'], 't': p['title'], 'c': p['kicker'], 'x': (text + ' ' + notes).strip().translate(DIGITS)})
    (ROOT / 'assets' / 'search-index.json').write_text(json.dumps(docs, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    body = f'''<header class="phero small">
  {img('dome', '', 'القبّة الذهبيّة والمنارة في حرم الإمام الرضا عليه السلام ليلاً', '100vw', True)}
  <div class="phero-text">
    <nav class="crumb" aria-label="مسار الصفحة"><a href="index.html">الرئيسيّة</a><span aria-hidden="true">‹</span><span>البحث</span></nav>
    <h1 class="gold-text">البحث في الكتاب</h1>
    <p>ابحث في نصّ الكتاب كاملاً وفي هوامشه</p>
  </div>
</header>
<main class="pattern" id="main">
  <div class="search-page">
    <form class="search" id="s-form" role="search" action="bahth.html" method="get">
      {use('search')}
      <input type="search" name="q" id="s-input" placeholder="اكتب كلمة أو عبارة… مثل: وجع الأسنان" aria-label="ابحث في الكتاب" autocomplete="off">
      <button type="submit">ابحث</button>
    </form>
    <div class="s-status" id="s-status" role="status" aria-live="polite"></div>
    <div class="results" id="s-results"></div>
    <div class="back-index" id="s-more-wrap" hidden><button class="btn btn-line" type="button" id="s-more">عرض نتائج أكثر</button></div>
    <div class="s-hint" id="s-hint">
      <p>البحث لا يتأثّر بالتشكيل ولا بأشكال الهمزة. جرّب مثلاً:</p>
      <div class="chips"><a href="?q=%D8%A7%D9%84%D8%B1%D8%B2%D9%82">الرزق</a><a href="?q=%D8%A7%D9%84%D8%AD%D9%85%D9%89">الحمّى</a><a href="?q=%D9%88%D8%AC%D8%B9+%D8%A7%D9%84%D8%A3%D8%B3%D9%86%D8%A7%D9%86">وجع الأسنان</a><a href="?q=%D8%A2%D9%8A%D8%A9+%D8%A7%D9%84%D9%83%D8%B1%D8%B3%D9%8A">آية الكرسي</a><a href="?q=%D9%82%D8%B6%D8%A7%D8%A1+%D8%A7%D9%84%D8%AD%D8%A7%D8%AC%D8%A9">قضاء الحاجة</a><a href="?q=%D8%A7%D9%84%D8%B3%D9%81%D8%B1">السفر</a><a href="?q=%D8%AE%D9%8A%D8%B1%D8%A9">خيرة</a></div>
    </div>
  </div>
</main>'''
    layout('bahth.html', 'البحث في الكتاب', f'ابحث في نصّ {FULL} كاملاً وفي هوامشه.', body, mode='over', scripts=('assets/js/search.js',))
    return len(docs)


def build_about(stats):
    credits = ''.join(
        f'<li><a href="{url}" rel="noopener">{label}</a> — تصوير <bdi dir="ltr">{by}</bdi> (<bdi dir="ltr">{esc(name)}</bdi>)</li>'
        for _, name, by, url, label in PHOTOS)
    fixes = json.loads((ROOT / 'data' / 'corrections.json').read_text(encoding='utf-8'))
    fixed = sum(item['count'] for item in fixes)
    cw, ch = png_size(FIG_DIR / 'safhat-al-unwan.png')
    figures = len(FIG_ALT)
    body = f'''<header class="phero small">
  {img('dome', '', 'القبّة الذهبيّة والمنارة في حرم الإمام الرضا عليه السلام ليلاً', '100vw', True)}
  <div class="phero-text">
    <nav class="crumb" aria-label="مسار الصفحة"><a href="index.html">الرئيسيّة</a><span aria-hidden="true">‹</span><span>عن الكتاب</span></nav>
    <h1 class="gold-text">عن الكتاب</h1>
    <p>{FULL}</p>
  </div>
</header>
<main class="pattern" id="main">
  <div class="chapter-page">
    <article class="paper about prose">
      <h2>الكتاب</h2>
      <figure class="cover"><img src="assets/img/kitab/safhat-al-unwan.png" width="{cw}" height="{ch}" alt="صفحة عنوان الكتاب المطبوع: التحفة الرضويّة في مجرّبات الإماميّة، طهران عام ١٤٢٢" loading="lazy" decoding="async"><figcaption>صفحة العنوان في الكتاب المطبوع</figcaption></figure>
      <dl class="facts">
        <dt>العنوان</dt><dd>{FULL}</dd>
        <dt>المؤلّف</dt><dd>{AUTHOR}</dd>
        <dt>المحتوى</dt><dd>مقدّمة في الدعاء والداعي، وخمسة فصول في {ar(stats['sections'])} باباً من المجرّبات المأثورة وغير المأثورة</dd>
        <dt>الهوامش</dt><dd>{ar(stats['notes'])} هامشاً وتعليقاً للمؤلّف</dd>
        <dt>الطبعة</dt><dd>طهران، عام ١٤٢٢ هـ، كما في صفحة العنوان</dd>
        <dt>الحجم</dt><dd>{ar(BOOK['pages'])} صفحة في النسخة المطبوعة</dd>
        <dt>مصدر النصّ</dt><dd>مكتبة <a href="https://books.rafed.net/view/2073" rel="noopener">شبكة رافد للتنمية الثقافيّة</a></dd>
      </dl>
      <p>جمع المؤلّف في هذا الكتاب، كما يقول في خطبته، «طائفةً من شتّى المجرّبات»، منها ما اقتطفه من كتب علماء الإماميّة، ومنها ما حدّثه به بعض المؤمنين، وذكر مصادرها ونوّه بأسماء المجرّبين لها.</p>
      <p><a href="{START}">ابدأ القراءة من أوّل الكتاب</a>، أو تصفّح <a href="fihris.html">الفهرس الكامل</a>، أو <a href="bahth.html">ابحث في نصّه</a>.</p>
      <h2>عن هذه النسخة</h2>
      <p>نصّ الكتاب في هذا الموقع منقول عن النسخة الرقميّة المنشورة في شبكة رافد. وقد روجع النصّ كلّه وصُحّحت فيه أخطاء الطباعة الظاهرة في {ar(fixed)} موضعاً: كلمات التصقت ببعضها أو انفصلت، وحروف سقطت أو زادت أو تبدّلت أو تقدّم بعضها على بعض. وقوبلت الآيات القرآنيّة على نصّ المصحف. وقائمة التصحيحات كاملة في ملفّ <bdi dir="ltr">data/corrections.json</bdi> من مستودع الموقع.</p>
      <p>وما عدا ذلك باقٍ على ألفاظه ورسمه في الأصل، ومنه رسم الكتاب المطبوع لمثل «الصلوة» و«مأة» و«مسئلة» و«يقرء» و«قرائة»، وترك الهمزة في مثل «ان» و«الى». وفي مواضع قليلة من الأصل الرقمي سقطٌ لا يُستدرك إلّا بالرجوع إلى المطبوع، فتُرك على حاله.</p>
      <p>الهوامش في الكتاب المطبوع أسفل كلّ صفحة، وقد جُمعت هنا في آخر كلّ باب، ورُقّمت من جديد، ويمكن قراءة الهامش بالضغط على رقمه في المتن. أرقام الصفحات المذكورة في الفهرس هي أرقام صفحات الكتاب المطبوع.</p>
      <p>أربعة هوامش سقطت أرقامها من متن الأصل الرقمي فوُضعت في مواضعها بحسب السياق. وثلاثة هوامش في شروح دعاء السمات (الباب ٢ من الفصل الرابع) لا رقم لها في المتن لاضطراب ترقيم تلك الصفحة في الأصل، فأُلحقت بآخر هوامش الباب. وفي الباب ١٤ من الفصل الثاني رقمان سقط نصّ هامشيهما من الأصل، وقد نُبّه على ذلك في موضعهما.</p>
      <p>الآيات القرآنيّة مميّزة باللون الأخضر، ونصوص الأدعية والأذكار مميّزة بخطّ أثقل، وتعليقات المؤلّف المبدوءة بكلمة «الرضوي» مميّزة بإطار جانبي.</p>
      <p>الأشكال والجداول والطلاسم المرسومة في الكتاب، وعددها {ar(figures)}، مأخوذة من صور النسخة الرقميّة نفسها وموضوعة في مواضعها، وهي بدقّة الأصل. وفي آخر الكتاب <a href="{APPENDIX_URL}">ملحق بمؤلّفات أخرى للمؤلّف</a> كما في المطبوع.</p>
      <h2 id="credits">الصور والخطوط</h2>
      <p>صور حرم الإمام عليّ بن موسى الرضا عليه السلام في مشهد المقدّسة مأخوذة من ويكيميديا كومنز، ومنشورة برخصة <a href="https://creativecommons.org/licenses/by-sa/4.0/deed.ar" rel="noopener">المشاع الإبداعي: نَسب المصنَّف – الترخيص بالمثل 4.0</a>، وقد غُيّر حجمها واقتُصّت لتناسب الموقع:</p>
      <ul class="credits">{credits}</ul>
      <p>الخطوط المستعملة: «أميري» و«أميري قرآن» لنصّ الكتاب والآيات، و«عارف رقعة» للعناوين الزخرفيّة، و«IBM Plex Sans Arabic» للقوائم والأزرار، وكلّها خطوط حرّة.</p>
    </article>
  </div>
</main>'''
    layout('an-al-kitab.html', 'عن الكتاب', f'عن {FULL} لمؤلّفه {AUTHOR}، ومصدر نصّه، وحقوق الصور.', body, mode='over', active='about')


def build_404():
    page = rf"""<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>الصفحة غير موجودة — {SITE}</title>
<meta name="robots" content="noindex">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'%3E%3Crect width='64' height='64' rx='12' fill='%23060b18'/%3E%3Cg fill='none' stroke='%23cfa44a' stroke-width='3'%3E%3Crect x='16' y='16' width='32' height='32'/%3E%3Crect x='16' y='16' width='32' height='32' transform='rotate(45 32 32)'/%3E%3C/g%3E%3C/svg%3E">
<meta name="theme-color" content="#060b18">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Amiri:wght@400;700&family=Aref+Ruqaa:wght@700&family=IBM+Plex+Sans+Arabic:wght@500;600&display=swap" rel="stylesheet">
<style>
*{{box-sizing:border-box;margin:0;padding:0}}
body{{min-height:100vh;display:grid;place-items:center;background:#060b18;color:#f8f1e2;font-family:'Amiri',serif;text-align:center;padding:40px 6vw}}
.brand{{font-family:'Aref Ruqaa',serif;font-weight:700;font-size:34px;color:#f3dfa6;text-decoration:none}}
h1{{font-size:clamp(90px,16vw,190px);line-height:1.3;font-weight:700;background:linear-gradient(180deg,#fff3cf 8%,#e9c873 42%,#cfa44a 62%,#a97c28 96%);-webkit-background-clip:text;background-clip:text;color:transparent}}
p{{font-size:27px;line-height:2;color:rgba(248,241,226,.82);margin-bottom:30px}}
.btns{{display:flex;gap:14px;justify-content:center;flex-wrap:wrap}}
.btns a{{font-family:'IBM Plex Sans Arabic',sans-serif;font-weight:600;font-size:17px;padding:12px 28px;border-radius:999px;text-decoration:none;border:1.5px solid rgba(243,223,166,.7);color:#f3dfa6}}
.btns a:first-child{{background:linear-gradient(180deg,#f0d993,#cfa44a 60%,#b98d36);color:#1a1305;border-color:transparent}}
.btns a:hover{{background:#f3dfa6;color:#060b18}}
</style>
</head>
<body>
<main>
  <a class="brand" data-href="index.html" href="index.html">التحفة الرضوية</a>
  <h1>٤٠٤</h1>
  <p>هذه الصفحة غير موجودة في الكتاب</p>
  <div class="btns"><a data-href="index.html" href="index.html">الصفحة الرئيسيّة</a><a data-href="fihris.html" href="fihris.html">فهرس الكتاب</a><a data-href="bahth.html" href="bahth.html">البحث في الكتاب</a></div>
</main>
<script>
(function () {{
  var path = location.pathname;
  var known = /^(.*?\/)(?:fasl-\d+|muqaddimat|mulhaq|assets|tools|data|source)\//.exec(path);
  var guess = known ? known[1] : path.slice(0, path.lastIndexOf('/') + 1);
  function apply(root) {{
    [].forEach.call(document.querySelectorAll('[data-href]'), function (a) {{ a.href = root + a.getAttribute('data-href'); }});
  }}
  apply(guess);
  if (!window.fetch) return;
  var parts = guess.split('/').filter(Boolean), roots = [];
  for (var i = parts.length; i >= 0; i--) roots.push('/' + parts.slice(0, i).join('/') + (i ? '/' : ''));
  (function next(k) {{
    if (k >= roots.length) return;
    fetch(roots[k] + 'assets/css/site.css', {{ method: 'HEAD' }}).then(function (r) {{
      if (r.ok) apply(roots[k]); else next(k + 1);
    }}, function () {{ next(k + 1); }});
  }})(0);
}})();
</script>
</body>
</html>
"""
    (ROOT / '404.html').write_text(page, encoding='utf-8')


def main():
    stats = {
        'sections': sum(len(c['sections']) for c in BOOK['chapters']),
        'notes': sum(1 for u in BOOK['front'] + [s for c in BOOK['chapters'] for s in c['sections']]
                     for n in u['notes'] if not is_editorial(n)),
    }
    (ROOT / 'assets' / 'img' / 'favicon.svg').write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" rx="12" fill="#060b18"/>'
        '<g fill="none" stroke="#cfa44a" stroke-width="3" stroke-linejoin="round"><rect x="16" y="16" width="32" height="32"/>'
        '<rect x="16" y="16" width="32" height="32" transform="rotate(45 32 32)"/></g><circle cx="32" cy="32" r="5" fill="#f3dfa6"/></svg>\n',
        encoding='utf-8')
    build_home(stats)
    build_fihris(stats)
    pages = build_reading()
    docs = build_search(pages)
    build_about(stats)
    build_404()
    (ROOT / '.nojekyll').write_text('', encoding='utf-8')
    print('pages:', len(pages) + 5, '| reading pages:', sum(1 for p in pages if p['kind'] == 'read'),
          '| search docs:', docs, '| sections:', stats['sections'], '| notes:', stats['notes'])


if __name__ == '__main__':
    main()
