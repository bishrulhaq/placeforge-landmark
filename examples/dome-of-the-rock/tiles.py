"""Draws the glazed tile and puts it into web/index.html. Run after every `pf web`: python3 tiles.py

The wall, drum and window panes are flat faces named dr_tx_* in the model. The page has no picture textures of its own, so this
adds a few lines to the built page that lay the drawings below on those faces, by their place in the world. The band that
carries writing on the real building is drawn here as script-like strokes: it is a texture, not letters or words."""
import base64, io, math, os, random, re
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
S = 2                                   # drawn at twice the size, then scaled down
PX = 100                                # pixels to a metre
NAVY, COBALT, LBLUE, TURQ = (27, 39, 78), (36, 56, 106), (92, 116, 148), (48, 112, 128)
WHITE, CREAM, OCHRE, GREEN = (176, 180, 176), (160, 158, 140), (146, 120, 66), (46, 100, 84)
GREY, DARK = (122, 126, 124), (26, 32, 42)
rnd = random.Random(17)


class Pen:
    """Draws in metres: u to the right, h upwards."""

    def __init__(self, w, h, u0, h0, ground):
        self.w, self.h, self.u0, self.h0 = w, h, u0, h0
        self.k = PX * S
        self.im = Image.new("RGB", (round(w * self.k), round(h * self.k)), ground)
        self.d = ImageDraw.Draw(self.im)

    def xy(self, u, h):
        return ((u - self.u0) * self.k, (self.h0 + self.h - h) * self.k)

    def rect(self, u0, h0, u1, h1, c):
        a, b = self.xy(u0, h1), self.xy(u1, h0)
        if b[0] > a[0] and b[1] > a[1]:
            self.d.rectangle([a, b], fill=c)

    def poly(self, pts, c):
        self.d.polygon([self.xy(*p) for p in pts], fill=c)

    def line(self, pts, width, c):
        self.d.line([self.xy(*p) for p in pts], fill=c, width=max(1, round(width * self.k)), joint="curve")

    def disc(self, u, h, r, c):
        a, b = self.xy(u - r, h + r), self.xy(u + r, h - r)
        self.d.ellipse([a, b], fill=c)

    def star(self, u, h, r, c, n=8, inner=0.62, turn=0.0):
        self.poly([(u + (r if i % 2 == 0 else r * inner) * math.cos(turn + math.pi * i / n),
                    h + (r if i % 2 == 0 else r * inner) * math.sin(turn + math.pi * i / n)) for i in range(2 * n)], c)

    def petals(self, u, h, r, c, n=4, turn=0.0, fat=0.34):
        for i in range(n):
            a = turn + 2 * math.pi * i / n
            ca, sa = math.cos(a), math.sin(a)
            pts = []
            for j in range(13):
                t = j / 12
                x, y = r * t, r * fat * math.sin(math.pi * t) * (1 - 0.3 * t)
                pts.append((x, y))
            pts += [(x, -y) for x, y in pts[::-1]]
            self.poly([(u + x * ca - y * sa, h + x * sa + y * ca) for x, y in pts], c)

    def done(self, grey=0.0):
        im = self.im.resize((self.im.width // S, self.im.height // S), Image.LANCZOS)
        if grey:
            im = Image.blend(im, Image.new("RGB", im.size, (112, 116, 118)), grey)
        b = io.BytesIO()
        im.save(b, "WEBP", quality=86, method=6)
        return "data:image/webp;base64," + base64.b64encode(b.getvalue()).decode()


# ---- the motifs, each repeating every `s` metres inside the box (u0, h0, u1, h1)
def cells(box, s):
    u0, h0, u1, h1 = box
    nu, nh = max(1, round((u1 - u0) / s)), max(1, round((h1 - h0) / s))
    du, dh = (u1 - u0) / nu, (h1 - h0) / nh
    for j in range(nh):
        for i in range(nu):
            yield i, j, u0 + (i + 0.5) * du, h0 + (j + 0.5) * dh, min(du, dh) / 2


def flowers(p, box, s=0.26, ground=COBALT, a=WHITE, b=TURQ, c=OCHRE):
    p.rect(*box, ground)
    for i, j, u, h, r in cells(box, s):
        p.petals(u, h, r * 0.98, a, 4, math.pi / 4, 0.36)
        p.petals(u, h, r * 0.8, b, 4, 0.0, 0.3)
        p.disc(u, h, r * 0.22, c)
        for du, dh in ((-r, -r), (r, -r), (-r, r), (r, r)):
            p.disc(u + du, h + dh, r * 0.2, b)


def stars(p, box, s=0.24, ground=NAVY, a=OCHRE, b=GREEN, c=WHITE):
    p.rect(*box, ground)
    for i, j, u, h, r in cells(box, s):
        p.star(u, h, r * 1.02, c, 8, 0.7)
        p.star(u, h, r * 0.86, a if (i + j) % 2 else b, 8, 0.68)
        p.petals(u, h, r * 0.5, ground, 4, math.pi / 4, 0.4)
        p.disc(u, h, r * 0.14, c)
        for du, dh in ((-r, -r), (r, r), (r, -r), (-r, r)):
            p.star(u + du, h + dh, r * 0.34, TURQ, 4, 0.4)


def lattice(p, box, s=0.22, ground=WHITE, a=COBALT, b=TURQ):
    p.rect(*box, ground)
    for i, j, u, h, r in cells(box, s):
        p.line([(u - r, h), (u, h + r), (u + r, h), (u, h - r), (u - r, h)], r * 0.16, a)
        p.petals(u, h, r * 0.66, a, 4, 0.0, 0.3)
        p.disc(u, h, r * 0.18, b)
        p.disc(u - r, h - r, r * 0.34, b)
        p.disc(u - r, h - r, r * 0.12, ground)


def framed(p, box, fill, w=0.07, **kw):
    """A panel inside its narrow turquoise band with a pale line."""
    u0, h0, u1, h1 = box
    p.rect(*box, NAVY)
    p.rect(u0 + 0.015, h0 + 0.015, u1 - 0.015, h1 - 0.015, TURQ)
    p.rect(u0 + w, h0 + w, u1 - w, h1 - w, WHITE)
    p.rect(u0 + w + 0.016, h0 + w + 0.016, u1 - w - 0.016, h1 - w - 0.016, NAVY)
    fill(p, (u0 + w + 0.03, h0 + w + 0.03, u1 - w - 0.03, h1 - w - 0.03), **kw)


def band(p, u0, u1, h0, h1):
    """A thin turquoise border with small teeth."""
    p.rect(u0, h0, u1, h1, TURQ)
    m = (h1 - h0) * 0.22
    p.rect(u0, h0, u1, h0 + m, NAVY)
    p.rect(u0, h1 - m, u1, h1, NAVY)
    u = u0
    while u < u1:
        p.star(u, (h0 + h1) / 2, (h1 - h0) * 0.24, WHITE, 4, 0.45)
        u += (h1 - h0) * 1.3


def script(p, u0, u1, h0, h1):
    """White flowing strokes on dark blue: uprights, bowls, loops and long tails, overlapping, and no letters."""
    p.rect(u0, h0, u1, h1, NAVY)
    H = h1 - h0
    base = h0 + H * 0.34
    ink = (196, 199, 194)

    def bez(a, b, c, d):
        return [tuple((1 - t) ** 3 * a[k] + 3 * (1 - t) ** 2 * t * b[k] + 3 * (1 - t) * t * t * c[k] + t ** 3 * d[k] for k in (0, 1)) for t in (i / 16 for i in range(17))]

    def stroke(a, b, c, d, w):
        pts = bez(a, b, c, d)
        for i in range(len(pts) - 1):                  # a broad nib: thick through the middle, thin at the ends
            p.line(pts[i:i + 2], w * (0.45 + 0.55 * math.sin(math.pi * (i + 0.5) / len(pts))), ink)

    for base, u in ((h0 + H * 0.24, u0), (h0 + H * 0.52, u0 + 0.06)):      # two tiers that run into each other
        while u < u1:
            w = rnd.uniform(0.07, 0.15)
            y = base + rnd.uniform(-0.08, 0.1) * H
            stroke((u, y), (u + w * 0.2, y - 0.16 * H), (u + w * 0.9, y - 0.06 * H), (u + w * 1.2, y + rnd.uniform(-0.05, 0.16) * H), 0.024)
            k = rnd.random()
            if k < 0.4:                                     # a leaning upright
                x = u + rnd.uniform(0, w)
                stroke((x + 0.07, y + H * rnd.uniform(0.26, 0.42)), (x + 0.03, y + 0.22 * H), (x - 0.03, y + 0.12 * H), (x, y - 0.03 * H), 0.022)
            elif k < 0.7:                                   # a curl
                x, yy, r = u + w / 2, y + rnd.uniform(0.04, 0.22) * H, rnd.uniform(0.022, 0.045)
                a0 = rnd.uniform(0, 6.283)
                p.line([(x + r * math.cos(a0 + q / 12 * 5.0), yy + r * 0.7 * math.sin(a0 + q / 12 * 5.0)) for q in range(13)], 0.016, ink)
            else:                                           # a long sweep over the next strokes
                y2 = y + H * rnd.uniform(0.06, 0.28)
                stroke((u, y2), (u + 0.12, y2 + 0.12 * H), (u + 0.22, y2 - 0.14 * H), (u + rnd.uniform(0.25, 0.45), y2 + 0.03 * H), 0.018)
            for _ in range(rnd.choice((0, 1, 2))):
                p.star(u + rnd.uniform(0, w), y + H * rnd.uniform(-0.12, 0.3), 0.015, ink, 4, 0.8)
            u += w * 0.72
    for h in (h0, h1 - 0.045):
        p.rect(u0, h, u1, h + 0.045, TURQ)
        p.rect(u0, h + 0.017, u1, h + 0.028, WHITE)


# ---- the three drawings
SIDE, BAY, AW, SILL, SPR = 20.59, 2.87, 1.72, 5.15, 7.15


def arch_line(cx, w, sill, spring, point=0.62, n=24):
    a = w / 2
    R = a * (1 + point)
    off = R - a
    top = math.asin(math.sqrt(R * R - off * off) / R)
    left = [(cx + off - R * math.cos(top * i / n), spring + R * math.sin(top * i / n)) for i in range(n + 1)]
    return [(cx - a, sill)] + left + [(2 * cx - u, h) for u, h in left[::-1]][1:] + [(cx + a, sill)]


def wall():
    half = SIDE / 2
    p = Pen(SIDE, 7.3, -half, 4.75, NAVY)
    band(p, -half, half, 4.75, 5.0)
    for i in range(-3, 4):
        cx = i * BAY
        u0, u1 = max(-half, cx - BAY / 2), min(half, cx + BAY / 2)
        if abs(i) == 3:
            u0, u1 = (-half, cx + BAY / 2) if i < 0 else (cx - BAY / 2, half)
        # the spandrel round the window, then the window's own frames
        framed(p, (cx - 1.12, 5.0, cx + 1.12, 8.78), flowers, s=0.27, ground=COBALT if i % 2 else NAVY, a=WHITE, b=TURQ if i % 2 else LBLUE)
        for grow, c in ((0.36, TURQ), (0.26, NAVY), (0.2, WHITE), (0.14, COBALT), (0.04, TURQ)):
            p.poly(arch_line(cx, AW + 0.34 + grow, 5.04, SPR), c)
        # the upright strip between two windows, by turns ochre stars and pale lattice
        for a, b in ((u0, cx - 1.12), (cx + 1.12, u1)):
            if b - a > 0.08:
                odd = (i + (a > cx)) % 2
                framed(p, (a, 5.0, b, 8.78), stars if odd else lattice, w=0.035,
                       **(dict(s=0.25, a=OCHRE, b=OCHRE) if odd else dict(s=0.2)))
        if abs(i) == 3:
            a, b = (u0, cx - 1.12) if i < 0 else (cx + 1.12, u1)
            framed(p, (a, 5.0, b, 8.78), stars, w=0.05, s=0.22, a=GREEN, b=TURQ)
    band(p, -half, half, 8.78, 8.9)
    p.rect(-half, 8.9, half, 9.55, NAVY)
    n = 9
    for i in range(n):
        a, b = -half + SIDE * i / n, -half + SIDE * (i + 1) / n
        if i % 2:
            framed(p, (a, 8.9, b, 9.55), lattice, w=0.05, s=0.26, ground=CREAM, a=NAVY)
        else:
            framed(p, (a, 8.9, b, 9.55), stars, w=0.05, s=0.27)
    band(p, -half, half, 9.55, 9.7)
    flowers(p, (-half, 9.7, half, 10.02), s=0.3, ground=NAVY, a=WHITE, b=GREEN)
    band(p, -half, half, 10.02, 10.14)
    n = 19
    for i in range(n):
        a, b = -half + SIDE * i / n, -half + SIDE * (i + 1) / n
        framed(p, (a, 10.14, b, 10.82), lattice if i % 3 else flowers, w=0.05, **(dict(s=0.24) if i % 3 else dict(s=0.28)))
    script(p, -half, half, 10.82, 11.72)
    p.rect(-half, 11.72, half, 12.05, COBALT)
    u = -half
    while u < half:
        p.poly(arch_line(u + 0.12, 0.2, 11.76, 11.86, 0.5, 8), WHITE)
        p.petals(u + 0.12, 11.88, 0.085, NAVY, 4, math.pi / 2, 0.4)
        p.disc(u + 0.25, 11.98, 0.04, OCHRE)
        u += 0.25
    return p.done()


def drum():
    circ = 2 * math.pi * 11.25
    W, unit = circ / 4, circ / 32
    p = Pen(W, 7.1, 0.0, 12.5, NAVY)
    flowers(p, (0, 12.5, W, 13.0), s=0.25)
    band(p, 0, W, 13.0, 13.3)
    for j in range(8):
        a, c = j * unit, (j + 0.5) * unit
        framed(p, (a, 13.3, a + unit, 17.3), flowers if j % 2 else lattice, w=0.08, **(dict(s=0.26, ground=NAVY, a=GREY, b=GREEN) if j % 2 else dict(s=0.22, ground=GREY, a=NAVY, b=GREEN)))
        if j % 2:                                        # a tall pointed panel
            for grow, col in ((0.16, WHITE), (0.08, NAVY)):
                p.poly(arch_line(c, unit - 0.62 + grow, 13.55, 15.7), col)
            p.d.polygon([p.xy(*q) for q in arch_line(c, unit - 0.66, 13.58, 15.7)], fill=GREY)
            for k in range(5):
                p.star(c, 14.0 + 0.5 * k, 0.24, NAVY if k % 2 else GREEN, 8, 0.65)
                p.disc(c, 14.0 + 0.5 * k, 0.07, OCHRE)
                for s in (-1, 1):
                    p.petals(c + s * 0.45, 14.25 + 0.5 * k, 0.16, COBALT, 4, 0.0, 0.34)
        else:                                            # a window with its screen
            for grow, col in ((0.3, TURQ), (0.18, WHITE), (0.1, NAVY)):
                p.poly(arch_line(c, unit - 0.9 + grow, 13.55, 15.9), col)
            screen(p, c, arch_line(c, unit - 0.94, 13.6, 15.9), 13.6, 17.0)
    band(p, 0, W, 17.3, 17.55)
    script(p, 0, W, 17.55, 18.85)
    band(p, 0, W, 18.85, 19.05)
    stars(p, (0, 19.05, W, 19.6), s=0.27)
    return p.done(grey=0.2)


def screen(p, cx, outline, h0, h1):
    """A pierced screen: rings in pale stone over the dark, with a blue shape in the middle."""
    mask = Image.new("L", p.im.size, 0)
    ImageDraw.Draw(mask).polygon([p.xy(*q) for q in outline], fill=255)
    back = p.im.copy()
    p.rect(cx - 1.2, h0 - 0.1, cx + 1.2, h1 + 1.0, DARK)
    mid = (h0 + h1) / 2 - 0.1
    s = 0.17
    for j in range(int((h1 + 1.0 - h0) / s) + 1):
        for i in range(-7, 8):
            u, h = cx + i * s, h0 + j * s
            blue = abs(u - cx) / 0.42 + abs(h - mid) / 0.95 < 1.0
            c = TURQ if blue else (150, 150, 132)
            p.line([(u + s * 0.46 * math.cos(t / 10 * 6.283), h + s * 0.46 * math.sin(t / 10 * 6.283)) for t in range(11)], 0.024, c)
            p.star(u + s / 2, h + s / 2, s * 0.22, COBALT if blue else (112, 110, 90), 4, 0.4)
    p.im = Image.composite(p.im, back, mask)
    p.d = ImageDraw.Draw(p.im)


def panes():
    """Two panes side by side, each 2.12 m by 3.85 m from 5.0 m up: the screened window and the blind panel."""
    p = Pen(4.24, 3.85, 0.0, 5.0, NAVY)
    for cx, blind in ((1.06, False), (3.18, True)):
        p.rect(cx - 1.06, 5.0, cx + 1.06, 8.85, TURQ)
        inner = arch_line(cx, AW - 0.06, SILL + 0.1, SPR)
        p.poly(arch_line(cx, AW + 0.14, SILL - 0.04, SPR), WHITE)
        p.poly(arch_line(cx, AW + 0.08, SILL, SPR), COBALT)
        if blind:
            mask = Image.new("L", p.im.size, 0)
            ImageDraw.Draw(mask).polygon([p.xy(*q) for q in inner], fill=255)
            back = p.im.copy()
            flowers(p, (cx - 0.9, SILL, cx + 0.9, 8.75), s=0.24, ground=NAVY, a=WHITE, b=LBLUE)
            framed(p, (cx - 0.55, 5.6, cx + 0.55, 6.9), stars, w=0.05, s=0.22)
            p.im = Image.composite(p.im, back, mask)
            p.d = ImageDraw.Draw(p.im)
        else:
            screen(p, cx, inner, SILL + 0.1, 8.2)
    return p.done()


JS = r"""
// drtile: the glazed tile of this place, laid on the faces named dr_tx_* by their place in the world (see tiles.py)
const DRT = (() => { const L = new THREE.TextureLoader(), t = u => { const x = L.load(u); x.colorSpace = THREE.SRGBColorSpace; x.wrapS = THREE.RepeatWrapping; x.anisotropy = 8; return x; };
  return { wall: t('%(wall)s'), drum: t('%(drum)s'), panes: t('%(panes)s') }; })();
function drTile(m, name) {
  const kind = name.slice(6), tex = kind === 'drum' ? DRT.drum : (kind === 'win' || kind === 'blind') ? DRT.panes : DRT.wall;
  const uv = { wall: 'vec2((du + 10.295) / 20.59, (hh - 4.75) / 7.3)',
    script: 'vec2((du + 10.295) / 20.59, (6.07 + fract((hh - 4.48) / 0.9) * 0.9) / 7.3)',
    panel: 'vec2((du + 10.295) / 20.59, (5.39 + clamp(fract((hh - 6.4) / 2.1), 0.02, 0.98) * 0.68) / 7.3)',
    drum: 'vec2((atan(dq.x, dq.y) * 57.29578 - (%(north).1f) + 5.625) / 90.0, (hh - 12.5) / 7.1)',
    win: 'vec2((du - 2.87 * floor(du / 2.87 + 0.5) + 1.06) / 4.24, (hh - 5.0) / 3.85)',
    blind: 'vec2(0.5 + (du - 2.87 * floor(du / 2.87 + 0.5) + 1.06) / 4.24, (hh - 5.0) / 3.85)' }[kind];
  if (!uv) return;
  const gw = kind === 'drum' ? 17.67 : (kind === 'win' || kind === 'blind') ? 4.24 : 20.59, gh = kind === 'drum' ? 7.1 : (kind === 'win' || kind === 'blind') ? 3.85 : 7.3;
  const prev = m.onBeforeCompile;
  m.onBeforeCompile = (sh, r) => { prev.call(m, sh, r); sh.uniforms.uDr = { value: tex };
    if (!sh.vertexShader.includes('varying vec3 vW;')) worldVaryings(sh);
    sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\nuniform sampler2D uDr;')
      .replace('#include <color_fragment>', `#include <color_fragment>
      { vec2 dq = vec2(vW.x - (%(cx).2f), -vW.z - (%(cy).2f)); vec2 nf = normalize(vec2(vNw.x, -vNw.z) + vec2(1e-5)); vec2 tg = vec2(-nf.y, nf.x);
        float du = dot(dq, tg), hh = vW.y - %(plat).2f, along = dot(vW, vec3(tg.x, 0.0, -tg.y));      // 'along' has no seam: it sets the mip level
        diffuseColor.rgb = textureGrad(uDr, ${uv}, vec2(dFdx(along) / ${gw.toFixed(2)}, dFdx(hh) / ${gh.toFixed(2)}), vec2(dFdy(along) / ${gw.toFixed(2)}, dFdy(hh) / ${gh.toFixed(2)})).rgb; }`)
      .replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\ntotalEmissiveRadiance *= diffuseColor.rgb * 5.5;'); };
  m.customProgramCacheKey = () => 'drtile ' + kind;
}
// drtile end
"""


def main():
    f = os.path.join(HERE, "web", "index.html")
    s = open(f, encoding="utf-8").read()
    s = re.sub(r"\n// drtile:.*?// drtile end\n", "", s, flags=re.S)
    s = s.replace("\n  if (/^dr_tx_/.test(info.name)) drTile(m, info.name);", "")
    js = JS % {"wall": wall(), "drum": drum(), "panes": panes(), "north": 351.0, "cx": -8.0, "cy": -2.5, "plat": 4.0}
    for old, new in (("// Glazed panels drawn from the mesh's UVs", js.lstrip("\n") + "// Glazed panels drawn from the mesh's UVs"),
                     ("  if (info.panels) panelShader(m, info.panels);", "  if (info.panels) panelShader(m, info.panels);\n  if (/^dr_tx_/.test(info.name)) drTile(m, info.name);")):
        assert s.count(old) == 1, "page code changed: %d x %s" % (s.count(old), old)
        s = s.replace(old, new if not old.startswith("// Glazed") else "\n" + new)
    # the diorama's cotton clouds threw one large dark shape on the open paving here: they float, and cast nothing
    s = s.replace("const sh = sunDirW.y > 0.26; for", "const sh = false; for").replace("m.castShadow = true; m.receiveShadow = false; ZUP.add(m); out.push(m);", "m.castShadow = false; m.receiveShadow = false; ZUP.add(m); out.push(m);")
    open(f, "w", encoding="utf-8").write(s)
    print("tiles: put into web/index.html, %.1f MB" % (os.path.getsize(f) / 1e6))


if __name__ == "__main__":
    main()
