"""Two-color football-crest keychain generator.

python3 keychain/make_keychain.py [css|ca|all]
(needs: pip install shapely trimesh svgelements manifold3d mapbox_earcut matplotlib scipy)

Colored base (shield + outline + key-ring tab) with the crest's details raised on top in a second color.
  css  CS Sfaxien, black + white      -> stl/css_keychain_*
  ca   Club Africain, red + white     -> stl/ca_keychain_*
  brand  Brand of Sacrifice (Berserk), black + red, cut-out shape -> stl/brand_keychain_*
  est  Esperance Sportive de Tunis, black + white (from the Illustrator file) -> stl/est_keychain_*
  est_flat  the same crest with a flat top: white inlaid flush in the black (needs a multi-color unit, e.g. CFS)
  moon  moon with sigil, black + white (from a black/white image) -> stl/moon_keychain_*
  sleep  Sleep Token sigil + crescent moon, black + white, 3.6 mm (rebuilt from a mockup photo) -> stl/sleep_keychain_*
  mafia  gangster bust in a fedora, black + white (from a grey-on-black image) -> stl/mafia_keychain_*
  flame  red flame devil, black cut-out base + red relief -> stl/flame_keychain_*
  lorenzo  Lorenzo logo with dragon, black disc + white relief -> stl/lorenzo_keychain_*
  lorenzo_tag  the same logo as a name tag: base follows the letters, ring on the left, tall white letters
  kratos  Kratos (God of War), white base + black lines + red mark, 3 colors (from a photo of a print)
Each writes <prefix>_<base>_base.stl, <prefix>_<top>_relief.stl, <prefix>_single_color.stl,
<prefix>_2color.3mf and images/<prefix>_preview.png.
"""
import os
import sys
import zipfile
import manifold3d
import numpy as np
import svgelements as se
import trimesh
from shapely import affinity
from shapely.geometry import LineString, Point, Polygon, box
from shapely.geometry.polygon import orient
from shapely.ops import unary_union

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

# --- parameters (mm) ---
SHIELD_H = 50.0      # height of the crest itself
BORDER = 1.2         # base-color outline around the crest (3 lines with a 0.4 nozzle)
BASE_T = 3.2         # base thickness (16 layers at 0.2)
TAB_R = 5.0          # key-ring tab outer radius
HOLE_R = 2.25        # key-ring hole radius (4.5 mm hole)
MIN_STROKE = 0.42    # thinnest line the nozzle prints reliably
ARABIC_GROW = 0.12   # extra width per side for the thin Arabic letters
CURVE_TOL = 0.05     # curve flattening step (svg units)


def rings_of(path):
    """Flatten a path into closed rings, starting a new ring at every move and close."""
    rings, cur = [], []
    after_close = False

    def flush():
        nonlocal cur
        if len(cur) >= 3:
            rings.append(np.array(cur))
        cur = []

    for seg in path.segments():
        if isinstance(seg, se.Move):
            flush()
            cur = [(seg.end.x, seg.end.y)]
            continue
        if isinstance(seg, se.Close):
            flush()
            cur = [(seg.end.x, seg.end.y)] if seg.end is not None else []
            after_close = True
            continue
        if after_close and isinstance(seg, se.Line):
            # the Arabic dots are drawn as "z l<jump> ...": the jump is a pen-up, not an edge
            cur = [(seg.end.x, seg.end.y)]
            after_close = False
            continue
        after_close = False
        n = 1 if isinstance(seg, se.Line) else max(int(seg.length() / CURVE_TOL), 4)
        for t in np.linspace(0, 1, n + 1)[1:]:
            p = seg.point(t)
            cur.append((p.x, p.y))
    flush()
    return rings


def shape_of(path):
    # the logo uses fill-rule evenodd
    g = Polygon()
    for r in rings_of(path):
        g = g.symmetric_difference(Polygon(r).buffer(0))
    return g


def crest_transform(shield):
    """svg y points down: flip, then scale so the crest is SHIELD_H tall, centered, top edge at y=0."""
    s = SHIELD_H / (shield.bounds[3] - shield.bounds[1])
    ref = affinity.scale(shield, s, -s, origin=(0, 0)).bounds
    dx, dy = -(ref[0] + ref[2]) / 2, -ref[3]
    return lambda g: affinity.translate(affinity.scale(g, s, -s, origin=(0, 0)), dx, dy)


def clean(g):
    """Drop slivers narrower than the nozzle can print."""
    r = MIN_STROKE / 2 * 0.9
    return g.buffer(-r).buffer(r)


def crest_css():
    """CS Sfaxien: white shield, black field with the stripes, white CSS and Arabic name on top."""
    paths = [e for e in se.SVG.parse(os.path.join(HERE, "cs_sfaxien_logo.svg")).elements() if isinstance(e, se.Path)]
    shapes = [shape_of(p) for p in paths]
    tf = crest_transform(shapes[0])
    shield, black, text = tf(shapes[0]), tf(shapes[1]), tf(unary_union(shapes[2:]))
    # the Arabic name sits in the top band, CSS letters below it
    band_bottom = -SHIELD_H * 0.17
    parts = list(getattr(text, "geoms", [text]))
    arabic = unary_union([p for p in parts if p.centroid.y > band_bottom])
    css = unary_union([p for p in parts if p.centroid.y <= band_bottom])
    arabic = arabic.buffer(ARABIC_GROW, join_style="round")
    white = unary_union([clean(shield.difference(black)), clean(css), arabic])
    return shield, white


def crest_ca():
    """Club Africain: paint the shapes in document order, tracking the red area."""
    svg = se.SVG.parse(os.path.join(HERE, "club_africain_logo.svg"))
    clip = shape_of(se.Path(svg.get_element_by_id("SVGID_1_")))  # clip of the red stripes
    red, shield = Polygon(), None
    for e in svg.elements():
        if not isinstance(e, se.Shape):
            continue
        if e.fill is None or e.fill.value is None:
            # stroke-only outline of the striped area
            g = clip.exterior.buffer(e.stroke_width / 2)
            is_red = True
        else:
            g = shape_of(se.Path(e))
            is_red = str(e.fill).lower() != "#ffffff"
        if e.id == "path4":  # outer white border: its outside ring is the crest silhouette
            shield = Polygon(max(getattr(g, "geoms", [g]), key=lambda p: p.area).exterior)
        if isinstance(e, se.Rect):
            g = g.intersection(clip)
        red = red.union(g) if is_red else red.difference(g)
    tf = crest_transform(shield)
    shield = tf(shield)
    return shield, shield.difference(tf(red))


def _isect(p, d, q, e):
    """Intersection of the lines p + t*d and q + s*e."""
    return p + np.linalg.solve(np.array([d, -e]).T, q - p)[0] * d


def thick_polyline(pts, widths, tips=(0, 0)):
    """Centerline polyline -> polygon with one width per segment, mitred joins and pointed ends."""
    pts = [np.array(p, float) for p in pts]
    dirs = [(b - a) / np.linalg.norm(b - a) for a, b in zip(pts, pts[1:])]
    nors = [np.array([-d[1], d[0]]) for d in dirs]
    sides = []
    for sgn in (1, -1):
        line = [pts[0] + sgn * nors[0] * widths[0] / 2]
        for i in range(1, len(pts) - 1):
            line.append(_isect(pts[i] + sgn * nors[i - 1] * widths[i - 1] / 2, dirs[i - 1],
                               pts[i] + sgn * nors[i] * widths[i] / 2, dirs[i]))
        line.append(pts[-1] + sgn * nors[-1] * widths[-1] / 2)
        sides.append(line)
    ring = list(sides[0])
    if tips[1]:
        ring.append(pts[-1] + dirs[-1] * tips[1])
    ring += sides[1][::-1]
    if tips[0]:
        ring.append(pts[0] - dirs[0] * tips[0])
    return Polygon(ring).buffer(0)


def roughen(g, seed=7, amp=0.09, corr=0.45, bite_every=2.5, bite_depth=(0.12, 0.35), bite_w=(0.3, 0.7)):
    """Hand-carved edge: smooth random wobble plus small chips, pushed inward (mm)."""
    rng = np.random.default_rng(seed)
    step = 0.05

    def ring_xy(line):
        n = max(int(line.length / step), 16)
        pts = np.array([line.interpolate(t).coords[0] for t in np.linspace(0, line.length, n, endpoint=False)])
        nxt, prv = np.roll(pts, -1, 0), np.roll(pts, 1, 0)
        tang = nxt - prv
        out = np.c_[tang[:, 1], -tang[:, 0]]  # right-hand normal = out of the material (orient(g, 1))
        out /= np.linalg.norm(out, axis=1)[:, None]
        noise = rng.normal(size=n)
        k = np.exp(-0.5 * (np.arange(-3 * int(corr / step), 3 * int(corr / step) + 1) * step / corr) ** 2)
        noise = np.convolve(np.r_[noise[-len(k):], noise, noise[:len(k)]], k / k.sum(), "same")[len(k):-len(k)]
        d = noise / noise.std() * amp - amp
        s_pos = np.arange(n) * step
        for _ in range(int(line.length / bite_every)):
            c, w, dep = rng.uniform(0, line.length), rng.uniform(*bite_w), rng.uniform(*bite_depth)
            dist = np.abs((s_pos - c + line.length / 2) % line.length - line.length / 2)
            d -= dep * np.clip(1 - dist / (w / 2), 0, None)
        return pts + out * d[:, None]

    polys = []
    for p in getattr(g, "geoms", [g]):
        p = orient(p, 1)
        polys.append(Polygon(ring_xy(p.exterior), [ring_xy(i) for i in p.interiors]).buffer(0))
    return unary_union(polys)


def crest_brand():
    """Brand of Sacrifice, rebuilt as strokes measured from the hand-drawn reference (2x pixel coords)."""
    P = dict(TL=(236, 108), UL=(85, 270), LR=(544, 668), BOT=(306, 913), LL=(81, 652), UR=(535, 284), TR=(384, 118))
    WS, WX, WU, WL = 40, 38, 44, 62  # stem, X, upper arms, lower V
    loop = thick_polyline([P["TL"], P["UL"], P["LR"], P["BOT"], P["LL"], P["UR"], P["TR"]],
                          [WU, WX, WL, WL, WX, WU], tips=(22, 22))
    stem = thick_polyline([(315, 95), (307, 900)], [WS], tips=(57, 0))
    sym = unary_union([loop, stem])
    tf = crest_transform(sym)
    sym = tf(sym)
    return sym, roughen(sym)


def thicken(g, r):
    """Widen the thin lines of g (narrower than 2r) to about 2r.

    The thin parts are what an opening removes. Each one only grows by what it is missing (its mean width is
    estimated from area and perimeter), so lines already close to 2r stay as they are. Small leftovers at
    corners are skipped, so corners stay sharp instead of growing blobs.
    """
    thin = g.difference(g.buffer(-0.95 * r).buffer(0.95 * r))
    grown = []
    for p in getattr(thin, "geoms", [thin]):
        if p.is_empty or p.area < 2 * r * r:
            continue
        x0, y0, x1, y1 = p.bounds
        if max(x1 - x0, y1 - y0) < 3 * r:
            continue
        mean_w = 2 * p.area / p.length
        grow = r - mean_w / 2
        if grow > 0.01:
            grown.append(p.buffer(grow))
    return unary_union([g] + grown)


def _bezier(p0, p1, p2, p3, n=12):
    t = np.linspace(0, 1, n + 1)[1:, None]
    return (1 - t) ** 3 * p0 + 3 * (1 - t) ** 2 * t * p1 + 3 * (1 - t) * t ** 2 * p2 + t ** 3 * p3


def parse_ai3(fn):
    """Adobe Illustrator 3 (text PostScript) -> painted items in drawing order.

    Each item: dict(kind="fill"|"stroke", cmyk, width (pt), rings=[N x 2 arrays]). Fill + stroke paths ("b")
    give a fill item and, when the outline color differs, a stroke item marked outline=True (the border of
    a filled shape, e.g. an eye). Compound paths (*u .. *U) are one fill (even-odd).
    """
    items, fill, stroke, width = [], (0, 0, 0, 1), (0, 0, 0, 1), 1.0
    sub, cur, compound, started = [], [], None, False

    def end_sub():
        nonlocal cur
        if len(cur) >= 2:
            sub.append(np.array(cur))
        cur = []

    for line in open(fn, encoding="latin-1"):
        t = line.split()
        if not t:
            continue
        if t[0] == "%%EndSetup":
            started = True
            continue
        if not started or t[0].startswith("%"):
            continue
        op = t[-1]
        try:
            v = [float(x) for x in t[:-1]]
        except ValueError:
            continue
        if op == "k" and len(v) == 4:
            fill = tuple(v)
        elif op == "K" and len(v) == 4:
            stroke = tuple(v)
        elif op == "w" and len(v) == 1:
            width = v[0]
        elif op == "m":
            end_sub()
            cur = [tuple(v)]
        elif op in ("l", "L"):
            cur.append(tuple(v))
        elif op in ("c", "C", "v", "V", "y", "Y"):
            p0 = np.array(cur[-1])
            if op in "cC":
                c1, c2, p3 = np.array(v[0:2]), np.array(v[2:4]), np.array(v[4:6])
            elif op in "vV":
                c1, c2, p3 = p0, np.array(v[0:2]), np.array(v[2:4])
            else:
                c1, c2, p3 = np.array(v[0:2]), np.array(v[2:4]), np.array(v[2:4])
            cur += [tuple(p) for p in _bezier(p0, c1, c2, p3)]
        elif op in ("f", "F", "b", "B", "s", "S", "n", "N"):
            end_sub()
            new = []
            if op in "fFbB":
                new.append(dict(kind="fill", cmyk=fill, width=0, rings=list(sub)))
            if op in "sS" or (op in "bB" and stroke != fill):
                new.append(dict(kind="stroke", cmyk=stroke, width=width, rings=list(sub), outline=op in "bB"))
            (compound if compound is not None else items).extend(new)
            sub = []
        elif op == "*u":
            compound = []
        elif op == "*U":
            fills = [c for c in compound if c["kind"] == "fill"]
            if fills:
                items.append(dict(kind="fill", cmyk=fills[0]["cmyk"], width=0,
                                  rings=[r for c in fills for r in c["rings"]]))
            items += [c for c in compound if c["kind"] == "stroke"]
            compound = None
    return items


def cmyk_is_light(c):
    r, g, b = ((1 - x) * (1 - c[3]) for x in c[:3])
    return 0.299 * r + 0.587 * g + 0.114 * b > 0.5


def arc_text(text, font, r_base, cap_h, a0, a1, tracking):
    """Text along the bottom of a circle (centered at 0,0), read left to right, letter tops toward the center.

    Spread between angles a0..a1 (degrees, a0 < a1, e.g. 195..345); letters are squeezed horizontally to fit.
    """
    from fontTools.ttLib import TTFont
    from matplotlib.font_manager import FontProperties
    from matplotlib.textpath import TextPath
    tt = TTFont(font)
    upm, cmap, hmtx = tt["head"].unitsPerEm, tt.getBestCmap(), tt["hmtx"]
    h = TextPath((0, 0), "H", size=1, prop=FontProperties(fname=font)).get_extents()
    em = cap_h / h.height
    prop = FontProperties(fname=font)
    glyphs, adv = [], []
    for ch in text:
        g = Polygon()
        if ch != " ":
            for ring in TextPath((0, 0), ch, size=em, prop=prop).to_polygons():
                if len(ring) >= 3:
                    g = g.symmetric_difference(Polygon(ring).buffer(0))
        glyphs.append(g)
        adv.append(hmtx[cmap[ord(ch)]][0] / upm * em)
    arc = np.radians(a1 - a0) * (r_base - cap_h / 2)
    sx = (arc - tracking * (len(text) - 1)) / sum(adv)
    out, pos = [], 0.0
    for g, a in zip(glyphs, adv):
        w = a * sx
        theta = np.radians(a0) + (pos + w / 2) / (r_base - cap_h / 2)
        pos += w + tracking
        if g.is_empty:
            continue
        g = affinity.scale(g, sx, 1, origin=(0, 0))
        g = affinity.translate(g, -w / 2, 0)                     # centered on the baseline point
        g = affinity.rotate(g, np.degrees(theta) + 90, origin=(0, 0))
        out.append(affinity.translate(g, r_base * np.cos(theta), r_base * np.sin(theta)))
    return unary_union(out), sx


def stl_mascot(fn, region):
    """Raised line-art from the print-ready EST STL (inches): union of the top faces of the bodies inside
    region (x0, y0, x1, y1 in mm)."""
    m = trimesh.load(fn)
    m.apply_scale(25.4)
    x0, y0, x1, y1 = region
    tris = []
    for b in m.split(only_watertight=False):
        (bx0, by0, _), (bx1, by1, _) = b.bounds
        if bx0 >= x0 and by0 >= y0 and bx1 <= x1 and by1 <= y1:
            tris += [Polygon(t) for t in b.triangles[b.face_normals[:, 2] > 0.99][:, :, :2]]
    return unary_union([t for t in tris if t.area > 1e-9]).buffer(1e-4).buffer(-1e-4)


def crest_est():
    """Esperance Sportive de Tunis from the Illustrator file, in two colors.

    Light colors (yellow, gold, skin, white) -> white; black, grey and red -> black. The bottom text is too
    condensed to print at this size, so it is re-lettered along the full bottom arc.
    The mascot is replaced by the one from the print-ready STL (esperance_tunis_mascot_source.stl), whose
    line-art is drawn for a nozzle, and used at its own size. That STL raises the lines on a dark background; here the mascot sits on
    white, so its lines become black and the space between them white (light face, dark hair and pupils).
    """
    items = parse_ai3(os.path.join(HERE, "esperance_tunis_logo.ai"))
    outer = Polygon(items[0]["rings"][0])          # first shape: the outer yellow rim
    c = outer.centroid
    radius = (outer.bounds[2] - outer.bounds[0]) / 2
    s = SHIELD_H / 2 / radius                       # pt -> mm
    tf = lambda g: affinity.scale(affinity.translate(g, -c.x, -c.y), s, s, origin=(0, 0))

    def filled(rings):
        g = Polygon()
        for r in rings:
            if len(r) >= 3:
                g = g.symmetric_difference(Polygon(r).buffer(0))
        return g

    white, old_mascot = Polygon(), []
    for i, it in enumerate(items):
        pts = np.concatenate(it["rings"])
        # items 13+ are the original mascot, except the "1919" digits and their outlines (below the mascot)
        if i >= 13 and not (pts[:, 1].min() > 607 and pts[:, 1].max() < 620):
            old_mascot.append(pts)
            continue
        if it["kind"] == "fill":
            g = filled(it["rings"])
        else:
            g = unary_union([LineString(r).buffer(it["width"] / 2) for r in it["rings"]])
        g = tf(g)
        if cmyk_is_light(it["cmyk"]):
            p = g.centroid
            ang = np.degrees(np.arctan2(p.y, p.x)) % 360
            if 0.79 < np.hypot(p.x, p.y) / (SHIELD_H / 2) < 0.965 and 190 < ang < 350:
                continue                                 # original bottom text, re-lettered below
            white = white.union(g)
        else:
            white = white.difference(g)

    # STL mascot at its own (printable) size: feet where the original mascot's feet were, centered on it.
    # It is a little taller than the original, so the middle stripe gets a 0.6 mm white gap around the hat.
    old = (np.concatenate(old_mascot) - [c.x, c.y]) * s
    ox0, oy0, ox1 = old[:, 0].min(), old[:, 1].min(), old[:, 0].max()
    lines = stl_mascot(os.path.join(HERE, "esperance_tunis_mascot_source.stl"), (-6.5, -5.2, 6.0, 16.2))
    lx0, ly0, lx1, ly1 = lines.bounds
    lines = affinity.translate(lines, (ox0 + ox1) / 2 - (lx0 + lx1) / 2, oy0 - ly0)
    silhouette = unary_union([Polygon(p.exterior) for p in getattr(lines, "geoms", [lines])])
    mid = (silhouette.bounds[1] + silhouette.bounds[3]) / 2
    halo = silhouette.buffer(0.6).intersection(box(-SHIELD_H, mid, SHIELD_H, SHIELD_H))
    white = white.union(silhouette).union(halo).difference(lines)

    disk = Point(0, 0).buffer(SHIELD_H / 2, 256)
    black = thicken(disk.difference(white), MIN_STROKE / 2)  # gaps and lines the nozzle must keep open
    white = thicken(disk.difference(black), 0.17).intersection(disk)  # thin rims (Arachne prints 0.34)
    text, _ = arc_text("ESPERANCE SPORTIVE DE TUNIS", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
                       r_base=0.947 * SHIELD_H / 2, cap_h=3.1, a0=196, a1=344, tracking=0.32)
    white = unary_union([white, text])
    top = lambda g: affinity.translate(g, 0, -SHIELD_H / 2)          # top edge at y=0
    return top(disk), top(white)


def mask_to_shapes(mask, px_mm, sigma=1.0):
    """Raster mask -> smooth shapely geometry in mm (subpixel contours, even-odd nesting); y up."""
    import cv2
    from skimage import measure
    m = cv2.GaussianBlur(np.pad(mask.astype(float), 2), (0, 0), sigma)
    rings = [Polygon(np.c_[c[:, 1] - 2, -(c[:, 0] - 2)] * px_mm).buffer(0)
             for c in measure.find_contours(m, 0.5) if len(c) > 8]
    g = Polygon()
    for p in sorted(rings, key=lambda p: -p.area):
        g = g.symmetric_difference(p)
    return g.simplify(0.01)


def crest_moon():
    """Moon with the sigil, from a black-and-white image.

    The sigil is drawn inverted where it crosses the dark maria (white strokes on black), so it is kept as part of
    the image. The moon texture is cleaned to what a 0.4 mm nozzle prints: specks under 0.45 x 0.45 mm and lines
    under 0.37 mm (both colors) are dropped; the sigil's 0.7-0.8 mm strokes are untouched.
    """
    import cv2
    from PIL import Image
    from scipy import ndimage as ndi
    g = np.array(Image.open(os.path.join(HERE, "moon_logo.webp")).convert("L"))
    ys, xs = np.nonzero(g < 128)
    (cx, cy), radius = cv2.minEnclosingCircle(np.c_[xs, ys].astype(np.float32))  # the moon's black outer edge
    px_mm = SHIELD_H / (2 * radius)
    yy, xx = np.mgrid[:g.shape[0], :g.shape[1]]
    disk = np.hypot(xx - cx, yy - cy) < radius

    def drop_small(m, min_area):
        lab, n = ndi.label(m)
        if n == 0:
            return m
        return np.r_[False, ndi.sum(m, lab, range(1, n + 1)) >= min_area][lab]

    min_area = (0.45 / px_mm) ** 2
    r = int(round(MIN_STROKE * 0.88 / 2 / px_mm))
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))
    white = (g >= 128) & disk
    for _ in range(2):
        white = drop_small(white, min_area)
        white = ~drop_small(~white & disk, min_area) & disk
        white = cv2.morphologyEx(white.astype(np.uint8), cv2.MORPH_OPEN, k).astype(bool)
        white = cv2.morphologyEx(white.astype(np.uint8), cv2.MORPH_CLOSE, k).astype(bool) & disk
    shapes = affinity.translate(mask_to_shapes(white, px_mm), -cx * px_mm, cy * px_mm)
    circle = Point(0, 0).buffer(SHIELD_H / 2, 256)
    top = lambda geom: affinity.translate(geom, 0, -SHIELD_H / 2)     # top edge at y=0
    return top(circle), top(shapes.intersection(circle))


def crest_sleep():
    """Sleep Token sigil over a crescent moon, rebuilt from the mockup photo sleep_token_reference.jpg.

    Measured on the photo (pixels of the front view): outer circle center (258, 300.1) R 173.1; left crescent =
    outer circle minus a circle shifted up (thickness 21.64 + 2.16 cos - 11.08 sin, fitted, rms 0.8 px), kept
    on the left up to the leftmost spike; terminator of the textured moon = circle (189.9, 336.7) R 193.3.
    The sigil is traced from its left half and mirrored about its own axis (x = 255.75), so it is exactly
    symmetric; the right roof is extended to the moon's edge like the left one. The moon texture is traced,
    cleaned to printable spots and kept 0.6 mm away from the sigil (black halo), as in the mockup.
    """
    import cv2
    from PIL import Image
    from scipy import ndimage as ndi
    D_MM = 35.5                                    # outer white circle, gives ~54 mm total height like the mockup
    cx, cy, R0 = 258.0, 300.1, 173.1
    s = D_MM / (2 * R0)                            # mm per photo pixel
    x0, y0, F = 60, 110, 4                         # crop of the front view, upsampling for smooth outlines
    g = np.array(Image.open(os.path.join(HERE, "sleep_token_reference.jpg")).convert("L")).astype(np.float32)
    up = cv2.resize(g[y0:570, x0:460], None, fx=F, fy=F, interpolation=cv2.INTER_CUBIC)
    W = up > 150
    pmm = lambda x, y: ((x - cx) * s, -(y - cy) * s)          # photo pixel -> mm (origin at circle center, y up)
    to_mm = lambda geom: affinity.translate(geom, (x0 - cx) * s, -(y0 - cy) * s)  # mask_to_shapes frame -> mm

    D0 = Point(0, 0).buffer(R0 * s, 256)
    D1 = Point(*pmm(cx - 2.16, cy - 11.08)).buffer((R0 - 21.64) * s, 256)
    Dt = Point(*pmm(189.9, 336.7)).buffer(193.3 * s, 256)
    axis = pmm(255.75, 0)[0]
    big = 3 * SHIELD_H
    left_of = lambda x: box(-big, -big, x, big)
    # crescent only on the left, ending at the leftmost spike (x 163 px) in the lower half
    crescent = D0.difference(D1).intersection(left_of(axis))
    crescent = crescent.difference(box(pmm(163, 0)[0], -big, big, pmm(0, 350)[1]))
    texture_region = D0.difference(Dt)

    # sigil: left half of the trace, mirrored
    trace = to_mm(mask_to_shapes(W, s / F))
    below_top = box(-big, -big, big, pmm(0, 200)[1])               # the sigil starts at y 210 px (central spike)
    left = trace.intersection(left_of(axis)).intersection(below_top).difference(crescent).difference(texture_region)
    # left roof, extended to the moon's edge (centroid and direction measured on the photo)
    c0, d = np.array(pmm(152.8, 281.9)), np.array([-0.684, -0.730])
    roof_ext = LineString([c0, c0 + d * R0 * s]).buffer(11.1 * s / 2, cap_style="flat").intersection(D0)
    left = unary_union([left, roof_ext])
    sigil = unary_union([left, affinity.scale(left, -1, 1, origin=(axis, 0))]).buffer(0.01).buffer(-0.01)

    # moon texture: traced inside the region, specks below the nozzle removed, 0.6 mm halo around the sigil
    yy, xx = np.mgrid[:W.shape[0], :W.shape[1]]
    px, py = x0 + xx / F, y0 + yy / F
    region = (np.hypot(px - cx, py - cy) < R0) & (np.hypot(px - 189.9, py - 336.7) > 193.3)
    tex = W & region
    min_area = (0.45 / (s / F)) ** 2
    r = int(round(0.185 / (s / F)))
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))

    def drop_small(m):
        lab, n = ndi.label(m)
        return m if n == 0 else np.r_[False, ndi.sum(m, lab, range(1, n + 1)) >= min_area][lab]

    for _ in range(2):
        tex = drop_small(tex)
        tex = ~drop_small(~tex & region) & region
        tex = cv2.morphologyEx(tex.astype(np.uint8), cv2.MORPH_OPEN, k).astype(bool)
        tex = cv2.morphologyEx(tex.astype(np.uint8), cv2.MORPH_CLOSE, k).astype(bool) & region
    texture = to_mm(mask_to_shapes(tex, s / F)).intersection(D0).difference(sigil.buffer(0.6))

    white = unary_union([sigil, crescent, texture])
    shield = unary_union([D0, sigil]).buffer(1.2).buffer(-1.2)      # disc + rounded lobe around the spikes
    black = thicken(shield.difference(white), MIN_STROKE / 2)
    white = thicken(shield.difference(black), 0.17).intersection(shield)
    top = shield.bounds[3]
    return affinity.translate(shield, 0, -top), affinity.translate(white, 0, -top)


def light_art(fn, size_px_mm, threshold=100):
    """Light artwork on a dark image -> shapely geometry in mm, centered on its smallest enclosing circle.

    size_px_mm(r_px, bbox_w_px) gives the mm per (4x upsampled) pixel. Specks under 0.45 x 0.45 mm are dropped.
    """
    import cv2
    from PIL import Image
    from scipy import ndimage as ndi
    g = np.array(Image.open(os.path.join(HERE, fn)).convert("L")).astype(np.float32)
    F = 4
    light = cv2.resize(g, None, fx=F, fy=F, interpolation=cv2.INTER_CUBIC) > threshold
    ys, xs = np.nonzero(light)
    (cx, cy), r_px = cv2.minEnclosingCircle(np.c_[xs, ys].astype(np.float32))
    px_mm = size_px_mm(r_px, xs.max() - xs.min() + 1)
    lab, n = ndi.label(light)
    light = np.r_[False, ndi.sum(light, lab, range(1, n + 1)) >= (0.45 / px_mm) ** 2][lab]
    return affinity.translate(mask_to_shapes(light, px_mm), -cx * px_mm, cy * px_mm)


def light_on_disc(fn, threshold=100, fill=0.9):
    """Light artwork on a dark image -> raised white on a black disc.

    The artwork is centered on its smallest enclosing circle and scaled to `fill` of the disc, so a margin of
    black stays around it. Lines/gaps under the nozzle width are widened.
    """
    art = light_art(fn, lambda r_px, w_px: fill * SHIELD_H / 2 / r_px, threshold)
    disk = Point(0, 0).buffer(SHIELD_H / 2, 256)
    black = thicken(disk.difference(art), MIN_STROKE / 2)
    white = thicken(disk.difference(black), 0.17).intersection(disk)
    top = lambda geom: affinity.translate(geom, 0, -SHIELD_H / 2)     # top edge at y=0
    return top(disk), top(white)


def crest_mafia():
    """Gangster bust (grey on black) on a black disc: the grey parts become the raised white."""
    return light_on_disc("mafia_reference.jpg")


def crest_lorenzo():
    """Lorenzo logo with the dragon (white on black) on a black disc."""
    return light_on_disc("lorenzo_reference.jpg")


def crest_flame():
    """Red flame-devil logo on a textured black photo: the red becomes the relief, the base follows its outline.

    The logo is SHIELD_H tall; the base is the logo with its inner gaps closed (one solid piece). The ring tab
    sits on the tallest flame tip, so that tip is placed at x = 0.
    """
    from PIL import Image
    from scipy import ndimage as ndi
    a = np.array(Image.open(os.path.join(HERE, "flame_devil_reference.jpg")).convert("RGB")).astype(int)
    red = (a[..., 0] > 120) & (a[..., 1] < 90) & (a[..., 2] < 90)
    lab, n = ndi.label(red)
    sizes = ndi.sum(red, lab, range(1, n + 1))
    red = np.r_[False, sizes >= 0.01 * sizes.max()][lab]                # the logo's pieces, no specks
    ys, xs = np.nonzero(red)
    px_mm = SHIELD_H / (ys.max() - ys.min() + 1)
    logo = mask_to_shapes(red, px_mm, sigma=1.5)
    tip_x = xs[ys == ys.min()].mean() * px_mm
    logo = affinity.translate(logo, -tip_x, -logo.bounds[3])
    shield = logo.buffer(1.5).buffer(-1.5)                                 # gaps between the pieces closed
    black = thicken(shield.difference(logo), MIN_STROKE / 2)
    white = thicken(shield.difference(black), 0.17).intersection(shield)
    return shield, white


def crest_lorenzo_tag():
    """Lorenzo as a name tag: logo 60 mm wide, base = the letters' outline grown 3 mm and rounded."""
    art = light_art("lorenzo_reference.jpg", lambda r_px, w_px: 60.0 / w_px)
    shield = art.buffer(3.0).buffer(1.5).buffer(-1.5)       # rounded outline, small gaps filled
    black = thicken(shield.difference(art), MIN_STROKE / 2)
    white = thicken(shield.difference(black), 0.17).intersection(shield)
    return shield, white


def crest_kratos():
    """Kratos keychain rebuilt from a photo of a printed one (kratos_reference.webp).

    The photo is taken at an angle: an ellipse fitted to the round upper outline (center 304, 315; 526 x 447 px)
    is stretched back to a circle. Inside the outline, red -> red mark, dark -> black lines, the rest -> white
    base. The beard tip runs off the bottom of the photo, so the outline is closed with a short point there.
    """
    import cv2
    from PIL import Image
    from scipy import ndimage as ndi
    a = np.array(Image.open(os.path.join(HERE, "kratos_reference.webp")).convert("RGB"))
    F = 3
    ex, ey, w_px, h_px = 304.0, 315.0, 526.0, 447.0
    k = w_px / h_px
    M = np.array([[F, 0, 0], [0, F * k, F * ey * (1 - k)]], np.float32)   # y stretched about the ellipse center
    H, W = int(a.shape[0] * F * k + 1), a.shape[1] * F
    img = cv2.warpAffine(a, M, (W, H), flags=cv2.INTER_CUBIC, borderValue=(0, 0, 0)).astype(int)
    px_mm = SHIELD_H / (w_px * F)                                         # the round outline is 50 mm wide
    cx, cy = ex * F, ey * F * k + F * ey * (1 - k)

    def drop_small(m, area_mm2=0.2):
        lab, n = ndi.label(m)
        return m if n == 0 else np.r_[False, ndi.sum(m, lab, range(1, n + 1)) >= area_mm2 / px_mm ** 2][lab]

    # outline: all large white pieces, joined and filled (the chain and ring are thin and drop out)
    white = img.min(-1) > 150
    op = cv2.morphologyEx(white.astype(np.uint8), cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7 * F, 7 * F)))
    big = drop_small(op.astype(bool), 30.0)
    cl = cv2.morphologyEx(big.astype(np.uint8), cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (31 * F, 31 * F)))
    sil = ndi.binary_fill_holes(cl)
    lab, n = ndi.label(sil)
    sil = lab == (np.argmax(ndi.sum(sil, lab, range(1, n + 1))) + 1)

    r, g, b = img[..., 0], img[..., 1], img[..., 2]
    red = sil & (r > 110) & (r - g > 45) & (r - b > 35)
    red = drop_small(ndi.binary_fill_holes(cv2.morphologyEx(red.astype(np.uint8), cv2.MORPH_CLOSE,
                     cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9)))), 4.0)
    # the photo shows the print's bumpy surface: smooth it, then fill white specks inside the black areas
    gray = cv2.medianBlur(cv2.cvtColor(img.astype(np.uint8), cv2.COLOR_RGB2GRAY), 2 * F + 1)
    # the light falls unevenly (glare on the right): compare each pixel to the local white level
    white_level = cv2.GaussianBlur(cv2.dilate(gray, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (41 * F, 41 * F))),
                                   (0, 0), 15 * F).astype(float)
    dark = sil & (gray < 0.62 * white_level) & ~red
    specks = sil & ~dark & ~red & ~drop_small(sil & ~dark & ~red, 0.15)
    dark |= specks
    hole = (np.hypot(*np.mgrid[:H, :W][::-1] - np.array([318 * F, 112 * F * k + F * ey * (1 - k)])[:, None, None])
            < 16 * F)                                                     # the printed keychain's own ring hole
    dark &= ~hole
    dark = drop_small(dark)
    to_mm = lambda m: affinity.translate(mask_to_shapes(m, px_mm, sigma=1.5), -cx * px_mm, cy * px_mm)
    outline = to_mm(sil).buffer(-0.3)
    # close the cut-off beard tip: extend the bottom of the outline into a short point
    xb0, yb0, xb1, yb1 = outline.bounds
    bottom = outline.intersection(box(xb0, yb0, xb1, yb0 + 0.6))
    if not bottom.is_empty:
        bx0, _, bx1, _ = bottom.bounds
        outline = unary_union([outline, Polygon([(bx0, yb0 + 0.6), (bx1, yb0 + 0.6), ((bx0 + bx1) / 2, yb0 - 2.5)])])
    outline = outline.buffer(1.0).buffer(-1.0)
    lines = to_mm(dark).intersection(outline.buffer(-0.6))
    mark = to_mm(red).intersection(outline)
    lines = thicken(lines, MIN_STROKE / 2)                                # black lines at least 0.42 mm
    gaps = thicken(outline.difference(lines), 0.17)                       # white gaps at least 0.34 mm
    lines = outline.difference(gaps).difference(mark)
    top = outline.bounds[3]
    t = lambda geom: affinity.translate(geom, 0, -top)
    return t(outline), t(lines), t(mark)


def crest_kanji(char="悟", disc_d=45.0, ring_w=2.0, char_h=29.0, bold=0.9):
    """Round medallion with one raised kanji inside a raised ring (Goku's "悟" by default).

    The glyph comes from WenQuanYi Zen Hei (installed system font, not shipped here), made bolder by `bold` mm.
    """
    from matplotlib.font_manager import FontProperties
    from matplotlib.textpath import TextPath
    font = "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc"
    path = TextPath((0, 0), char, size=100, prop=FontProperties(fname=font))
    g = Polygon()
    for ring in path.to_polygons(closed_only=True):
        if len(ring) >= 3:
            g = g.symmetric_difference(Polygon(ring).buffer(0))
    x0, y0, x1, y1 = g.bounds
    s = char_h / max(x1 - x0, y1 - y0)
    g = affinity.scale(g, s, s, origin=(0, 0))
    x0, y0, x1, y1 = g.bounds
    g = affinity.translate(g, -(x0 + x1) / 2, -(y0 + y1) / 2).buffer(bold, join_style="mitre", mitre_limit=2)
    r = disc_d / 2
    disc = Point(0, 0).buffer(r, 256)
    ring = disc.difference(Point(0, 0).buffer(r - ring_w, 256))
    shield = affinity.translate(disc, 0, -r)
    top = affinity.translate(unary_union([ring, thicken(g, MIN_STROKE / 2)]), 0, -r)
    return shield, top


def font_letter(ch, bounds, font="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"):
    """One letter from a bold font, stretched to fill bounds (x0, y0, x1, y1) in mm."""
    from matplotlib.font_manager import FontProperties
    from matplotlib.textpath import TextPath
    g = Polygon()
    for ring in TextPath((0, 0), ch, size=100, prop=FontProperties(fname=font)).to_polygons(closed_only=True):
        if len(ring) >= 3:
            g = g.symmetric_difference(Polygon(ring).buffer(0))
    a0, b0, a1, b1 = g.bounds
    x0, y0, x1, y1 = bounds
    g = affinity.scale(g, (x1 - x0) / (a1 - a0), (y1 - y0) / (b1 - b0), origin=(a0, b0))
    return affinity.translate(g, x0 - a0, y0 - b0)


def crest_fcb(width=50.0):
    """FC Barcelona line-art crest rebuilt from a photo of a printed one (fcb_reference.jpg, straight front view).

    Dark pixels -> black lines raised on a white shield; the shield is the outer black outline filled. The photo's
    hanging ring (centered near column 703) is cut off along a line bridging the top arch under it: build_2d adds
    the usual tab. `width` is the shield width in mm.
    """
    from PIL import Image
    from scipy import ndimage as ndi
    g = np.array(Image.open(os.path.join(HERE, "fcb_reference.jpg")).convert("L")).astype(float)
    dark = g < 110
    lab, n = ndi.label(dark)
    sizes = ndi.sum(dark, lab, range(1, n + 1))
    dark = np.r_[False, sizes >= 40][lab]                                 # drop print-texture specks
    # the printed "FCB" letters are blobby (the B's holes closed up): note their boxes, redraw them from a font
    letters = []
    for i, (sr, sc) in enumerate(ndi.find_objects(lab)):
        if 990 < sr.start and sr.stop < 1120 and sr.stop - sr.start > 30:
            letters.append((sc.start, sr.start, sc.stop, sr.stop))
            dark[lab == i + 1] = False
    letters.sort()
    shield_px = ndi.binary_fill_holes(lab == (np.argmax(sizes) + 1))
    # cut the ring: under it, the shield top follows a straight line between the arch on either side
    xa, xb = 630, 776
    top = lambda x: np.nonzero(shield_px[:, x])[0].min()
    ya, yb = top(xa), top(xb)
    rows = np.arange(g.shape[0])[:, None]
    cols = np.arange(xa, xb + 1)[None, :]
    shield_px[:, xa:xb + 1] &= rows >= ya + (yb - ya) * (cols - xa) / (xb - xa)
    shield_px = ndi.binary_opening(shield_px, iterations=2)
    ys, xs = np.nonzero(shield_px)
    px_mm = width / (xs.max() - xs.min() + 1)
    shield = mask_to_shapes(shield_px, px_mm, sigma=1.5)
    shield = max(getattr(shield, "geoms", [shield]), key=lambda p: p.area)
    # the white areas are the big light regions; light specks on the textured black (glints) stay black
    light = shield_px & ~dark
    light = ndi.binary_opening(light, iterations=1)
    lab, n = ndi.label(light)
    light = np.r_[False, ndi.sum(light, lab, range(1, n + 1)) >= 120][lab]
    light = ndi.binary_closing(light, iterations=1) & shield_px
    lines = shield.difference(mask_to_shapes(light, px_mm, sigma=1.5))
    lines = unary_union([lines] + [font_letter(ch, (c0 * px_mm, -r1 * px_mm, c1 * px_mm, -r0 * px_mm))
                                   for ch, (c0, r0, c1, r1) in zip("FCB", letters)])
    x0, y0, x1, y1 = shield.bounds
    t = lambda geom: affinity.translate(geom, -(x0 + x1) / 2, -y1)
    shield, lines = t(shield), t(lines)
    black = thicken(lines, MIN_STROKE / 2)
    white = thicken(shield.difference(black), 0.17).intersection(shield)   # white gaps >= 0.34 mm
    return shield, shield.difference(white)


def crest_liverbird(height=75.0):
    """Liver bird cut-out (one color) traced from a photo of a printed one (liverbird_reference.jpg).

    The photo is slightly from the side, so the darker red side walls show: only the bright red top face is
    kept (red hue and a blurred red level > 160). Its hanging loop is removed (build_2d adds the usual tab on the
    head). Pieces cut off by glare are bridged back to the body, then the edges are smoothed. `height` is the bird's height in mm.
    """
    from PIL import Image
    from scipy import ndimage as ndi
    a = np.array(Image.open(os.path.join(HERE, "liverbird_reference.jpg")).convert("RGB")).astype(float)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    face = (r > g + 50) & (r > b + 50) & (ndi.gaussian_filter(r, 2.5) > 160)
    face[:548, 600:830] = False                                           # the photo's hanging loop
    face = ndi.binary_closing(face, iterations=2)
    holes = ndi.binary_fill_holes(face) & ~face
    lab, n = ndi.label(holes)
    face |= np.r_[False, ndi.sum(holes, lab, range(1, n + 1)) < 2000][lab]   # fill glare pits, keep real gaps
    lab, n = ndi.label(face)
    face = np.r_[False, ndi.sum(face, lab, range(1, n + 1)) >= 300][lab]
    ys, xs = np.nonzero(face)
    px_mm = height / (ys.max() - ys.min() + 1)
    bird = mask_to_shapes(face, px_mm, sigma=2.0)
    pieces = sorted([p for p in getattr(bird, "geoms", [bird]) if p.area > 0.5], key=lambda p: -p.area)
    from shapely.ops import nearest_points
    body = pieces[0]
    for p in pieces[1:]:
        pa, pb = nearest_points(p, body)
        body = unary_union([body, p, LineString([pa, pb]).buffer(0.6)])
    body = body.buffer(0.35).buffer(-0.7).buffer(0.35)                  # smooth the ragged glare edges
    body = max(getattr(body, "geoms", [body]), key=lambda p: p.area)
    bird = thicken(body, MIN_STROKE)                                     # feather tips >= 0.84 mm
    # tab on the head, where the photo's loop was (column 715); build_2d finds the outline's top there
    return affinity.translate(bird, -715 * px_mm, 0), Polygon()


LOGOS = {
    "css": dict(name="CS Sfaxien", crest=crest_css, base="black", top="white", relief_t=0.8,
                colors=("#0d0d0d", "#f2f2f2")),
    # 1.0 mm (5 layers) of white so the red base does not tint it pink
    "ca": dict(name="Club Africain", crest=crest_ca, base="red", top="white", relief_t=1.0,
               colors=("#d40514", "#f4f4f4")),
    # cut-out keychain: the base follows the symbol; the ring tab overlaps the stem tip for strength
    "brand": dict(name="Brand of Sacrifice", crest=crest_brand, base="black", top="red", relief_t=1.0,
                  colors=("#0d0d0d", "#c8101a"), border=1.5, tab_overlap=3.5),
    # 1.0 mm of white so the black base does not grey it
    "est": dict(name="Esperance Sportive de Tunis", crest=crest_est, base="black", top="white", relief_t=1.0,
                colors=("#0d0d0d", "#f2f2f2")),
    # flat top: the black body is full height and the white is inlaid 1.0 mm deep, flush with it
    "est_flat": dict(name="Esperance Sportive de Tunis (flat)", crest=crest_est, base="black", top="white",
                     relief_t=1.0, colors=("#0d0d0d", "#f2f2f2"), flat=True),
    "moon": dict(name="Moon", crest=crest_moon, base="black", top="white", relief_t=1.0,
                 colors=("#0d0d0d", "#f2f2f2")),
    # like the mockup: ~54 mm tall, 3.6 mm thick (2.6 mm base + 1.0 mm white)
    "sleep": dict(name="Sleep Token", crest=crest_sleep, base="black", top="white", relief_t=1.0, base_t=2.6,
                  colors=("#0d0d0d", "#f2f2f2"), border=1.5),
    "mafia": dict(name="Mafia", crest=crest_mafia, base="black", top="white", relief_t=1.0,
                  colors=("#0d0d0d", "#f2f2f2")),
    # cut-out: the tab overlaps the top flame tip for strength
    "flame": dict(name="Flame devil", crest=crest_flame, base="black", top="red", relief_t=1.0,
                  colors=("#0d0d0d", "#c8101a"), border=1.5, tab_overlap=3.5),
    "lorenzo": dict(name="Lorenzo", crest=crest_lorenzo, base="black", top="white", relief_t=1.0,
                    colors=("#0d0d0d", "#f2f2f2")),
    # name-tag style: tall letters (2 mm), ring on the left end, outline already in the crest (border 0)
    "lorenzo_tag": dict(name="Lorenzo tag", crest=crest_lorenzo_tag, base="black", top="white", relief_t=2.0,
                        colors=("#0d0d0d", "#f2f2f2"), border=0, tab_side="left", tab_overlap=2.5),
    # 3 colors: white base, black lines and red mark raised on top (multi-color unit for the top layers)
    "kratos": dict(name="Kratos", crest=crest_kratos, base="white", top="black", extra="red", relief_t=1.0,
                   colors=("#ededed", "#1c1c1c", "#b3202c"), border=0),
    # Goku medallion: white disc and tab, black ring and kanji raised 1.0 mm (like the photo)
    "goku": dict(name="Goku kanji", crest=crest_kanji, base="white", top="black", relief_t=1.0,
                 colors=("#ededed", "#1c1c1c"), border=0, tab_overlap=1.8),
    # FC Barcelona line-art from a photo of a printed one: white shield, black lines raised 1.0 mm
    "fcb": dict(name="FC Barcelona", crest=crest_fcb, base="white", top="black", relief_t=1.0,
                colors=("#ededed", "#1c1c1c"), border=0, tab_overlap=2.0, tab_on_outline=True),
    # one-color red cut-out, 3 mm thick, ring on the head
    "liverbird": dict(name="Liver bird", crest=crest_liverbird, base="red", top="red", relief_t=0, base_t=3.0,
                      colors=("#c8101a", "#c8101a"), border=0, tab_overlap=2.0, tab_on_outline=True, single=True),
}


def build_2d(logo):
    """-> base, top[, extra]. A crest may return a third shape: a second relief color (logo["extra"])."""
    shield, white, *extra = logo["crest"]()
    outline = shield.buffer(logo.get("border", BORDER), join_style="round")
    x0, y0, x1, y1 = outline.bounds
    if logo.get("tab_side") == "left":
        # ring on the left end, at the height of the outline's left edge
        left_edge = outline.intersection(box(x0, y0, x0 + 1.0, y1))
        tab_c = (x0 - TAB_R + logo.get("tab_overlap", 1.5), left_edge.centroid.y)
    else:
        top = y1
        if logo.get("tab_on_outline"):
            # the outline dips at x = 0 (e.g. a shield's arched top): sit the tab on the outline there
            top = outline.intersection(LineString([(0, y0 - 1), (0, y1 + 1)])).bounds[3]
        tab_c = (0, top + TAB_R - logo.get("tab_overlap", 1.5))
    tab = Point(*tab_c).buffer(TAB_R, 128)
    hole = Point(*tab_c).buffer(HOLE_R, 128)
    base = unary_union([outline, tab]).difference(hole)
    def clean_part(g):
        g = g.intersection(shield)
        g = g.buffer(0.02).buffer(-0.02)  # fuse point contacts so the mesh stays manifold
        return unary_union([p for p in getattr(g, "geoms", [g]) if p.area > 0.02])  # drop specks

    if extra:
        extra = clean_part(extra[0])
        return base, clean_part(white.difference(extra)), extra
    return base, clean_part(white)


def extrude(g, h, z0):
    rings = []
    g = g.simplify(0.01)  # 10 micron: invisible, keeps the files small
    for p in getattr(g, "geoms", [g]):
        rings.append(np.array(p.exterior.coords[:-1]))
        rings += [np.array(i.coords[:-1]) for i in p.interiors]
    cs = manifold3d.CrossSection(rings, manifold3d.FillRule.EvenOdd)
    out = cs.extrude(h).translate((0, 0, z0)).to_mesh()
    return trimesh.Trimesh(out.vert_properties[:, :3], out.tri_verts)


# Filament slot of each color in Creality Print after syncing the CFS (1A white, 1B black, 1C -, 1D red)
FILAMENT = {"white": 1, "black": 2, "red": 4}
BED_CENTER = (110, 107.5)  # K2 SE bed 220 x 215 mm


def write_3mf(path, title, parts):
    """One object made of named parts, each already assigned to its filament.

    parts: [(name, mesh, filament)]. Metadata/model_settings.config holds the per-part "extruder"; OrcaSlicer
    and Creality Print read it from any 3MF, so the parts open in their colors.
    """
    res, comps, cfg = [], [], []
    for i, (name, m, filament) in enumerate(parts, start=1):
        v = "".join(f'<vertex x="{a:.4f}" y="{b:.4f}" z="{c:.4f}"/>' for a, b, c in m.vertices)
        t = "".join(f'<triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in m.faces)
        res.append(f'<object id="{i}" name="{name}" type="model"><mesh><vertices>{v}</vertices>'
                   f'<triangles>{t}</triangles></mesh></object>')
        comps.append(f'<component objectid="{i}"/>')
        cfg.append(f'  <part id="{i}" subtype="normal_part">\n'
                   f'   <metadata key="name" value="{name}"/>\n'
                   f'   <metadata key="extruder" value="{filament}"/>\n'
                   f'  </part>\n')
    oid = len(parts) + 1
    model = ('<?xml version="1.0" encoding="UTF-8"?>\n'
             '<model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
             f'<metadata name="Title">{title}</metadata><resources>' + "".join(res) +
             f'<object id="{oid}" name="{title.replace(" ", "_")}" type="model"><components>{"".join(comps)}</components></object>'
             f'</resources><build><item objectid="{oid}" transform="1 0 0 0 1 0 0 0 1 {BED_CENTER[0]} {BED_CENTER[1]} 0"/>'
             '</build></model>')
    settings = ('<?xml version="1.0" encoding="UTF-8"?>\n<config>\n'
                f' <object id="{oid}">\n'
                f'  <metadata key="name" value="{title}"/>\n'
                f'  <metadata key="extruder" value="{parts[0][2]}"/>\n' + "".join(cfg) +
                ' </object>\n</config>\n')
    ct = ('<?xml version="1.0" encoding="UTF-8"?>\n<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
          '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
          '<Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>'
          '<Default Extension="config" ContentType="text/xml"/></Types>')
    rels = ('<?xml version="1.0" encoding="UTF-8"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in [("[Content_Types].xml", ct), ("_rels/.rels", rels), ("3D/3dmodel.model", model),
                           ("Metadata/model_settings.config", settings)]:
            z.writestr(zipfile.ZipInfo(name, date_time=(2026, 1, 1, 0, 0, 0)), data, zipfile.ZIP_DEFLATED)


def preview(base, white, path, logo, thickness, extra=None):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    bg = "#20242a"
    base_c, top_c = logo["colors"][:2]

    from matplotlib.patches import PathPatch
    from matplotlib.path import Path as MPath
    from shapely.geometry.polygon import orient

    def draw(ax, g, color):
        # one compound path per polygon (holes wound the other way) so islands inside holes stay visible
        for p in getattr(g, "geoms", [g]):
            if p.is_empty:
                continue
            p = orient(p, 1)
            rings = [np.asarray(p.exterior.coords)] + [np.asarray(i.coords) for i in p.interiors]
            codes = np.concatenate([[MPath.MOVETO] + [MPath.LINETO] * (len(r) - 2) + [MPath.CLOSEPOLY] for r in rings])
            ax.add_patch(PathPatch(MPath(np.concatenate(rings), codes), color=color, lw=0))

    fig, ax = plt.subplots(figsize=(6, 7.5), facecolor=bg)
    ax.set_facecolor(bg)
    draw(ax, base, base_c)
    draw(ax, white, top_c)
    if extra is not None:
        draw(ax, extra, logo["colors"][2])
    for p in getattr(base, "geoms", [base]):
        ax.plot(*p.exterior.xy, color="#555", lw=0.6)
        for i in p.interiors:
            ax.plot(*i.xy, color="#555", lw=0.6)
    x0, y0, x1, y1 = base.bounds
    ax.set_title(f"{logo['name']} keychain  {x1 - x0:.1f} x {y1 - y0:.1f} x {thickness:.1f} mm", color="w", fontsize=11)
    ax.set_aspect("equal")
    ax.autoscale_view()
    ax.axis("off")
    plt.savefig(path, dpi=160, bbox_inches="tight", facecolor=fig.get_facecolor())


def make(key):
    logo = LOGOS[key]
    base2d, white2d, *extra2d = build_2d(logo)
    relief_t = logo["relief_t"]
    base_t = logo.get("base_t", BASE_T)
    base = extrude(base2d, base_t, 0)
    if logo.get("single"):
        # one color: just the cut-out body
        assert base.is_volume
        pre = os.path.join(ROOT, "stl", f"{key}_keychain")
        base.export(f"{pre}_{logo['base']}.stl")
        write_3mf(f"{pre}_1color.3mf", f"{logo['name']} keychain", [(f"{logo['base']}_body", base, FILAMENT[logo["base"]])])
        preview(base2d, Polygon(), os.path.join(ROOT, "images", f"{key}_keychain_preview.png"), logo, base_t)
        print(key, "watertight", base.is_watertight, "extents", np.round(base.extents, 2), "volume", round(base.volume, 1))
        return
    white = extrude(white2d, relief_t, base_t)
    flat = logo.get("flat", False)
    if flat:
        # black fills the top layer everywhere the white is not: one flat face, two colors in the same layers
        base = trimesh.boolean.union([base, extrude(base2d.difference(white2d), relief_t, base_t)], engine="manifold")
    parts = [base, white]
    if extra2d:
        extra = extrude(extra2d[0], relief_t, base_t)
        parts.append(extra)
    single = trimesh.boolean.union(parts, engine="manifold")
    assert all(p.is_volume for p in parts) and single.is_volume
    out = os.path.join(ROOT, "stl")
    os.makedirs(out, exist_ok=True)
    pre = os.path.join(out, f"{key}_keychain")
    base_name = f"{logo['base']}_body" if flat else f"{logo['base']}_base"
    base.export(f"{pre}_{base_name}.stl")
    top_name = f"{logo['top']}_inlay" if flat else f"{logo['top']}_relief"
    white.export(f"{pre}_{top_name}.stl")
    if not flat:  # a flat keychain in one color would just be a plain disc
        single.export(f"{pre}_single_color.stl")
    parts_3mf = [(base_name, base, FILAMENT[logo["base"]]), (top_name, white, FILAMENT[logo["top"]])]
    if extra2d:
        extra_name = f"{logo['extra']}_relief"
        extra.export(f"{pre}_{extra_name}.stl")
        parts_3mf.append((extra_name, extra, FILAMENT[logo["extra"]]))
    write_3mf(f"{pre}_{len(parts_3mf)}color.3mf", f"{logo['name']} keychain", parts_3mf)
    preview(base2d, white2d, os.path.join(ROOT, "images", f"{key}_keychain_preview.png"), logo, base_t + relief_t,
            extra2d[0] if extra2d else None)
    for n, m in [("base", base), ("white", white), ("single", single)]:
        print(key, n, "watertight", m.is_watertight, "extents", np.round(m.extents, 2), "volume", round(m.volume, 1))


def main():
    which = sys.argv[1] if len(sys.argv) > 1 else "all"
    for key in LOGOS if which == "all" else [which]:
        make(key)


if __name__ == "__main__":
    main()
