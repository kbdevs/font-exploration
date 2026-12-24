"""The rule-based fonts. Run `python rules.py` to build them all, or name the ones you want."""
import sys
from kit import *
from phish import phish

ALNUM_ = UP + LOW + DIG + '_'
MONO = 'sources/GeistMono-Regular.ttf'
TONE = dict(red=('#FFD6D3', '#B01018'), amber=('#FFE5A0', '#694200'), green=('#C9EFD1', '#0C5A2A'), blue=('#D5E5FF', '#143F8F'), grey=(None, '#8B8B8B'))
ASCII = [chr(c) for c in range(32, 127)]


class Marker(Font):
    """Adds highlighted copies of every character and rules that say when to use them."""
    def __init__(self, family, tones, mono=False):
        super().__init__(family, *([MONO] if mono else []), keep_kern=not mono)
        self.tones, self.fea, self.k = tones, '', 0
        for t in tones:
            bg, fg = TONE[t]
            for c in ASCII:
                g = self.g(c); w = self.width(g); ink = [(g, fg)] if c != ' ' else []
                self.color(f'{g}.{t}', w, ([(rect(-1, -215, w + 2, 1130), bg)] if bg else []) + ink, plain=[x[0] for x in ink])
        self.lines(1180, 300)

    def any(self, chars): return cls(dict.fromkeys(x for c in chars for x in [self.g(c)] + [f'{self.g(c)}.{t}' for t in self.tones]))

    def mark(self, seqs, tone, unless=(), left=ALNUM_, right=ALNUM_, never=()):
        """seqs: strings (any case) or lists of character sets. unless: (before, after) that cancel the mark."""
        self.k += 1; ign, rows = [], []  # rows: following letters; first: the letter that decides
        first = []
        up = lambda s: [c.lower() + c.upper() if c.isalpha() else c for c in s] if isinstance(s, str) else list(s)
        for seq in seqs:
            seq = up(seq)
            for i, chars in enumerate(seq):
                a = ' '.join(self.any(s) for s in seq[i + 1:]); base = list(dict.fromkeys(self.g(c) for c in chars)); core = f"{cls(base)}' {a}"
                (rows if i else first).append(f" sub {cls(f'{self.g(c)}.{tone}' for c in dict.fromkeys(seq[i - 1])) if i else ''} {core} by {cls([f'{g}.{tone}' for g in base])};\n")
                if i: continue  # the first letter decides, the rest follow it
                if left: ign.append(f'{self.any(left)} {core}')
                if right: ign.append(f'{core} {self.any(right)}')
                for pre, post in unless: ign.append(' '.join([self.any(s) for s in up(pre)] + [core] + [self.any(s) for s in up(post)]))
        for s in never: ign.append(f"{cls(self.g(c) for c in s[0])}' {' '.join(self.any(x) for x in s[1:])}")
        n = f'm{self.k}'; self.fea += f'lookup {n} {{\n' + ''.join(rows) + (f" ignore sub {', '.join(ign)};\n" if ign else '') + ''.join(first) + f'}} {n};\n'

    def each(self, phrases, tone, **kw):
        for p in sorted(phrases, key=len, reverse=True): self.mark([p], tone, **kw)


def chmod(F=None):
    F = F or Marker('Chmod Mono', ['green', 'amber', 'red'], True); flags = ['---', '--x', '-w-', '-wx', 'r--', 'r-x', 'rw-', 'rwx']; oct_ = '01234567'; lab = {}
    for d in oct_:  # the last digit is what everyone on the machine gets, so writable there is red
        for who, tone in (('u', 'green'), ('g', 'green'), ('o', 'red' if int(d) & 2 else 'green')):
            n = f'{F.g(d)}.{who}'; F.color(n, 760, [(rect(-1, -215, 762, 1130), TONE[tone][0]), (F.place(F.g(d), 1, 80), TONE[tone][1])] + [(F.place(F.g(x), .4, 20 + i * 240, 960), ('#F0625C' if tone == 'red' else '#3FAE70') if F.family == 'Shell Mono' else '#B01018' if tone == 'red' else '#23834A') for i, x in enumerate(flags[int(d)])]); lab[d, who] = n
    D = cls([F.g(c) for c in oct_]); S = {w: cls([lab[d, w] for d in oct_]) for w in 'ugo'}; word = 'c h m o d space'; F.fea = 'lookup perm {\n'
    for pre in (word, word + ' hyphen R space'):
        for z in ('', 'zero '): F.fea += f" ignore sub {pre} {z}{D}' {D} {D} {F.any(ALNUM_)};\n sub {pre} {z}{D}' {D} {D} by {S['u']};\n"
    F.lines(1330, 300); F.save(F.fea + f" sub {S['u']} {D}' by {S['g']};\n sub {S['g']} {D}' by {S['o']};\n}} perm;\n")


def danger(F):  # only used inside Shell Mono; uh-oh-mono is a whole font for this
    names = [[ALNUM_ + '.'] * n + list(' ') + ['wW', 'hH', 'eE', 'rR', 'eE'] for n in range(1, 21)]
    F.mark(['delete from'], 'red', unless=[([], [' '] + n) for n in names])
    F.each(['rm -rf', 'rm -fr', 'git push --force', 'git push -f', 'git reset --hard', 'git clean -fd', 'drop table', 'drop database', 'truncate table', 'mkfs', 'dd if=', 'kubectl delete',
            'terraform destroy', 'docker system prune', 'flushall'], 'red', left=ALNUM_ + '-', right='-' + LOW + UP)
    F.each(['| sh', '| bash', '| sudo bash', '| zsh'], 'red', left='', right=ALNUM_ + '-')
    F.save(F.fea)


def leftover(F=None):
    F = F or Marker('Leftover Sans', ['amber', 'red'])
    inner = [c for c in ASCII if c not in '[]{}']
    for o, c in ('[]', '{}'):  # [Name], {first_name}, {{company}}
        O, C = F.g(o), F.g(c); I = cls([F.g(x) for x in inner]); n = 'br' + O; hi = lambda s: cls([F.g(x) + '.amber' for x in s])
        F.fea += f'lookup {n} {{\n ignore sub {O}\' {cls([F.g(x) for x in DIG])}, {O}\' {F.g(" ")};\n' + ''.join(f" sub {O}' {(O + ' ') * d}{(I + ' ') * k}{C} by {O}.amber;\n" for d in (0, 1) for k in range(1, 31))
        F.fea += f" sub {hi(inner + [o])} {I}' by {hi(inner)};\n sub {hi(inner + [c])} {C}' by {C}.amber;\n}} {n};\n"
    F.each(['todo', 'tbd', 'tbc', 'fixme', 'lorem ipsum', 'xxx', 'insert name', 'insert link', 'link here', 'your name here', 'company name', 'placeholder', 'dolor sit amet'], 'amber')
    F.each(['undefined', 'nan', 'null', 'object object', 'hi ,', 'hey ,', 'dear ,', 'hello ,', 'example.com', 'localhost'], 'red')
    F.save(F.fea)


def checksum():
    F = Font('Check Digit', MONO); D = [F.g(c) for c in DIG]; Dc = cls(D); SEP = '[space hyphen]'; rows, start, goods, bads, sts = [], [], [], [], []
    tick = F.draw(line(110, 330, 250, 170, 80) + line(222, 176, 480, 560, 80)); cross = F.draw(line(130, 180, 470, 540, 80) + line(130, 540, 470, 180, 80))
    for d in D:
        for t in ('green', 'red'):
            bg, fg = TONE[t]; box = rect(-1, -215, 602, 1130)
            F.color(f'{d}.{t}', 600, [(box, bg), (d, fg)], plain=[d]); F.color(f'{d}.{t}end', 1200, [(rect(-1, -215, 1200, 1130), bg), (d, fg), (F.place(tick if t == 'green' else cross, 1, 600), fg)], plain=[d, F.place(tick if t == 'green' else cross, 1, 600)])
    for s in ('space', 'hyphen'):
        for t in ('green', 'red'): F.color(f'{s}.{t}', 600, [(rect(-1, -215, 602, 1130), TONE[t][0])] + ([(s, TONE[t][1])] if s == 'hyphen' else []), plain=[s] if s == 'hyphen' else [])
    body = {d: [] for d in D}
    for fam, n, groups in ((16, 16, (4, 4, 4, 4)), (15, 15, (4, 6, 5))):
        val = lambda pos, d: (lambda v: v - 9 if v > 9 else v)(d * 2) if (n - pos) % 2 == 0 else d  # Luhn: double every second digit from the right
        nm = lambda pos, s, d: f'{D[d]}.c{fam}_{pos}_{s}'
        table = {}
        for pos in range(n):
            for s in range(10):
                for d in range(10):
                    if pos == n - 1: t = f"{D[d]}.{'green' if s == 0 else 'red'}end"
                    else: t = F.place(D[d]); F._put(nm(pos, s, d), F.glyf[t], 600); body[D[d]].append(nm(pos, s, d)); t = nm(pos, s, d)
                    table[pos, s, d] = t
        first = [3, 4, 5, 6, 2] if fam == 16 else [3]
        solid = (Dc + ' ') * (n - 1); g = [(Dc + ' ') * k for k in groups]; g[0] = (Dc + ' ') * 3
        for tail in (solid, (SEP + ' ').join(g)):
            for d in first:
                if fam == 15 or d != 3: start.append((tail, D[d], table[0, val(0, d) % 10, d]))
        for pos in range(n - 1):
            for s in range(10):
                prev = cls([table[pos, s, d] for d in range(10)]); out = cls([table[pos + 1, (s + val(pos + 1, d)) % 10, d] for d in range(10)])
                rows += [f" sub {prev} {Dc}' by {out};\n", f" sub {prev} {SEP} {Dc}' by {out};\n"]
    ign = f" ignore sub {Dc} {Dc}', {Dc} {SEP} {Dc}';\n"
    allst = [x for d in D for x in body[d]]; allcls = cls(allst)
    fea = 'lookup luhn {\n' + ''.join(rows) + ign + ''.join(f" ignore sub {d}' {t}{Dc};\n sub {d}' {t} by {o};\n" for t, d, o in start) + '} luhn;\n'
    for t in ('green', 'red'):  # paint back over the whole number once the last digit is known
        done = cls([f'{d}.{t}' for d in D] + [f'{d}.{t}end' for d in D] + [f'space.{t}', f'hyphen.{t}'])
        fea += f'lookup back_{t} {{\n rsub {cls(allst + ["space", "hyphen"])}\' {done} by {cls([f"{d}.{t}" for d in D for _ in body[d]] + [f"space.{t}", f"hyphen.{t}"])};\n}} back_{t};\n'
    # a space before the card number is not part of it
    for t in ('green', 'red'): fea += f"lookup trim_{t} {{\n ignore sub {cls([f'{d}.{t}' for d in D])} [space.{t} hyphen.{t}]';\n sub [space.{t} hyphen.{t}]' by [space hyphen];\n}} trim_{t};\n"
    F.lines(1180, 300); F.save(fea)


def realdate(F=None):
    F = F or Marker('Real Date', ['red', 'amber']); d = DIG
    Y = [['12', d, d, d], [d, d]]; nl = [['12', d, '02468', '1235679'], ['12', d, '13579', '01345789']]
    big = [['1', '3456789'], ['23456789', d]]; over = [['3', '23456789'], ['456789', d]]; ok = [['0', '123456789'], ['123456789'], ['1', '012']]; anyn = [[d, d], [d]]
    short = [[['0', '469'], ['1', '1']], [['469'], ['1', '1']]]; s30 = sum(short, []); feb = [['0', '2'], ['2']]; zero = [['0', '0'], ['0']]
    red = []
    def sl(a, b, y=Y): red.extend(p + ['/'] + q + ['/'] + z for p in a for q in b for z in y)
    sl(big, big); sl(over, ok); sl(ok, over); sl([['3', '1']], s30); sl(s30, [['3', '1']]); sl([['3', '01']], feb); sl(feb, [['3', '01']]); sl([['2', '9']], feb, nl); sl(feb, [['2', '9']], nl); sl(zero, anyn); sl(anyn, zero)
    y4 = ['12', d, d, d, '-']
    iso = [y4 + m + ['-', d, d] for m in (['0', '0'], ['1', '3456789'], ['23456789', d])] + [y4 + [d, d, '-'] + x for x in (['0', '0'], ['3', '23456789'], ['456789', d])]
    iso += [y4 + ['0', '2', '-', '3', '01'], y4 + ['0', '469', '-', '3', '1'], y4 + ['1', '1', '-', '3', '1']] + [n + ['-', '0', '2', '-', '2', '9'] for n in nl]
    for s in red + iso: F.mark([s], 'red', left=d + '/-', right=d + '/-')
    pad = lambda n: [[c for c in str(n)]] + ([['0', str(n)]] if n < 10 else [])
    same = [p + ['/'] + q + ['/'] for n in range(1, 13) for p in pad(n) for q in pad(n)]
    fits = lambda s, q: len(s) == len(q) and all(set(x) & set(y) for x, y in zip(s, q))
    for z in Y:  # both numbers could be the month, unless they are equal
        for p in ok:
            for q in ok:
                shape = p + ['/'] + q + ['/'] + z; equal = [(s + z) for s in same if fits(s + z, shape)]
                F.mark([shape], 'amber', left=d + '/', right=d + '/', never=equal)
    F.save(F.fea)


def allergen():
    F = Marker('Allergen Sans', ['amber'])
    plant = [(x + ' ', '') for x in ('coconut', 'oat', 'rice', 'hemp', 'pea')]
    for w in ['milk', 'butter', 'cream', 'cheese', 'yogurt', 'yoghurt']: F.mark([w], 'amber', unless=plant + ([(x + ' ', '') for x in ('peanut', 'cocoa', 'shea', 'almond', 'cashew', 'nut')] if w == 'butter' else []) + ([('almond ', ''), ('soy ', ''), ('soya ', '')] if w == 'milk' else []))
    words = '''buttermilk whey casein caseinate lactose ghee egg eggs albumen albumin mayonnaise peanut peanuts groundnut almond almonds cashew cashews walnut walnuts hazelnut hazelnuts
 pecan pecans pistachio pistachios macadamia wheat barley rye gluten semolina spelt couscous malt seitan soy soya soybean soybeans tofu edamame miso tempeh sesame tahini fish anchovy anchovies cod salmon tuna shrimp
 shrimps prawn prawns crab lobster crayfish mussel mussels oyster oysters squid clam clams scallop scallops celery celeriac mustard lupin sulphite sulphites sulfite sulfites'''.split()
    F.each(words + ['milk powder', 'brazil nut', 'brazil nuts', 'pine nuts', 'sulphur dioxide'], 'amber'); F.save(F.fea)


def fineprint(F=None):
    F = F or Marker('Fine Print', ['red', 'amber'])
    F.each(['automatically renew', 'automatically renews', 'auto-renew', 'auto-renews', 'automatic renewal', 'non-refundable', 'nonrefundable', 'no refunds', 'sole discretion', 'without notice', 'without prior notice', 'binding arbitration',
            'class action', 'waive', 'waives', 'waiver', 'irrevocable', 'irrevocably', 'perpetual', 'in perpetuity', 'indemnify', 'unlimited liability', 'personal guarantee', 'non-compete', 'exclusive license', 'work for hire', 'liquidated damages', 'cancellation fee', 'early termination fee'], 'red')
    F.each(['terminate', 'termination', 'third parties', 'third party', 'as is', 'may change', 'subject to change', 'at any time', 'late fee', 'penalty', 'interest', 'exclusive', 'exclusivity', 'assign', 'confidential', 'governing law', 'minimum term', 'up to', 'reasonable efforts', 'price increase', 'share your data'], 'amber')
    F.save(F.fea)


def cron(F=None):
    F = F or Font('Cron Mono', MONO); cc = DIG + '*/,-' + UP + LOW; col = ['#2563C9', '#0F7F5C', '#A85B00', '#8A3FB5', '#C02672']; names = ['min', 'hour', 'day', 'mon', 'wday']
    if F.family == 'Shell Mono': col = ['#5B9BFF', '#2FB58C', '#D9952B', '#BD7CE8', '#E9669F']  # terminals are mostly dark
    st, hd, bad = [], [], []
    for i in range(5):
        lab = [F.place(F.g(c), .44, k * 264, 880) for k, c in enumerate(names[i])]
        st.append([F.color(f'{F.g(c)}.f{i}', 600, [(F.g(c), col[i])]) for c in cc])
        hd.append([F.color(f'{F.g(c)}.h{i}', 600, [(F.g(c), col[i])] + [(l, col[i]) for l in lab]) for c in cc])
        bad.append(([F.color(f'{F.g(c)}.b{i}', 600, [(rect(-1, -190, 602, 960), TONE['red'][0]), (F.g(c), TONE['red'][1])], plain=[F.g(c)]) for c in DIG],
                    [F.color(f'{F.g(c)}.x{i}', 600, [(rect(-1, -190, 602, 960), TONE['red'][0]), (F.g(c), TONE['red'][1])] + [(l, col[i]) for l in lab], plain=[F.g(c)]) for c in DIG]))
        F.draw([], f'gap{i}', 600)
    C, first = cls([F.g(c) for c in cc]), DIG + '*'; X = cls([F.g(c) for c in first]); fea = 'lookup fields {\n'
    at = lambda i, s: [f'{F.g(c)}.{k}{i}' for k in 'hf' for c in s]
    for i in range(5):
        fea += f" sub {cls(at(i, cc))} {C}' by {cls(st[i])};\n"
        if i < 4: fea += f" sub {cls(at(i, cc))} space' {C} by gap{i};\n sub gap{i} {C}' by {cls(hd[i + 1])};\n"
    body = cls([F.g(c) for c in ASCII if c != ' ']); field = cls([F.g(c) for c in DIG + '*/,-'])
    fea += f" ignore sub {body} {X}', {body} space {X}';\n" + ''.join(f" sub {X}' {(field + ' ') * i}space {(field + ' ') * j}space {field} by {cls([f'{F.g(c)}.h0' for c in first])};\n" for i in range(12) for j in range(1, 12)) + '} fields;\n'
    # Numbers outside a field's range: 0-59, 0-23, 1-31, 1-12, 0-7
    two = [[('6789', DIG)], [('2', '456789'), ('3456789', DIG)], [('3', '23456789'), ('456789', DIG), ('0', '0')], [('1', '3456789'), ('23456789', DIG), ('0', '0')], [('123456789', DIG)]]; one = ['', '', '0', '0', '89']
    fea += 'lookup range {\n'
    for i in range(5):
        dg = cls(at(i, DIG + '/') + [f'{F.g(c)}.{k}{i}' for k in 'bx' for c in DIG]); T = lambda s, k: cls([f'{F.g(c)}.{k}{i}' for c in s])
        for a, b in two[i]:
            for k, o in ('hx', 'fb'):
                fea += f" ignore sub {dg} {T(a, k)}' {cls(at(i, b))}, {T(a, k)}' {cls(at(i, DIG))} {cls(at(i, DIG))};\n sub {T(a, k)}' {cls(at(i, b))} by {T(a, o)};\n"
            fea += f" sub {cls([f'{F.g(c)}.{o}{i}' for o in 'bx' for c in a])} {T(b, 'f')}' by {T(b, 'b')};\n"
        if one[i]:
            for k, o in ('hx', 'fb'): fea += f" ignore sub {dg} {T(one[i], k)}', {T(one[i], k)}' {cls(at(i, DIG))};\n sub {T(one[i], k)}' by {T(one[i], o)};\n"
    F.lines(1320, 260); F.save(fea + '} range;\n')


def tail(F=None):
    F = F or Marker('Tail Mono', ['red', 'amber', 'blue', 'green', 'grey'], True)
    codes = {200: 'OK', 201: 'Created', 202: 'Accepted', 204: 'Empty', 301: 'Moved', 302: 'Found', 304: 'Cached', 307: 'Redirect', 308: 'Redirect', 400: 'Bad req', 401: 'No login', 402: 'Pay', 403: 'Denied', 404: 'Missing', 405: 'Method',
             408: 'Timeout', 409: 'Conflict', 410: 'Gone', 413: 'Too big', 415: 'Bad type', 418: 'Teapot', 422: 'Invalid', 429: 'Slow down', 499: 'Hung up', 500: 'Crashed', 501: 'Not built', 502: 'Bad gate', 503: 'Down', 504: 'Timeout'}
    F.each(['error', 'fatal', 'critical', 'panic', 'exception', 'failed', 'failure', 'oomkilled', 'segfault', 'econnrefused', 'etimedout'], 'red'); F.each(['warn', 'warning', 'deprecated', 'retrying', 'timeout'], 'amber')
    F.each(['info', 'notice'], 'blue'); F.each(['ok', 'pass', 'passed', 'success', 'ready'], 'green'); F.each(['debug', 'trace', 'verbose'], 'grey')
    tone = {2: 'green', 3: 'blue', 4: 'amber', 5: 'red'}; edge = ALNUM_ + '.:/-,$'
    units = [('', ' ' + u) for u in ('ms', 'mb', 'kb', 'gb', 'bytes', 'rows', 'items', 'users', 'files')]
    for code, label in codes.items():
        t = tone[code // 100]; a, b, c = (F.g(x) for x in str(code)); n = f'http{code}'
        F.color(n, 600, F.layers_as_colors(f'{a}.{t}') + [(F.place(F.g(ch), .36, i * 200 + 10, 960), FG) for i, ch in enumerate(label) if ch != ' '])
        F.mark([[str(code)[0], str(code)[1], str(code)[2]]], t, unless=units, left=edge, right=ALNUM_ + '.:/-%')
        F.fea += f"lookup L{code} {{ sub {a}.{t}' {b}.{t} {c}.{t} by {n}; }} L{code};\n"
    F.lines(1330, 300); F.save(F.fea)


def fifty():
    F = Marker('Fifty Mono', ['amber', 'red'], True); a = [F.g(c) for c in ASCII]; al = cls(a)
    # Fifty characters fit in a git log line; past 72, GitHub cuts the title off.
    amb, red = [g + '.amber' for g in a], [g + '.red' for g in a]
    F.save(f"lookup past50 {{\n sub {(F.any(ASCII) + ' ') * 50}{al}' by {cls(amb)};\n}} past50;\n"
           f"lookup past72 {{\n sub {(cls(amb + red) + ' ') * 22}{cls(amb)}' by {cls(red)};\n}} past72;\n")


def readback():
    F = Font('Readback Mono', MONO); say = {'0': 'zero', 'O': 'oh', 'o': 'oh', '1': 'one', 'l': 'ell', 'I': 'eye', '|': 'pipe', '5': 'five', 'S': 'ess', '2': 'two', 'Z': 'zee', '8': 'eight', 'B': 'bee', '-': 'dash', '_': 'under', '.': 'dot', ',': 'comma', "'": 'quote', '`': 'tick', ' ': 'space'}
    for c in ASCII:
        g = F.g(c); ink = F.place(g); col = '#1F66D1' if c in DIG else '#C2410C' if c in UP else FG if c in LOW else '#B0186B'
        F.color(g + '.say', 780, [(F.place(ink, 1, 90), col)] if c != ' ' else [(rect(250, 0, 280, 40), col)])
    lab = {}
    for c, w in say.items():  # labels are drawn after every letter exists in its original shape
        s = min(.36, 740 / (600 * len(w))); n = F.g(c) + '.say'; col = F.palette[F.layers[n][0][1]] if F.layers[n][0][1] != 0xFFFF else FG
        lab[n] = [(F.place(F.g(x), s, 390 - len(w) * 300 * s + i * 600 * s, 930), col) for i, x in enumerate(w)]
    for n, L in lab.items():
        old = F.layers_as_colors(n); F.color(n, 780, old + L)
    F.lines(1300, 300); F.save(f"lookup say {{ sub {cls([F.g(c) for c in ASCII])} by {cls([F.g(c) + '.say' for c in ASCII])}; }} say;\n")


def layers_as_colors(self, name): return [(g, FG if i == 0xFFFF else self.palette[i]) for g, i in self.layers[name]]
Font.layers_as_colors = layers_as_colors
ALL = dict(phish=phish, chmod=chmod, checksum=checksum, realdate=realdate, leftover=leftover, tail=tail, cron=cron, fineprint=fineprint, allergen=allergen, fifty=fifty, readback=readback)
if __name__ == '__main__':
    for name in sys.argv[1:] or ALL: ALL[name](); print('built', name, flush=True)
