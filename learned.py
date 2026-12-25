"""Fonts with a trained model inside.

Model: logistic regression over 1-, 2- and 3-letter chunks, trained on labelled data. Each letter's
learned weight depends on it and the two before it, rounded to a few levels. The font looks the level
up, keeps a running total in hidden copies of each letter, and colours the text if the total is high.
"""
import hashlib, random, re, sys, zipfile
import numpy as np
import pyarrow.parquet as pq
import uharfbuzz as hb
from scipy.sparse import csr_matrix
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from kit import *
from rules import TONE

R = random.Random(0); DATA = 'data'  # see README: fetch_data.sh fills this
half = lambda x, n=10: int(hashlib.md5(x.encode()).hexdigest(), 16) % n


def domains():
    ok = re.compile(r'^(?=.{4,40}$)[a-z0-9-]+(\.[a-z0-9-]+)+$'); reg = lambda x: '.'.join(x.split('.')[-2:])
    top = [l.split(',')[1] for l in zipfile.ZipFile(f'{DATA}/tranco/top.zip').read('top-1m.csv').decode().split()][:300000]
    top = [x for x in top if ok.match(x)]; known = set(top)
    bad = list({re.sub(r'^www\.', '', x.strip().lower()) for x in open(f'{DATA}/phish/active.txt', errors='replace')}); bad = sorted(x for x in bad if ok.match(x) and x not in known); R.shuffle(bad)
    seen, keep = {}, []
    for x in bad:  # at most 20 per host, so one provider cannot dominate
        seen[reg(x)] = seen.get(reg(x), 0) + 1
        if seen[reg(x)] <= 20: keep.append(x)
    good = R.sample(top, 110000); subs = 'www mail app docs blog support api m shop en accounts login help news store dev my secure cdn portal status careers'.split()
    good = [f'{R.choice(subs)}.{x}' if R.random() < .3 else x for x in good]  # popular lists hold bare names, so add ordinary subdomains
    rows = [(x, 1) for x in keep[:110000]] + [(x, 0) for x in good]; R.shuffle(rows)
    return [[r for r in rows if half(reg(r[0])) in s] for s in (range(2, 10), [1], [0])]


def clauses():
    def fix(s):
        s = re.sub(r"``|''", '"', s.strip()); s = re.sub(r' ([,.;:!?)\]])', r'\1', s); s = re.sub(r'([(\[]) ', r'\1', s); s = re.sub(r" (n't|'s|'re|'ll|'ve)", r'\1', s); return s
    def load(n):
        t = pq.read_table(f'{DATA}/tos/{n}.parquet'); return [(fix(x), int(len(y) > 0)) for x, y in zip(t['text'].to_pylist(), t['labels'].to_pylist()) if len(x) > 15]
    return load('train'), load('validation'), load('test')


class Model:
    def __init__(self, kind, load, levels, states, C, fpr):
        self.kind, self.K, self.S = kind, levels, states
        self.chars = LOW + '0-.' if kind == 'domain' else LOW + '0 .,\'"-()/:;?!&$%*'
        self.V = len(self.chars); self.ix = {c: i for i, c in enumerate(self.chars)}; V = self.V
        tr, va, te = load(); yt, yv, ye = (np.array([y for _, y in s]) for s in (tr, va, te))
        lr = LogisticRegression(C=C, max_iter=600, class_weight='balanced').fit(self.matrix([x for x, _ in tr]), yt); w = lr.coef_[0]; B = V + 1
        uni, bi, tri = w[:V], w[V:V + B * V].reshape(B, V), w[V + B * V:].reshape(B, B, V)
        full = uni[None, None, :] + bi[None, :, :] + tri
        best = None
        for step in np.geomspace(.08, 1.6, 14):  # rounding size: pick what works best once everything is whole numbers
            W = np.clip(np.round(full / step), -levels, levels).astype(int)
            for start in (states // 4, states // 3, states // 2, states * 2 // 3):
                a = roc_auc_score(yv, self.scores([x for x, _ in va], W, start))
                if best is None or a > best[0]: best = (a, W, start)
        _, self.W, self.start = best; sv = self.scores([x for x, _ in va]); neg = np.sort(sv[yv == 0])[::-1]
        self.cut = [int(neg[int(len(neg) * f)]) + 1 for f in fpr]  # thresholds chosen on validation data only
        self.test, self.ye = te, ye; se = self.scores([x for x, _ in te]); self.se = se
        print(f'{kind}: train {len(tr)} test {len(te)} | held-out AUC full {roc_auc_score(ye, lr.decision_function(self.matrix([x for x, _ in te]))):.3f} rounded {roc_auc_score(ye, se):.3f}')
        for n, c in zip(('amber', 'red'), self.cut): print(f'  {n}: catches {(se[ye == 1] >= c).mean():.1%}, false alarms {(se[ye == 0] >= c).mean():.1%} (cut {c}/{states})', flush=True)

    def ids(self, s): return [self.ix.get('0' if c.isdigit() else c, self.ix.get('*', 0)) for c in s.lower()]

    def matrix(self, xs):
        V, B = self.V, self.V + 1; r, c = [], []
        for n, s in enumerate(xs):
            a = b = V
            for i in self.ids(s): r += [n] * 3; c += [i, V + b * V + i, V + B * V + (a * B + b) * V + i]; a, b = b, i
        return csr_matrix((np.ones(len(r)), (r, c)), shape=(len(xs), V + B * V + B * B * V))

    def scores(self, xs, W=None, start=None):
        W = self.W if W is None else W; start = self.start if start is None else start; out = []
        for s in xs:
            a = b = self.V; t = start
            for i in self.ids(s): t = min(self.S - 1, max(0, t + W[a, b, i])); a, b = b, i
            out.append(t)
        return np.array(out)


def saved(path='models/phish.npz'):
    """Weights for Phish Sense: the same small model, taught by a much larger network (see README)."""
    z = np.load(path); m = Model.__new__(Model); m.kind, m.chars = 'domain', LOW + '0-.'; m.V = len(m.chars); m.ix = {c: i for i, c in enumerate(m.chars)}
    m.K, m.S, m.start, m.W, m.cut = int(z['K']), int(z['S']), int(z['start']), z['W'].astype(int), z['cut'].tolist(); return m


def compile_font(m, family, F=None):
    F, alone = F or Font(family), F is None; K, S, V = m.K, m.S, m.V
    shown = [chr(c) for c in range(32, 127)] if m.kind != 'domain' else list(UP + LOW + DIG + '-.')
    groups = [[] for _ in range(V)]
    for c in shown: groups[m.ids(c)[0]].append(F.g(c))
    for G in groups: G += [f'{g}.fake' for g in G if f'{g}.fake' in F.names]  # letters Phish Sans already turned red
    al = [g for G in groups for g in G]
    def twin(g, tag):
        if g in F.layers: return F.color(f'{g}.{tag}', F.width(g), F.layers_as_colors(g))
        F._put(f'{g}.{tag}', F.glyf[F.place(g)] if g != 'space' else F.glyf[g], F.width(g)); return f'{g}.{tag}'
    for g in al:
        for k in range(2 * K + 1): twin(g, f'w{k}')
        for s in range(S): twin(g, f's{s}')
        for t in ('amber', 'red'):
            bg, fg = TONE[t]; F.color(f'{g}.{t}', F.width(g), [(rect(-1, -215, F.width(g) + 2, 1130), bg)] + ([(g.removesuffix('.fake'), fg)] if g != 'space' else []), plain=[g.removesuffix('.fake')] if g != 'space' else [])
    alls = cls(al); fea, used = [], []
    seen = [cls([x for g in G for x in [g] + [f'{g}.w{k}' for k in range(2 * K + 1)]]) for G in groups]  # a letter, before or after it was weighed
    fea.append(''.join(f'@v{i} = {s};\n' for i, s in enumerate(seen)))
    def lookup(n, body): used.append(n); fea.append(f'lookup {n} {{\n{body}}} {n};\n')
    dot = F.g('.')
    for c in range(V):  # 1. weigh each letter from the two before it
        T = groups[c]; body = ''; to = lambda k: cls([f'{g}.w{k + K}' for g in T])
        for b in range(V):
            row = m.W[:, b, c]; common = np.bincount(row[:V] + K).argmax() - K
            for k in sorted(set(row[:V])):
                if k != common: body += f" sub [{' '.join(f'@v{a}' for a in range(V) if row[a] == k)}] @v{b} {cls(T)}' by {to(k)};\n"
            if row[V] != common: body += f" sub [{' '.join(f'@v{a}' for a in range(V))}] @v{b} {cls(T)}' by {to(common)};\n"  # row[V]: nothing two letters back
            body += f" sub @v{b} {cls(T)}' by {to(row[V])};\n"
        lookup(f'weigh{c}', body + f" sub {cls(T)}' by {to(m.W[V, V, c])};\n")
    if m.kind == 'domain':  # a full stop that ends a sentence is not part of the address
        weighed = cls([f'{g}.w{k}' for g in al if g != dot for k in range(2 * K + 1)]); dots = cls([f'{dot}.w{k}' for k in range(2 * K + 1)])
        lookup('stop', f" ignore sub {dots}' {weighed};\n sub {dots}' by {dot};\n")
    body = ''  # 2. running total
    for s in range(S):
        for k in range(-K, K + 1): body += f" sub @s{s} @w{k + K}' by @s{min(S - 1, max(0, s + k))};\n"
    for k in range(-K, K + 1): body += f" sub @w{k + K}' by @s{min(S - 1, max(0, m.start + k))};\n"
    fea.append(''.join(f"@s{s} = {cls([f'{g}.s{s}' for g in al])};\n" for s in range(S)) + ''.join(f"@w{k} = {cls([f'{g}.w{k}' for g in al])};\n" for k in range(2 * K + 1)) + f"@any = [{' '.join(f'@s{s}' for s in range(S))}];\n")
    lookup('total', body)
    name = lambda t, lo, hi: (cls([f'{g}.s{s}' for s in range(lo, hi) for g in al]), cls([f'{g}.{t}' for s in range(lo, hi) for g in al]))
    body = " ignore sub @any' @any;\n"; bands = [('red', m.cut[1], S)] + ([('amber', m.cut[0], m.cut[1])] if alone and m.cut[0] < m.cut[1] else [])
    for t, lo, hi in bands:  # 3. judge at the end, 4. paint back to the start
        a, b = name(t, lo, hi)
        if m.kind == 'domain':
            dots = cls([f'{dot}.s{s}' for s in range(S)]); abc = [g for c in range(26) for g in groups[c]]; rest = cls([f'{g}.s{s}' for s in range(S) for g in abc]); a = cls([f'{g}.s{s}' for s in range(lo, hi) for g in abc]); b = cls([f'{g}.{t}' for s in range(lo, hi) for g in abc])
            body += ''.join(f" sub {dots} {(rest + ' ') * n}{a}' by {b};\n" for n in range(1, 14))
        else: body += f" sub {'@any ' * 12}{a}' by {b};\n"  # too short to judge otherwise
    lookup('judge', body)
    for t, *_ in bands: lookup(f'paint_{t}', f" rsub @any' {cls([f'{g}.{t}' for g in al])} by {name(t, 0, S)[1]};\n")
    # @any is ordered by total then letter, the same order name() uses
    F.lines(1000, 300); F.save(''.join(fea))


def check(m, family, n=4000):
    """Run the finished font over held-out examples and compare it with the model."""
    ps = family.replace(' ', ''); f = TTFont(f'fonts/{ps}.ttf'); font = hb.Font(hb.Face(open(f'fonts/{ps}.ttf', 'rb').read())); cm = f.getBestCmap(); order = f.getGlyphOrder(); pal = [tuple(c)[:3] for c in f['CPAL'].palettes[0]]
    hexes = {t: tuple(int(TONE[t][0][i:i + 2], 16) for i in (5, 3, 1)) for t in ('amber', 'red')}; tone = {}
    for g, L in f['COLR'].ColorLayers.items(): tone[g] = next((t for t, v in hexes.items() if tuple((pal[L[0].colorID][0], pal[L[0].colorID][1], pal[L[0].colorID][2])) == v), None)
    rows = [(x, y, s) for (x, y), s in zip(m.test, m.se) if len(x) > 12 or m.kind == 'domain'][:n]; same = 0; hit = {'amber': [0, 0], 'red': [0, 0]}; tot = [0, 0]; odd = []
    for x, y, s in rows:
        b = hb.Buffer(); b.add_str(x); b.guess_segment_properties(); hb.shape(font, b); got = {tone.get(order[i.codepoint]) for i in b.glyph_infos} - {None}
        want = 'red' if s >= m.cut[1] else 'amber' if s >= m.cut[0] else None; g = 'red' if 'red' in got else 'amber' if got else None; same += g == want; tot[y] += 1
        if g != want and len(odd) < 4: odd.append((x[:70], want, g))
        if g: hit['amber'][y] += 1
        if g == 'red': hit['red'][y] += 1
    print(f'  font: agrees with model on {same}/{len(rows)} held-out | flagged {hit["amber"][1] / tot[1]:.1%} of bad, {hit["amber"][0] / tot[0]:.1%} of good | red {hit["red"][1] / tot[1]:.1%} / {hit["red"][0] / tot[0]:.1%}', odd, flush=True)


JOBS = {'domain': (domains, 4, 48, .3, (.05, .01), 'Phish Sense'), 'clause': (clauses, 6, 48, .03, (.05, .02), 'Small Print')}
PROBE = {'domain': ['google.com', 'mail.google.com', 'docs.github.com', 'nytimes.com', 'bbc.co.uk', 'en.wikipedia.org', 'chase.com', 'accounts.google.com', 'secure-login-paypal.com', 'usps-redelivery-help.top', 'verify-wallet-support.xyz', 'netflix-billing-update.info', 'my-account-confirm.web.app', 'dhl-parcel-track8827.com', 'coinbase-support-id.com', 'claim-airdrop-token.xyz'],
         'clause': ['We may terminate your account at any time without notice.', 'You waive your right to a jury trial.', 'We can change these terms whenever we like.', 'We are not liable for any damages you suffer.', 'You can contact us by email.', 'Your data is stored in Ireland.', 'Click the button to create an account.', 'We may remove your content at our discretion.', 'Disputes will be decided by the courts of California.', 'Payment is due on the first of the month.']}
if __name__ == '__main__':
    for j in sys.argv[1:] or JOBS:
        load, K, S, C, fpr, fam = JOBS[j]
        if j == 'domain': m = saved(); m.test = load()[2]; m.ye = np.array([y for _, y in m.test]); m.se = m.scores([x for x, _ in m.test])
        else: m = Model(j, load, K, S, C, fpr)
        for x, s in zip(PROBE[j], m.scores(PROBE[j])): print('   ', 'RED  ' if s >= m.cut[1] else 'AMBER' if s >= m.cut[0] else '  -  ', s, x)
        compile_font(m, fam); check(m, fam)
