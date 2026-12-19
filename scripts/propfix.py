import re
W = {' ': .278, 'f': .278, 'i': .222, 'j': .222, 'l': .222, 'm': .833, 'r': .333, 't': .278, 'w': .722, 'c': .5, 'k': .5, 's': .5, 'v': .5, 'x': .5, 'y': .5, 'z': .5,
     'I': .278, 'M': .833, 'W': .944, 'J': .5, "'": .191, '’': .222, ',': .278, '.': .278, '-': .333, ':': .278, ';': .278, '!': .278, '(': .333, ')': .333, '#': .556, '/': .278}
def w(ch):
    if ch in W: return W[ch]
    if ch.isupper(): return .667
    return .556
TOK = re.compile(r"\{[^}]*\}|[^{]")
def chord_xs(line):
    """return list of (x, token) for chord line markup; token may be {X} or other non-space"""
    x = 0.0; out = []
    i = 0
    for m in TOK.finditer(line):
        t = m.group(0)
        if t.startswith('{'):
            out.append((x, t)); x += sum(w(c) for c in t[1:-1])
        else:
            if t != ' ':
                out.append((x, t))
            x += w(t)
    return out
def x_to_col(lyric, x):
    acc = 0.0
    for i, ch in enumerate(lyric):
        if acc + w(ch) / 2 >= x:
            return i
        acc += w(ch)
    return len(lyric) + int(round((x - acc) / .556))
def plain_len(s):
    return len(re.sub(r"\{([^}]*)\}", r"\1", s))
def needs_fix(body):
    pairs = [(body[i][1:], body[i + 1][1:]) for i in range(len(body) - 1) if body[i][0] == 'c' and body[i + 1][0] == 'l']
    if len(pairs) < 3: return False
    over = sum(1 for c, l in pairs if plain_len(c.rstrip()) > len(l.rstrip()) + 3)
    return over >= max(2, len(pairs) * 0.2)
def fix(body):
    if not needs_fix(body): return body
    out = list(body)
    for i in range(len(body) - 1):
        if body[i][0] == 'c' and body[i + 1][0] == 'l':
            lyr = body[i + 1][1:]
            toks = chord_xs(body[i][1:])
            line = ''
            for x, t in toks:
                col = x_to_col(lyr, x)
                L = len(lyr.rstrip())
                if col > L - 1: col = max(0, L - 2)
                if line and col <= len(line):
                    col = len(line) + (1 if not line.endswith(' ') else 0)
                line = line.ljust(col) + t
            out[i] = 'c' + line
    return out
