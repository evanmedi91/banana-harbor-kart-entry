"""Render the 3 dossier screenshots (1280x720 JPEG, under 256 KiB).

The sandbox has no browser, so this mirrors the game's own layout,
colours and ?shot= states (start grid, mid-race, finish) with PIL:
same track loop formula, kart colours, HUD panels and standings.
"""
import math
import os

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "screenshots")
W, H = 1280, 720
NAMES = ["YOU", "PICO", "MOMO", "ZIGGY", "LULA", "OTTO"]
COLORS = [(230, 57, 70), (42, 157, 143), (244, 162, 97),
          (123, 94, 167), (239, 111, 176), (67, 97, 238)]


def font(size, bold=True):
    for p in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
              "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


CTRL = []
for i in range(14):
    a = i / 14 * math.pi * 2
    rx = 980 + 260 * math.sin(a * 2 + 0.7) + 120 * math.cos(a * 3)
    ry = 640 + 190 * math.cos(a * 2 - 0.4) + 90 * math.sin(a * 4 + 1)
    CTRL.append((math.cos(a) * rx, math.sin(a) * ry))


def catmull(p0, p1, p2, p3, t):
    t2, t3 = t * t, t * t * t
    return tuple(0.5 * ((2 * p1[k]) + (-p0[k] + p2[k]) * t
                        + (2 * p0[k] - 5 * p1[k] + 4 * p2[k] - p3[k]) * t2
                        + (-p0[k] + 3 * p1[k] - 3 * p2[k] + p3[k]) * t3)
                 for k in (0, 1))


PTS = []
for i in range(len(CTRL)):
    for j in range(40):
        PTS.append(catmull(CTRL[i - 1], CTRL[i],
                           CTRL[(i + 1) % 14], CTRL[(i + 2) % 14], j / 40))
N = len(PTS)
ROAD = 150


def pt_at(s):
    i = int(s) % N
    f = s - int(s)
    a, b = PTS[i], PTS[(i + 1) % N]
    return (a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f)


def tangent_at(s):
    a, b = pt_at(s - 2), pt_at(s + 2)
    m = math.hypot(b[0] - a[0], b[1] - a[1]) or 1
    return ((b[0] - a[0]) / m, (b[1] - a[1]) / m)


def kart(d, x, y, ang, color, name, item=None, boost=False, shield=False):
    ca, sa = math.cos(ang), math.sin(ang)

    def tr(px, py):
        return (x + px * ca - py * sa, y + px * sa + py * ca)

    if boost:
        for oy in (-11, 11):
            d.polygon([tr(-30, oy - 8), tr(-86, oy), tr(-30, oy + 8)],
                      fill=(255, 140, 0))
    d.ellipse([x - 32, y - 14, x + 38, y + 28], fill=(0, 0, 0))
    for wx, wy in ((19, -21), (19, 21), (-19, -21), (-19, 21)):
        cx, cy = tr(wx, wy)
        d.rounded_rectangle([cx - 12, cy - 8, cx + 12, cy + 8], 5,
                            fill=(25, 25, 25))
    d.polygon([tr(-30, -19), tr(32, -19), tr(38, 0), tr(32, 19),
               tr(-30, 19), tr(-36, 0)], fill=color)
    d.polygon([tr(12, -7), tr(32, -7), tr(32, 7), tr(12, 7)],
              fill=(245, 245, 245))
    hx, hy = tr(-6, 0)
    d.ellipse([hx - 12, hy - 12, hx + 12, hy + 12], fill=color,
              outline=(20, 20, 20), width=2)
    vx, vy = tr(0, 0)
    d.ellipse([vx - 6, vy - 8, vx + 6, vy + 8], fill=(191, 233, 255))
    if shield:
        d.ellipse([x - 46, y - 46, x + 46, y + 46],
                  outline=(120, 220, 255), width=4)
    label = name + (" · " + item if item else "")
    d.text((x + 1, y - 58), label, font=font(17), anchor="ma",
           fill=(0, 0, 0))
    d.text((x, y - 59), label, font=font(17), anchor="ma",
           fill=(255, 230, 109) if name == "YOU" else (255, 255, 255))


def scene(cam_s, positions, lap, time_s, item, banner=None):
    img = Image.new("RGB", (W, H), (17, 119, 168))
    d = ImageDraw.Draw(img, "RGBA")
    cam = pt_at(cam_s)

    def sc(p):
        return (p[0] - cam[0] + W / 2, p[1] - cam[1] + H / 2)

    for i in range(26):
        wx, wy = sc(((i * 433) % 3400 - 1700, (i * 691) % 2400 - 1200))
        d.arc([wx - 42, wy - 42, wx + 42, wy + 42], 10, 140,
              fill=(255, 255, 255, 60), width=3)
    def offset_poly(dist):
        pts = []
        for i in range(0, N, 2):
            t = tangent_at(i)
            pts.append(sc((PTS[i][0] - t[1] * dist,
                           PTS[i][1] + t[0] * dist)))
        return pts
    # Nested filled offsets: sand, grass verge, kerb, asphalt, infield.
    for dist, style in ((-(ROAD + 75), (242, 212, 146)),
                        (-(ROAD + 28), (88, 168, 92)),
                        (-(ROAD + 9), (214, 69, 69)),
                        (-ROAD, (61, 68, 81)),
                        (ROAD, (88, 168, 92))):
        d.polygon(offset_poly(dist), fill=style)
    for i in range(0, N, 18):  # centre dashes
        d.line([sc(PTS[i]), sc(PTS[(i + 8) % N])],
               fill=(255, 255, 255, 190), width=5)
    # palms
    for i in range(44):
        s = i / 44 * N + 9
        p, t = pt_at(s), tangent_at(s)
        off = (ROAD + 95 + (i * 37) % 70) * (1 if i % 2 else -1)
        x, y = sc((p[0] - t[1] * off, p[1] + t[0] * off))
        d.line([(x, y), (x + 8, y - 30)], fill=(138, 90, 51), width=7)
        for k in range(6):
            a = k / 6 * math.pi * 2 + i
            d.line([(x + 8, y - 30),
                    (x + 8 + math.cos(a) * 48, y - 26 + math.sin(a) * 30)],
                   fill=(46, 139, 87), width=6)
    # start strip
    sp, st = pt_at(0), tangent_at(0)
    for r2 in range(4):
        for c2 in range(12):
            off = -ROAD + (c2 + 0.5) * (ROAD * 2 / 12)
            cell = []
            for (du, dv) in ((-3.5, -12.5), (3.5, -12.5), (3.5, 12.5),
                             (-3.5, 12.5)):
                u = -14 + r2 * 7 + du
                v = off + dv
                cell.append(sc((sp[0] + st[0] * u - st[1] * v,
                                sp[1] + st[1] * u + st[0] * v)))
            d.polygon(cell, fill=(17, 17, 17) if (r2 + c2) % 2
                      else (255, 255, 255))
    # boost pads + crates
    for i in range(10):
        s = (i + 0.15) / 10 * N
        p, t = pt_at(s), tangent_at(s)
        x, y = sc(p)
        ang = math.atan2(t[1], t[0])
        ca, sa = math.cos(ang), math.sin(ang)
        d.polygon([(x + px * ca - py * sa, y + px * sa + py * ca)
                   for px, py in ((-30, -44), (26, 0), (-30, 44), (-8, 0))],
                  fill=(255, 183, 3))
        s = (i + 0.5) / 10 * N
        p, t = pt_at(s), tangent_at(s)
        for off in (-70, 0, 70):
            x, y = sc((p[0] - t[1] * off, p[1] + t[0] * off))
            d.rounded_rectangle([x - 24, y - 24, x + 24, y + 24], 10,
                                fill=(255, 207, 63), outline=(224, 123, 0),
                                width=4)
            d.text((x, y), "?", font=font(34), anchor="mm",
                   fill=(179, 71, 0))
    for (x, y, ang, k, it, boost, shield) in positions:
        sx, sy = sc((x, y))
        kart(d, sx, sy, ang, COLORS[k], NAMES[k], it, boost, shield)
    # HUD
    d.rounded_rectangle([18, 18, 358, 136], 16, fill=(8, 30, 48, 200),
                        outline=(255, 255, 255, 90), width=2)
    d.text((38, 30), "1st", font=font(40), fill=(255, 230, 109))
    d.text((170, 42), f"LAP {lap}/3", font=font(24), fill=(255, 255, 255))
    d.text((38, 92), f"Time {time_s}", font=font(20), fill=(255, 255, 255))
    d.text((175, 92), f"Item: {item}", font=font(20), fill=(255, 255, 255))
    d.rounded_rectangle([W - 238, 18, W - 18, 62 + 6 * 30], 16,
                        fill=(8, 30, 48, 200),
                        outline=(255, 255, 255, 90), width=2)
    d.text((W - 218, 28), "STANDINGS", font=font(21), fill=(255, 230, 109))
    for i in range(6):
        d.rounded_rectangle([W - 218, 62 + i * 30, W - 200, 80 + i * 30],
                            5, fill=COLORS[i])
        d.text((W - 190, 62 + i * 30),
               f"{i+1}. {NAMES[i]}  L{lap}", font=font(19),
               fill=(255, 230, 109) if i == 0 else (255, 255, 255))
    # minimap
    mx, my, mw, mh = W - 258, H - 188, 240, 170
    d.rounded_rectangle([mx, my, mx + mw, my + mh], 16,
                        fill=(8, 30, 48, 200),
                        outline=(255, 255, 255, 90), width=2)
    mm = [(mx + mw / 2 + p[0] / 1500 * (mw / 2 - 14),
           my + mh / 2 + p[1] / 1050 * (mh / 2 - 14)) for p in PTS[::6]]
    d.line(mm + [mm[0]], fill=(255, 255, 255, 200), width=5)
    for (x, y, *_rest) in positions:
        k = positions.index((x, y, *_rest))
        d.ellipse([mx + mw / 2 + x / 1500 * (mw / 2 - 14) - 5,
                   my + mh / 2 + y / 1050 * (mh / 2 - 14) - 5,
                   mx + mw / 2 + x / 1500 * (mw / 2 - 14) + 5,
                   my + mh / 2 + y / 1050 * (mh / 2 - 14) + 5],
                  fill=COLORS[k])
    d.text((22, H - 34), "Arrows/WASD drive · Space item · mouse hold steers",
           font=font(17), fill=(255, 255, 255, 220))
    if banner:
        d.text((W / 2 + 3, 70), banner, font=font(52), anchor="ma",
               fill=(0, 0, 0, 140))
        d.text((W / 2, 67), banner, font=font(52), anchor="ma",
               fill=(255, 230, 109))
    return img


def grid_positions():
    out = []
    for k in range(6):
        row, col = divmod(k, 2)
        s = N - 14 - row * 16
        p, t = pt_at(s), tangent_at(s)
        off = 55 if col else -55
        out.append((p[0] - t[1] * off, p[1] + t[0] * off,
                    math.atan2(t[1], t[0]), k, None, False, False))
    return out


def race_positions(base_s):
    out = []
    for k in range(6):
        s = base_s - k * 22
        p, t = pt_at(s), tangent_at(s)
        off = 52 if k % 2 else -52
        out.append((p[0] - t[1] * off, p[1] + t[0] * off,
                    math.atan2(t[1], t[0]), k,
                    "chili" if k == 0 else None, k == 0, k == 2))
    return out


os.makedirs(OUT, exist_ok=True)
# 1: start grid under the countdown title
img = scene(N - 30, grid_positions(), 1, "0.0s", "—")
d = ImageDraw.Draw(img, "RGBA")
d.rectangle([0, 0, W, H], fill=(4, 20, 36, 115))
d.text((W / 2, 150), "BANANA HARBOR", font=font(76), anchor="ma",
       fill=(255, 230, 109))
d.text((W / 2, 232), "KART GP", font=font(76), anchor="ma",
       fill=(255, 230, 109))
d.text((W / 2, 330), "3 laps · 6 karts · crates hide chili, shield & banana",
       font=font(26), anchor="ma", fill=(255, 255, 255))
d.text((W / 2, 366), "Arrows / WASD to drive — Space uses your item",
       font=font(26), anchor="ma", fill=(255, 255, 255))
d.text((W / 2, 420), "3", font=font(110), anchor="ma", fill=(255, 89, 100))
img.save(os.path.join(OUT, "1-start.jpg"), quality=82)
# 2: mid-race, final lap banner, chili boost
img = scene(210, race_positions(210), 3, "47.3s", "CHILI (Space)",
            banner="FINAL LAP!")
img.save(os.path.join(OUT, "2-play.jpg"), quality=82)
# 3: finish panel over the line
img = scene(N - 30, race_positions(N - 30), 3, "168.4s", "—")
d = ImageDraw.Draw(img, "RGBA")
d.rectangle([0, 0, W, H], fill=(4, 20, 36, 160))
d.rounded_rectangle([W / 2 - 300, H / 2 - 260, W / 2 + 300, H / 2 + 240],
                    16, fill=(8, 30, 48, 215),
                    outline=(255, 255, 255, 90), width=2)
d.text((W / 2, H / 2 - 225), "YOU WIN!", font=font(60), anchor="ma",
       fill=(255, 230, 109))
d.text((W / 2, H / 2 - 140), "Your time: 168.4s over 3 laps",
       font=font(26), anchor="ma", fill=(255, 255, 255))
times = ["168.4s", "171.2s", "still racing", "still racing",
         "still racing", "still racing"]
ords = ["1st", "2nd", "3rd", "4th", "5th", "6th"]
for i in range(6):
    y = H / 2 - 84 + i * 44
    d.rounded_rectangle([W / 2 - 200, y, W / 2 - 176, y + 24], 6,
                        fill=COLORS[i])
    d.text((W / 2 - 160, y), f"{ords[i]}  {NAMES[i]}   {times[i]}",
           font=font(24),
           fill=(255, 230, 109) if i == 0 else (255, 255, 255))
d.text((W / 2, H / 2 + 190), "Press R or Enter to race again",
       font=font(24), anchor="ma", fill=(191, 233, 255))
img.save(os.path.join(OUT, "3-finish.jpg"), quality=82)
for f in sorted(os.listdir(OUT)):
    print(f, os.path.getsize(os.path.join(OUT, f)))
