import re, json, os, sys
from chords import chord_line, tab_line, inline_to_two_lines, LABEL_RE, strip_acc

import os
S = os.environ.get('CARNET_WORK', os.getcwd())

def load(path):
    t = open(path, encoding='utf-8', errors='replace').read()
    t = t.replace('\r\n', '\n').replace('\r', '\n').replace('\f', '\n\n\n').replace('\u00a0', ' ').replace('\u200b', '').replace('\ufeff', '')
    lines = [l.expandtabs(8).rstrip() for l in t.split('\n')]
    return lines

SEP_RE = re.compile(r"\s[-–—:/]\s|\s?[-–—]\s|\s[-–—]|\S_\S|\s:\s?|\s?:\s")
SECTION_RE = re.compile(r"^[\[\(]?\s*(intro|outro|refrain|ref\.?|chorus|couplet|verse|pont|bridge|solo|fin|coda|pr[ée]-?refrain|pre-?chorus|interlude|riff|rythmique|rythme|accords?|chords?|instru\w*|break|final|tag|capo|tuning|accordage|strum\w*|couplets?|\d+\s*(er|e|ème)?\s*couplet|bis|repeat|ending|r[ée]p[ée]ter|tab\w*|1|2|3|4)\b", re.I)

def is_chordish(l):
    return chord_line(l) is not None or tab_line(l) or inline_to_two_lines(l) is not None

def upper_ratio(s):
    letters = [c for c in s if c.isalpha()]
    if len(letters) < 4:
        return 0
    return sum(c.isupper() for c in letters) / len(letters)

def title_candidates(lines, strict=False):
    out = []
    n = len(lines)
    for i, l in enumerate(lines):
        s = l.strip()
        if not s or len(s) > 75 or len(s) < 3:
            continue
        if is_chordish(l) or SECTION_RE.match(s):
            continue
        if s.endswith(',') or s.endswith(';'):
            continue
        blanks_before = 0
        j = i - 1
        while j >= 0 and not lines[j].strip():
            blanks_before += 1; j -= 1
        if j >= 0 and blanks_before == 0:
            continue
        # chords soon after
        nxt = [x for x in lines[i + 1:i + 16] if x.strip()][:10]
        if not any(is_chordish(x) for x in nxt):
            continue
        score = 0
        if SEP_RE.search(s): score += 2
        if upper_ratio(s) > 0.7: score += 2
        if blanks_before >= 2 or j < 0: score += 1
        if nxt and re.match(r"^\(.*\)$|^(paroles|musique|par |de |capo|interpr|auteur|compositeur|album|by |artist|chanté)", nxt[0].strip(), re.I): score += 2
        if re.search(r"[.!?]$", s) and not re.search(r"\.\.\.$", s): score -= 1
        if len(s.split()) > 9: score -= 1
        out.append((i, s, score, blanks_before))
    return out

if __name__ == '__main__':
    f = sys.argv[1]
    lines = load(f)
    for i, s, sc, b in title_candidates(lines):
        if sc >= int(sys.argv[2]) if len(sys.argv) > 2 else 2:
            print(i, sc, b, s)
