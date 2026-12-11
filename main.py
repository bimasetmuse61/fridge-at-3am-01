#!/usr/bin/env python3
"""One Image: The Fridge at 3 A.M.

Draws ONE PNG (1024x1024) of a fridge's secret night life, stdlib only.
The scene: at 3 a.m. the leftovers hold a meeting on the bottom shelf,
the milk carton stands guard with a flashlight, a bitten cake slice
pretends it was never touched, and the pickles play poker.
No text in the image; the story is told by the food itself.

Writes to /output/entry.png (or ./output/entry.png when /output is absent).
"""

import math
import os
import struct
import zlib

W = 1024
H = 1024

# ---------------------------------------------------------------- canvas
buf = bytearray(W * H * 3)


def _blend(i, r, g, b, a):
    if a >= 1.0:
        buf[i] = r
        buf[i + 1] = g
        buf[i + 2] = b
    elif a > 0.0:
        ia = 1.0 - a
        buf[i] = int(r * a + buf[i] * ia)
        buf[i + 1] = int(g * a + buf[i + 1] * ia)
        buf[i + 2] = int(b * a + buf[i + 2] * ia)


def px(x, y, color, a=1.0):
    if 0 <= x < W and 0 <= y < H:
        _blend((y * W + x) * 3, color[0], color[1], color[2], a)


def rect(x, y, w, h, color, a=1.0):
    x0 = max(0, int(x))
    y0 = max(0, int(y))
    x1 = min(W, int(x + w))
    y1 = min(H, int(y + h))
    r, g, b = color
    for yy in range(y0, y1):
        base = yy * W * 3
        for xx in range(x0, x1):
            _blend(base + xx * 3, r, g, b, a)


def circle(cx, cy, rad, color, a=1.0):
    r, g, b = color
    rad = int(rad)
    for yy in range(max(0, cy - rad), min(H, cy + rad + 1)):
        dy = yy - cy
        dx = int(math.sqrt(max(0, rad * rad - dy * dy)))
        base = yy * W * 3
        for xx in range(max(0, cx - dx), min(W, cx + dx + 1)):
            _blend(base + xx * 3, r, g, b, a)


def ellipse(cx, cy, rx, ry, color, a=1.0):
    r, g, b = color
    rx = int(rx)
    ry = int(ry)
    for yy in range(max(0, cy - ry), min(H, cy + ry + 1)):
        dy = (yy - cy) / ry
        dx = int(rx * math.sqrt(max(0.0, 1.0 - dy * dy)))
        base = yy * W * 3
        for xx in range(max(0, cx - dx), min(W, cx + dx + 1)):
            _blend(base + xx * 3, r, g, b, a)


def poly(points, color, a=1.0):
    """Scanline fill of a simple polygon."""
    r, g, b = color
    ys = [p[1] for p in points]
    y0 = max(0, int(min(ys)))
    y1 = min(H - 1, int(max(ys)) + 1)
    n = len(points)
    for yy in range(y0, y1 + 1):
        xs = []
        for i in range(n):
            x1, y1p = points[i]
            x2, y2p = points[(i + 1) % n]
            if (y1p <= yy < y2p) or (y2p <= yy < y1p):
                t = (yy - y1p) / (y2p - y1p)
                xs.append(x1 + t * (x2 - x1))
        xs.sort()
        base = yy * W * 3
        for k in range(0, len(xs) - 1, 2):
            xa = max(0, int(xs[k]))
            xb = min(W, int(xs[k + 1]) + 1)
            for xx in range(xa, xb):
                _blend(base + xx * 3, r, g, b, a)


def line(x0, y0, x1, y1, color, width=1, a=1.0):
    steps = int(max(abs(x1 - x0), abs(y1 - y0))) + 1
    rad = width // 2
    for i in range(steps + 1):
        t = i / steps
        x = int(x0 + (x1 - x0) * t)
        y = int(y0 + (y1 - y0) * t)
        if rad <= 0:
            px(x, y, color, a)
        else:
            circle(x, y, rad, color, a)


def rrect(x, y, w, h, rad, color, a=1.0):
    """Filled rounded rectangle."""
    rect(x + rad, y, w - 2 * rad, h, color, a)
    rect(x, y + rad, w, h - 2 * rad, color, a)
    circle(x + rad, y + rad, rad, color, a)
    circle(x + w - rad, y + rad, rad, color, a)
    circle(x + rad, y + h - rad, rad, color, a)
    circle(x + w - rad, y + h - rad, rad, color, a)


# ---------------------------------------------------------------- faces
def eyes(cx, cy, dx, dy, look=(0, 0), size=7, closed=False):
    """Two eyes at (cx-dx, cy+dy) and (cx+dx, cy+dy)."""
    if closed:
        for ex in (cx - dx, cx + dx):
            line(ex - size, cy + dy, ex + size, cy + dy, (40, 30, 25), 3)
        return
    for ex in (cx - dx, cx + dx):
        circle(ex, cy + dy, size, (255, 255, 255))
        circle(ex + look[0], cy + dy + look[1], size // 2 + 1, (30, 25, 20))


def mouth(cx, cy, w, kind="smile"):
    if kind == "smile":
        for t in range(0, 13):
            ang = math.pi * (0.15 + 0.7 * t / 12)
            px(int(cx + math.cos(ang) * w), int(cy + math.sin(ang) * w * 0.6),
               (40, 30, 25))
            px(int(cx + math.cos(ang) * w), int(cy + math.sin(ang) * w * 0.6) + 1,
               (40, 30, 25))
    elif kind == "o":
        circle(cx, cy, w // 2, (40, 30, 25))
    elif kind == "flat":
        line(cx - w, cy, cx + w, cy, (40, 30, 25), 3)
    elif kind == "worried":
        for t in range(0, 13):
            ang = math.pi * (1.15 - 0.7 * t / 12)
            px(int(cx + math.cos(ang) * w), int(cy - math.sin(ang) * w * 0.6),
               (40, 30, 25))


# ---------------------------------------------------------------- background
def background():
    # vertical gradient: lit top -> dark bottom
    top = (38, 54, 82)
    bot = (10, 15, 28)
    for yy in range(H):
        t = yy / (H - 1)
        r = int(top[0] + (bot[0] - top[0]) * t)
        g = int(top[1] + (bot[1] - top[1]) * t)
        b = int(top[2] + (bot[2] - top[2]) * t)
        base = yy * W * 3
        for xx in range(W):
            buf[base + xx * 3] = r
            buf[base + xx * 3 + 1] = g
            buf[base + xx * 3 + 2] = b
    # warm bulb glow, centre (512, 120)
    bx, by = 512, 120
    for yy in range(0, 700):
        dy = yy - by
        for xx in range(W):
            dx = xx - bx
            d2 = dx * dx + dy * dy
            if d2 < 520 * 520:
                d = math.sqrt(d2)
                f = max(0.0, 1.0 - d / 520.0) ** 2 * 0.55
                i = (yy * W + xx) * 3
                buf[i] = min(255, int(buf[i] + 235 * f))
                buf[i + 1] = min(255, int(buf[i + 1] + 185 * f))
                buf[i + 2] = min(255, int(buf[i + 2] + 110 * f))
    # fridge frame
    rect(0, 0, W, 34, (4, 6, 12))
    rect(0, 0, 34, H, (4, 6, 12))
    rect(W - 34, 0, 34, H, (4, 6, 12))
    rect(0, H - 30, W, 30, (4, 6, 12))
    # side-wall shading
    rect(34, 34, 26, H - 64, (22, 32, 52), 0.6)
    rect(W - 60, 34, 26, H - 64, (16, 24, 42), 0.6)
    # vignette: darken corners
    for yy in range(H):
        for xx in (0, 1):
            pass
    for yy in range(0, H, 1):
        dy = min(yy, H - 1 - yy) / (H / 2)
        for xx in range(0, W, 1):
            dx = min(xx, W - 1 - xx) / (W / 2)
            m = min(dx, dy)
            if m < 0.12:
                f = (0.12 - m) / 0.12 * 0.35
                i = (yy * W + xx) * 3
                buf[i] = int(buf[i] * (1 - f))
                buf[i + 1] = int(buf[i + 1] * (1 - f))
                buf[i + 2] = int(buf[i + 2] * (1 - f))


def shelf(y):
    rect(60, y, 904, 14, (44, 58, 82))
    rect(60, y, 904, 4, (92, 110, 145))
    rect(60, y + 14, 904, 6, (12, 18, 34), 0.7)


def bulb():
    # fixture + glowing bulb
    rect(472, 34, 80, 16, (70, 80, 100))
    circle(512, 92, 34, (255, 226, 150), 0.25)
    circle(512, 92, 24, (255, 236, 180), 0.45)
    circle(512, 92, 16, (255, 248, 220))
    circle(512, 92, 16, (255, 248, 220))
    # light rays
    for ang in (-55, -30, -8, 15, 38, 60):
        a = math.radians(ang + 90)
        line(512, 100, int(512 + math.cos(a) * 110), int(100 + math.sin(a) * 110),
             (255, 230, 160), 2, 0.06)


def clock():
    cx, cy, r = 884, 150, 48
    circle(cx, cy, r + 5, (20, 26, 40))
    circle(cx, cy, r, (240, 238, 225))
    for h in range(12):
        a = math.radians(h * 30)
        x1 = cx + int(math.cos(a) * (r - 6))
        y1 = cy + int(math.sin(a) * (r - 6))
        x2 = cx + int(math.cos(a) * (r - 13))
        y2 = cy + int(math.sin(a) * (r - 13))
        line(x1, y1, x2, y2, (40, 40, 50), 3)
    # hands at 3:00 -> hour hand right, minute hand up
    line(cx, cy, cx + 26, cy, (30, 30, 40), 5)
    line(cx, cy, cx, cy - 34, (30, 30, 40), 4)
    circle(cx, cy, 5, (200, 60, 50))


# ---------------------------------------------------------------- top shelf
def egg_carton():
    # carton box
    rrect(120, 252, 220, 78, 14, (196, 164, 120))
    rect(120, 252, 220, 16, (214, 184, 138))
    # four sleeping eggs
    for i, ex in enumerate((158, 208, 258, 308)):
        ellipse(ex, 236, 26, 34, (250, 246, 235))
        ellipse(ex, 236, 26, 34, (250, 246, 235))
        # closed sleepy eyes
        line(ex - 11, 232, ex - 2, 232, (60, 50, 40), 3)
        line(ex + 2, 232, ex + 11, 232, (60, 50, 40), 3)
        # tiny blanket edge
        rect(ex - 26, 258, 52, 10, (150, 90, 110), 0.9)
    # "Z" floating above one egg (sleep symbol, not text)
    line(330, 196, 352, 196, (180, 200, 230), 4)
    line(352, 196, 330, 216, (180, 200, 230), 4)
    line(330, 216, 352, 216, (180, 200, 230), 4)


def jam_jar():
    rrect(430, 210, 110, 120, 18, (150, 30, 40))
    rrect(430, 210, 110, 120, 18, (190, 45, 55), 0.85)
    rect(438, 196, 94, 20, (200, 170, 60))
    rect(438, 196, 94, 6, (230, 200, 90))
    rrect(452, 252, 66, 44, 8, (245, 240, 220))
    circle(485, 274, 10, (190, 45, 55))
    # jam face: sleepy, lid askew
    eyes(485, 240, 14, 0, (0, 1), 6)


def butter_dish():
    ellipse(770, 330, 110, 16, (20, 28, 46), 0.6)
    rrect(700, 272, 140, 52, 10, (245, 220, 90))
    rrect(700, 272, 140, 18, 10, (250, 235, 130))
    eyes(770, 296, 22, 0, (2, 0), 7)
    mouth(770, 308, 8, "flat")


# ---------------------------------------------------------------- middle shelf
def cake_slice():
    # plate
    ellipse(210, 560, 130, 18, (20, 28, 46), 0.6)
    ellipse(210, 552, 118, 16, (235, 235, 240))
    # cake wedge: a slice with a slanted top, point at the left
    poly([(115, 552), (310, 552), (310, 458), (200, 424), (115, 478)],
         (235, 130, 150))
    # sponge layer
    poly([(115, 552), (310, 552), (310, 512), (115, 512)], (250, 235, 225))
    # frosting along the slanted top
    poly([(115, 478), (200, 424), (310, 458), (310, 482), (200, 448),
          (115, 500)], (255, 245, 240))
    # cherry on top
    circle(200, 410, 14, (200, 30, 45))
    line(200, 398, 212, 386, (60, 140, 60), 4)
    # BITE taken out of the slice's right edge (the lie: "never touched")
    circle(312, 486, 20, (26, 36, 56))
    circle(300, 500, 8, (26, 36, 56))
    # guilty face: eyes glancing sideways, worried mouth, sweat drop
    eyes(205, 505, 24, 0, (4, 0), 9)
    mouth(205, 528, 10, "worried")
    circle(252, 478, 6, (170, 220, 255))
    poly([(252, 466), (258, 480), (246, 480)], (170, 220, 255))
    # fork leaning on the plate, crumbs leading away
    line(330, 500, 352, 552, (200, 200, 205), 5)
    line(330, 500, 324, 486, (200, 200, 205), 4)
    line(330, 500, 336, 486, (200, 200, 205), 4)
    for cx, cy in ((368, 556), (388, 560), (410, 556)):
        circle(cx, cy, 3, (235, 130, 150))


def pickle_poker():
    # table
    ellipse(690, 560, 120, 14, (20, 28, 46), 0.6)
    ellipse(690, 528, 110, 26, (120, 70, 40))
    rect(682, 528, 16, 30, (90, 55, 30))
    # cards on the table
    for (cx, cy, ang) in ((650, 512, -18), (690, 506, 4), (730, 512, 20)):
        poly([(cx - 16, cy - 22), (cx + 16, cy - 22), (cx + 16, cy + 22),
              (cx - 16, cy + 22)], (245, 244, 235))
        circle(cx, cy, 6, (200, 40, 50))
    # chips
    for i, col in enumerate(((220, 60, 60), (60, 120, 220), (240, 200, 60))):
        circle(756 + i * 4, 520 - i * 2, 8, col)
        circle(756 + i * 4, 520 - i * 2, 8, (255, 255, 255), 0.25)
    # three pickles around the table
    pickle_char(590, 470, 34, 46, look=(-2, 1))
    pickle_char(690, 440, 36, 50, look=(0, 2))
    pickle_char(792, 470, 34, 46, look=(2, 1))
    # pickle jar behind, lid off, one pickle climbing out
    rrect(830, 430, 90, 130, 16, (120, 160, 90), 0.9)
    rrect(830, 430, 90, 130, 16, (150, 190, 110), 0.55)
    ellipse(875, 432, 45, 10, (200, 220, 160))
    pickle_char(876, 400, 26, 36, look=(0, 2))


def pickle_char(cx, cy, rx, ry, look=(0, 0)):
    ellipse(cx, cy, rx, ry, (90, 150, 60))
    ellipse(cx, cy, rx, ry, (110, 175, 75), 0.7)
    # bumps
    for bx, by in ((-rx + 8, -ry // 2), (rx - 8, -ry // 3), (-rx + 10, ry // 3),
                   (rx - 10, ry // 2), (0, -ry + 6)):
        circle(cx + bx, cy + by, 5, (80, 135, 55))
    eyes(cx, cy - 6, rx // 2 - 4, 0, look, 7)
    mouth(cx, cy + 16, 9, "smile")


# ---------------------------------------------------------------- bottom shelf
def leftover_tub(x, y, w, h, body, lid, look, speaker=False):
    rrect(x, y, w, h, 16, body)
    rrect(x - 4, y - 14, w + 8, 22, 10, lid)
    rect(x - 4, y - 14, w + 8, 7, (255, 255, 255), 0.25)
    eyes(x + w // 2, y + h // 2 - 6, w // 5, 0, look, 8)
    if speaker:
        mouth(x + w // 2, y + h // 2 + 18, 10, "o")
        # little spoon held up like a gavel
        line(x + w - 6, y - 6, x + w + 14, y - 44, (210, 210, 215), 5)
        ellipse(x + w + 16, y - 50, 9, 12, (210, 210, 215))
    else:
        mouth(x + w // 2, y + h // 2 + 18, 9, "smile")


def leftovers_meeting():
    # little round table (bottle cap)
    ellipse(330, 800, 130, 14, (20, 28, 46), 0.6)
    ellipse(330, 768, 96, 22, (150, 40, 50))
    ellipse(330, 764, 96, 20, (190, 60, 70))
    # four tubs in a circle around the table
    leftover_tub(150, 690, 96, 92, (230, 120, 50), (250, 150, 80), (-2, 0))
    leftover_tub(268, 648, 100, 96, (40, 150, 140), (70, 190, 180), (0, 1),
                 speaker=True)
    leftover_tub(396, 690, 96, 92, (190, 60, 70), (230, 90, 100), (2, 0))
    leftover_tub(282, 736, 96, 64, (140, 90, 180), (175, 120, 210), (0, -1))
    # candle on the table edge, drawn last so it stays visible in front
    rect(252, 724, 12, 40, (245, 240, 220))
    circle(258, 716, 7, (255, 200, 60))
    circle(258, 716, 7, (255, 230, 140), 0.6)
    circle(258, 712, 4, (255, 250, 220))
    # tiny crumbs on the table edge
    for cx, cy in ((248, 776), (414, 778)):
        circle(cx, cy, 3, (240, 220, 160))


def milk_guard():
    # flashlight beam cone toward the meeting
    poly([(812, 700), (560, 640), (560, 760)], (255, 240, 150), 0.16)
    poly([(812, 700), (640, 668), (640, 732)], (255, 240, 150), 0.16)
    # carton body
    poly([(800, 800), (920, 800), (920, 620), (860, 560), (800, 620)],
         (245, 245, 248))
    poly([(800, 800), (920, 800), (920, 700), (800, 700)], (210, 225, 245))
    # roof / cap
    poly([(800, 620), (860, 560), (920, 620), (860, 600)], (200, 210, 225))
    rect(848, 540, 24, 22, (60, 120, 200))
    rect(848, 540, 24, 6, (90, 150, 230))
    # label stripe
    rect(800, 660, 120, 34, (220, 60, 60))
    ellipse(860, 677, 12, 12, (255, 255, 255))
    # alert eyes + stern mouth
    eyes(860, 640, 24, 0, (-3, 0), 9)
    line(836, 622, 852, 626, (40, 30, 25), 4)
    line(884, 622, 868, 626, (40, 30, 25), 4)
    mouth(860, 742, 10, "flat")
    # arm holding flashlight
    line(806, 700, 780, 716, (245, 245, 248), 10)
    circle(776, 718, 12, (60, 60, 70))
    circle(770, 718, 7, (255, 240, 150))
    # shadow
    ellipse(860, 802, 80, 10, (10, 14, 26), 0.6)


def sleeping_carrot():
    # bottom of the fridge: a carrot asleep on the floor
    poly([(120, 930), (300, 918), (300, 946), (120, 950)], (230, 120, 40))
    poly([(300, 918), (340, 906), (340, 952), (300, 946)], (200, 95, 30))
    for lx, ly in ((330, 900), (348, 912), (330, 928)):
        line(340, 922, lx, ly, (70, 160, 70), 5)
    line(150, 928, 162, 928, (60, 50, 40), 3)
    line(180, 926, 192, 926, (60, 50, 40), 3)
    # crumbs
    for cx, cy in ((560, 940), (600, 928), (640, 944)):
        circle(cx, cy, 4, (200, 180, 140))


# ---------------------------------------------------------------- PNG encode
def write_png(path, data):
    def chunk(typ, payload):
        c = struct.pack(">I", len(payload)) + typ + payload
        c += struct.pack(">I", zlib.crc32(typ + payload) & 0xFFFFFFFF)
        return c

    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw += data[y * stride:(y + 1) * stride]
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", ihdr)
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    background()
    bulb()
    clock()
    shelf(330)
    shelf(560)
    shelf(800)
    egg_carton()
    jam_jar()
    butter_dish()
    cake_slice()
    pickle_poker()
    leftovers_meeting()
    milk_guard()
    sleeping_carrot()
    out = "/output/entry.png"
    if not os.path.isdir("/output"):
        out = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                           "output", "entry.png")
    size = write_png(out, buf)
    print(f"wrote {out} {W}x{H} {size} bytes")


if __name__ == "__main__":
    main()
