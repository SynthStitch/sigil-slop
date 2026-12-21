#!/usr/bin/env python3
"""Sigil engine: turns a word into a stroke network built on two real sigil traditions.

1. Kamea tracing (Agrippa / Western ceremonial magic): letters become numbers, and the sigil is the
   path that visits those numbers on a grid. Start is marked with a ring, the end with a bar (here: a thorn).
2. The CCRU Numogram as the grid's grammar:
   - letters -> numbers with AQ (Alphanumeric Qabbala: 0-9 = 0-9, A=10 ... Z=35), digitally reduced to a zone 0-9
   - zones sit on the phone-keypad layout (7 8 9 / 4 5 6 / 1 2 3, 0 below), as CCRU's zone notes describe
   - syzygies (zone pairs summing to 9: 9::0 8::1 7::2 6::3 5::4) become thick melted walls (closed cells)
   - currents (larger - smaller of each syzygy: -> 9, 7, 5, 3, 1) become tapered blades flowing to that zone
   - gates (n(n+1)/2, digit-summed: 0->0 1->1 2->3 3->6 4->1 5->6 6->3 7->1 8->9 9->9) become long sweeping
     tendrils; a gate that returns to its own zone becomes a closed loop (a hole)
3. Bilateral mirror symmetry, as in neo-tribal / cybersigilism.

Output: JSON list of strokes {"pts": [[x, y], ...], "taper": b, "sc": radius scale}, in scene units where
the frame is 2 tall and 2*aspect wide (centre 0,0).
    python3 sigil_engine.py WORD ASPECT SEED OUT.json [--mirror] [--png PREVIEW.png W H]
"""
import json, math, random, sys, subprocess

def aq(ch):
    if ch.isdigit():
        return int(ch)
    if ch.isalpha():
        return ord(ch.upper()) - 55            # A=10 ... Z=35
    return None

def droot(n):
    return 0 if n == 0 else 1 + (n - 1) % 9

SYZ = {n: 9 - n for n in range(10)}
CURRENT = {n: abs(n - (9 - n)) for n in range(10)}                       # zone -> current target
GATE = {n: droot(n * (n + 1) // 2) for n in range(10)}                    # zone -> gate target
KEYPAD = {7: (-1, 1), 8: (0, 1), 9: (1, 1), 4: (-1, 0), 5: (0, 0), 6: (1, 0),
          1: (-1, -1), 2: (0, -1), 3: (1, -1), 0: (0, -2)}

def catmull(P, per=24, closed=False):
    if closed:
        P = P[-1:] + P + P[:2]
    else:
        P = [(2 * P[0][0] - P[1][0], 2 * P[0][1] - P[1][1])] + P + [(2 * P[-1][0] - P[-2][0], 2 * P[-1][1] - P[-2][1])]
    out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for k in range(per):
            t = k / per
            out.append(tuple(0.5 * ((2 * p1[j]) + (-p0[j] + p2[j]) * t + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t * t
                                    + (-p0[j] + 3 * p1[j] - 3 * p2[j] + p3[j]) * t ** 3) for j in (0, 1)))
    out.append(P[-2] if not closed else out[0])
    return out

def build(word, aspect, seed, mirror):
    rng = random.Random(seed * 7919 + sum(ord(c) for c in word))
    vals = [v for v in (aq(c) for c in word) if v is not None]
    zones = [droot(v) for v in vals]
    total = sum(vals)
    # grid: keypad stretched to the frame, nudged per zone so it never reads as a grid
    sx = min(0.62 * aspect, 0.55) if not mirror else min(0.42 * aspect, 0.42)
    sy = 0.6
    pos = {}
    for z, (gx, gy) in KEYPAD.items():
        if mirror:
            gx = abs(gx) * 0.9 + 0.35          # fold onto the right half; the mirror makes the left
        pos[z] = (gx * sx + rng.uniform(-0.07, 0.07), gy * sy + 0.18 + rng.uniform(-0.07, 0.07))
    strokes = []
    def add(pts, taper, sc):
        strokes.append({"pts": [list(p) for p in pts], "taper": taper, "sc": sc})
    def bend(a, b, amt):
        mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        dx, dy = b[0] - a[0], b[1] - a[1]
        return (mx - dy * amt, my + dx * amt)

    # 1. kamea path: trace the word's zones; repeated zones make a small loop
    path = []
    for i, z in enumerate(zones):
        p = pos[z]
        if path and z == zones[i - 1]:
            r = 0.09
            path += [(p[0] + r, p[1] + r), (p[0] + 2 * r, p[1]), (p[0] + r, p[1] - r)]
        path.append(p)
    if len(path) >= 2:
        main = catmull(path)
        add(main, 0.0, 1.35)
        # start ring
        sx0, sy0 = path[0]
        ring = [(sx0 + 0.075 * math.cos(t), sy0 + 0.075 * math.sin(t)) for t in (2 * math.pi * k / 10 for k in range(10))]
        add(catmull(ring, 10, closed=True), 0.0, 0.9)
        # end bar -> thorn continuing the last direction
        (ax, ay), (bx, by) = main[-6], main[-1]
        d = math.hypot(bx - ax, by - ay) or 1
        ux, uy = (bx - ax) / d, (by - ay) / d
        add(catmull([(bx, by), (bx + ux * 0.18 - uy * 0.04, by + uy * 0.18 + ux * 0.04), (bx + ux * 0.38 - uy * 0.12, by + uy * 0.38 + ux * 0.12)]), 1.3, 1.5)

    used = sorted(set(zones))
    # 2. syzygy walls: bulging double arcs make a closed cell between each visited zone and its twin
    for z in used:
        t = SYZ[z]
        if z < t:
            a, b = pos[z], pos[t]
            add(catmull([a, bend(a, b, 0.28), b]), 0.0, 1.1)
            add(catmull([a, bend(a, b, -0.22), b]), 0.0, 1.0)
    # 3. currents: tapered blades from each visited syzygy toward its current zone
    for z in used:
        c = CURRENT[z]
        if c in (z, SYZ[z]):
            continue                              # Warp/Plex currents fold onto themselves: handled as loops
        a, b = pos[z], pos[c]
        add(catmull([a, bend(a, b, rng.uniform(0.15, 0.3)), (b[0] * 0.92 + a[0] * 0.08, b[1] * 0.92 + a[1] * 0.08)]), 1.2, 1.25)
    # 4. gates: long tendrils out of the frame; self-gates become loops
    for z in used:
        g = GATE[z]
        a = pos[z]
        if g == z:
            r = 0.11 + 0.02 * (z % 3)
            loop = [(a[0] + r * 1.4 * math.cos(t), a[1] + r * 0.8 * math.sin(t) - r * 0.4) for t in (2 * math.pi * k / 8 for k in range(8))]
            add(catmull(loop, 12, closed=True), 0.0, 0.9)
            continue
        b = pos[g]
        dx, dy = b[0] - a[0], b[1] - a[1]
        far = (b[0] + dx * 1.6 + rng.uniform(-0.2, 0.2), b[1] + dy * 1.6 + rng.uniform(-0.2, 0.2))
        add(catmull([a, bend(a, b, rng.uniform(-0.35, 0.35)), b, far]), 1.6, 1.0)
    # 5. small hooked barbs at the visited zones (the tribal thorn vocabulary), count from the AQ total
    for k in range(3 + total % 5):
        z = used[k % len(used)]
        a = pos[z]
        ang = rng.uniform(0, 2 * math.pi)
        L = rng.uniform(0.16, 0.3)
        side = rng.choice((-1, 1))
        pts = [a]
        for i in range(1, 6):
            ang += side * 0.25
            pts.append((pts[-1][0] + math.cos(ang) * L / 5, pts[-1][1] + math.sin(ang) * L / 5))
        add(catmull(pts), 1.3, 1.1)
    if mirror:
        strokes += [{"pts": [[-x, y] for x, y in s["pts"]], "taper": s["taper"], "sc": s["sc"]} for s in strokes]
    return strokes, zones, total

def preview(strokes, aspect, path, W, H, thick=0.018):
    import numpy as np
    img = np.zeros((H, W), np.float32)
    yy, xx = np.mgrid[0:H, 0:W]
    for s in strokes:
        pts = s["pts"]; n = len(pts)
        dense = []
        for p, q in zip(pts, pts[1:]):
            m = max(1, int(math.hypot(q[0] - p[0], q[1] - p[1]) / 0.004))
            dense += [(p[0] + (q[0] - p[0]) * j / m, p[1] + (q[1] - p[1]) * j / m) for j in range(m)]
        n = len(dense)
        for i, (x, y) in enumerate(dense[::2]):
            t = 2 * i / max(n - 1, 1)
            r = thick * s["sc"] * (1 - min(t, 1)) ** s["taper"] if s["taper"] else thick * s["sc"]
            px = (x / aspect + 1) / 2 * W; py = (1 - y) / 2 * H; rp = max(r / 2 * H, 0.7)
            x0, x1, y0, y1 = int(max(px - rp - 1, 0)), int(min(px + rp + 2, W)), int(max(py - rp - 1, 0)), int(min(py + rp + 2, H))
            if x0 >= x1 or y0 >= y1:
                continue
            d = np.hypot(xx[y0:y1, x0:x1] - px, yy[y0:y1, x0:x1] - py)
            img[y0:y1, x0:x1] = np.maximum(img[y0:y1, x0:x1], np.clip(rp - d + 0.5, 0, 1))
    raw = ((1 - img) * 255).astype(np.uint8).tobytes()
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "gray", "-s", f"{W}x{H}", "-i", "-", path],
                   input=raw, check=True)

if __name__ == "__main__":
    a = sys.argv[1:]
    word, aspect, seed, out = a[0], float(a[1]), int(a[2]), a[3]
    mirror = "--mirror" in a
    strokes, zones, total = build(word, aspect, seed, mirror)
    json.dump(strokes, open(out, "w"))
    print(f"{word}: AQ {total} -> zones {zones}, {len(strokes)} strokes")
    if "--png" in a:
        i = a.index("--png")
        preview(strokes, aspect, a[i + 1], int(a[i + 2]), int(a[i + 3]))
