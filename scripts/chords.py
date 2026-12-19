import re, unicodedata

FR = {'do': 'C', 'ré': 'D', 're': 'D', 'mi': 'E', 'fa': 'F', 'sol': 'G', 'la': 'A', 'si': 'B'}
SUF = r"(?:maj|min|m|M|dim|aug|sus|add|°|ø|\+|-|\d{1,2}|b\d{1,2}|#\d{1,2}|/\d{1,2}|\(\S{1,8}?\)|\*)*"
EN_RE = re.compile(r"^([A-G])([#b♯♭]?)(" + SUF + r")(?:/([A-G][#b]?))?$")
FR_RE = re.compile(r"^(Do|Ré|Re|RE|RÉ|DO|Mi|MI|Fa|FA|Sol|SOL|La|LA|Si|SI)([#b♯♭]?)(" + SUF + r")(?:/((?:Do|Ré|Re|Mi|Fa|Sol|La|Si)[#b]?))?$")
FILL_RE = re.compile(r"^(?:\(?[xX×]\s?\d+\)?|\d+\s?[xX×]|\(?bis\)?|\||\|\||:\|\|?|\|\|?:|-+|–|—|/+|\.+|%|N\.?C\.?|,|\(|\)|\*+|>|→|\d{1,2}|\[|\])$", re.I)
LABEL_RE = re.compile(r"^\(?\s*(intro|outro|refrain|ref|chorus|couplet|verse|pont|bridge|solo|fin|coda|pre-?refrain|pré-?refrain|interlude|riff|rythmique|rythme|accords?|chords?|instru(?:mental)?|break|final|tag|capo|tuning|accordage|strum|couplets?)\b[^:]*:?\s*\)?$", re.I)

def strip_acc(s):
    return ''.join(c for c in unicodedata.normalize('NFD', s) if unicodedata.category(c) != 'Mn')

def norm_acc(a):
    return {'♯': '#', '♭': 'b'}.get(a, a)

def fr_to_en(tok):
    m = FR_RE.match(tok)
    if not m:
        return None
    root = FR[strip_acc(m.group(1)).lower() if strip_acc(m.group(1)).lower() != 're' else 're']
    bass = ''
    if m.group(4):
        b = m.group(4)
        bm = re.match(r"(Do|Ré|Re|Mi|Fa|Sol|La|Si)([#b]?)", b)
        bass = '/' + FR[strip_acc(bm.group(1)).lower()] + bm.group(2)
    return root + norm_acc(m.group(2)) + m.group(3) + bass

def is_en(tok):
    return bool(EN_RE.match(tok))

def classify_token(tok, frl=False):
    """returns ('en', tok) / ('fr', converted) / ('fill',tok) / None"""
    t = tok.strip()
    # strip surrounding brackets/parentheses e.g. (Am) [G]
    core = t.strip('[]()|,.:;')
    if not core:
        return ('fill', t)
    if is_en(core):
        return ('en', core)
    c = fr_to_en(core)
    if c:
        return ('fr', c)
    if frl and re.match(r'^(do|ré|re|mi|fa|sol|la|si)', core):
        c = fr_to_en(core[0].upper() + core[1:])
        if c:
            return ('fr', c)
    if FILL_RE.match(t) or FILL_RE.match(core) or core.lower() in FILLW:
        return ('fill', t)
    return None

FILLW = {'fois','times','x','bis','etc','...','ad','lib','libitum','puis','then','repeat','reprise','arpège','arpeges','arpèges','arpège)','riff','sus','(riff)','ter','2x','3x','4x','et','&','fin','or','ou'}
WORDS_EN_AMBIG = {'A', 'Am', 'Bm'}  # fine

def chord_line(line, frl=False):
    """Return list of (col, chord) if the line is a chord line else None."""
    s = re.sub(r"\.{2,}", lambda m: ' ' * len(m.group(0)), line.rstrip())
    if not s.strip():
        return None
    body = s
    # optional leading label like "Intro :" / "Refrain:" / "Couplet 1 -"
    lab = re.match(r"^\s*([A-Za-zÀ-ÿ\-]+(?:\s*\d)?\s*(?:\d)?\s*[:=]|\(?(?:intro|refrain|couplet|pont|solo|outro|fin|chorus|verse|bridge)\)?\s*[:\-]?)", s, re.I)
    start = 0
    if lab and LABEL_RE.match(lab.group(0).strip()) :
        start = lab.end()
    toks = [(m.start(), m.group(0)) for m in re.finditer(r"\S+", s[start:])]
    toks = [(c + start, t) for c, t in toks]
    if not toks:
        return None
    chords = []
    nfr = 0; nwords = 0
    for col, t in toks:
        # split tokens like "Am-G-C" or "Am/G" handled by regex; split dashes between chords
        parts = re.split(r"(?<=[^\s/])-(?=[A-GDRMFSL])", t) if '-' in t and not t.startswith('-') else [t]
        off = 0
        for p in parts:
            r = classify_token(p, frl)
            if r is None:
                nwords += 1
            elif r[0] in ('en', 'fr'):
                lead = len(p) - len(p.lstrip('[(|'))
                chords.append((col + off + lead, r[1], r[0]))
                if r[0] == 'fr':
                    nfr += 1
            off += len(p) + 1
    if not chords:
        return None
    if nwords * 3 > len(chords):
        return None
    if re.search(r'(?<![A-Za-z])[xX0-9]{6}(?![0-9])|[xX0-9]-[xX0-9]-[xX0-9]-[xX0-9]', s):
        return None
    # guard: single lowercase-ish french word lines like "La" alone in lyrics -> accept only with suffix or more chords
    if len(chords) == 1 and nwords == 0 and chords[0][2] == 'fr' and toks[0][1] in ('La', 'Si', 'Mi', 'Do', 'Sol', 'Fa'):
        if len(toks) == 1:
            return chords  # ambiguous, accept
    return chords

TAB_RE = re.compile(r"^\s*[eEBGDAbgda]?\s*[|:]?[-0-9hpbrx/\\~|()^.]{6,}")
def tab_line(line):
    s = line.strip()
    if len(s) < 8:
        return False
    if re.match(r"^[eEBGDAbgda]\s*[|:]", s) and s.count('-') >= 4:
        return True
    return bool(re.match(r"^[-0-9|hpbrx/\\~()^.]{10,}$", s)) and s.count('-') >= 5

INLINE_RE = re.compile(r"\[([^\[\]\s]{1,10})\]")

def inline_to_two_lines(line):
    """'[A]Ecoutez-moi, [Bm]vous' -> (chordline, lyric) if bracketed chords present"""
    ms = list(INLINE_RE.finditer(line))
    if not ms:
        return None
    good = []
    for m in ms:
        r = classify_token(m.group(1))
        if r and r[0] in ('en', 'fr'):
            good.append((m, r[1]))
    if not good or len(good) < len(ms) * 0.6:
        return None
    lyric = ''
    chords = []
    pos = 0
    for m, ch in good:
        lyric += line[pos:m.start()]
        col = len(lyric)
        # avoid overlap
        if chords and col <= chords[-1][0] + len(chords[-1][1]):
            col = chords[-1][0] + len(chords[-1][1]) + 1
            lyric = lyric.ljust(col)
        chords.append((col, ch))
        pos = m.end()
    lyric += line[pos:]
    cl = ''
    for col, ch in chords:
        cl = cl.ljust(col) + ch + ' '
    return cl.rstrip(), lyric
