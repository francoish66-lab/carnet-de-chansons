import re, json, os, sys, unicodedata
from collections import defaultdict
from chords import chord_line, tab_line, inline_to_two_lines, classify_token, strip_acc
from split import load, title_candidates, SECTION_RE, is_chordish

import os
S = os.environ.get('CARNET_WORK', os.getcwd())

def key(s):
    s = strip_acc(s.lower())
    s = re.sub(r"\(.*?\)", " ", s)
    s = re.sub(r"[^a-z0-9]+", " ", s)
    return ' '.join(s.split())

CAPO_RE = re.compile(r"\s*[-(,]?\s*capo\s*:?\s*(\d+)\s*\)?", re.I)
SEPS = [' - ', ' – ', ' — ', ' : ', ' :', ': ', ' -', '- ', '–', '_', ' / ']

KA = set()
KA_WORDS = set()
EXTRA_ARTISTS = ["Renaud","Francis Cabrel","Cabrel","Jacques Brel","Georges Brassens","Jean-Jacques Goldman","Goldman","Téléphone","Telephone","Noir Désir","Starmania","Johnny Hallyday","Eddy Mitchell","Jacques Dutronc","Michel Sardou","Sardou","Laurent Voulzy","Bernard Lavilliers","Lavilliers","Pink Floyd","Depeche Mode","Claude François","Gérard de Palmas","De Palmas","Thiéfaine","U2","Rita Mitsouko","Benjamin Biolay","Biolay","Jean-Louis Aubert","Aubert","Dire Straits","Lavoine","Marc Lavoine","Mylène Farmer","Farmer","Kravitz","Lenny Kravitz","Céline Dion","Dion","Armanet","Bertrand Belin","Indochine","Queen","Prince","Bob Marley","Kim Wilde","Eurythmics","Grégoire","Asaf Avidan","Max Boublil","Daho","Etienne Daho","Bashung","Alain Bashung","Souchon","Alain Souchon","Michel Berger","Berger","Kavinsky","Feu Chatterton","Le Forestier","Maxime Le Forestier","Stephan Eicher","Vivien Savage","Chedid","Louis Chedid","Matthieu Chedid","-M-","Gainsbourg","Serge Gainsbourg","Bourvil","Dalida","Phil Collins","Doors","The Doors","Vanessa Paradis","Julien Clerc","Balavoine","Aznavour","Christophe","Nougaro","Brel","Brassens","Ferrat","Jean Ferrat","Trenet","Hallyday","Mitchell","Polnareff","Bruel","Cali","Dassin","Joe Dassin","Lennon","John Lennon","Beatles","The Beatles","Rolling Stones","Eagles","Oasis","No Doubt","Simple Minds","Hendrix","Jimi Hendrix","Clapton","Eric Clapton","Seal","INXS","Bonnie Tyler","Robbie Williams","Deep Purple","Manu Chao","Jarabe de Palo","Heroes del Silencio","Héroes del Silencio","Antoine","Greco","Juliette Gréco","Diane Tell","Nancy Sinatra","Adamo","Axel Bauer","Nino Ferrer","Thiefaine","Fugain","Michel Fugain","Jonasz","Michel Jonasz","Guichard","Daniel Guichard","Distel","Sacha Distel","Gall","France Gall","Daran","Dyonisos","Dionysos","Jefferson Airplane","Quilapayun","Jeanette","Plastic Bertrand","Martinho da Vila","Carla Bruni","Bruni","Capdevielle","Lafontaine","Philippe Lafontaine","Thierry Hazard","Hazard","Birkin","Jane Birkin","Bertignac","Garou","Leloup","Jean Leloup","Spandau Ballet","Mano Negra","Coutin","Patrick Coutin","Michel Delpech","Delpech","Les Innocents","Pagny","Florent Pagny","Obispo","Pascal Obispo","Zazie","Raphael","Bénabar","Vianney","Calogero","Stromae","Zaz","Kendji","Louane","Christophe Maé","Maé","Nolwenn","Tryo","Sanseverino","Higelin","Ferré","Léo Ferré","Moustaki","Reggiani","Barbara","Piaf","Edith Piaf","Montand","Yves Montand","Sheila","Sylvie Vartan","Vartan","Gilbert Bécaud","Bécaud","Hugues Aufray","Aufray","Gérard Lenorman","Lenorman","Francis Lalanne","Lalanne","Mickey 3D","Saez","Damien Saez","Gaëtan Roussel","Louise Attaque","Les Négresses Vertes","Têtes Raides","Raphaël","Cock Robin","Cure","The Cure","Police","The Police","Sting","Bowie","David Bowie","Dylan","Bob Dylan","Neil Young","Cat Stevens","Simon","Simon & Garfunkel","Leonard Cohen","Cohen","Nirvana","Metallica","Red Hot Chili Peppers","Eric","Gilbert Montagné","Herbert Léonard","Patrick Hernandez","Jean-Patrick Capdevielle"]

CONN = {'de','du','le','la','les','the','et','and','des'}
def is_artist(x):
    k = key(x)
    if not k: return False
    if k in KA: return True
    ws = k.split()
    if len(ws) > 3 or ws[-1] in CONN: return False
    return all(w in KA_WORDS or w in CONN for w in ws) and any(w in KA_WORDS for w in ws)

def add_artist(a):
    k = key(a)
    if k and len(k) > 1:
        KA.add(k)
        for w in k.split():
            if len(w) >= 4 and w not in CONN: KA_WORDS.add(w)

for _a in EXTRA_ARTISTS: add_artist(_a)

def split_artist_title(s, known_artists=None):
    s = s.strip().strip('"').strip()
    s = re.sub(r"\s+\d{1,3}$", "", s)  # page numbers
    s = s.replace('\\_', '_')
    s = CAPO_RE.sub(' ', s).strip()
    if is_artist(s):
        return s, ''
    m = re.match(r"^(.*?)\s*\(([^()]+)\)\s*$", s)
    if m and is_artist(m.group(2)):
        return m.group(2).strip(), m.group(1).strip(' -–:')
    for sep in SEPS:
        if sep in s:
            a, t = s.split(sep, 1)
            a, t = a.strip(' .-–:"/'), t.strip(' .-–:"«»/')
            if a and t:
                if is_artist(t) and not is_artist(a):
                    a, t = t, a
                elif not is_artist(a) and not is_artist(t) and sep in ('_', ' / '):
                    pass
                return a, t
    # "Artist Title" with known artist prefix / suffix
    k = s.split()
    for n in (3, 2, 1):
        if len(k) > n and is_artist(' '.join(k[:n])):
            return ' '.join(k[:n]), ' '.join(k[n:])
        if len(k) > n and is_artist(' '.join(k[-n:])):
            return ' '.join(k[-n:]), ' '.join(k[:-n])
    return '', s.strip(' .-–:"')

# ---------------- TOC parsing ----------------

def toc_compil(lines):
    """compil style: entries 'Artist - Title 12' at top"""
    entries = []
    end = 0
    for i, l in enumerate(lines[:1500]):
        s = l.strip()
        if not s:
            continue
        if re.search(r"\S\s+\d{1,3}\s*$", s) and not chord_line(s):
            entries.append(re.sub(r"\s+\d{1,3}\s*$", "", s).strip())
            end = i
        elif len(entries) > 10 and i - end > 5:
            break
    return entries, end + 1

def toc_tabfr(lines):
    entries = []; artist = ''
    start = None
    for i, l in enumerate(lines[:800]):
        if 'TABLE DES MATIERES' in l.upper():
            start = i; break
    if start is None:
        return [], 0
    i = start + 1
    first = None
    while i < len(lines):
        s = lines[i].strip()
        if s:
            if upper(s) and len(s) < 40:
                artist = s.title() if s != 'CHANSONS DIVERSES' else ''
            else:
                t = re.sub(r"\(paroles\)", "", s).strip()
                if first is None:
                    first = key(t)
                elif key(t) == first:
                    break
                entries.append((artist, t))
        i += 1
    # body begins where first title appears again
    body = i
    # back up to the artist header before
    return entries, body

def upper(s):
    letters = [c for c in s if c.isalpha()]
    return len(letters) >= 2 and sum(c.isupper() for c in letters) / len(letters) > 0.85

def locate(lines, start, titles):
    """find each title sequentially; returns list of (lineidx, idx in titles)"""
    pos = []
    i = start
    for ti, t in enumerate(titles):
        k = key(t)
        if not k:
            continue
        found = None
        for j in range(i, min(len(lines), i + 4000)):
            lk = key(lines[j])
            if lk and (lk == k or (len(k) > 6 and lk.startswith(k) and len(lk) - len(k) < 25)):
                found = j; break
        if found is None:
            # try by title part only
            kt = key(split_artist_title(t)[1])
            for j in range(i, min(len(lines), i + 4000)):
                lk = key(lines[j])
                if kt and len(kt) > 3 and lk and (lk == kt or lk.endswith(' ' + kt) or lk.startswith(kt + ' ')) and len(lk) < len(kt) + 30:
                    found = j; break
        if found is not None:
            pos.append((found, ti))
            i = found + 1
    return pos

def toc_tabfr2(lines):
    entries = []; artist = ''
    start = None
    for i, l in enumerate(lines[:800]):
        if 'TABLE DES MATIERES' in l.upper():
            start = i; break
    if start is None:
        return [], 0
    blank = 0; i = start + 1
    while i < len(lines):
        s = lines[i].strip()
        if not s:
            blank += 1
            if blank >= 8 and entries:
                break
        else:
            blank = 0
            if upper(s) and len(s) < 40:
                artist = s.title() if 'DIVERSES' not in s and 'OPERETTE' not in s and 'OCCITANE' not in s else ''
            else:
                entries.append((artist, re.sub(r"\(paroles\)", "", s).strip()))
        i += 1
    return entries, i

# ---------------- song body normalisation ----------------

LEAD_RE = re.compile(r"^(\s*)((?:\(?[A-G][#b]?[^\s]{0,7}\)?\s+){1,3})(\S.*)$")

def mark_chords(line, chords_cols):
    """chords_cols: list of (col, chord). Return markup string with {chord} at original columns."""
    out = ''
    s = line
    # we rebuild: keep non-chord text, replace chord tokens
    toks = [(m.start(), m.end(), m.group(0)) for m in re.finditer(r"\S+", s)]
    cc = dict(chords_cols)
    res = list(s)
    # simpler: walk tokens, for each token containing chords at col positions, replace
    pieces = []
    last = 0
    for (a, b, t) in toks:
        inside = [(c, ch) for c, ch in chords_cols if a <= c < b]
        if not inside:
            continue
        pieces.append(s[last:a])
        # rebuild token: replace chord substrings in order
        tok = t
        rebuilt = ''
        p = a
        for c, ch in inside:
            # find original chord text length at c
            m = re.match(r"[A-Za-zÀ-ÿ#b♯♭0-9+°ø()/*-]+", s[c:b])
            orig = m.group(0) if m else ch
            # trim trailing punctuation or dash-joined part
            m2 = re.match(r"(Do|Ré|Re|RE|RÉ|DO|Mi|MI|Fa|FA|Sol|SOL|La|LA|Si|SI|[A-G])[#b♯♭]?[^-\s\]\),|:]*", s[c:b])
            orig = m2.group(0) if m2 else orig
            orig = orig.rstrip('|:,')
            if orig.endswith(')') and '(' not in orig:
                orig = orig[:-1]
            rebuilt += s[p:c].replace('{', '(').replace('}', ')') + '{' + ch + '}'
            p = c + len(orig)
        rebuilt += s[p:b].replace('{', '(').replace('}', ')')
        pieces.append(rebuilt)
        last = b
    pieces.append(s[last:])
    return ''.join(pieces)

AMB = {'A','E','Si','SI','La','LA','Do','DO','Mi','MI','Fa','FA','Sol','SOL','Re','RE','Ré','RÉ'}

def lead_split(l, minrest=2):
    ms = list(re.finditer(r"\S+", l))
    k = 0
    if ms:
        t0 = ms[0].group(0)
        if t0.strip('[](),.:;') in AMB:
            if t0 != t0.strip('[](),.:;') and not (t0.startswith('[') or t0.startswith('(')):
                return None
            gap = l[ms[0].end():ms[1].start()] if len(ms) > 1 else '  '
            nxt = classify_token(ms[1].group(0)) if len(ms) > 1 else None
            if len(gap) < 2 and not (nxt and nxt[0] in ('en', 'fr')):
                return None
    for m in ms[:3]:
        c = classify_token(m.group(0))
        if c and c[0] in ('en', 'fr'):
            k += 1
        else:
            break
    if k == 0 or len(ms) - k < minrest:
        return None
    cut = ms[k].start()
    return l[:cut], l[cut:]

def process_lines(raw):
    # trim
    while raw and not raw[0].strip(): raw = raw[1:]
    while raw and not raw[-1].strip(): raw = raw[:-1]
    # leading-chord style detection
    frl = sum(1 for l in raw if not chord_line(l) and chord_line(l, True) and any(t not in ('la','La') for t in l.split())) >= 3
    lead_count = sum(1 for l in raw if not chord_line(l) and lead_split(l))
    lead_mode = lead_count >= 4
    out = []
    blank = 0
    nchord = 0
    for l in raw:
        if not l.strip():
            blank += 1
            if blank <= 1:
                out.append('b')
            continue
        blank = 0
        l = l.replace('{', '(').replace('}', ')')
        if tab_line(l):
            out.append('t' + l); continue
        cl = chord_line(l, frl)
        if cl:
            out.append('c' + mark_chords(l, [(c, ch) for c, ch, _ in cl])); nchord += len(cl); continue
        il = inline_to_two_lines(l)
        if il:
            cl2 = chord_line(il[0])
            out.append('c' + mark_chords(il[0], [(c, ch) for c, ch, _ in cl2]) if cl2 else 'l' + il[0])
            if il[1].strip():
                out.append('l' + il[1])
            nchord += len(cl2 or [])
            continue
        # trailing chords: lyrics  <gap>  chords
        m = re.match(r"^(.*?\S)(\s{3,}|\t+)(\S.*)$", l)
        if m:
            tail = m.group(3)
            tcl = chord_line(tail)
            if tcl and len(m.group(1).split()) >= 1 and not chord_line(m.group(1)):
                off = len(m.group(1)) + len(m.group(2))
                out.append('l' + m.group(1) + m.group(2) + mark_chords(tail, [(c, ch) for c, ch, _ in tcl]))
                nchord += len(tcl)
                continue
        if lead_mode:
            r = lead_split(l, 1)
            if r:
                pre, rest = r
                cl3 = chord_line(pre)
                if cl3:
                    out.append('l' + mark_chords(pre, [(c, ch) for c, ch, _ in cl3]) + rest)
                    nchord += len(cl3)
                    continue
        s = l.strip()
        if len(s) < 40 and SECTION_RE.match(s) and (s.endswith(':') or s.startswith('[') or s.startswith('(') or len(s.split()) <= 3):
            out.append('h' + l.rstrip()); continue
        out.append('l' + l)
    while out and out[-1] == 'b': out.pop()
    while out and out[0] == 'b': out.pop(0)
    return out, nchord

# ---------------- documents ----------------
DOC_ARTIST = {
 'renaud': 'Renaud', 'cabrel': 'Francis Cabrel', 'brel': 'Jacques Brel', 'brassens': 'Georges Brassens',
 'goldman': 'Jean-Jacques Goldman', 'telephone': 'Téléphone', 'noir desir': 'Noir Désir', 'starmania': 'Starmania',
 'hallyday': 'Johnny Hallyday', 'eddy mitchell': 'Eddy Mitchell', 'dutronc': 'Jacques Dutronc', 'sardou': 'Michel Sardou',
 'voulzy': 'Laurent Voulzy', 'lavilliers': 'Bernard Lavilliers', 'heroes del silencio': 'Héroes del Silencio',
 'pink floyd': 'Pink Floyd', 'depeche mode': 'Depeche Mode', 'claude  francois': 'Claude François', 'de palmas': 'Gérard de Palmas',
 'thiefaine': 'Hubert-Félix Thiéfaine', 'u2': 'U2', 'rita mitsouko': 'Les Rita Mitsouko', 'biolay': 'Benjamin Biolay',
 'aubert jl': 'Jean-Louis Aubert', 'sultans': 'Dire Straits',
}
MULTI_HINT = ['all', 'compil', 'tab en cours', 'tab.doc', 'tabfran', 'jim.doc', 'nouveau document', 'tab enfants']

def doc_artist(title):
    t = title.lower()
    if t.strip() == 'm.doc':
        return '-M-'
    for k, v in DOC_ARTIST.items():
        if t.startswith(k) or (' ' + k) in t or t.replace('.docx', '').replace('.doc', '').replace('.txt', '').strip() == k:
            return v
    return ''

def clean_title(t):
    t = re.sub(r"\.(docx?|txt|pdf|htm|html|PDF)$", "", t)
    t = re.sub(r"\[\d\]|\(\d\)", "", t)
    t = re.sub(r",guitare,\d+", "", t)
    t = re.sub(r"_?(tab|Tab|TAB|gtr\d)$", "", t).strip(' _-')
    t = re.sub(r"\s+tab$", "", t).strip()
    t = re.sub(r"Chords by", "-", t)
    return t.strip()

def segments_from_positions(lines, poss, meta, default_artist=''):
    """poss: sorted list of (lineidx, (artist,title))"""
    segs = []
    for k, (li, (a, t)) in enumerate(poss):
        end = poss[k + 1][0] if k + 1 < len(poss) else len(lines)
        body = lines[li + 1:end]
        segs.append({'artist': a or default_artist, 'title': t, 'raw': body, 'src': meta})
    return segs

def heuristic_split(lines, meta, default_artist, known):
    cands = title_candidates(lines)
    acc = []
    last = -10
    for i, s, sc, b in cands:
        k = key(s); kt = key(split_artist_title(s)[1])
        if re.match(r"^(paroles|musique|par |auteur|compositeur|interpr|album|capo|accordage|tuning|\(|www|http|chanté)", s, re.I):
            continue
        boost = 2 if (k in known or kt in known) else 0
        if bad_title(s): continue
        if sc + boost >= 2 and i - last > 3:
            acc.append((i, s)); last = i
    return acc

RULE_RE = re.compile(r"^\s*[_=*~-]{6,}\s*$")
STAR_RE = re.compile(r"^\s*\*{3,}\s*(.+?)\s*\*{3,}\s*$")
META_RE = re.compile(r"^(paroles|musique|par |auteur|compositeur|interpr|album|capo|accordage|tuning|\(|www|http|chanté|see more|intro|accords?\b|chords?\b|tab\b)", re.I)

def bad_title(s):
    if re.search(r"[xX0-9]{6}|\d{3,}|https?:|www\.", s): return True
    toks = s.split()
    nc = sum(1 for t in toks if classify_token(t) and classify_token(t)[0] in ('en','fr'))
    if toks and nc / len(toks) >= 0.4 and len(toks) > 1: return True
    if META_RE.match(s): return True
    if len(re.sub(r"[^A-Za-zÀ-ÿ]", "", s)) < 2: return True
    return False

def split_doc(L, da, known):
    stars = [(i, STAR_RE.match(l).group(1)) for i, l in enumerate(L) if STAR_RE.match(l)]
    if len(stars) >= 3:
        return stars
    rules = [i for i, l in enumerate(L) if RULE_RE.match(l)]
    if len(rules) >= 3:
        out = []
        for r in [-1] + rules:
            for j in range(r + 1, min(len(L), r + 8)):
                s = L[j].strip()
                if not s: continue
                if RULE_RE.match(L[j]): break
                if not bad_title(s) and not chord_line(s):
                    out.append((j, s)); break
                if chord_line(s) or tab_line(s):
                    break
        if len(out) >= max(3, len(rules) * 0.5):
            return out
    return heuristic_split(L, '', da, known)

def main():
    m = json.load(open(S + '/map.json'))
    songs = []
    known = set()
    # 1. compil files with TOC
    for path, name in [(S + '/txt/compil.txt', 'compil.docx'), (S + '/txt/compil_ambiance_gdoc.txt', 'compil ambiance')]:
        L = load(path)
        e, end = toc_compil(L)
        pos = locate(L, end, e)
        poss = [(li, split_artist_title(e[ti])) for li, ti in pos]
        for x in e:
            if ' - ' in x or ' – ' in x or ' : ' in x: add_artist(re.split(r' [-–:] ', x)[0])
        for a, t in [split_artist_title(x) for x in e]:
            known.add(key(t)); known.add(key(a + ' ' + t))
        songs += segments_from_positions(L, poss, name)
    # TabFrancais
    fid = '15tSVSM4EsU8miSvJB8HAzjXPcIRv7iyF'
    L = load(S + '/conv/' + fid + '.txt')
    e, end = toc_tabfr2(L)
    for a, t in e:
        known.add(key(t)); add_artist(a)
    pos = locate(L, end, [t for a, t in e])
    poss = [(li, (e[ti][0], e[ti][1])) for li, ti in pos]
    # strip artist header line at end of previous segment
    segs = segments_from_positions(L, poss, m[fid]['title'])
    for sg in segs:
        r = sg['raw']
        while r and (not r[-1].strip() or (upper(r[-1].strip()) and len(r[-1].strip()) < 40 and not chord_line(r[-1]))):
            r.pop()
    songs += segs
    # 2. all other files
    for fid, v in m.items():
        if fid == '15tSVSM4EsU8miSvJB8HAzjXPcIRv7iyF':
            continue
        title = v['title']
        L = load(S + '/conv/' + fid + '.txt')
        da = doc_artist(title)
        acc = split_doc(L, da, known)
        multi = any(h in title.lower() for h in MULTI_HINT) or (da and not re.search(r"[-_–]", title) and not title.lower().endswith('.htm') and not title.lower().endswith('.pdf'))
        if multi and len(acc) >= 2:
            pre = L[:acc[0][0]]
            poss = []
            for i, s in acc:
                a, t = split_artist_title(s, known)
                poss.append((i, (a, t)))
            if sum(1 for x in pre if chord_line(x)) >= 3:
                a, t = split_artist_title(clean_title(title))
                songs.append({'artist': a or da, 'title': t, 'raw': pre, 'src': title})
            songs += segments_from_positions(L, poss, title, da)
        else:
            a, t = split_artist_title(clean_title(title), known)
            # first line repeating title -> drop
            songs.append({'artist': a or da, 'title': t, 'raw': L, 'src': title, 'single': True})
    return songs, known

if __name__ == '__main__':
    songs, known = main()
    json.dump(songs, open(S + '/songs_raw.json', 'w'), ensure_ascii=False)
    print(len(songs))
    from collections import Counter
    c = Counter(s['src'] for s in songs)
    for k, n in c.most_common(): print(n, k)
