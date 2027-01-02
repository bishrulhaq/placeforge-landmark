"""The carving of the Arc de Triomphe as real relief: bodies, drapery, wings, weapons, with no face features.

The four great groups are placed joint by joint from the photos (cc_01 for the east pair, cc_39 for La Paix; La Résistance
has no licensed photo here and follows written descriptions), fused into one stone mass and thinned."""
import bmesh, bpy, math, random
from mathutils import Vector as V, Matrix
import pf_core as pf
from kit22 import prism, loft, done


def ball(bm, c, r, sub=2, m=0, s=(1, 1, 1)):
    M = Matrix.Translation(c) @ Matrix.Diagonal((r * s[0], r * s[1], r * s[2], 1))
    for v in bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1.0, matrix=M)["verts"]:
        for f in v.link_faces:
            f.material_index = m


def limb(bm, a, b, r0, r1, n=8, caps=True):
    prism(bm, a, b, r0, r1, n=n, cap=True)
    if caps:
        ball(bm, a, r0, 1)
        ball(bm, b, r1, 1)


def sweep(bm, rings):
    """Closed loft of elliptical rings: (centre, half width along X, half depth along Y, folds)."""
    n = 28
    out = []
    for c, rx, ry, folds in rings:
        out.append([V(c) + V((rx * math.cos(2 * math.pi * i / n) * (1 + folds * math.cos(7 * math.pi * i / 7 * 1)),
                              ry * math.sin(2 * math.pi * i / n) * (1 + folds * math.cos(14 * math.pi * i / n * 1)), 0)) for i in range(n)])
    loft(bm, out, 0, False)


class Group:
    def __init__(self, cx, ku, z0, kz):
        self.cx, self.ku, self.z0, self.kz = cx, ku, z0, kz
        self.solid, self.thin = bmesh.new(), bmesh.new()

    def P(self, q):
        """(photo crop X, photo crop Y, metres out of the wall) -> group space (u, out, z) as Blender (x, y, z)."""
        x, y, d = q
        return V(((x - self.cx) * self.ku, -d, self.z0 - y * self.kz))

    def figure(self, head, neck, waist, hips, legs=(), arms=(), skirt=None, cloak=None, helmet=False, bare=False, k=1.0):
        bm = self.solid
        H, N, W, B = (self.P(q) for q in (head, neck, waist, hips))
        ball(bm, H, 0.37 * k, 2, s=(0.9, 0.95, 1.15))
        if helmet:
            ball(bm, H + V((0, 0, 0.2 * k)), 0.4 * k, 2, s=(1, 1, 0.8))
            for i in range(9):
                a = math.radians(-50 + 16 * i)
                ball(bm, H + V((math.sin(a) * 0.48 * k, 0.05, (0.28 + 0.34 * math.cos(a)) * k)), 0.12 * k, 1)
        else:
            rnd = random.Random(int(H.x * 97 + H.z * 13))
            for i in range(16):                                    # hair
                a, b = rnd.uniform(0, 6.28), rnd.uniform(0.1, 1.4)
                ball(bm, H + V((math.cos(a) * math.sin(b), math.sin(a) * math.sin(b) * 0.7 + 0.25, math.cos(b))) * (0.34 * k), 0.15 * k, 1)
        limb(bm, N, H, 0.2 * k, 0.18 * k, 8, False)
        C = N.lerp(W, 0.35)
        sweep(bm, [(B, 0.55 * k, 0.4 * k, 0), (W, 0.43 * k, 0.32 * k, 0), (C, 0.72 * k, 0.48 * k, 0), (N.lerp(W, 0.08), 0.68 * k, 0.34 * k, 0), (N + V((0, 0, 0.08)), 0.24 * k, 0.22 * k, 0)])
        if bare:                                                    # the chest's two planes
            for s in (-1, 1):
                ball(bm, C + V((s * 0.27 * k, -0.34 * k, 0.08)), 0.27 * k, 2, s=(1.1, 0.6, 0.85))
        for sh, el, hd in arms:
            S, E, D = self.P(sh), self.P(el), self.P(hd)
            limb(bm, N.lerp(S, 0.4), S, 0.3 * k, 0.28 * k, 8, False)
            limb(bm, S, E, 0.27 * k, 0.19 * k)
            limb(bm, E, D, 0.2 * k, 0.12 * k)
            ball(bm, D + (D - E).normalized() * 0.16 * k, 0.17 * k, 1, s=(1, 0.8, 1.2))
        for hip, kn, ft in legs:
            S, E, D = self.P(hip), self.P(kn), self.P(ft)
            limb(bm, S, E, 0.42 * k, 0.24 * k)
            limb(bm, E, D, 0.25 * k, 0.13 * k)
            ball(bm, E.lerp(D, 0.25), 0.24 * k, 1)                  # calf
            ball(bm, D + V((0, -0.22 * k, 0.02)), 0.17 * k, 1, s=(0.9, 1.9, 0.7))
        if skirt:
            top, bot, rt, rb = skirt
            self.drape(top, bot, rt, rb)
        if cloak:
            self.sheet(cloak, 0.28, 0.17)

    def drape(self, top, bot, rt, rb, n=11):
        A, B = self.P(top), self.P(bot)
        m = 40
        rings = []
        for j in range(7):
            t = j / 6
            c = A.lerp(B, t)
            r = rt + (rb - rt) * t
            rings.append([c + V((r * math.cos(2 * math.pi * i / m), 0.6 * r * math.sin(2 * math.pi * i / m), 0)) * (1 + (0.05 + 0.15 * t) * math.sin(n * 2 * math.pi * i / m + 2.2 * t)) + c * 0
                          for i in range(m)])
        loft(self.solid, rings, 0, False)

    def sheet(self, pts, thick=0.25, ridge=0.14):
        """A hanging cloth between two edges: pts = [left top, right top, right bottom, left bottom], with folds."""
        a, b, c, d = (self.P(q) for q in pts)
        n, k = 22, 10
        F = [[a.lerp(b, i / n).lerp(d.lerp(c, i / n), j / k) + V((0, -ridge * (1 + math.sin(i * 1.75 + j * 0.45)) , 0)) for i in range(n + 1)] for j in range(k + 1)]
        bm = self.solid
        A = [[bm.verts.new(p) for p in r] for r in F]
        B = [[bm.verts.new(p + V((0, thick, 0))) for p in r] for r in F]
        for j in range(k):
            for i in range(n):
                bm.faces.new((A[j][i], A[j][i + 1], A[j + 1][i + 1], A[j + 1][i]))
                bm.faces.new((B[j][i], B[j + 1][i], B[j + 1][i + 1], B[j][i + 1]))
        for i in range(n):
            for j, fl in ((0, 1), (k, -1)):
                bm.faces.new((A[j][i], B[j][i], B[j][i + 1], A[j][i + 1])[::fl])
        for j in range(k):
            for i, fl in ((0, -1), (n, 1)):
                bm.faces.new((A[j][i], B[j][i], B[j + 1][i], A[j + 1][i])[::fl])

    def mass(self, outline, d=0.42, lumps=260, seed=1):
        """The carved ground behind the figures: a slab in the group's outline, broken up by cloth and foliage."""
        rnd = random.Random(seed)
        pts = [self.P((x, y, 0)) for x, y in outline]
        loft(self.solid, [[p + V((0, o, 0)) for p in pts] for o in (0.15, -d)], 0, False)

        def inside(x, y):
            c = False
            for (x0, y0), (x1, y1) in zip(outline, outline[1:] + outline[:1]):
                if (y0 > y) != (y1 > y) and x < x0 + (x1 - x0) * (y - y0) / (y1 - y0):
                    c = not c
            return c
        xs, ys = [p[0] for p in outline], [p[1] for p in outline]
        n = 0
        while n < lumps:
            x, y = rnd.uniform(min(xs), max(xs)), rnd.uniform(min(ys), max(ys))
            if not inside(x, y):
                continue
            n += 1
            a = self.P((x, y, d - 0.05 + rnd.random() * 0.15))
            ang = rnd.uniform(-0.5, 0.5) + (x - self.cx) * 0.004
            L = rnd.uniform(0.35, 0.9)
            limb(self.solid, a, a + V((math.sin(ang) * L, rnd.uniform(-0.15, 0.15), -math.cos(ang) * L)), rnd.uniform(0.07, 0.17), 0.05, 5, False)

    def wing(self, root, tips, d=None):
        """Long flat feathers from the shoulder to each tip, overlapping like a fan, and a thick leading edge."""
        R = self.P(root)
        T = [self.P(q) for q in tips]
        for i, t in enumerate(T):
            u = (t - R).normalized()
            s = u.cross(V((0, 1, 0))).normalized()
            lift = V((0, -0.035 * (i % 3), 0))
            def ring(f, w, th):
                c = R.lerp(t, f) + lift
                return [c + s * w, c + V((0, -th, 0)), c - s * w, c + V((0, th, 0))]
            loft(self.thin, [ring(0.05, 0.16, 0.1), ring(0.5, 0.25, 0.13), ring(0.86, 0.21, 0.08), ring(1.0, 0.03, 0.02)], 0, False)
        limb(self.thin, R, T[0].lerp(R, 0.25), 0.24, 0.12, 7)

    def bar(self, a, b, r=0.07, m=0):
        prism(self.thin, self.P(a), self.P(b), r, r * 0.8, n=6, cap=True)

    def disc(self, c, r, d=0.18):
        p = self.P(c)
        prism(self.thin, p, p + V((0, -d, 0)), r, r * 0.9, n=18, cap=True)
        prism(self.thin, p + V((0, -d, 0)), p + V((0, -d - 0.12, 0)), r * 0.35, r * 0.15, n=10, cap=True)

    def palm(self, base, tip, w=1.0):
        A, B = self.P(base), self.P(tip)
        u = B - A
        s = u.cross(V((0, 1, 0))).normalized()
        prism(self.thin, A, B, 0.1, 0.03, n=5, cap=True)
        for i in range(2, 15):
            c = A.lerp(B, i / 15)
            for k in (-1, 1):
                e = c + s * (k * w * math.sin(math.pi * i / 16)) + u * 0.13
                loft(self.thin, [[c + u.normalized() * 0.09, c + V((0, -0.08, 0)), c - u.normalized() * 0.09, c + V((0, 0.08, 0))],
                                 [e + u.normalized() * 0.01, e + V((0, -0.01, 0)), e - u.normalized() * 0.01, e + V((0, 0.01, 0))]], 0, False)


def triumph(g):
    """Le Triomphe de 1810 (Cortot): the emperor in a long cloak, Victory crowning him, Fame with a trumpet above."""
    g.mass([(150, 110), (260, 60), (430, 60), (590, 130), (570, 260), (630, 330), (620, 520), (660, 700), (620, 930), (130, 940), (90, 780), (60, 580), (130, 420), (70, 300), (140, 250)], seed=2)
    g.figure((330, 458, 1.65), (335, 520, 1.55), (352, 640, 1.45), (355, 700, 1.45), k=1.08,
             legs=[((325, 700, 1.4), (310, 810, 1.5), (330, 890, 1.6)), ((385, 700, 1.4), (385, 800, 1.6), (405, 895, 1.75))],
             arms=[((270, 545, 1.5), (235, 615, 1.8), (175, 660, 2.0)), ((400, 545, 1.5), (420, 600, 1.9), (370, 585, 2.15))])
    g.sheet([(285, 515, 1.3), (420, 515, 1.3), (440, 780, 1.4), (255, 790, 1.4)], 0.3, 0.2)
    g.figure((500, 490, 1.35), (505, 550, 1.2), (505, 660, 1.15), (505, 720, 1.1), bare=True,
             arms=[((455, 570, 1.25), (410, 520, 1.6), (350, 425, 1.75)), ((565, 575, 1.2), (590, 660, 1.35), (560, 740, 1.5))],
             skirt=((505, 690, 1.1), (515, 930, 1.2), 0.72, 1.05))
    g.wing((540, 560, 0.5), [(660, 440, 0.6), (665, 500, 0.55), (660, 570, 0.5), (650, 640, 0.5)])
    g.figure((190, 690, 1.5), (200, 740, 1.35), (180, 820, 1.25), (175, 860, 1.2),
             legs=[((185, 860, 1.3), (280, 855, 1.85), (295, 930, 1.6))], arms=[((235, 760, 1.35), (275, 830, 1.75), (300, 850, 1.95))],
             skirt=((180, 820, 1.2), (160, 935, 1.2), 0.75, 1.15))
    g.figure((180, 525, 0.85), (190, 575, 0.75), (185, 670, 0.7), (185, 720, 0.7),
             arms=[((140, 600, 0.75), (110, 600, 1.0), (75, 560, 1.1)), ((230, 600, 0.75), (235, 650, 1.1), (180, 640, 1.2))],
             skirt=((185, 700, 0.65), (170, 900, 0.7), 0.6, 0.8))
    g.sheet([(60, 545, 0.6), (130, 520, 0.6), (200, 720, 0.8), (130, 730, 0.8)], 0.3, 0.05)          # the tablet History writes on
    g.figure((620, 705, 1.0), (590, 750, 0.9), (570, 830, 0.85), (565, 870, 0.85), legs=[((565, 870, 0.9), (620, 880, 1.2), (600, 930, 1.3))],
             arms=[((590, 775, 1.0), (560, 830, 1.35), (520, 830, 1.4))], k=0.9)
    # Fame, flying level above, blowing the trumpet to the viewer's left
    g.figure((375, 195, 1.75), (390, 250, 1.6), (385, 340, 1.4), (345, 385, 1.3), bare=False,
             arms=[((340, 260, 1.65), (270, 245, 1.9), (200, 200, 2.0)), ((445, 265, 1.6), (440, 340, 1.9), (495, 305, 2.0))])
    g.sheet([(310, 350, 1.25), (410, 350, 1.25), (230, 450, 0.75), (80, 420, 0.6)], 0.35, 0.18)
    g.limbs = None
    limb(g.solid, g.P((345, 385, 1.3)), g.P((215, 395, 1.2)), 0.5, 0.3)
    limb(g.solid, g.P((215, 395, 1.2)), g.P((120, 440, 0.9)), 0.3, 0.13)
    g.wing((420, 250, 0.9), [(590, 110, 0.9), (610, 160, 0.85), (615, 215, 0.8), (590, 265, 0.75), (540, 300, 0.7)])
    g.wing((340, 270, 0.6), [(75, 355, 0.6), (95, 300, 0.6), (140, 265, 0.55), (210, 240, 0.5)])
    g.bar((385, 225, 2.0), (70, 240, 2.05), 0.09)
    prism(g.thin, g.P((100, 238, 2.05)), g.P((62, 241, 2.05)), 0.1, 0.34, n=10, cap=True)
    g.palm((470, 300, 1.6), (330, 75, 0.9), 0.75)
    g.bar((360, 120, 1.5), (500, 330, 1.9), 0.08)
    ball(g.thin, g.P((345, 100, 1.2)), 0.4, 2, s=(1.2, 0.8, 1))
    g.sheet([(500, 330, 1.0), (620, 340, 0.8), (615, 440, 0.8), (520, 440, 1.0)], 0.25, 0.14)
    for a, b in (((260, 200, 0.6), (120, 130, 0.5)), ((280, 170, 0.6), (190, 80, 0.5)), ((420, 180, 0.6), (540, 90, 0.5)), ((450, 230, 0.6), (590, 180, 0.5))):
        g.palm(a, b, 0.6)
    g.palm((590, 690, 1.0), (600, 500, 0.8), 0.45)


def depart(g):
    """Le Départ des volontaires de 1792 (Rude), "La Marseillaise": the winged Liberty crying out over the volunteers."""
    g.mass([(190, 120), (330, 110), (470, 60), (610, 190), (645, 220), (600, 330), (640, 380), (580, 470), (620, 560), (590, 840), (190, 850), (110, 640), (110, 480), (160, 390), (100, 240), (130, 130)], seed=3)
    # the Genius of War: arm flung up, the other pointing with the sword to the viewer's left, legs striding
    g.figure((368, 190, 2.0), (375, 250, 1.85), (385, 340, 1.65), (385, 390, 1.55), k=1.1, helmet=True,
             arms=[((420, 265, 1.8), (455, 190, 2.0), (460, 85, 2.1)), ((325, 262, 1.8), (245, 235, 2.0), (150, 238, 2.05))],
             legs=[((385, 390, 1.6), (330, 415, 2.0), (290, 440, 1.5)), ((410, 390, 1.5), (460, 370, 1.9), (540, 420, 1.3))],
             skirt=((385, 340, 1.5), (365, 440, 1.3), 0.6, 0.95))
    ball(g.thin, g.P((372, 125, 1.9)), 0.3, 1, s=(1.6, 0.8, 0.8))                      # the cockerel on the helmet
    g.sheet([(390, 260, 1.4), (620, 230, 0.9), (640, 370, 0.9), (470, 420, 1.2)], 0.3, 0.22)
    g.sheet([(190, 240, 0.9), (360, 260, 1.2), (330, 420, 1.1), (200, 350, 0.9)], 0.3, 0.2)
    g.wing((405, 255, 1.2), [(610, 145, 1.0), (645, 200, 0.95), (640, 255, 0.9), (600, 300, 0.85), (550, 330, 0.8), (500, 345, 0.8), (560, 110, 0.9)])
    g.wing((355, 245, 0.9), [(420, 22, 0.8), (390, 40, 0.8), (350, 60, 0.75), (300, 90, 0.7), (270, 130, 0.7), (250, 180, 0.65)])
    g.bar((165, 238, 2.1), (75, 240, 2.1), 0.07)
    g.bar((160, 215, 2.1), (168, 262, 2.1), 0.06)
    for a, b in (((330, 420, 0.8), (105, 130, 0.7)), ((345, 400, 0.7), (135, 105, 0.6)), ((300, 440, 0.8), (90, 245, 0.7)), ((370, 360, 0.6), (200, 95, 0.55))):
        g.bar(a, b, 0.08)
        ball(g.thin, g.P(b), 0.2, 1, s=(0.7, 0.7, 1.9))
    # the bearded leader, his helmet raised, and the youth at his side
    g.figure((350, 475, 2.05), (345, 540, 1.9), (330, 630, 1.75), (325, 680, 1.7), bare=True, k=1.05,
             arms=[((285, 550, 1.85), (235, 490, 2.0), (180, 440, 1.8)), ((400, 560, 1.85), (420, 620, 2.1), (365, 660, 2.25))],
             legs=[((300, 680, 1.7), (305, 760, 2.0), (325, 835, 2.0)), ((355, 680, 1.65), (395, 745, 1.75), (385, 830, 1.8))],
             skirt=((325, 655, 1.7), (320, 730, 1.7), 0.6, 0.75))
    for i in range(14):                                                               # his beard
        ball(g.solid, g.P((335 + (i % 5) * 7, 500 + (i % 3) * 10, 2.28 - (i % 2) * 0.08)), 0.13, 1)
    g.figure((470, 485, 1.75), (465, 540, 1.65), (445, 640, 1.55), (440, 690, 1.5), bare=True, k=0.95,
             arms=[((420, 560, 1.65), (400, 630, 1.95), (430, 690, 2.0)), ((510, 560, 1.6), (510, 640, 1.9), (470, 680, 2.0))],
             legs=[((420, 690, 1.5), (390, 760, 1.8), (375, 835, 1.8)), ((465, 690, 1.5), (500, 750, 1.75), (540, 830, 1.75))])
    g.figure((570, 490, 1.35), (560, 545, 1.25), (555, 640, 1.2), (550, 700, 1.15), helmet=True,
             arms=[((520, 570, 1.25), (500, 620, 1.6), (545, 650, 1.75)), ((600, 575, 1.2), (610, 660, 1.4), (590, 700, 1.6))],
             legs=[((550, 700, 1.2), (555, 760, 1.35), (560, 830, 1.4))], skirt=((555, 640, 1.15), (570, 800, 1.2), 0.65, 0.95))
    g.disc((610, 610, 1.4), 0.85)
    g.bar((640, 720, 1.7), (510, 620, 2.0), 0.08)
    g.figure((160, 500, 1.4), (170, 550, 1.3), (180, 640, 1.2), (190, 690, 1.15), bare=True,
             arms=[((130, 565, 1.3), (110, 640, 1.65), (75, 665, 1.9)), ((215, 560, 1.35), (245, 620, 1.7), (200, 660, 1.85))],
             legs=[((165, 690, 1.2), (150, 750, 1.55), (185, 830, 1.5)), ((215, 690, 1.2), (250, 740, 1.4), (215, 835, 1.4))])
    g.bar((40, 610, 1.9), (135, 705, 1.9), 0.07)
    g.figure((265, 610, 1.55), (270, 650, 1.45), (255, 720, 1.4), (250, 750, 1.35), k=0.72,
             legs=[((240, 750, 1.4), (230, 790, 1.6), (215, 838, 1.6)), ((275, 750, 1.4), (285, 795, 1.55), (300, 838, 1.6))],
             arms=[((240, 665, 1.5), (220, 700, 1.75), (250, 720, 1.85))])
    for h in ((250, 455, 0.9), (205, 425, 0.75), (505, 465, 0.95), (420, 450, 1.0)):
        ball(g.solid, g.P(h), 0.36, 2)
        ball(g.solid, g.P((h[0], h[1] - 18, h[2])), 0.34, 2, s=(1.1, 1, 0.7))


def peace(g):
    """La Paix de 1815 (Etex): Minerva above, the warrior sheathing his sword, the ploughman and his bull, a mother and child."""
    g.mass([(230, 40), (370, 45), (520, 210), (570, 360), (610, 520), (560, 640), (590, 760), (500, 900), (110, 910), (80, 720), (60, 560), (130, 420), (130, 260)], seed=4)
    g.figure((300, 85, 1.5), (310, 140, 1.35), (320, 250, 1.1), (320, 320, 1.0), helmet=True, k=1.1,
             arms=[((265, 165, 1.35), (215, 250, 1.6), (235, 320, 1.7)), ((370, 160, 1.35), (440, 190, 1.6), (480, 130, 1.5))],
             skirt=((320, 250, 1.05), (320, 470, 0.7), 0.7, 1.1), cloak=[(330, 140, 1.0), (420, 165, 1.0), (440, 380, 0.7), (350, 400, 0.9)])
    g.figure((285, 345, 2.0), (290, 405, 1.85), (295, 500, 1.75), (295, 560, 1.7), bare=True, helmet=True, k=1.08,
             arms=[((235, 420, 1.8), (215, 500, 2.1), (280, 490, 2.3)), ((345, 420, 1.8), (370, 490, 2.1), (320, 500, 2.3))],
             legs=[((275, 560, 1.75), (245, 680, 1.95), (220, 840, 1.9)), ((320, 560, 1.75), (335, 690, 1.85), (340, 835, 1.85))])
    g.bar((270, 460, 2.35), (360, 640, 2.3), 0.09)
    g.figure((170, 420, 1.4), (175, 475, 1.3), (180, 570, 1.2), (180, 620, 1.15),
             arms=[((215, 495, 1.3), (250, 550, 1.6), (220, 590, 1.7))], skirt=((180, 580, 1.1), (160, 860, 1.1), 0.65, 0.95))
    g.figure((430, 600, 1.8), (420, 650, 1.65), (390, 720, 1.5), (385, 770, 1.45), bare=True,
             arms=[((385, 655, 1.7), (360, 730, 2.0), (420, 760, 2.15)), ((465, 670, 1.65), (520, 720, 1.9), (505, 760, 2.05))],
             legs=[((385, 770, 1.5), (480, 800, 1.95), (470, 870, 1.7)), ((370, 770, 1.4), (390, 860, 1.7), (330, 870, 1.5))])
    g.figure((120, 610, 1.3), (130, 660, 1.2), (140, 740, 1.15), (145, 780, 1.1), arms=[((165, 670, 1.25), (200, 720, 1.5), (180, 760, 1.6))],
             skirt=((140, 740, 1.1), (140, 880, 1.15), 0.65, 1.0), k=0.95)
    g.figure((195, 700, 1.6), (197, 730, 1.5), (200, 790, 1.45), (200, 815, 1.4), k=0.55, legs=[((190, 815, 1.4), (190, 840, 1.55), (185, 880, 1.55)), ((215, 815, 1.4), (220, 840, 1.55), (230, 880, 1.55))])
    # the bull's head and neck on the viewer's right
    limb(g.solid, g.P((520, 420, 0.6)), g.P((450, 310, 1.2)), 0.95, 0.6, 10)
    limb(g.solid, g.P((450, 300, 1.25)), g.P((415, 370, 1.75)), 0.52, 0.3, 10)
    for a, b in (((455, 270, 1.4), (430, 215, 1.5)), ((485, 285, 1.3), (530, 240, 1.35)), ((495, 300, 1.2), (545, 310, 1.15))):
        g.bar(a, b, 0.12)
    for a, b in (((470, 700, 0.7), (570, 480, 0.6)), ((490, 720, 0.7), (590, 560, 0.6)), ((500, 760, 0.7), (580, 660, 0.6)), ((440, 250, 0.6), (390, 60, 0.5)),
                 ((400, 220, 0.6), (330, 40, 0.5)), ((200, 330, 0.6), (130, 260, 0.5)), ((200, 400, 0.6), (90, 390, 0.5))):
        g.palm(a, b, 0.6)


def resist(g):
    """La Résistance de 1814 (Etex), from written descriptions: a young man stands his ground between his kneeling wife and
    his falling father, a horseman drops behind them, and the Spirit of the Future hovers above. Poses are our own."""
    g.mass([(200, 110), (360, 50), (500, 100), (590, 250), (570, 420), (620, 560), (560, 900), (140, 900), (70, 700), (130, 500), (90, 350), (150, 200)], seed=5)
    g.figure((310, 360, 1.95), (315, 420, 1.8), (325, 520, 1.65), (325, 580, 1.6), bare=True, k=1.12,
             arms=[((260, 430, 1.75), (200, 500, 1.95), (215, 590, 2.0)), ((375, 430, 1.75), (420, 500, 2.0), (365, 520, 2.25))],
             legs=[((300, 580, 1.65), (255, 710, 1.95), (215, 860, 1.9)), ((355, 580, 1.65), (385, 700, 1.9), (400, 860, 1.9))])
    g.sheet([(330, 420, 1.2), (420, 440, 1.0), (450, 700, 0.9), (360, 680, 1.2)], 0.3, 0.18)
    g.bar((215, 590, 2.05), (170, 820, 2.0), 0.09)
    g.figure((170, 520, 1.5), (180, 575, 1.35), (185, 680, 1.25), (180, 730, 1.2),
             arms=[((220, 595, 1.4), (270, 620, 1.9), (300, 590, 2.1))], skirt=((185, 690, 1.2), (170, 890, 1.25), 0.72, 1.1))
    g.figure((150, 700, 1.75), (152, 730, 1.65), (155, 795, 1.6), (155, 825, 1.55), k=0.55, legs=[((150, 825, 1.6), (140, 850, 1.75), (135, 890, 1.75))])
    g.figure((470, 590, 1.7), (460, 640, 1.55), (440, 720, 1.45), (440, 770, 1.4), bare=True,
             arms=[((420, 650, 1.6), (385, 700, 1.9), (360, 650, 2.0)), ((500, 660, 1.5), (545, 730, 1.65), (520, 800, 1.8))],
             legs=[((440, 770, 1.45), (510, 810, 1.9), (500, 885, 1.7))], skirt=((440, 750, 1.35), (455, 890, 1.4), 0.6, 0.95))
    limb(g.solid, g.P((520, 470, 0.7)), g.P((440, 330, 1.1)), 0.9, 0.55, 10)                     # the fallen horse
    limb(g.solid, g.P((440, 330, 1.15)), g.P((520, 300, 1.5)), 0.5, 0.25, 10)
    g.figure((530, 400, 1.3), (500, 420, 1.2), (470, 480, 1.1), (470, 520, 1.05), helmet=True, k=0.9,
             arms=[((520, 450, 1.25), (570, 500, 1.4), (580, 580, 1.45))])
    g.figure((300, 150, 1.7), (310, 205, 1.55), (330, 285, 1.35), (360, 330, 1.25),
             arms=[((265, 215, 1.6), (215, 270, 1.85), (245, 330, 2.0)), ((355, 210, 1.55), (420, 180, 1.75), (470, 115, 1.7))])
    g.sheet([(320, 300, 1.2), (420, 310, 1.1), (560, 380, 0.7), (440, 420, 0.8)], 0.3, 0.18)
    limb(g.solid, g.P((360, 330, 1.25)), g.P((500, 320, 0.9)), 0.45, 0.14)
    g.wing((350, 215, 0.9), [(570, 130, 0.8), (590, 190, 0.75), (575, 250, 0.7), (520, 285, 0.7), (510, 80, 0.75)])
    g.wing((280, 215, 0.7), [(90, 180, 0.6), (110, 120, 0.6), (150, 75, 0.55), (100, 250, 0.5)])
    for a, b in (((200, 480, 0.6), (110, 230, 0.5)), ((230, 420, 0.6), (170, 180, 0.5))):
        g.bar(a, b, 0.08)
        ball(g.thin, g.P(b), 0.2, 1, s=(0.7, 0.7, 1.9))


DEF = {"triumph": (triumph, 350, 0.01185, 19.7, 0.0133), "depart": (depart, 350, 0.01334, 20.1, 0.01495),
       "peace": (peace, 320, 0.0131, 19.6, 0.0137), "resist": (resist, 330, 0.0133, 19.6, 0.0137)}


def group(name, kind, F, u, stone, bearing, at, z):
    fn, cx, ku, z0, kz = DEF[kind]
    g = Group(cx, ku, z0, kz)
    fn(g)
    # fuse every body, cloth and lump into one carved mass, then thin it
    me = bpy.data.meshes.new(name + "_raw")
    bmesh.ops.recalc_face_normals(g.solid, faces=g.solid.faces[:])
    g.solid.to_mesh(me)
    o = bpy.data.objects.new(name + "_raw", me)
    bpy.context.scene.collection.objects.link(o)
    md = o.modifiers.new("v", "REMESH")
    md.mode, md.voxel_size = "VOXEL", 0.075
    dg = bpy.context.evaluated_depsgraph_get()
    m2 = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    o.modifiers.clear()
    o.data = m2
    md = o.modifiers.new("d", "DECIMATE")
    m2.calc_loop_triangles()
    md.ratio = min(1.0, 24000.0 / max(1, len(m2.loop_triangles)))
    dg = bpy.context.evaluated_depsgraph_get()
    m3 = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    bm = bmesh.new()
    bm.from_mesh(m3)
    bpy.data.objects.remove(o)
    tmp = bpy.data.meshes.new(name + "_thin")
    g.thin.to_mesh(tmp)
    bm.from_mesh(tmp)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    for f in bm.faces:
        f.material_index, f.smooth = 0, len(f.verts) == 3      # the fused mass is all triangles: carved, not faceted
    for f in bm.faces:                                    # out of the wall is -y here: what lies close to the wall is ground
        if min(-v.co.y for v in f.verts) < 0.62:
            f.material_index = 1
    # group space (u, -out, z) -> the face
    for v in bm.verts:
        q = v.co.copy()
        v.co = F(u + q.x, q.z, -q.y)
    done(name, bm, stone, bearing, at, z)


# ---------------------------------------------------------------- the smaller reliefs
def man(bm, F, u, z, h, d, rnd, m, lean=None):
    k = h / 1.9
    lean = rnd.uniform(-0.45, 0.45) if lean is None else lean
    sink = 0.55 if rnd.random() < 0.18 else 1.0                  # kneeling or stooping
    p = lambda du, dz, dd=0.0: F(u + du * k, z + dz * k * (sink if dz < 2.0 else 1.0), d * (0.55 + dd))
    step = rnd.uniform(0.08, 0.38)
    for s in (-1, 1):
        prism(bm, p(s * step, 0), p(s * 0.1 + lean * 0.4, 0.95), 0.085 * k, 0.15 * k, n=5, mat=m, cap=True)
    hip, neck = p(lean * 0.45, 0.9), p(lean, 1.55, 0.15)
    prism(bm, hip, neck, 0.2 * k, 0.23 * k, n=6, mat=m, cap=True)
    ball(bm, p(lean * 1.15, 1.76, 0.25), 0.15 * k, 1, m)
    for s in (-1, 1):
        e = p(lean + s * rnd.uniform(0.2, 0.55), rnd.uniform(0.9, 1.5), 0.2)
        prism(bm, p(lean + s * 0.18, 1.48, 0.15), e, 0.08 * k, 0.06 * k, n=4, mat=m, cap=True)
        prism(bm, e, p(lean + s * rnd.uniform(0.1, 0.8), rnd.uniform(0.9, 1.9), 0.3), 0.06 * k, 0.045 * k, n=4, mat=m, cap=True)
    if rnd.random() < 0.4:                                    # a skirt or cloak
        prism(bm, p(lean, 1.4, -0.2), p(lean * 0.2, 0.25, -0.15), 0.17 * k, 0.33 * k, n=6, mat=m, cap=True)
    if rnd.random() < 0.15:                                   # a round shield
        prism(bm, p(0.28, 1.15, 0.2), p(0.28, 1.15, 0.5), 0.33 * k, 0.26 * k, n=9, mat=m, cap=True)
    if rnd.random() < 0.06:                                   # a flag
        F_ = [p(-0.2, 2.5, 0.0), p(-1.0, 2.25, 0.1), p(-0.9, 1.75, 0.1), p(-0.15, 2.0, 0.0)]
        prism(bm, p(-0.2, 1.0, 0.0), p(-0.2, 2.55, 0.0), 0.03 * k, n=4, mat=m, cap=True)
        loft(bm, [F_, [q + F.n * (d * 0.25) for q in F_]], m, False)
    if rnd.random() < 0.18:                                   # a spear or flag staff
        a = rnd.uniform(-0.35, 0.35)
        prism(bm, p(0.3, 0.5, 0.2), p(0.3 + a * 1.4, 2.0, 0.2), 0.03 * k, n=4, mat=m, cap=True)


def horse(bm, F, u, z, h, d, rnd, m, s=1):
    k = h / 1.9
    p = lambda du, dz, dd=0.0: F(u + s * du * k, z + dz * k, d * (0.6 + dd))
    prism(bm, p(-0.5, 0.95), p(0.4, 1.05), 0.33 * k, 0.3 * k, n=7, mat=m, cap=True)
    ball(bm, p(-0.5, 0.95), 0.34 * k, 1, m)
    prism(bm, p(0.35, 1.1), p(0.75, 1.65, 0.15), 0.23 * k, 0.13 * k, n=6, mat=m, cap=True)
    prism(bm, p(0.72, 1.68, 0.15), p(1.05, 1.42, 0.2), 0.13 * k, 0.07 * k, n=5, mat=m, cap=True)
    for a, b, c in ((-0.55, -0.65, -0.5), (-0.35, -0.2, -0.3), (0.35, 0.6, 0.5), (0.45, 0.85, 0.95)):
        prism(bm, p(a, 0.85), p(b, 0.45), 0.09 * k, 0.06 * k, n=4, mat=m, cap=True)
        prism(bm, p(b, 0.45), p(c, 0.02), 0.06 * k, 0.045 * k, n=4, mat=m, cap=True)
    prism(bm, p(-0.75, 1.1), p(-1.05, 0.5), 0.1 * k, 0.03 * k, n=5, mat=m, cap=True)
    man(bm, F, u - s * 0.05, z + 0.62 * k, h * 0.72, d * 1.15, rnd, m)


def crowd(bm, F, u0, u1, z, h, d, m, rnd, step=None, horses=0.07):
    step = step or h * 0.22
    u = u0 + step * 0.5
    while u < u1:
        if rnd.random() < horses and u + h * 0.6 < u1 and u - h * 0.6 > u0:
            horse(bm, F, u, z, h * 0.9, d, rnd, m, rnd.choice((-1, 1)))
            u += step * 2.6
        else:
            man(bm, F, u, z, h * rnd.uniform(0.86, 1.0), d * rnd.uniform(0.75, 1.15), rnd, m)
            u += step * rnd.uniform(0.8, 1.2)


def victory(bm, F, u, z, s, m, k=1.0):
    """A winged figure lying along the curve of an arch, reaching in towards the keystone (s: +1 right of the arch)."""
    p = lambda du, dz, d: F(u + s * du * k, z + dz * k, d)
    ch, hp = p(0.0, 0.9, 0.62), p(1.25, -0.25, 0.5)
    limb(bm, hp, ch, 0.38 * k, 0.48 * k)
    ball(bm, p(-0.25, 1.65, 0.75), 0.33 * k, 2, m)
    limb(bm, p(-0.15, 1.25, 0.65), p(-1.2, 1.35, 0.75), 0.21 * k, 0.15 * k)
    limb(bm, p(-1.2, 1.35, 0.75), p(-2.3, 1.75, 0.7), 0.15 * k, 0.1 * k)
    prism(bm, p(-1.5, 1.6, 0.75), p(-3.5, 2.2, 0.75), 0.07 * k, 0.12 * k, n=6, mat=m, cap=True)
    limb(bm, hp, p(2.15, -1.45, 0.55), 0.38 * k, 0.24 * k)
    limb(bm, p(2.15, -1.45, 0.55), p(2.6, -2.7, 0.4), 0.22 * k, 0.1 * k)
    for i in range(7):
        a = math.radians(20 + i * 17)
        root = p(0.3, 1.0, 0.3)
        tip = p(0.3 + math.cos(a) * 2.4, 1.0 + math.sin(a) * 1.5 - 0.5, 0.22 + 0.02 * i)
        prism(bm, root, root.lerp(tip, 0.6), 0.12 * k, 0.24 * k, n=4, mat=m, cap=True)
        prism(bm, root.lerp(tip, 0.6), tip, 0.24 * k, 0.03, n=4, mat=m, cap=True)
    for i in range(6):                                        # drapery trailing
        prism(bm, p(0.9 + i * 0.22, 0.1 - i * 0.2, 0.5), p(1.5 + i * 0.28, -1.3 - i * 0.28, 0.18), 0.2 * k, 0.05, n=5, mat=m, cap=True)


def small_reliefs(bm, F, long, R, spring, m):
    rnd = random.Random(int(F.n.x * 3 + F.n.y * 7 + 20))
    w = F.w
    crowd(bm, F, -w + 0.1, w - 0.1, 35.55, 2.05, 0.42, m, rnd, 0.46, 0.06)                  # the great frieze
    if long:
        for u in (-14.9, 14.9):
            crowd(bm, F, u - 4.4, u + 4.4, 25.65, 3.9, 0.55, m, rnd, 0.72, 0.1)
            crowd(bm, F, u - 3.9, u + 3.9, 26.4, 3.9, 0.25, m, rnd, 1.1, 0.0)
        for s in (-1, 1):
            victory(bm, F, s * 6.4, 27.9, s, m)
        for u in (-14.9, 14.9):                                                             # carved blocks beside the meander
            F.box(bm, u - 0.5, u + 0.5, 33.6, 34.4, 0.0, 0.2, m)
    else:
        crowd(bm, F, -4.4, 4.4, 25.65, 3.9, 0.55, m, rnd, 0.72, 0.1)
        crowd(bm, F, -3.8, 3.8, 26.4, 3.9, 0.25, m, rnd, 1.1, 0.0)
        for s in (-1, 1):                                                                   # the river figures over the side arch
            victory(bm, F, s * 3.9, 17.4, s, m, 0.62)
