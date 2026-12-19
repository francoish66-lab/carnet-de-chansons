"""Accords glissés dans les paroles ('par Am ti') et accords en ligne -> ligne d'accords au-dessus."""
import re, json, collections
from chords import EN_RE, FR_RE, fr_to_en

LET = "A-Za-zÀ-ÿœŒ"
CH = re.compile(r"\{([^}]*)\}")
VOCAB = collections.Counter()

def plain(x):
    return CH.sub(' ', x)

def build_vocab(segments):
    for body in segments:
        if strong_lines(body) >= 2:
            continue
        for l in body:
            if l[0] == 'l' and '{' not in l:
                for w in re.findall(r"[%s]+(?![%s'’])" % (LET, LET), plain(l[1:])):
                    VOCAB[w.lower()] += 1

def isword(w):
    return VOCAB.get(w.lower(), 0) >= 3

def tok_chord(t, loose):
    """chord name for a bare token, or None"""
    if EN_RE.match(t):
        if t in ('A', 'E') and not loose:
            return None
        return t.replace('♯', '#').replace('♭', 'b')
    m = FR_RE.match(t)
    if m and (m.group(2) or m.group(3)) and not isword(t):
        return fr_to_en(t)
    return None

TOK = re.compile(r"\{[^}]*\}|\S+|\s+")

def strong_lines(body):
    n = 0
    for l in body:
        if l[0] != 'l':
            continue
        toks = [t for t in TOK.findall(l[1:]) if not t.isspace()]
        for i, t in enumerate(toks):
            if i > 0 and not t.startswith('{') and t not in ('A', 'E', 'I') and tok_chord(t, False):
                n += 1
                break
    return n

def should_join(left, right):
    lw = re.search(r"[%s]+$" % LET, left)
    rw = re.match(r"[%s]+" % LET, right)
    if not lw or not rw:
        return False
    lw, rw = lw.group(0), rw.group(0)
    return VOCAB.get((lw + rw).lower(), 0) >= 1 or not isword(rw)

def convert(line, embed):
    toks = TOK.findall(line)
    items = []  # ('c', name, sb, sa) / ('t', text)
    for i, t in enumerate(toks):
        if t.startswith('{'):
            items.append(['c', t[1:-1]])
        elif t.isspace():
            items.append(['s', t])
        else:
            nm = None
            if embed:
                first = all(x[0] == 's' or x[0] == 'c' for x in items)
                nm = tok_chord(t, True)
                if nm and t in ('A', 'E') and first:
                    nxt = toks[i + 1] if i + 1 < len(toks) else '  '
                    if len(nxt) < 2 and not (i + 2 < len(toks) and (toks[i + 2].startswith('{') or tok_chord(toks[i + 2], True))):
                        nm = None
            items.append(['c', nm] if nm else ['t', t])
    if not any(x[0] == 'c' for x in items):
        return None
    texts = [x for x in items if x[0] == 't']
    if not texts:
        return None
    # chords only after the last lyric word: keep the line as is (accords en fin de ligne)
    last_t = max(i for i, x in enumerate(items) if x[0] == 't')
    if all(i > last_t for i, x in enumerate(items) if x[0] == 'c'):
        return None
    words = sum(len(re.findall(r"[%s]{2,}" % LET, x[1])) for x in texts)
    if words < (1 if embed else 2):
        return None
    L = ''
    pend = False
    chords = []
    i = 0
    n = len(items)
    while i < n:
        kind, v = items[i]
        if kind == 'c':
            sb = items[i - 1][1] if i > 0 and items[i - 1][0] == 's' else ''
            j = i + 1
            group = [v]
            while j < n and (items[j][0] == 'c' or (items[j][0] == 's' and j + 1 < n and items[j + 1][0] == 'c')):
                if items[j][0] == 'c':
                    group.append(items[j][1])
                j += 1
            sa = items[j][1] if j < n and items[j][0] == 's' else ''
            nt = items[j + 1][1] if j < n and items[j][0] == 's' and j + 1 < n else (items[j][1] if j < n and items[j][0] == 't' else '')
            join = bool(L) and bool(nt) and sb == ' ' and sa == ' ' and len(group) == 1 and should_join(L, nt)
            if join:
                pend = False
            elif L:
                pend = True
            for g in group:
                chords.append((len(L) + (1 if pend else 0), g))
            i = j + 1 if (j < n and items[j][0] == 's') else j
            continue
        if kind == 's':
            if L:
                pend = True
        else:
            if pend:
                L += ' '
                pend = False
            L += v
        i += 1
    L = L.rstrip()
    C = ''
    for col, g in chords:
        if C:
            col = max(col, len(C) + 1)
        C = C.ljust(col) + '{' + g + '}'
    return C, L

def fix_cline(x):
    x = re.sub(r"\.{2,}", lambda m: ' ' * len(m.group(0)), x)
    x = re.sub(r"\}\{", "} {", x)
    def rep(m):
        t = m.group(0)
        c = tok_chord(t, True)
        return '{' + c + '}' if c and len(c) == len(t) else t
    parts = re.split(r"(\{[^}]*\})", x)
    return ''.join(p if p.startswith('{') else re.sub(r"(?<![^\s(\[|/-])[A-G][#b]?[^\s{}()\[\]|,/-]*(?:/[A-G][#b]?)?(?![^\s)\]|,-])", rep, p) for p in parts)

BASSP = re.compile(r"\{([A-G][#b]?[^{}/()]*)\(B([A-G][#b]?)\)\}")

def _clean(x):
    x = BASSP.sub(r"{\1/\2}", x)
    return re.sub(r"\{([^}]*--[^}]*)\}", r"\1", x)

def process(body):
    out = []
    for l in _process(body):
        if l == 'b':
            out.append(l); continue
        x = _clean(l[1:])
        if l[0] == 'c' and '{' not in x and re.search(r"-{4,}", x):
            out.append('t' + x); continue
        out.append(l[0] + x)
    return out

def _process(body):
    embed = strong_lines(body) >= 2
    out = []
    for l in body:
        if l[0] == 'c':
            r = mark_loose(fix_cline(l[1:]))
            out.append('c' + (r[1] if r else fix_cline(l[1:])))
            continue
        if l[0] == 'l' and ('{' in l or embed):
            r = convert(l[1:], embed)
            if r:
                if out and out[-1][0] == 'c' and not out[-1][1:].strip('{}ABCDEFGmb#0123456789 /sujadi'):
                    pass
                out.append('c' + r[0])
                out.append('l' + r[1])
                continue
        if l[0] == 'l':
            r = mark_loose(l[1:])
            if r:
                out.append(r[0] + r[1])
                continue
        out.append(l)
    return out

LOOSE = re.compile(r"^([A-G])([#b♯♭]?)((?:maj|min|dim|aug|sus|add|m|M|°|º|ø|\+|-(?!-)|[#b]\d{1,2}|\d{1,2}[#b](?![A-Za-z])|\d|\([^)\s]{1,10}\)|\*|/sus\d|/\d{1,2})*)(/[A-G][#b♯♭]?)?$")
SUFW = re.compile(r"^\(?(?:add|sus|maj|min|dim|aug|M|m)?\d{0,2}\)?$")
from chords import FILL_RE, FILLW, LABEL_RE

def core_of(t):
    pre = re.match(r"^[\[|,.:;=*(]*", t).group(0)
    rest = t[len(pre):]
    suf = re.search(r"[\]|,.:;=*)]*$", rest).group(0)
    core = rest[:len(rest) - len(suf)] if suf else rest
    # rebalance parentheses: keep "(...)" belonging to the chord
    while suf.startswith(')') and core.count('(') > core.count(')'):
        core += ')'; suf = suf[1:]
    if pre.endswith('(') and core.count(')') > core.count('('):
        pre = pre[:-1]; core = '(' + core
    return pre, core, suf

def loose_chord(core):
    if '--' in core or re.search(r"\([xX\d]{4,}", core):
        return None
    m = LOOSE.match(core)
    if not m:
        c = tok_chord(core, True) if core and core[0].isupper() and len(core) > 2 else None
        return c
    return core.replace('♯', '#').replace('♭', 'b')

def mark_loose(x):
    """returns (kind, line) with chords marked, or None if nothing to change"""
    parts = re.split(r"(\{[^}]*\})", x)
    toks = []
    for p in parts:
        if p.startswith('{'):
            toks.append(('C', p))
        else:
            for m in re.finditer(r"\S+|\s+", p):
                toks.append(('S' if m.group(0).isspace() else 'T', m.group(0)))
    words = [t for k, t in toks if k == 'T']
    nC = sum(1 for k, _ in toks if k == 'C')
    info = []
    nchord = nC; nfill = 0
    for k, t in toks:
        if k != 'T':
            continue
        pre, core, suf = core_of(t)
        c = loose_chord(core) if core else None
        if c:
            nchord += 1
        elif not core or re.match(r"^\(?[\dxX]{4,6}\)?$", core) or FILL_RE.match(t) or FILL_RE.match(core) or core.lower() in FILLW or SUFW.match(core) and core:
            nfill += 1
    total = nC + len(words)
    if not words or nchord == 0:
        return None
    s = x.strip()
    label = re.match(r"^[^:]{1,40}:\s", s) is not None
    chordline = (nchord + nfill) >= 0.6 * total
    out = ''
    changed = False
    for i, (k, t) in enumerate(toks):
        if k != 'T':
            out += t; continue
        pre, core, suf = core_of(t)
        c = loose_chord(core) if core else None
        if c and not chordline:
            single = len(core) == 1
            gl = toks[i - 1][1] if i > 1 and toks[i - 1][0] == 'S' else ''
            gr = toks[i + 1][1] if i + 1 < len(toks) and toks[i + 1][0] == 'S' else ''
            wide = len(gl) >= 2 or len(gr) >= 2 or (i == 0 and len(gr) >= 2) or (i + 1 >= len(toks) and len(gl) >= 2) or re.search(r":\s*$", ''.join(x for _, x in toks[:i]))
            if core in ('A', 'E', 'I') and not (wide and (len(gl) >= 2 or len(gr) >= 2)):
                c = None
            elif single and nchord < 2 and not wide:
                c = None
        if c:
            out += pre + '{' + c + '}' + suf; changed = True
        else:
            out += t
    if not changed and not (chordline and nC):
        return None
    return ('c' if chordline else 'l'), out
