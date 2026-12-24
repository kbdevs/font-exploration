"""Phish Sans: turns the fake letters in lookalike web addresses red. Rules only, no model."""
import itertools, unicodedata
from kit import *

ALNUM = UP + LOW + DIG


def phish(F=None):
    F = F or Font('Phish Sans', keep_kern=True); RED = '#E5202B'; red = {}
    def r(n):
        if n not in red:
            red[n] = n + '.fake'; F.color(red[n], F.width(n), [(n, RED)], plain=[n])
        return red[n]
    cyr = [F.cmap[c] for c in range(0x400, 0x530) if c in F.cmap and unicodedata.category(chr(c))[0] == 'L']
    look = [F.g(c) for c in 'асеорхуіјѕһӏАВСЕНІЈКМОРЅТХУ' if ord(c) in F.cmap]
    native = [g for g in cyr if g not in look]
    lat = [F.g(c) for c in UP + LOW]
    safe = {}
    for g in look: safe[g] = F.draw([], g + '.ok', F.width(g)); F.glyf.glyphs[safe[g]] = F.glyf[g]
    for g in cyr: r(g)
    C = lambda s: cls(s)
    reds = [red[g] for g in cyr]
    fea = f'''lookup nextToLatin {{
 sub {C(lat)} {C(cyr)}' by {C(reds)};
 sub {C(cyr)}' {C(lat)} by {C(reds)};
 sub {C(reds)} {C(look)}' by {C([red[g] for g in look])};
}} nextToLatin;
lookup realWord {{
 sub {C(native + list(safe.values()) + ['space'])} {C(look)}' by {C(safe.values())};
''' + ''.join(f" sub {C(look)}' {C(look) + ' ' if k else ''}{(C(look) + ' ') * max(0, k - 1)}{C(native)} by {C(safe.values())};\n" for k in range(12)) \
      + ''.join(f" sub {C(look)}' {(C(look) + ' ') * k}space {C(cyr)} by {C(safe.values())};\n" for k in range(8)) + f'''}} realWord;
lookup lone {{ sub {C(look)}' by {C([red[g] for g in look])}; }} lone;
'''
    # Known names: every position accepts the true letter or a fake; only the fakes turn red.
    fakes = {c: [] for c in LOW}
    for cp, g in F.cmap.items():
        d = unicodedata.normalize('NFD', chr(cp))
        if len(d) > 1 and d[0].lower() in fakes and cp < 0x2000: fakes[d[0].lower()].append(g)
    for c, s in dict(l='I1|', i='l1|', o='0', e='3', a='4', s='5', g='q9', t='7', b='8').items(): fakes[c] += [F.g(x) for x in s]
    pairs = {'m': 'rn', 'w': 'vv', 'd': 'cl'}
    brands = '''paypal apple icloud google gmail youtube microsoft outlook office amazon netflix facebook instagram whatsapp
 linkedin twitter tiktok discord telegram coinbase binance metamask kraken stripe venmo chase wellsfargo citibank
 bankofamerica americanexpress mastercard visa ebay walmart target costco fedex dhl usps spotify steam roblox dropbox
 docusign adobe github gitlab slack zoom openai chatgpt anthropic claude vercel cloudflare robinhood shopify'''.split()
    an = C([F.g(c) for c in ALNUM])
    for b in brands:
        rows, ign = [], []
        opts = [[c] + ([pairs[c]] if c in pairs else []) for c in b]
        for combo in itertools.product(*opts):
            if sum(len(x) > 1 for x in combo) > 2: continue
            seq = []  # (glyphs allowed here, fakes to redden here)
            for x in combo:
                if len(x) > 1: seq += [([F.g(ch)], [F.g(ch)]) for ch in x]
                else: seq.append(([F.g(x), F.g(x.upper())], fakes[x]))
            for i, (ok, bad) in enumerate(seq):
                bad = [g for g in dict.fromkeys(bad) if g not in ok or len(ok) == 1]
                if not bad: continue
                before = [C(dict.fromkeys(o + f + [r(z) for z in f])) for o, f in seq[:i]]
                after = [C(dict.fromkeys(o + f)) for o, f in seq[i + 1:]]
                t = C(bad) + "'"
                if len(b) < 6: ign.append(' '.join([an] + before + [t] + after)); ign.append(' '.join(before + [t] + after + [an]))
                rows.append(f" sub {' '.join(before + [t] + after)} by {C([r(z) for z in bad])};\n")
        fea += f"lookup b_{b} {{\n" + (f" ignore sub {', '.join(ign)};\n" if ign else '') + f"{''.join(rows)}}} b_{b};\n"
    F.save(fea)
