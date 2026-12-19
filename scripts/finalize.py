import json, re
import propfix
from build import *

raw0 = json.load(open(S + '/songs_raw.json'))
from overrides import O, ART, JUNK
JK = set(key(j) for j in JUNK)
raw = []
for s in raw0:
    k = key(s['title'] or '')
    if k in JK or k.startswith(('atu voudrais','u c n beau','em dm em','figure 2','what a wicked','and i wanna','cours de guitare','placer un capo')):
        if raw and raw[-1]['src'] == s['src']:
            raw[-1]['raw'] += [''] + ([s['title']] if s['title'] else []) + s['raw']
        continue
    raw.append(s)

def fix_meta(artist, title, src):
    title = re.sub(r"(\s+(menu|tab\d?|capo\s*:?\s*(\d+|[IVX]+)?|ok))+\s*$", "", title.strip(), flags=re.I)
    artist = re.sub(r"(\s+(menu|tab\d?|capo\s*\d*))+\s*$", "", artist.strip(), flags=re.I)
    ka, kt = key(artist), key(title)
    if kt in ('capo', '') and artist:
        artist, title = '', artist
        ka, kt = key(artist), key(title)
    m = re.match(r"^(.+?)\s+[-–]\s+(.+)$", title)
    if m and is_artist(m.group(1)) and not is_artist(artist):
        artist, title = m.group(1), artist or m.group(2)
        ka, kt = key(artist), key(title)
    if (is_artist(title) or kt in ALIAS) and not (is_artist(artist) or ka in ALIAS):
        artist, title = title, artist
        ka, kt = key(artist), key(title)
    for kk in (kt, key(artist + ' ' + title), key(re.sub(r'\.(docx?|txt|pdf|htm)$', '', src))):
        if kk in O:
            a2, t2 = O[kk]
            artist = a2 if a2 or not artist else artist
            title = t2 or title
            break
    if key(artist) in ART:
        artist = ART[key(artist)]
    return artist, title


ALIAS = {}
for a in EXTRA_ARTISTS:
    w = a.split()
    if len(w) >= 2:
        ALIAS.setdefault(key(w[-1]), a)
        ALIAS[key(a)] = a
ALIAS.update({key('Telephone'): 'Téléphone', key('stones'): 'The Rolling Stones', key('rolling stones'): 'The Rolling Stones',
              key('M'): '-M-', key('Mathieu chedid'): '-M-', key('M Berger'): 'Michel Berger', key('Dion'): 'Céline Dion',
              key('farmer'): 'Mylène Farmer', key('De palmas'): 'Gérard de Palmas', key('Gérald De palmas'): 'Gérard de Palmas',
              key('G. De Palmas'): 'Gérard de Palmas', key('Noir desir'): 'Noir Désir', key('Eurythmics'): 'Eurythmics',
              key('The Eurythmics'): 'Eurythmics', key('Brel'): 'Jacques Brel', key('Brassens'): 'Georges Brassens',
              key('Aznavour'): 'Charles Aznavour', key('Balavoine'): 'Daniel Balavoine', key('Dassin'): 'Joe Dassin',
              key('Cali'): 'Cali', key('CALI'): 'Cali', key('Queen'): 'Queen', key('Prince'): 'Prince', key('Christophe'): 'Christophe',
              key('Chedid'): 'Louis Chedid', key('Thiefaine'): 'Hubert-Félix Thiéfaine', key('Sheller'): 'William Sheller',
              key('Renaud'): 'Renaud', key('Claude francois'): 'Claude François', key('Dalida Delon'): 'Dalida & Alain Delon',
              key('Dalida/Delon'): 'Dalida & Alain Delon', key('Bruel'): 'Patrick Bruel', key('Patrick bruel'): 'Patrick Bruel',
              key('Clerc'): 'Julien Clerc', key('Nougaro'): 'Claude Nougaro', key('Hallyday'): 'Johnny Hallyday',
              key('Gainsbourg'): 'Serge Gainsbourg', key('Bashung'): 'Alain Bashung', key('Souchon'): 'Alain Souchon',
              key('Voulzy'): 'Laurent Voulzy', key('Aubert'): 'Jean-Louis Aubert', key('kravitz'): 'Lenny Kravitz',
              key('lavoine'): 'Marc Lavoine', key('Armanet'): 'Juliette Armanet', key('Calogero'): 'Calogero',
              key('Fugain'): 'Michel Fugain', key('Cabrel'): 'Francis Cabrel', key('Goldman'): 'Jean-Jacques Goldman',
              key('Sardou'): 'Michel Sardou', key('Lavilliers'): 'Bernard Lavilliers', key('Biolay'): 'Benjamin Biolay',
              key('Pagny'): 'Florent Pagny', key('Obispo'): 'Pascal Obispo', key('Polnareff'): 'Michel Polnareff'})

def canon_artist(a):
    a = re.sub(r"\s+(menu|tab\d?|capo.*)$", "", a.strip(), flags=re.I).strip(' -–:.,')
    if not a:
        return ''
    k = key(a)
    if k in ALIAS:
        return ALIAS[k]
    if a.isupper() or a.islower():
        a = ' '.join(w.capitalize() if len(w) > 2 or i == 0 else w for i, w in enumerate(a.lower().split()))
    return a

def nice_title(t):
    t = re.sub(r"\s+(menu|tab\d?)\s*$", "", t.strip(), flags=re.I)
    t = re.sub(r"\s*\(paroles\)", "", t, flags=re.I)
    t = t.strip(' -–:.,"«»*+')
    if t.isupper() or (sum(c.isupper() for c in t) > 0.7 * max(1, sum(c.isalpha() for c in t))):
        t = t.lower()
    if t and t[0].islower():
        t = t[0].upper() + t[1:]
    return t

out = []
for s in raw:
    body, nch = process_lines(s['raw'])
    body = propfix.fix(body)
    _ind = [len(x[1:]) - len(x[1:].lstrip(' ')) for x in body if x[0] in 'clt' and x[1:].strip()]
    if _ind and min(_ind) > 0:
        _m = min(_ind)
        body = [x[0] + x[1 + _m:] if x[0] in 'clth' and x[1:1 + _m].strip() == '' else x for x in body]
    title = s['title'] or ''
    artist = s['artist'] or ''
    capo = None
    m = re.search(r"capo\s*:?\s*(\d+|I{1,3}V?|IV|V|VI{0,3})", title + ' ' + ' '.join(x[1:] for x in body[:6]), re.I)
    if m:
        v = m.group(1)
        rom = {'I': 1, 'II': 2, 'III': 3, 'IV': 4, 'V': 5, 'VI': 6, 'VII': 7}
        capo = int(v) if v.isdigit() else rom.get(v.upper())
        if capo and capo > 12: capo = None
    artist, title = fix_meta(artist, title, s['src'])
    title = CAPO_RE.sub(' ', title)
    title = re.sub(r"\bcapo\s*[IVX]+\b", "", title, flags=re.I).strip()
    # drop leading lines repeating title / artist
    kt, ka = key(title), key(artist)
    while body and body[0][0] in 'lhb' and (body[0] == 'b' or (key(body[0][1:]) and (key(body[0][1:]) in (kt, ka, key(artist + ' ' + title), key(title + ' ' + artist)) or (kt and key(body[0][1:]).startswith(kt) and len(key(body[0][1:])) < len(kt) + 25)))):
        body.pop(0)
    if not title:
        for x in body:
            if x[0] == 'l' and x[1:].strip():
                title = x[1:].strip()[:50]; break
    nonblank = [x for x in body if x != 'b']
    if len(nonblank) < 4:
        continue
    if nch == 0 and not any(x[0] == 't' for x in body) and len(nonblank) < 8:
        continue
    out.append({'a': canon_artist(artist), 't': nice_title(title), 'src': s['src'], 'capo': capo, 'n': nch, 'b': body})

import embed
embed.build_vocab([s['b'] for s in out])
for s in out:
    s['b'] = embed.process(s['b'])
    s['n'] = sum(x.count('{') for x in s['b'])

# ---- dedupe ----
def words(b):
    return set(w for x in b if x[0] == 'l' for w in key(re.sub(r"\{[^}]*\}", " ", x[1:])).split() if len(w) > 2)

groups = {}
for s in out:
    groups.setdefault(key(s['t']), []).append(s)

final = []
for k, lst in groups.items():
    clusters = []
    for s in sorted(lst, key=lambda x: (-len(x['a']) > 0, -x['n'])):
        placed = False
        for c in clusters:
            ca = key(c[0]['a']); sa = key(s['a'])
            if not ca or not sa or ca == sa or ca in sa or sa in ca:
                c.append(s); placed = True; break
        if not placed:
            clusters.append([s])
    for c in clusters:
        c.sort(key=lambda x: -x['n'])
        kept = []
        for s in c:
            ws = words(s['b'])
            dup = False
            for kk in kept:
                wk = kk['_w']
                if ws and wk and len(ws & wk) / max(1, len(ws | wk)) > 0.75:
                    dup = True; kk['_src'].add(s['src']); break
            if not dup:
                s['_w'] = ws; s['_src'] = {s['src']}; kept.append(s)
        artist = next((x['a'] for x in c if x['a']), '')
        title = max((x['t'] for x in c), key=lambda t: (sum(ch.islower() for ch in t) > 0, len(t) < 60, -abs(len(t) - 25)))
        final.append({'a': artist, 't': title, 'v': [{'src': sorted(x['_src']), 'capo': x['capo'], 'b': x['b']} for x in kept[:4]]})

final.sort(key=lambda x: (key(x['a']) or 'zzz', key(x['t'])))
json.dump(final, open(S + '/songs.json', 'w'), ensure_ascii=False, separators=(',', ':'))
print(len(out), 'songs ->', len(final), 'unique; versions', sum(len(x['v']) for x in final))
import os; print(os.path.getsize(S + '/songs.json') // 1024, 'KB')
