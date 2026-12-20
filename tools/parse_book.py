import difflib
import json
import os
import re
import sys
from html.parser import HTMLParser

ORDINALS = ['الأوّل', 'الثاني', 'الثالث', 'الرابع', 'الخامس']
CHAPTER_SHORT = [
    'طلب الرزق وأداء الديون',
    'الشفاء من العلل والأمراض',
    'الدعاء على الأعداء والظالمين',
    'قضاء الحاجات',
    'مجرّبات متفرّقة',
]
FRONT = [
    ('tasdir', 'تصدير الكتاب', 'تصدير الكتاب', 1),
    ('ihda', 'اهداء الكتاب', 'إهداء الكتاب', 3),
    ('tanbih', 'تنبيه لقرّاء الكتاب', 'تنبيه لقرّاء الكتاب', 5),
    ('khutba', 'بسم الله الرحمن الرحيم', 'خطبة الكتاب', 6),
    ('muqaddima', 'مقدّمة في الدعاء والداعي', 'مقدّمة في الدعاء والداعي', 7),
]
TERMINAL = '.؟!:»)*﴾'
NUM_RE = re.compile(r'^(\d+)\s*ـ\s*(.+)$', re.S)
BIRD_RE = re.compile(r'^[جصسع] (?:ط|ك|م|ف|ي|لا) ـ\s*(.+)$')
NOTE_RE = re.compile(r'^\s*\((\d+)\)\s*')
MARKS = re.compile(r'[ً-ْٰـ]')


def css_rules(source):
    paras, spans = {}, {}
    for kind, name, rule in re.findall(r'(p|span)\.([ps]\d+) \{([^}]*)\}', source):
        size = re.search(r'font: ([\d.]+)px', rule)
        color = re.search(r'color: (#[0-9a-fA-F]+)', rule)
        info = {
            'size': float(size.group(1)) if size else None,
            'color': color.group(1).lower() if color else None,
            'head': 'margin: 12.0px' in rule,
            'align': (re.search(r'text-align: (\w+)', rule) or [None, None])[1],
        }
        (paras if kind == 'p' else spans)[name] = info
    return paras, spans


class Reader(HTMLParser):
    def __init__(self, paras, spans):
        super().__init__(convert_charrefs=True)
        self.pstyle, self.sstyle = paras, spans
        self.blocks = []
        self.para = None
        self.table = None
        self.stack = []
        self.bold = 0
        self.sup = 0

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == 'table':
            self.table = {'kind': 'table', 'cells': []}
        elif tag == 'td' and self.table is not None:
            self.table['cells'].append([])
        elif tag == 'p':
            st = self.pstyle.get(a.get('class'), {})
            self.para = {'kind': 'p', 'cls': a.get('class'), 'size': st.get('size') or 12.0,
                         'green': st.get('color') == '#008000', 'colored': st.get('color') is not None,
                         'head': st.get('head', False), 'align': st.get('align'), 'runs': []}
            self.stack = []
        elif tag == 'span':
            self.stack.append(a.get('class'))
        elif tag == 'b':
            self.bold += 1
        elif tag == 'sup':
            self.sup += 1
        elif tag == 'br' and self.para is not None:
            self.para['runs'].append({'t': '\n', 'g': False, 'z': 12.0, 'b': False, 'sup': False})

    def handle_endtag(self, tag):
        if tag == 'span' and self.stack:
            self.stack.pop()
        elif tag == 'b':
            self.bold = max(0, self.bold - 1)
        elif tag == 'sup':
            self.sup = max(0, self.sup - 1)
        elif tag == 'p' and self.para is not None:
            if self.table is not None and self.table['cells']:
                self.table['cells'][-1].append(self.para)
            elif self.table is None:
                self.blocks.append(self.para)
            self.para = None
        elif tag == 'table' and self.table is not None:
            self.blocks.append(self.table)
            self.table = None

    def handle_data(self, data):
        if self.para is None:
            return
        size, green = self.para['size'], self.para['green']
        for cls in self.stack:
            st = self.sstyle.get(cls)
            if not st:
                continue
            if st['size']:
                size = st['size']
            if st['color']:
                green = st['color'] == '#008000'
        text = data.replace('\n', ' ').replace(' ', ' ')
        self.para['runs'].append({'t': text, 'g': green, 'z': size, 'b': self.bold > 0, 'sup': self.sup > 0})


def text_of(block):
    if block['kind'] == 'table':
        return ' '.join(text_of(p) for cell in block['cells'] for p in cell)
    return re.sub(r'\s+', ' ', ''.join(r['t'] for r in block['runs'])).strip()


def is_sep(block):
    return block['kind'] == 'p' and text_of(block).startswith('______')


def is_blank(block):
    return block['kind'] == 'p' and not text_of(block)


def footnoteish(block):
    if block['kind'] != 'p' or block['head']:
        return False
    if block['size'] == 13.0:
        return True
    return block['size'] == 12.0 and not block['colored']


MISSING_NOTE = 'نصّ هذا الهامش غير موجود في النسخة الرقميّة التي أُخذ عنها الكتاب.'
MANUAL_REFS = [
    ('طب الأئِمة.', 'سكن الورم'),
    ('لعِقتُ الشيء', 'مِثْل لَعْقِ'),
    ('من اراد الوقوف على جملة منها', 'مِثْل لَعْقِ'),
    ('دوائر المعارف.', 'التربة الحسينيّة المقدسة'),
]
FIGURES = [
    (1, (1, 5), 'والطلسم المرقوم', 'after'),
    (2, (2, 1), 'وهذه صور الثلاث طلسمات', 'after'),
    (3, (2, 1), 'وقد جرّب مراراً كثيرة لقطع الحمّى', 'after'),
    (4, (2, 2), 'يسكنان من ساعتهما', 'after'),
    (5, (2, 2), 'لوجع الرأس هذا الطلّسم', 'inline-ref'),
    (6, (2, 5), 'في مسجد من المساجد', 'after'),
    (7, (2, 15), 'يا مستعلون يا مستعلمون', 'inline'),
    (8, (2, 29), 'اكثر من سبع وحدات', 'after'),
    (9, (2, 40), 'وهذا ما تكتبه', 'after'),
    (10, (4, 8), 'وفي وسطها خطّ، آخر، هكذا', 'inline'),
    (11, (5, 1), 'أبجد بحساب الجمل', 'note'),
    (12, (5, 2), 'كذا وجدت بخطّ السيد العلّامة الوالد', 'after'),
    (13, (5, 14), None, 'start'),
    (14, (5, 17), 'ج ط ـ الطاووس', 'before'),
    (15, (5, 17), 'ج ط ـ الطاووس', 'before'),
    (16, (5, 31), 'يكتب باسم المرأة واسم امّها', 'after'),
    (17, (5, 33), 'فاذا وضعت حلّها سريعاً', 'after'),
    (18, (5, 33), 'فالبسه فان حوائِجك', 'after'),
    (19, (5, 75), 'وهو القاهر فوق عباده', 'after'),
    (20, (5, 82), 'همر لا طا م لا مه ط', 'after'),
]
NONTEXT = ('r', 'br', 'x', 'f')
CORRECTIONS = {}


ARABIC = '\u0621-\u063a\u0641-\u065f\u0670\u0671-\u06d3'


def load_corrections(path):
    if not os.path.exists(path):
        return
    with open(path, encoding='utf-8') as f:
        items = json.load(f)
    for item in items:
        wrong = item['from']
        head = f'(?<![{ARABIC}])' if re.match(f'[{ARABIC}]', wrong[0]) else ''
        tail = f'(?![{ARABIC}])' if re.match(f'[{ARABIC}]', wrong[-1]) else ''
        CORRECTIONS[wrong] = (re.compile(head + re.escape(wrong) + tail), item['to'])


def fix_typos(t):
    for wrong, (pattern, right) in CORRECTIONS.items():
        if wrong in t:
            t = pattern.sub(right, t)
    return t


def split_multi_refs(blocks):
    for block in blocks:
        paras = [block] if block['kind'] == 'p' else [p for c in block['cells'] for p in c]
        for p in paras:
            runs = []
            for r in p['runs']:
                marks = re.findall(r'\(\d+\)', r['t']) if r['sup'] else []
                if len(marks) < 2:
                    runs.append(r)
                    continue
                for mark in marks:
                    part = dict(r)
                    part['t'] = mark
                    runs.append(part)
            p['runs'] = runs


def missing_note(run):
    para = {'kind': 'p', 'cls': 'p10', 'size': 12.0, 'green': False, 'colored': False, 'head': False, 'align': None,
            'runs': [{'t': MISSING_NOTE, 'g': False, 'z': 12.0, 'b': False, 'sup': False, 'ed': True}]}
    return {'blocks': [para], 'refs': 1, 'owner': None}


def place_manual_refs(body, notes, report):
    index = {id(b): i for i, b in enumerate(body)}
    for prefix, anchor in MANUAL_REFS:
        note = next((n for n in notes if n['refs'] == 0 and text_of(n['blocks'][0]).startswith(prefix)), None)
        if note is None or id(note.get('after')) not in index:
            report['manual_failed'].append(prefix)
            continue
        end = index[id(note['after'])]
        done = False
        for j in range(end, max(-1, end - 20), -1):
            block = body[j]
            if block['kind'] != 'p':
                continue
            for ri, r in enumerate(block['runs']):
                if r['sup'] or anchor not in r['t']:
                    continue
                cut = r['t'].index(anchor) + len(anchor)
                before, after = dict(r), dict(r)
                before['t'], after['t'] = r['t'][:cut], r['t'][cut:]
                block['runs'][ri:ri + 1] = [before] + ([after] if after['t'] else [])
                at = ri + 1
                while at < len(block['runs']) and block['runs'][at]['sup']:
                    at += 1
                block['runs'].insert(at, {'t': '(0)', 'g': False, 'z': r['z'], 'b': False, 'sup': True, 'note': note})
                note['refs'] += 1
                done = True
                break
            if done:
                break
        if not done:
            report['manual_failed'].append(prefix)


def ref_numbers(block):
    paras = [block] if block['kind'] == 'p' else [p for c in block['cells'] for p in c]
    found = []
    for p in paras:
        for r in p['runs']:
            if r['sup']:
                m = re.search(r'\((\d+)\)', r['t'])
                if m:
                    found.append((r, int(m.group(1))))
    return found


def strip_note_prefix(block):
    remaining = NOTE_RE.match(text_of(block)).group(0).strip()
    for r in block['runs']:
        if not remaining:
            break
        new = ''
        for ch in r['t']:
            if remaining and ch == remaining[0]:
                remaining = remaining[1:]
            elif remaining and ch.isspace():
                continue
            else:
                new += ch
        r['t'] = new.lstrip() if not remaining else new


def split_para(block, offset):
    first, second = dict(block), dict(block)
    first['runs'], second['runs'] = [], []
    pos = 0
    for r in block['runs']:
        end = pos + len(r['t'])
        if end <= offset:
            first['runs'].append(r)
        elif pos >= offset:
            second['runs'].append(r)
        else:
            a, b = dict(r), dict(r)
            a['t'], b['t'] = r['t'][:offset - pos], r['t'][offset - pos:]
            first['runs'].append(a)
            second['runs'].append(b)
        pos = end
    return first, second


def split_inline_notes(block, number, limit):
    parts = [block]
    while number + 1 <= limit:
        raw = ''.join(r['t'] for r in parts[-1]['runs'])
        m = re.search(r'(?<=[\s.،])\(%d\)' % (number + 1), raw[3:])
        if not m:
            break
        a, b = split_para(parts[-1], m.start() + 3)
        parts[-1:] = [a, b]
        number += 1
    return parts


def link_plain_refs(segment, number, note):
    hits = []
    for b in segment:
        paras = [b] if b['kind'] == 'p' else [p for c in b['cells'] for p in c]
        for p in paras:
            for idx, r in enumerate(p['runs']):
                if not r['sup']:
                    for m in re.finditer(r'\(%d\)' % number, r['t']):
                        hits.append((p, idx, m))
    if len(hits) != 1:
        return False
    p, idx, m = hits[0]
    r = p['runs'][idx]
    before, after, ref = dict(r), dict(r), dict(r)
    before['t'], after['t'] = r['t'][:m.start()], r['t'][m.end():]
    ref.update({'t': '(%d)' % number, 'sup': True, 'note': note})
    p['runs'][idx:idx + 1] = [before, ref, after]
    note['refs'] += 1
    return True


def ends_open(block):
    t = re.sub(r'\(\d+\)\s*$', '', text_of(block)).strip()
    return bool(t) and t[-1] not in TERMINAL


def starts_item(block):
    t = text_of(block)
    return bool(NUM_RE.match(t)) or t.startswith('•') or t.startswith('*')


def resolve_footnotes(blocks, report):
    body, notes = [], []
    pending = []
    segment = []
    last_note = None
    i = 0
    merge_candidate = None
    while i < len(blocks):
        b = blocks[i]
        if is_blank(b):
            i += 1
            continue
        if not is_sep(b):
            if merge_candidate is not None:
                prev = merge_candidate
                merge_candidate = None
                if (b['kind'] == 'p' and not b['head'] and not starts_item(b)
                        and b.get('align') != 'center' and body and body[-1] is prev):
                    prev['runs'].append({'t': ' ', 'g': False, 'z': prev['size'], 'b': False, 'sup': False})
                    prev['runs'].extend(b['runs'])
                    pending.extend(ref_numbers(b))
                    segment.append(prev)
                    report['merged'] += 1
                    i += 1
                    continue
            body.append(b)
            segment.append(b)
            pending.extend(ref_numbers(b))
            i += 1
            continue
        i += 1
        expected = max([n for _, n in pending], default=0)
        found = {}
        current = None
        while i < len(blocks):
            b = blocks[i]
            if is_sep(b):
                break
            if is_blank(b):
                i += 1
                continue
            m = NOTE_RE.match(text_of(b)) if b['kind'] == 'p' else None
            if m and int(m.group(1)) == len(found) + 1 and not b['head']:
                nxt = next((x for x in blocks[i + 1:i + 4] if not is_blank(x)), None)
                nm = NOTE_RE.match(text_of(nxt)) if nxt is not None and nxt['kind'] == 'p' else None
                number = int(m.group(1))
                parts = [b]
                if not (nm and int(nm.group(1)) == number + 1):
                    parts = split_inline_notes(b, number, max(expected, number))
                for offset, part in enumerate(parts):
                    strip_note_prefix(part)
                    current = {'blocks': [part], 'refs': 0, 'owner': None}
                    found[number + offset] = current
                    notes.append(current)
                i += 1
                continue
            if len(found) < expected and not b.get('head'):
                target = current or last_note
                if target is None:
                    break
                target['blocks'].append(b)
                if current is None:
                    report['carry'] += 1
                i += 1
                continue
            if current is None and not found and last_note is not None and expected == 0 and not b.get('head'):
                if last_note.get('carried') is not True:
                    last_note['blocks'].append(b)
                    last_note['carried'] = True
                    report['carry_only'].append(text_of(b)[:60])
                    i += 1
                    continue
                if footnoteish(b):
                    last_note['blocks'].append(b)
                    i += 1
                    continue
                break
            if current is not None and footnoteish(b):
                current['blocks'].append(b)
                i += 1
                continue
            break
        for run, n in pending:
            note = found.get(n)
            if note is None:
                report['missing'].append((n, text_of(body[-1])[:50] if body else ''))
                note = missing_note(run)
                notes.append(note)
                run['note'] = note
            else:
                run['note'] = note
                note['refs'] += 1
        for n, note in found.items():
            if note['refs'] == 0 and link_plain_refs(segment, n, note):
                report['linked'] += 1
            if note['refs'] == 0:
                note['after'] = body[-1] if body else None
                report['unreferenced'].append((n, text_of(note['blocks'][0])[:50]))
        if len(found) < expected:
            report['short'].append((expected, len(found), text_of(body[-1])[:50] if body else ''))
        if found:
            last_note = found[max(found)]
        if last_note is not None:
            last_note.pop('carried', None) if found else None
        pending = []
        segment = []
        prev_body = body[-1] if body else None
        if prev_body is not None and prev_body['kind'] == 'p' and not prev_body['head'] and ends_open(prev_body):
            merge_candidate = prev_body
    return body, notes


def clean_text(t):
    t = re.sub(r'[\uf000-\uf8ff]', '•', t)
    t = re.sub(r'[ \t]+', ' ', t)
    t = re.sub(r' +([،؛:])', r'\1', t)
    t = re.sub(r'([،؛])(?=[^\s\d)»﴾،؛.])', r'\1 ', t)
    t = fix_typos(t)
    t = re.sub(f'(?<![{ARABIC}])([صج])(\\d)', r'\1 \2', t)
    return t


def convert_runs(para, note_index):
    raw = []
    for r in para['runs']:
        if r['sup']:
            if 'note' in r and r['note'] in note_index:
                raw.append(['r', note_index[r['note']]])
            elif r.get('dead') and r['t'].strip():
                raw.append(['x', r['t'].strip()])
            continue
        if not r['t']:
            continue
        kind = 'e' if r.get('ed') else ('q' if r['g'] else ('d' if r['z'] == 15.0 else ('b' if r['b'] else '')))
        if r['t'] == '\n':
            raw.append(['br', ''])
        elif raw and raw[-1][0] == kind and kind != 'r':
            raw[-1][1] += r['t']
        else:
            raw.append([kind, r['t']])
    runs = []
    for kind, text in raw:
        if kind in NONTEXT:
            runs.append([kind, text])
            continue
        if (kind != 'q' and runs and runs[-1][0] == 'q' and re.fullmatch(r'[\s().،*\d٠-٩]*', text)
                and re.search(r'[\d٠-٩]', text)):
            runs[-1][1] += text
            continue
        if kind == 'q' and runs and runs[-1][0] == 'q':
            runs[-1][1] += text
            continue
        runs.append([kind, text])
    for idx, run in enumerate(runs):
        if run[0] != 'q':
            continue
        if idx > 0 and runs[idx - 1][0] not in NONTEXT:
            runs[idx - 1][1] = re.sub(r'[(*«]\s*$', '', runs[idx - 1][1])
        if idx + 1 < len(runs) and runs[idx + 1][0] not in NONTEXT:
            runs[idx + 1][1] = re.sub(r'^\s*[)*»]', '', runs[idx + 1][1])
        run[1] = re.sub(r'^[\s*(]+|[\s*)]+$', '', run[1])
    out = []
    for kind, text in runs:
        if kind in NONTEXT:
            out.append([kind, text])
            continue
        text = clean_text(text)
        if not text.strip():
            if out and out[-1][0] == '' and not out[-1][1].endswith(' '):
                out[-1][1] += ' '
            elif out and out[-1][0] != 'br':
                out.append(['', ' '])
            continue
        if out and out[-1][0] == kind:
            out[-1][1] += text
        else:
            out.append([kind, text])
    for idx, run in enumerate(out):
        if run[0] in NONTEXT:
            continue
        if idx > 0 and out[idx - 1][0] not in NONTEXT and re.match(r'^[،؛:.]', run[1]):
            out[idx - 1][1] = out[idx - 1][1].rstrip()
    while out and out[0][0] == 'br':
        out.pop(0)
    while out and out[-1][0] == 'br':
        out.pop()
    while out and out[0][0] == '' and not out[0][1].strip():
        out.pop(0)
    while out and out[-1][0] == '' and not out[-1][1].strip():
        out.pop()
    if out and out[0][0] not in NONTEXT:
        out[0][1] = out[0][1].lstrip()
    if out and out[-1][0] not in NONTEXT:
        out[-1][1] = out[-1][1].rstrip()
    return [r for r in out if r[0] in NONTEXT or r[1]]


def letters(text):
    return len(re.sub(r'[^ء-ي]', '', text))


def convert_para(para, note_index):
    runs = convert_runs(para, note_index)
    if not runs:
        return None
    total = sum(letters(r[1]) for r in runs if r[0] not in NONTEXT) or 1
    q = sum(letters(r[1]) for r in runs if r[0] == 'q')
    d = sum(letters(r[1]) for r in runs if r[0] == 'd')
    plain = ''.join(r[1] for r in runs if r[0] not in NONTEXT).strip()
    if para.get('display'):
        return {'t': 'display', 'r': runs}
    if para['cls'] in ('p5', 'p8'):
        return {'t': 'sign', 'r': [[('' if k == 'd' else k), v] for k, v in runs]}
    if q / total >= 0.7:
        return {'t': 'ayah', 'r': runs}
    if d / total >= 0.6:
        return {'t': 'dua', 'r': [[('' if k == 'd' else ('n' if k in ('', 'b') else k)), v] for k, v in runs]}
    if para.get('align') == 'center':
        return {'t': 'center', 'r': runs}
    block = {'t': 'p', 'r': runs}
    if re.match(r'^الرضوي\s*:?', plain):
        block['k'] = 'rizvi'
    return block


def convert_blocks(blocks, note_index):
    out = []
    for b in blocks:
        if b['kind'] == 'table':
            cells = b['cells']
            if len(cells) == 1:
                for p in cells[0]:
                    runs = convert_runs(p, note_index)
                    halves, cur = [], []
                    for run in runs:
                        if run[0] == 'br':
                            if cur:
                                halves.append(cur)
                            cur = []
                        else:
                            cur.append(run)
                    if cur:
                        halves.append(cur)
                    if not halves:
                        continue
                    if out and out[-1]['t'] == 'poem':
                        out[-1]['lines'].append(halves)
                    else:
                        out.append({'t': 'poem', 'lines': [halves]})
            else:
                paras = [p for c in cells for p in c]
                for p in paras:
                    conv = convert_para(p, note_index)
                    if conv:
                        out.append(conv)
                out.append({'t': 'fig'})
            continue
        if b.get('sub'):
            out.append({'t': 'h', 'id': b['sub'], 'r': convert_runs(b, note_index)})
            continue
        conv = convert_para(b, note_index)
        if conv:
            out.append(conv)
    return out


def finish_unit(unit):
    order, index = [], {}

    def visit(block):
        paras = [block] if block['kind'] == 'p' else [p for c in block['cells'] for p in c]
        for p in paras:
            for r in p['runs']:
                note = r.get('note')
                if note is not None and id(note) not in index:
                    index[id(note)] = len(order) + 1
                    order.append(note)

    for b in unit.get('title_blocks', []) + unit['raw']:
        visit(b)
    for note in unit.pop('orphans', []):
        if id(note) not in index:
            index[id(note)] = len(order) + 1
            order.append(note)

    class Index(dict):
        def __contains__(self, note):
            return id(note) in index

        def __getitem__(self, note):
            return index[id(note)]

    note_index = Index()
    done = 0
    while done < len(order):
        for b in order[done]['blocks']:
            visit(b)
        done += 1
    unit['blocks'] = convert_blocks(unit.pop('raw'), note_index)
    unit['notes'] = [convert_blocks(n['blocks'], note_index) for n in order]
    if 'title_blocks' in unit:
        tb = unit.pop('title_blocks')
        merged = []
        for b in tb:
            if merged:
                merged.append(['', ' '])
            merged.extend(convert_runs(b, note_index))
        unit['title_runs'] = merged
    return unit


def run_text(runs):
    return ''.join(r[1] for r in runs if r[0] not in NONTEXT)


def squash(text):
    return re.sub(r'\s+', '', text)


def place_figures(chapters, report):
    sections = {(c['n'], s['n']): s for c in chapters for s in c['sections']}
    for number, key, anchor, mode in FIGURES:
        unit = sections[key]
        blocks = unit['blocks']
        fig = {'t': 'fig', 'n': number}
        if mode == 'start':
            blocks.append(fig)
            continue
        if mode == 'note':
            note = next((n for n in unit['notes'] if any('r' in b and squash(anchor) in squash(run_text(b['r'])) for b in n)), None)
            if note is None:
                report['figures_failed'].append(number)
            else:
                note.append(fig)
            continue
        at = next((i for i, b in enumerate(blocks) if 'r' in b and squash(anchor) in squash(run_text(b['r']))), None)
        if at is None:
            report['figures_failed'].append(number)
            continue
        if mode == 'before':
            while at > 0 and blocks[at - 1]['t'] == 'fig':
                at -= 1
            blocks.insert(at, fig)
            blocks[at], blocks[at + 1] = blocks[at + 1], blocks[at]
            if blocks[at]['t'] != 'fig':
                blocks[at], blocks[at + 1] = blocks[at + 1], blocks[at]
            continue
        if mode == 'after':
            if at + 1 < len(blocks) and blocks[at + 1]['t'] == 'fig' and 'n' not in blocks[at + 1]:
                blocks[at + 1]['n'] = number
            else:
                blocks.insert(at + 1, fig)
            continue
        runs = blocks[at]['r']
        ri = next((i for i, r in enumerate(runs) if r[0] not in NONTEXT and anchor in r[1]), None)
        if ri is None:
            report['figures_failed'].append(number)
            continue
        kind, text = runs[ri]
        cut = text.index(anchor) + len(anchor)
        parts = [[kind, text[:cut]]] + ([[kind, text[cut:]]] if text[cut:].strip() else [])
        runs[ri:ri + 1] = parts
        pos = ri + 1
        if mode == 'inline-ref':
            while pos < len(runs) and runs[pos][0] == 'r':
                pos += 1
        runs.insert(pos, ['f', number])
    for unit in sections.values():
        for b in unit['blocks']:
            if b['t'] == 'fig' and 'n' not in b:
                report['figures_failed'].append('bare placeholder in %s' % unit['title'][:30])


def appendix_unit(blocks):
    start = next((i for i, b in enumerate(blocks)
                  if b['kind'] == 'p' and b['head'] and text_of(b) == 'لمؤلف هذا الكتاب'), None)
    if start is None:
        return None
    raw, subs = [], []
    for b in blocks[start + 1:]:
        if b['kind'] != 'p' or is_blank(b):
            continue
        t = text_of(b)
        if 'PAGE' in t or 'STYLEREF' in t:
            continue
        if b['head']:
            if t == 'من السنة القادة والأتباع' and raw and raw[-1].get('sub'):
                raw[-1]['runs'].append({'t': ' ', 'g': False, 'z': 12.0, 'b': False, 'sup': False})
                raw[-1]['runs'].extend(b['runs'])
                subs[-1]['title'] = plain_title(text_of(raw[-1]))
                continue
            b['sub'] = 'k%d' % (len(subs) + 1)
            subs.append({'id': b['sub'], 'title': plain_title(t)})
        raw.append(b)
    unit = {'id': 'muallafat', 'title': 'لمؤلّف هذا الكتاب', 'page': None, 'subs': subs, 'raw': raw}
    finish_unit(unit)
    return unit


def plain_title(text):
    text = re.sub(r'\s*\(\d+\)', '', text)
    text = clean_text(re.sub(r'\s+', ' ', text)).strip()
    if text.startswith('(') and text.endswith(')') and text.count('(') == 1:
        text = text[1:-1]
    return text


def norm(t):
    t = re.sub(r'\(\d+\)', '', t)
    t = MARKS.sub('', t)
    return re.sub(r'[^ء-ي]', '', t)


def toc_pages(blocks):
    entries = []
    for b in blocks:
        t = text_of(b) if b['kind'] == 'p' else ''
        if 'لمؤلف هذا الكتاب' in t and 'PAGE' not in t:
            break
        t = re.sub(r'TOC \\o "1-3" \\p " " \\u', '', t)
        m = re.search(r'PAGEREF _Toc\d+ \\h (\d+)', t)
        page = int(m.group(1)) if m else None
        t = re.sub(r'\s*PAGEREF.*', '', t)
        m2 = re.search(r'\s(\d+)\s*$', t)
        if page is None and m2:
            page, t = int(m2.group(1)), t[:m2.start()]
        if t.strip():
            entries.append((norm(t), page))
    return entries


class Pager:
    def __init__(self, entries):
        self.entries, self.pos = entries, 0

    def find(self, text):
        n = norm(text)
        best, at = 0, None
        for j in range(self.pos, min(self.pos + 12, len(self.entries))):
            tn = self.entries[j][0]
            ratio = 1.0 if (tn == n or (len(tn) > 8 and (tn in n or n in tn))) else difflib.SequenceMatcher(None, tn, n).ratio()
            if ratio > best:
                best, at = ratio, j
            if ratio == 1.0:
                break
        if at is not None and best > 0.72:
            self.pos = at + 1
            return self.entries[at][1]
        return None


def structure(body, notes, pager, report):
    front, chapters = [], []
    unit = None
    chapter = None
    section = None
    front_keys = list(FRONT)
    seen_tanbih = False
    owner_of = {}
    prev_was_title = False
    in_sub = False

    def open_unit(u):
        nonlocal unit
        unit = u
        u['raw'] = []
        u['orphans'] = []

    for b in body:
        owner_of[id(b)] = unit
        text = text_of(b) if b['kind'] == 'p' else ''
        is_head = b['kind'] == 'p' and (b['head'] or (b['cls'] == 'p16' and b['runs'] and all(r['b'] for r in b['runs'] if r['t'].strip())))
        if is_head and chapter is None and front_keys:
            key, match, title, page = front_keys[0]
            if text == match and (key != 'khutba' or seen_tanbih):
                front_keys.pop(0)
                if key == 'tanbih':
                    seen_tanbih = True
                u = {'id': key, 'title': title, 'page': page}
                front.append(u)
                open_unit(u)
                owner_of[id(b)] = u
                prev_was_title = False
                continue
        if is_head and text.startswith('الفصل ') and ':' in text:
            chapter = {'n': len(chapters) + 1, 'label': 'الفصل ' + ORDINALS[len(chapters)],
                       'short': CHAPTER_SHORT[len(chapters)], 'title': plain_title(text.split(':', 1)[1]),
                       'sections': [], 'intro': {'raw': [], 'orphans': []}}
            chapters.append(chapter)
            section = None
            in_sub = False
            unit = chapter['intro']
            owner_of[id(b)] = unit
            pager.find(text)
            prev_was_title = True
            continue
        if chapter is not None and is_head:
            mb = BIRD_RE.match(text)
            m = NUM_RE.match(text)
            forced = text == 'مجرّبات لرفع الصُداع'
            if mb and section is not None:
                sub_id = 's%d' % (len(section['subs']) + 1)
                section['subs'].append({'id': sub_id, 'title': plain_title(mb.group(1))})
                b['sub'] = sub_id
                section['raw'].append(b)
                owner_of[id(b)] = section
                prev_was_title = False
                continue
            if m or forced:
                num = int(m.group(1)) if m else len(chapter['sections']) + 1
                title_text = m.group(2) if m else text
                if num == 1 and len(chapter['sections']) > 1:
                    in_sub = True
                if in_sub:
                    sub_id = 's%d' % (len(section['subs']) + 1)
                    section['subs'].append({'id': sub_id, 'n': num, 'title': plain_title(title_text), 'page': pager.find(title_text)})
                    b['sub'] = sub_id
                    section['raw'].append(b)
                    owner_of[id(b)] = section
                    prev_was_title = False
                    continue
                section = {'n': num, 'title': plain_title(title_text), 'page': pager.find(title_text),
                           'subs': [], 'title_blocks': [b]}
                strip_number(b)
                chapter['sections'].append(section)
                open_unit(section)
                owner_of[id(b)] = section
                prev_was_title = True
                continue
            if prev_was_title:
                pager.find(text)
                if section is None:
                    chapter['title'] = plain_title(chapter['title'] + ' ' + text)
                else:
                    section['title'] = plain_title(section['title'] + ' ' + text)
                    section['title_blocks'].append(b)
                    owner_of[id(b)] = section
                continue
            if section is not None and section['subs'] and in_sub:
                section['subs'][-1]['title'] = plain_title(section['subs'][-1]['title'] + ' ' + text)
                last = section['raw'][-1]
                if last.get('sub'):
                    last['runs'].append({'t': ' ', 'g': False, 'z': 12.0, 'b': False, 'sup': False})
                    last['runs'].extend(b['runs'])
                    owner_of[id(b)] = section
                    continue
        prev_was_title = False
        if unit is None:
            report['dropped'].append(text[:50])
            continue
        if is_head and b['kind'] == 'p':
            b['display'] = True
            b['head'] = False
        unit['raw'].append(b)
        owner_of[id(b)] = unit
    for note in notes:
        if note['refs'] == 0:
            owner = owner_of.get(id(note.get('after')))
            if owner is not None:
                owner['orphans'].append(note)
    return front, chapters


def strip_number(block):
    remaining = True
    for r in block['runs']:
        if r['sup']:
            continue
        m = re.match(r'^\s*\d+\s*ـ\s*', r['t'])
        if m and remaining:
            r['t'] = r['t'][m.end():]
        if r['t'].strip():
            break


def main():
    src, out = sys.argv[1], sys.argv[2]
    with open(src, encoding='utf-8') as f:
        source = f.read()
    paras, spans = css_rules(source)
    reader = Reader(paras, spans)
    reader.feed(source[source.index('<body>'):])
    blocks = reader.blocks
    load_corrections(os.path.join(os.path.dirname(os.path.abspath(out)), 'corrections.json'))
    split_multi_refs(blocks)
    cut = next(i for i, b in enumerate(blocks) if b['kind'] == 'p' and b['head'] and text_of(b).startswith('فهرس عناوين'))
    report = {'linked': 0, 'merged': 0, 'carry': 0, 'carry_only': [], 'missing': [], 'unreferenced': [], 'short': [], 'dropped': [],
              'manual_failed': [], 'figures_failed': []}
    body, notes = resolve_footnotes(blocks[:cut], report)
    place_manual_refs(body, notes, report)
    report['unreferenced'] = [text_of(n['blocks'][0])[:50] for n in notes if n['refs'] == 0]
    pager = Pager(toc_pages(blocks[cut + 1:]))
    front, chapters = structure(body, notes, pager, report)
    for u in front:
        finish_unit(u)
    for c in chapters:
        finish_unit(c['intro'])
        for s in c['sections']:
            finish_unit(s)
    place_figures(chapters, report)
    book = {
        'title': 'التحفة الرضويّة في مجرّبات الإماميّة',
        'author': 'السيّد محمّد الرضي الرضوي',
        'pages': 368,
        'front': front,
        'chapters': chapters,
        'appendix': appendix_unit(blocks[cut + 1:]),
    }
    with open(out, 'w', encoding='utf-8') as f:
        json.dump(book, f, ensure_ascii=False, separators=(',', ':'))
    print('front:', [(u['id'], len(u['blocks']), len(u['notes'])) for u in front])
    for c in chapters:
        nums = [s['n'] for s in c['sections']]
        print(c['n'], c['title'][:60], '| sections', len(nums), '| seq', nums == list(range(1, len(nums) + 1)),
              '| intro blocks', len(c['intro']['blocks']), '| notes', sum(len(s['notes']) for s in c['sections']),
              '| no page', [s['n'] for s in c['sections'] if not s['page']])
    print('notes total', len(notes), '| plain refs linked', report['linked'], '| merged paragraphs', report['merged'], '| carried-over', report['carry'])
    print('appendix:', len(book['appendix']['blocks']) if book['appendix'] else None, '| corrections loaded', len(CORRECTIONS))
    for key in ('carry_only', 'missing', 'unreferenced', 'short', 'dropped', 'manual_failed', 'figures_failed'):
        print(key, len(report[key]))
        for item in report[key][:60]:
            print('   ', item)


if __name__ == '__main__':
    main()
