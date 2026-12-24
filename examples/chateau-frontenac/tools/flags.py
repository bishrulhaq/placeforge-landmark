"""Draw the flags that fly on the hotel (assets/flags/*.png): Quebec, Quebec City (simplified ship) and the hotel's plain white one.
Canada's flag is the drawing already used in the Montreal Biosphere project."""
import math, os
from PIL import Image, ImageDraw, ImageFont
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "flags")
S = 4                                                         # drawn large, then reduced
BLUE, WHITE, GOLD = (0, 61, 165), (250, 250, 250), (240, 176, 40)


def lily(h, col):
    """A fleur-de-lis h pixels high."""
    f = ImageFont.truetype("/System/Library/Fonts/Apple Symbols.ttf", int(h * 1.6))
    im = Image.new("L", (int(h * 3), int(h * 3)), 0)
    ImageDraw.Draw(im).text((h * .5, h * .3), "\u269c", font=f, fill=255)
    im = im.crop(im.getbbox())
    im = im.resize((int(im.width * h / im.height), int(h)))
    return Image.merge("RGBA", [Image.new("L", im.size, c) for c in col] + [im])


def quebec():
    W, H = 600 * S, 400 * S
    im = Image.new("RGBA", (W, H), BLUE + (255,))
    d = ImageDraw.Draw(im)
    a = H // 5
    d.rectangle([W // 2 - a // 2, 0, W // 2 + a // 2, H], fill=WHITE)
    d.rectangle([0, H // 2 - a // 2, W, H // 2 + a // 2], fill=WHITE)
    l = lily(H * 0.30, WHITE)
    for x in (0.5 * (W / 2 - a / 2), W - 0.5 * (W / 2 - a / 2)):
        for y in (0.2 * H, 0.8 * H):
            im.alpha_composite(l, (int(x - l.width / 2), int(y - l.height / 2)))
    return im.resize((600, 400), Image.LANCZOS)


def quebec_city():
    W, H = 600 * S, 400 * S
    im = Image.new("RGBA", (W, H), BLUE + (255,))
    d = ImageDraw.Draw(im)
    b = H * 0.075                                             # white border with battlements that point inward
    d.rectangle([0, 0, W, b], fill=WHITE); d.rectangle([0, H - b, W, H], fill=WHITE)
    d.rectangle([0, 0, b, H], fill=WHITE); d.rectangle([W - b, 0, W, H], fill=WHITE)
    for n, L, hor in ((9, W, True), (6, H, False)):
        p = L / n
        for k in range(n):
            u0, u1 = (k + 0.25) * p, (k + 0.75) * p
            for near in (True, False):
                q = (b, 2 * b) if near else ((H if hor else W) - 2 * b, (H if hor else W) - b)
                d.rectangle([u0, q[0], u1, q[1]] if hor else [q[0], u0, q[1], u1], fill=WHITE)
    X = lambda x: W / 2 + x * H; Y = lambda y: H / 2 - y * H
    d.polygon([(X(x), Y(y)) for x, y in ((-.26, -.10), (-.20, -.20), (.18, -.20), (.27, -.06), (.17, -.10))], fill=GOLD)
    for x, h in ((-.13, .16), (0, .25), (.12, .17)):
        d.rectangle([X(x) - .006 * H, Y(h + .03), X(x) + .006 * H, Y(-.12)], fill=GOLD)
        for z0, z1, w in ((-.07, h * .42, .075), (h * .48, h, .055)):
            d.polygon([(X(x - w), Y(z0)), (X(x + w), Y(z0)), (X(x + w * .8), Y(z1)), (X(x - w * .8), Y(z1))], fill=GOLD)
    return im.resize((600, 400), Image.LANCZOS)


os.makedirs(OUT, exist_ok=True)
quebec().convert("RGB").save(os.path.join(OUT, "quebec.png"))
quebec_city().convert("RGB").save(os.path.join(OUT, "quebec_city.png"))
Image.new("RGB", (60, 40), (240, 240, 236)).save(os.path.join(OUT, "white.png"))
