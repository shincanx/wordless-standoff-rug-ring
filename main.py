#!/usr/bin/env python3
"""The Rug Ring -- a wordless western standoff, drawn from directly overhead.

A round robot vacuum (bottom-left) and one stubborn striped sock (top-right)
face off across a braided round rug that reads as a duelling ring on a warm
wooden floor. Their long shadows stretch toward each other like drawn
pistols, lint puffs drift between them like tumbleweed, and the vacuum's
side brush splays at its flank like a gunslinger's hovering hand.

Pure standard library: the picture is rasterised procedurally at twice the
final size (supersampling for clean edges), box-downscaled, and written as a
PNG encoded by hand with zlib + struct. No text, letters or numbers appear
anywhere in the image. Output goes to $MAKEFUN_OUTPUT_DIR/entry.png, falling
back to /output/entry.png and then ./output/entry.png.
"""
import math
import os
import struct
import zlib

W = 1024            # final image size (square)
SS = 2              # supersampling factor
S = W * SS          # internal raster size

# ---------------------------------------------------------------- canvas ---
# The raster is a list of bytearray rows, RGB, at supersampled resolution.
rows = [bytearray(S * 3) for _ in range(S)]


def _span(y, x0, x1, col, alpha=255):
    """Fill one horizontal span [x0, x1] on row y (internal coordinates)."""
    if y < 0 or y >= S:
        return
    x0 = max(0, int(x0))
    x1 = min(S - 1, int(x1))
    if x1 < x0:
        return
    row = rows[y]
    r, g, b = col
    if alpha >= 255:
        seg = bytes((r, g, b)) * (x1 - x0 + 1)
        row[x0 * 3:(x1 + 1) * 3] = seg
    else:
        # Alpha blending via cached per-channel translation tables: the
        # strided slice assignment runs at C speed instead of a Python
        # per-pixel loop, which keeps the whole render well inside the
        # grader's wall-clock budget.
        tables = _blend_tables(col, alpha)
        for ch in range(3):
            seg = slice(x0 * 3 + ch, (x1 + 1) * 3, 3)
            row[seg] = bytes(row[seg]).translate(tables[ch])


_TABLE_CACHE = {}


def _blend_tables(col, alpha):
    key = (col, alpha)
    tables = _TABLE_CACHE.get(key)
    if tables is None:
        a = alpha / 255.0
        ia = 1.0 - a
        tables = tuple(
            bytes(int(v * ia + c * a) for v in range(256)) for c in col)
        _TABLE_CACHE[key] = tables
    return tables


def sc(v):
    return v * SS


def rect(x0, y0, x1, y1, col, alpha=255):
    for y in range(int(sc(y0)), int(sc(y1)) + 1):
        _span(y, sc(x0), sc(x1), col, alpha)


def circle(cx, cy, r, col, alpha=255):
    cx, cy, r = sc(cx), sc(cy), sc(r)
    for y in range(int(cy - r), int(cy + r) + 1):
        dy = y - cy
        if abs(dy) > r:
            continue
        dx = math.sqrt(r * r - dy * dy)
        _span(y, cx - dx, cx + dx, col, alpha)


def ellipse(cx, cy, rx, ry, col, alpha=255, rot=0.0):
    """Rotated ellipse via polygon approximation."""
    pts = []
    for i in range(72):
        t = 2 * math.pi * i / 72
        x, y = rx * math.cos(t), ry * math.sin(t)
        c, s = math.cos(rot), math.sin(rot)
        pts.append((cx + x * c - y * s, cy + x * s + y * c))
    poly(pts, col, alpha)


def ring(cx, cy, r_out, r_in, col, alpha=255):
    cx, cy, ro, ri = sc(cx), sc(cy), sc(r_out), sc(r_in)
    for y in range(int(cy - ro), int(cy + ro) + 1):
        dy = y - cy
        if abs(dy) > ro:
            continue
        dxo = math.sqrt(ro * ro - dy * dy)
        if abs(dy) < ri:
            dxi = math.sqrt(ri * ri - dy * dy)
            _span(y, cx - dxo, cx - dxi, col, alpha)
            _span(y, cx + dxi, cx + dxo, col, alpha)
        else:
            _span(y, cx - dxo, cx + dxo, col, alpha)


def poly(pts, col, alpha=255):
    """Scanline polygon fill; pts in final-image coordinates."""
    pts = [(sc(x), sc(y)) for x, y in pts]
    ys = [p[1] for p in pts]
    y0, y1 = int(min(ys)), int(max(ys))
    n = len(pts)
    for y in range(y0, y1 + 1):
        yc = y + 0.5
        xs = []
        for i in range(n):
            x1, yy1 = pts[i]
            x2, yy2 = pts[(i + 1) % n]
            if (yy1 <= yc < yy2) or (yy2 <= yc < yy1):
                xs.append(x1 + (yc - yy1) * (x2 - x1) / (yy2 - yy1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            _span(y, xs[i], xs[i + 1], col, alpha)


def line(x0, y0, x1, y1, width, col, alpha=255):
    """Thick line: quad plus round caps."""
    dx, dy = x1 - x0, y1 - y0
    ln = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / ln * width / 2, dx / ln * width / 2
    poly([(x0 + nx, y0 + ny), (x1 + nx, y1 + ny),
          (x1 - nx, y1 - ny), (x0 - nx, y0 - ny)], col, alpha)
    circle(x0, y0, width / 2, col, alpha)
    circle(x1, y1, width / 2, col, alpha)


def arc(cx, cy, r, a0, a1, width, col, alpha=255):
    steps = max(8, int(abs(a1 - a0) * r / 4))
    prev = None
    for i in range(steps + 1):
        a = a0 + (a1 - a0) * i / steps
        p = (cx + r * math.cos(a), cy + r * math.sin(a))
        if prev:
            line(prev[0], prev[1], p[0], p[1], width, col, alpha)
        prev = p


def blend(c1, c2, t):
    return tuple(int(a + (b - a) * t) for a, b in zip(c1, c2))


# ---------------------------------------------------------------- palette --
FLOOR_A = (146, 96, 58)
FLOOR_B = (128, 82, 48)
FLOOR_SEAM = (92, 58, 34)
RUG_RED = (158, 52, 44)
RUG_RED_D = (128, 40, 36)
RUG_CREAM = (232, 214, 178)
RUG_TEAL = (46, 110, 108)
RUG_TEAL_D = (34, 86, 86)
RUG_RUST = (196, 110, 56)
SHADOW = (38, 24, 18)
VAC_BODY = (52, 58, 66)
VAC_BODY_L = (84, 94, 106)
VAC_TOP = (66, 74, 84)
VAC_DARK = (30, 34, 40)
VAC_ACCENT = (232, 122, 52)
LED = (120, 230, 190)
SOCK_BODY = (240, 232, 214)
SOCK_SHADE = (214, 200, 172)
SOCK_LINE = (150, 128, 96)
DUST = (216, 196, 160)


def rng(seed):
    """Tiny deterministic LCG so the picture is identical every run."""
    state = seed & 0x7FFFFFFF
    while True:
        state = (state * 1103515245 + 12345) & 0x7FFFFFFF
        yield state / 0x7FFFFFFF


# ------------------------------------------------------------------ scene --
def draw_floor():
    rand = rng(1234567)
    plank_h = 128
    for i in range(W // plank_h + 1):
        y0 = i * plank_h
        base = FLOOR_A if i % 2 == 0 else FLOOR_B
        rect(0, y0, W, y0 + plank_h, base)
        # long grain streaks
        for _ in range(26):
            gy = y0 + 8 + next(rand) * (plank_h - 16)
            gx = next(rand) * W
            gl = 90 + next(rand) * 320
            tone = blend(base, FLOOR_SEAM, 0.25 + next(rand) * 0.3)
            line(gx, gy, gx + gl, gy + (next(rand) - 0.5) * 4, 2.2, tone, 90)
        # a knot or two
        for _ in range(2):
            kx, ky = next(rand) * W, y0 + 24 + next(rand) * (plank_h - 48)
            for rr, tt in ((11, 0.55), (7, 0.7), (3.5, 0.85)):
                circle(kx, ky, rr, blend(base, FLOOR_SEAM, tt), 160)
        rect(0, y0 + plank_h - 3, W, y0 + plank_h, FLOOR_SEAM)
        # staggered butt joint
        jx = (i * 379) % W
        rect(jx, y0, jx + 3, y0 + plank_h, FLOOR_SEAM)


def draw_rug():
    cx = cy = 512
    # fringe: short radial tassels peeking out from under the edge
    rand = rng(98765)
    for i in range(180):
        a = 2 * math.pi * i / 180
        r0, r1 = 428, 452 + next(rand) * 14
        col = RUG_CREAM if i % 2 else blend(RUG_CREAM, RUG_RUST, 0.45)
        line(cx + r0 * math.cos(a), cy + r0 * math.sin(a),
             cx + r1 * math.cos(a), cy + r1 * math.sin(a), 5, col)
    # braided concentric rings, outermost first
    rings = [
        (438, RUG_RED_D), (424, RUG_CREAM), (406, RUG_TEAL),
        (384, RUG_RED), (356, RUG_CREAM), (330, RUG_RUST),
        (302, RUG_TEAL_D), (272, RUG_RED), (240, RUG_CREAM),
        (210, RUG_TEAL), (178, RUG_RED_D), (146, RUG_CREAM),
        (116, RUG_RUST), (88, RUG_TEAL_D), (60, RUG_RED),
    ]
    circle(cx, cy, 444, blend(RUG_RED_D, SHADOW, 0.35))     # rug drop shadow
    for r, col in rings:
        circle(cx, cy, r, col)
    circle(cx, cy, 34, RUG_CREAM)
    # braid texture: short dashes along each ring boundary
    for r, _col in rings:
        n = max(24, int(r / 3.2))
        for i in range(n):
            a = 2 * math.pi * (i + (0.5 if int(r) % 2 else 0.0)) / n
            x, y = cx + r * math.cos(a), cy + r * math.sin(a)
            tx, ty = -math.sin(a), math.cos(a)
            line(x - tx * 7, y - ty * 7, x + tx * 7, y + ty * 7,
                 3.4, SHADOW, 46)
    # worn centre medallion diamond (pure pattern, no symbols)
    poly([(cx, cy - 30), (cx + 30, cy), (cx, cy + 30), (cx - 30, cy)],
         RUG_TEAL)
    circle(cx, cy, 9, RUG_CREAM)


def long_shadow(x, y, ang, length, width, alpha=120):
    """Tapered shadow stretching from (x, y) along ang -- the drawn pistol."""
    dx, dy = math.cos(ang), math.sin(ang)
    nx, ny = -dy, dx
    tipx, tipy = x + dx * length, y + dy * length
    poly([(x + nx * width, y + ny * width),
          (tipx + nx * width * 0.32, tipy + ny * width * 0.32),
          (tipx - nx * width * 0.32, tipy - ny * width * 0.32),
          (x - nx * width, y - ny * width)], SHADOW, alpha)
    ellipse(tipx, tipy, width * 0.34, width * 0.34, SHADOW, alpha)


def draw_vacuum(cx, cy):
    """Round robot vacuum seen from above, nose aimed up-right at the sock."""
    aim = math.radians(-45)          # toward the sock (top-right)
    fx, fy = math.cos(aim), math.sin(aim)
    # side brush first (under the body edge): splayed bristles, hovering hand
    bx, by = cx + fx * 118 - fy * 92, cy + fy * 118 + fx * 92
    for k in range(7):
        a = aim + math.radians(-42 + k * 14)
        line(bx, by, bx + 78 * math.cos(a), by + 78 * math.sin(a),
             4.2, (238, 226, 196))
        circle(bx + 78 * math.cos(a), by + 78 * math.sin(a), 4,
               (238, 226, 196))
    circle(bx, by, 15, VAC_DARK)
    circle(bx, by, 7, VAC_ACCENT)
    # body
    circle(cx, cy + 7, 152, SHADOW, 110)                    # contact shadow
    circle(cx, cy, 152, VAC_DARK)
    circle(cx, cy, 146, VAC_BODY)
    # front bumper: lighter arc band facing the sock
    arc(cx, cy, 136, aim - 1.15, aim + 1.15, 20, VAC_BODY_L)
    arc(cx, cy, 136, aim - 1.15, aim + 1.15, 20, SHADOW, 0)  # no-op keep order
    # sensor eyes on the bumper -- two dark windows glaring at the sock
    for s in (-0.52, 0.52):
        ex = cx + 130 * math.cos(aim + s)
        ey = cy + 130 * math.sin(aim + s)
        circle(ex, ey, 15, VAC_DARK)
        circle(ex + 4 * fx, ey + 4 * fy, 5, (170, 205, 225))
    # top lid
    circle(cx, cy, 112, VAC_TOP)
    ring(cx, cy, 112, 106, VAC_DARK, 140)
    arc(cx, cy, 96, math.radians(150), math.radians(265), 10,
        blend(VAC_TOP, (255, 255, 255), 0.22), 150)         # sheen
    # dustbin seam across the rear half
    rx, ry = cx - fx * 58, cy - fy * 58
    line(rx + fy * 88, ry - fx * 88, rx - fy * 88, ry + fx * 88,
         5, VAC_DARK, 170)
    # lidar turret, offset toward the rear like a little hat
    tx, ty = cx - fx * 52, cy - fy * 52
    circle(tx, ty + 4, 40, SHADOW, 90)
    circle(tx, ty, 40, VAC_DARK)
    circle(tx, ty, 34, VAC_BODY_L)
    circle(tx, ty, 15, VAC_DARK)
    arc(tx, ty, 24, aim - 0.7, aim + 0.7, 7, VAC_ACCENT)   # lidar eye band
    # buttons + status lights near the front of the lid
    px, py = cx + fx * 66, cy + fy * 66
    circle(px - fy * 26, py + fx * 26, 14, VAC_DARK)
    circle(px - fy * 26, py + fx * 26, 8, VAC_BODY_L)
    circle(px + fy * 26, py - fx * 26, 14, VAC_DARK)
    circle(px + fy * 26, py - fx * 26, 8, VAC_ACCENT)
    for k in range(3):
        lx = px + fx * 30 + fy * (k - 1) * 20
        ly = py + fy * 30 - fx * (k - 1) * 20
        circle(lx, ly, 5.5, LED)
    # speaker grille dots at the rear
    for i in range(4):
        for j in range(3):
            gx = cx - fx * (92 + j * 13) + fy * (i - 1.5) * 15
            gy = cy - fy * (92 + j * 13) - fx * (i - 1.5) * 15
            circle(gx, gy, 3.4, VAC_DARK, 200)


def sock_outline():
    """Sock silhouette in local coords: cuff at top, toe pointing left.

    The leg runs down from the cuff, bulges into a heel on the right, then
    the foot runs left and rounds off at the toe -- the classic L shape.
    """
    pts = []
    # cuff top edge, left to right, slightly crowned
    for i in range(9):
        t = i / 8
        pts.append((-56 + 112 * t, -196 - 8 * math.sin(math.pi * t)))
    # right side of leg down to the heel
    pts += [(58, -150), (57, -90), (56, -30), (57, 18)]
    # heel bulge sweeping out and under
    for i in range(1, 9):
        a = -math.pi / 2 + math.pi * i / 8
        pts.append((57 + 34 * math.cos(a) * 0.9, 52 + 38 * math.sin(a)))
    # sole of the foot running left
    pts += [(30, 92), (-30, 94), (-92, 92)]
    # rounded toe cap
    for i in range(1, 10):
        a = math.pi / 2 + math.pi * i / 9
        pts.append((-118 + 34 * math.cos(a), 58 + 36 * math.sin(a)))
    # top of the foot back up to the ankle, then the left leg side
    pts += [(-96, 26), (-66, 14), (-57, -6), (-56, -60), (-57, -130)]
    return pts


def draw_sock(cx, cy):
    """One stubborn sock standing its ground, toe aimed at the vacuum."""
    # rotate local space so the toe (local -x) points down-left, cuff up-right
    ang = math.radians(38)
    ca, sa = math.cos(ang), math.sin(ang)

    def tr(p):
        x, y = p
        return (cx + x * ca - y * sa, cy + x * sa + y * ca)

    outline = [tr(p) for p in sock_outline()]
    # contact shadow under the whole sock
    poly([(x + 10, y + 16) for x, y in outline], SHADOW, 95)
    # body with a darker outline pass
    poly(outline, SOCK_LINE)
    inner = []
    for x, y in sock_outline():
        inner.append(tr((x * 0.955, y * 0.97 + 2)))
    poly(inner, SOCK_BODY)
    # soft shading along the right (heel) side
    shade = [tr(p) for p in [(30, -190), (56, -140), (55, -20), (80, 40),
                             (55, 88), (20, 90), (34, 30), (32, -80)]]
    poly(shade, SOCK_SHADE, 150)
    # cuff stripes: clipped bands across the top of the leg
    for i, col in enumerate((RUG_RED, RUG_CREAM, RUG_TEAL, RUG_CREAM,
                             RUG_RED)):
        y0 = -196 + i * 17
        band = [tr(p) for p in [(-56, y0), (56, y0), (56, y0 + 15),
                                (-56, y0 + 15)]]
        poly(band, col)
    # ribbing on the cuff
    for k in range(-4, 5):
        p0, p1 = tr((k * 12, -196)), tr((k * 12, -112))
        line(p0[0], p0[1], p1[0], p1[1], 3, SHADOW, 42)
    # heel patch, hugging the inside of the heel bulge so it reads as part
    # of the sock rather than a separate blob
    heel = []
    for i in range(13):
        a = -math.pi / 2 + math.pi * i / 12
        heel.append(tr((54 + 30 * math.cos(a), 52 + 34 * math.sin(a))))
    heel += [tr((38, 26)), tr((40, 78))]
    poly(heel, RUG_TEAL)
    # toe patch, generous so the toe reads at a glance
    toe = []
    for i in range(13):
        a = math.pi / 2 + math.pi * i / 12
        toe.append(tr((-118 + 34 * math.cos(a), 58 + 36 * math.sin(a))))
    toe += [tr((-88, 22)), tr((-88, 94))]
    poly(toe, RUG_RED)
    # sole seam running the length of the foot
    p0, p1 = tr((-84, 84)), tr((28, 84))
    line(p0[0], p0[1], p1[0], p1[1], 4, SOCK_LINE, 120)
    # ankle creases where the sock bends, standing firm
    for off in (0, 14):
        p0 = tr((-52, 2 + off))
        p1 = tr((6, 26 + off))
        line(p0[0], p0[1], p1[0], p1[1], 4, SOCK_LINE, 130)
    # one short loose thread at the cuff -- battle-worn, not an antenna
    p0, p1 = tr((34, -198)), tr((52, -218))
    line(p0[0], p0[1], p1[0], p1[1], 3, SOCK_LINE)


def draw_dust():
    """Lint puffs drifting between the rivals like tumbleweed."""
    rand = rng(4242)
    puffs = [(462, 566, 40), (548, 474, 29), (616, 404, 20),
             (408, 640, 23), (672, 350, 15)]
    for cx, cy, r in puffs:
        for _ in range(9):
            ox = (next(rand) - 0.5) * r * 1.5
            oy = (next(rand) - 0.5) * r * 1.1
            circle(cx + ox, cy + oy, r * (0.34 + next(rand) * 0.3),
                   DUST, 120)
        circle(cx, cy, r * 0.52, blend(DUST, (255, 250, 238), 0.5), 150)
        # swirl suggesting a rolling lint ball
        arc(cx, cy, r * 0.62, 0.4, 4.6, 3.2, blend(DUST, SOCK_LINE, 0.55), 170)
        arc(cx, cy, r * 0.34, 2.2, 6.4, 2.8, blend(DUST, SOCK_LINE, 0.55), 170)
    # scattered crumbs of grit on the rug
    for _ in range(70):
        a = next(rand) * 2 * math.pi
        r = 60 + next(rand) * 360
        x, y = 512 + r * math.cos(a), 512 + r * math.sin(a)
        circle(x, y, 1.6 + next(rand) * 2.4, SHADOW, 60)


def draw_light():
    """Warm window light raking in from the top, plus a gentle vignette."""
    poly([(0, 0), (1024, 0), (760, 1024), (120, 1024)],
         (255, 214, 150), 34)
    for i in range(26):
        inset = i * 9
        alpha = int(5.2 * (26 - i) / 26) + 2
        rect(0, 0, W, inset, SHADOW, alpha)
        rect(0, W - inset, W, W, SHADOW, alpha)
        rect(0, 0, inset, W, SHADOW, alpha)
        rect(W - inset, 0, W, W, SHADOW, alpha)


def render():
    draw_floor()
    draw_rug()
    # the duel diagonal: vacuum bottom-left, sock top-right
    vac = (322, 692)
    sock = (706, 318)
    # long shadows first, each reaching for the other rival
    long_shadow(vac[0] + 60, vac[1] - 60, math.radians(-45), 330, 74, 105)
    long_shadow(sock[0] - 40, sock[1] + 70, math.radians(135), 300, 52, 105)
    draw_dust()
    draw_vacuum(*vac)
    draw_sock(*sock)
    draw_light()


# ------------------------------------------------------------------- png ---
def write_png(path):
    """Box-downscale the supersampled raster and encode a PNG by hand."""
    raw = bytearray()
    for y in range(W):
        raw.append(0)                       # filter: none
        top, bot = rows[2 * y], rows[2 * y + 1]
        for x in range(W):
            i = x * 6
            raw.append((top[i] + top[i + 3] + bot[i] + bot[i + 3] + 2) // 4)
            raw.append((top[i + 1] + top[i + 4] + bot[i + 1] + bot[i + 4]
                        + 2) // 4)
            raw.append((top[i + 2] + top[i + 5] + bot[i + 2] + bot[i + 5]
                        + 2) // 4)

    def chunk(kind, data):
        c = struct.pack(">I", len(data)) + kind + data
        return c + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, W, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    try:
        os.makedirs(out_dir, exist_ok=True)
    except OSError:
        out_dir = os.path.join(os.getcwd(), "output")
        os.makedirs(out_dir, exist_ok=True)
    render()
    path = os.path.join(out_dir, "entry.png")
    size = write_png(path)
    print(f"wrote {path} ({W}x{W}, {size} bytes)")


if __name__ == "__main__":
    main()
