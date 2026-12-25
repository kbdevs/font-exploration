"""Shared kit: start from Geist, add drawn colour glyphs and OpenType rules, save TTF + WOFF2."""
import math, re, string
from fontTools.ttLib import TTFont, newTable
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.cu2quPen import Cu2QuPen
from fontTools.colorLib.builder import buildCOLR, buildCPAL
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString

UP, LOW, DIG = string.ascii_uppercase, string.ascii_lowercase, string.digits
FG = None  # the reader's own text colour


# ---- shapes: each returns a list of point lists -------------------------------------------
def poly(*pts):
    a = sum(x1 * y2 - x2 * y1 for (x1, y1), (x2, y2) in zip(pts, pts[1:] + pts[:1]))
    return [list(pts) if a < 0 else list(pts)[::-1]]  # one winding, so overlaps join up

def rect(x, y, w, h): return poly((x, y), (x, y + h), (x + w, y + h), (x + w, y))

def oval(cx, cy, rx, ry=None, n=28, rot=0):
    ry = ry or rx; c, s = math.cos(rot), math.sin(rot); p = []
    for i in range(n):
        a = 2 * math.pi * i / n; x, y = rx * math.cos(a), ry * math.sin(a)
        p.append((cx + x * c - y * s, cy + x * s + y * c))
    return poly(*p)

def rrect(x, y, w, h, r, n=6):
    p = []
    for cx, cy, a0 in ((x + w - r, y + h - r, 0), (x + r, y + h - r, 90), (x + r, y + r, 180), (x + w - r, y + r, 270)):
        for i in range(n + 1):
            a = math.radians(a0 + 90 * i / n); p.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return poly(*p)

def line(x1, y1, x2, y2, t):
    d = math.hypot(x2 - x1, y2 - y1); nx, ny = -(y2 - y1) / d * t / 2, (x2 - x1) / d * t / 2
    return poly((x1 + nx, y1 + ny), (x2 + nx, y2 + ny), (x2 - nx, y2 - ny), (x1 - nx, y1 - ny))

def star(cx, cy, r, inner=.28, n=4, rot=math.pi / 2):
    return poly(*[(cx + (r if i % 2 == 0 else r * inner) * math.cos(rot + math.pi * i / n),
                   cy + (r if i % 2 == 0 else r * inner) * math.sin(rot + math.pi * i / n)) for i in range(2 * n)])


class Drawn:
    """Lets the pens look glyphs up by name while the font is still being built."""
    def __init__(self, glyf): self.glyf = glyf
    def __contains__(self, n): return n in self.glyf.glyphs
    def __getitem__(self, n):
        g, t = self.glyf[n], self.glyf
        return type('G', (), {'draw': lambda _, pen: g.draw(pen, t)})()


class Font:
    def __init__(self, family, base='sources/Geist-Regular.ttf', keep_kern=False):
        self.family, self.f = family, TTFont(base)
        f = self.f
        for t in ['GSUB', 'fpgm', 'prep', 'cvt ', 'meta', 'gasp'] + ([] if keep_kern else ['GPOS']):
            if t in f: del f[t]
        self.cmap = f.getBestCmap(); self.glyf = f['glyf']; self.hmtx = f['hmtx']
        for g in f.getGlyphOrder(): self.glyf[g].removeHinting()
        self.order = list(f.getGlyphOrder()); self.names = set(self.order)
        self.layers, self.palette, self.fea, self.keep_kern, self._n = {}, [], [], keep_kern, 0

    def g(self, ch): return self.cmap[ord(ch)]
    def width(self, name): return self.hmtx[name][0]

    def _put(self, name, glyph, width):
        if name not in self.names: self.order.append(name); self.names.add(name)
        self.glyf.glyphs[name] = glyph; self.hmtx.metrics[name] = (max(0, round(width)), 0)

    def draw(self, contours, name=None, width=0):
        self._n += 1; name = name or f'part{self._n}'; pen = TTGlyphPen(None)
        for c in contours:
            pts = [(round(x), round(y)) for x, y in c]; pen.moveTo(pts[0])
            for p in pts[1:]: pen.lineTo(p)
            pen.closePath()
        self._put(name, pen.glyph(), width); return name

    def place(self, name, scale=1, dx=0, dy=0, sy=None):
        """A moved or resized copy of a glyph."""
        self._n += 1; new = f'part{self._n}'; pen = TTGlyphPen(None)
        gs = Drawn(self.glyf); rec = DecomposingRecordingPen(gs); gs[name].draw(rec)
        rec.replay(TransformPen(pen, (scale, 0, 0, sy or scale, dx, dy))); self._put(new, pen.glyph(), 0); return new

    def fit(self, ch, h, cx, y):
        """Character scaled so capitals are h tall, centred on cx."""
        n = self.g(ch); s = h / 710; return self.place(n, s, cx - self.width(n) * s / 2, y)

    def borrow(self, path, ch):
        src = TTFont(path) if isinstance(path, str) else path
        gs = src.getGlyphSet(); self._n += 1; new = f'part{self._n}'; pen = TTGlyphPen(None); k = 1000 / src['head'].unitsPerEm
        rec = DecomposingRecordingPen(gs); gs[src.getBestCmap()[ord(ch)]].draw(rec)
        rec.replay(TransformPen(Cu2QuPen(pen, 1, reverse_direction='CFF ' in src), (k, 0, 0, k, 0, 0)))
        self._put(new, pen.glyph(), gs[src.getBestCmap()[ord(ch)]].width * k); return new

    def box(self, name):
        g = self.glyf[name]; g.recalcBounds(self.glyf); return g.xMin, g.yMin, g.xMax, g.yMax

    def color(self, name, width, layers, plain=None):
        """layers: (glyph or contours, '#hex' or FG). plain: glyphs shown where colour fonts do not work."""
        L = []
        for g, c in layers:
            if not isinstance(g, str): g = self.draw(g)
            if c is FG: i = 0xFFFF
            else:
                if c not in self.palette: self.palette.append(c)
                i = self.palette.index(c)
            L.append((g, i))
        pen = TTGlyphPen(Drawn(self.glyf))
        for g in ([x[0] for x in L] if plain is None else plain):
            if self.glyf[g].numberOfContours: pen.addComponent(g, (1, 0, 0, 1, 0, 0))
        self._put(name, pen.glyph(), width); self.layers[name] = L; return name

    def lines(self, asc, desc):
        h, o = self.f['hhea'], self.f['OS/2']
        h.ascent, h.descent, h.lineGap = asc, -desc, 0
        o.sTypoAscender, o.sTypoDescender, o.sTypoLineGap, o.usWinAscent, o.usWinDescent = asc, -desc, 0, asc, desc

    def save(self, features='', pos=''):
        f = self.f; f.setGlyphOrder(self.order); self.glyf.glyphOrder = self.order
        if hasattr(f, '_reverseGlyphOrderDict'): del f._reverseGlyphOrderDict
        for n in self.order:  # left offset must match the outline, or renderers slide the drawing sideways
            g = self.glyf[n]; g.recalcBounds(self.glyf)
            self.hmtx.metrics[n] = (self.hmtx.metrics[n][0], getattr(g, 'xMin', 0) if g.numberOfContours else 0)
        if self.layers:
            f['COLR'] = buildCOLR(self.layers, version=0, glyphMap=f.getReverseGlyphMap())
            f['CPAL'] = buildCPAL([[tuple(int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)) + (1,) for c in self.palette]])
        marks = getattr(self, 'markers', None)
        was = dict(f['GDEF'].table.GlyphClassDef.classDefs) if marks else {}
        if features:
            # While you type, browsers keep letters they already drew if nothing seems to link them to the new ones.
            # This rule changes nothing but links every letter to the one before it, so the whole line is checked again.
            base = cls(sorted(set(self.cmap.values()))); features = f"lookup link {{\n ignore sub {base} {base}';\n}} link;\n" + features
            head = ''.join(f'languagesystem {s} dflt;\n' for s in ('DFLT', 'latn', 'cyrl', 'grek'))
            # rclt is always on; calt covers apps that only know the common one
            tags = [l.split()[1] for l in features.splitlines() if l.startswith('lookup ') and '#sub' not in l]
            use = ''.join(f'feature {t} {{ {" ".join(f"lookup {x};" for x in tags)} }} {t};\n' for t in ('rclt', 'calt'))
            features = re.sub(r'(?m)^(lookup \w+) \{', r'\1 useExtension {', features)  # room for large tables
            addOpenTypeFeaturesFromString(f, head + features.replace('#sub', '') + use + pos, tables=['GSUB'] + (['GPOS'] if pos else []) + (['GDEF'] if marks else []))
        if marks:  # tell the text engine which glyphs are invisible markers, and let kerning look past them
            from fontTools.ttLib.tables import otTables as ot
            g = f['GDEF'].table; g.GlyphClassDef = getattr(g, 'GlyphClassDef', None) or ot.GlyphClassDef()
            old = {n for n, c in was.items() if c == 3}
            g.GlyphClassDef.classDefs = {n: 3 if n in marks or n in old else 1 for n in self.order}
            if 'GPOS' in f:
                for l in f['GPOS'].table.LookupList.Lookup:
                    if (l.SubTable[0].ExtensionLookupType if l.LookupType == 9 else l.LookupType) < 4: l.LookupFlag |= 8
        ps = self.family.replace(' ', '')
        n = f['name']; n.names = [r for r in n.names if r.nameID in (0, 13, 14)]
        for i, s in {1: self.family, 2: 'Regular', 3: ps + '-1.0', 4: self.family, 5: 'Version 1.000', 6: ps + '-Regular'}.items():
            n.setName(s, i, 3, 1, 0x409); n.setName(s, i, 1, 0, 0)
        f['post'].formatType = 3.0
        f.save(f'fonts/{ps}.ttf'); f.flavor = 'woff2'; f.save(f'fonts/{ps}.woff2')


def cls(names): return '[' + ' '.join(names) + ']'
