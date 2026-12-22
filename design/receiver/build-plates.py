"""Build the Receiver faceplates and tag keys from the generated artwork.

The artwork draws every key from a slightly different angle, so its pressed key
cannot stand in for the others. This script takes the straightest key, uses it for
every slot in both states, and sets the bank in a smaller slot. A second slot, for
more than five tags, adds a shorter arrow key at each end. Add and Settings get
narrow keys in a slot of their own. On phones they need another row of housing.
The cabinet around the housing gets a seamless tile of the same grain. The knob gets
the frames that turn its ridges by one place. The dial's printed scale and needle come
from an earlier drawing of the radio.

    uv run --with numpy,scipy,pillow design/receiver/build-plates.py [out-dir]

It prints the coordinates that receiver.css needs.
"""

import pathlib
import sys
from multiprocessing import Pool

import numpy as np
from PIL import Image
from scipy.interpolate import CubicSpline
from scipy.ndimage import affine_transform, gaussian_filter, map_coordinates, maximum_filter, zoom

HERE = pathlib.Path(__file__).parent
OUT = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "../../internal/web/static/tex"

PLATES = {
    "": dict(
        src="03-shared-housing.png",
        slot=(257, 68, 2005, 355),  # inner edge of the original slot
        stripes=(58, 118, 224, 212),
        cut_from=216,
        key=(958, 92, 1306, 347),
        shear=5.5,
        plain=(118, 218),  # rows of the key face with nothing moulded on them
        lit=(630, 128, 953, 345),
        lamp=(738, 74, 860, 108),
        scale=0.75,
        trim=34,
        margin=(17, 4),
        press=15,
        wall=145,  # where the front wall starts in the finished cell
        lamp_scale=0.72,
        face=(24, 57, 109),  # plain rows of the finished key, then the end of its ridges
        arrow=72,
        paged_tag=261,
        action=(76, 136),
        extra=0,
        knob=dict(
            box=(1428, 297, 263, 264),  # these are pixels of the finished plate
            cap=(1568.4, 426.7, 76.3),  # centre and radius
            rim=(1558.4, 428.5, 124.4),
            # The angle of each groove at its inner end, then at the rim.
            inner=[2.5, 15.3, 28.3, 41.4, 54.3, 66.6, 79.0, 91.9, 103.9, 116.0, 128.0, 140.3, 153.8, 167.6, 181.2]
            + [195.1, 208.9, 222.4, 234.6, 246.0, 256.9, 267.4, 277.5, 287.5, 297.6, 307.3, 316.9, 328.1, 338.7, 350.3],
            outer=[3.3, 15.9, 28.6, 41.4, 54.4, 66.6, 78.9, 91.5, 103.6, 115.5, 127.5, 140.7, 154.1, 167.8, 181.8]
            + [195.2, 208.5, 221.9, 234.8, 246.1, 256.7, 267.0, 277.1, 287.3, 297.0, 306.9, 317.7, 328.2, 338.6, 350.7],
        ),
    ),
    "-mobile": dict(
        src="03-shared-housing-mobile.png",
        slot=(54, 84, 1490, 438),
        stripes=None,
        cut_from=200,
        key=(644, 104, 918, 420),
        shear=0,
        plain=(132, 285),
        lit=(362, 150, 640, 420),
        lamp=(446, 88, 582, 126),
        scale=0.9,
        trim=52,
        margin=(17, 4),
        press=17,
        wall=220,
        lamp_scale=0.75,
        face=(32, 110, 177),
        arrow=70,
        paged_tag=219,  # narrower, so the slot keeps its width and its gap to the edge
        action=(140, 204),
        extra=229,  # rows of housing above the tag keys, for the logo and actions
        knob=dict(
            box=(737, 685, 277, 287),
            cap=(881.7, 827.0, 81.4),
            rim=(875.8, 827.8, 133.1),
            inner=[2.8, 15.7, 29.0, 42.3, 55.0, 67.3, 80.0, 92.9, 104.9, 116.7, 128.8, 141.5, 154.9, 168.7, 182.6]
            + [196.5, 210.0, 223.2, 235.0, 245.9, 256.3, 266.6, 276.5, 286.6, 296.6, 306.2, 316.3, 327.3, 338.5, 350.4],
            outer=[3.3, 16.1, 28.9, 42.1, 55.4, 67.7, 80.2, 92.8, 104.9, 116.7, 128.8, 141.8, 155.0, 168.8, 182.7]
            + [196.1, 209.3, 222.6, 234.9, 246.0, 256.3, 266.3, 276.3, 286.3, 296.1, 306.0, 316.8, 327.1, 337.9, 350.5],
        ),
    ),
}
ARROW_STEP = 0.85  # arrow key height against a tag key

# Plain housing in the desktop artwork, used to fill both plates and the cabinet.
PEBBLE = [(32, 212, 246, 372), (32, 44, 246, 116), (2018, 90, 2126, 372)]


KNOB_FRAMES = 12  # one for each degree between two ridges


def ease(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


def smooth(n):
    return ease(np.linspace(0, 1, n))


def cut(img, at, count, axis, fade=14):
    """Remove count rows or columns from at, crossfading the join."""
    img = np.moveaxis(img, axis, 0)
    a, b = img[: at + fade], img[at + count :]
    w = smooth(fade).reshape(-1, *[1] * (img.ndim - 1))
    joined = np.concatenate([a[:at], a[at:] * (1 - w) + b[:fade] * w, b[fade:]])
    return np.moveaxis(joined, 0, axis)


def blur(img, s):
    return gaussian_filter(img, (s, s, 0), mode="nearest")


def seam(e):
    """Mask the right side of the least visible path down through the error e."""
    c = e.copy()
    for i in range(1, len(c)):
        q = np.pad(c[i - 1], 1, constant_values=np.inf)
        c[i] += np.minimum(np.minimum(q[:-2], q[1:-1]), q[2:])
    j = int(c[-1].argmin())
    m = np.ones(e.shape)
    for i in range(len(c) - 1, -1, -1):
        m[i, :j] = 0
        if i:
            lo = max(j - 1, 0)
            j = lo + int(c[i - 1, lo : j + 2].argmin())
    return m


def quilt(sources, h, w, rng, block=34, lap=12):
    """Lay random blocks of real grain, joined along the least visible seam."""
    out = np.zeros((h + block, w + block, 3))
    step = block - lap
    for y in range(0, h, step):
        for x in range(0, w, step):
            best = None
            for _ in range(60):
                s = sources[rng.integers(len(sources))]
                sy, sx = (rng.integers(d - block + 1) for d in s.shape[:2])
                p = s[sy : sy + block, sx : sx + block]
                d = ((p - out[y : y + block, x : x + block]) ** 2).sum(2)
                err = (d[:lap].sum() if y else 0) + (d[:, :lap].sum() if x else 0)
                if best is None or err < best[0]:
                    best = err, p, d
            _, p, d = best
            keep = np.ones((block, block))
            for on, e, axis in ((x, d[:, :lap], 0), (y, d[:lap].T, 1)):
                if not on:
                    continue
                m = np.ones((block, block))
                m[:, :lap] = seam(e)
                keep = np.minimum(keep, m if axis == 0 else m.T)
            k = keep[..., None]
            o = out[y : y + block, x : x + block]
            out[y : y + block, x : x + block] = p * k + o * (1 - k)
    return out[:h, :w]


def panel_grain():
    src = np.asarray(Image.open(HERE / PLATES[""]["src"]).convert("RGB")).astype(float)
    return [unlit(src - blur(src, 9))[b:e, a:d] for a, b, d, e in PEBBLE]


def tile(n=768, lap=24):
    """A square of the panel's grain that repeats without a visible join."""
    out = quilt(panel_grain(), n + lap, n + lap, np.random.default_rng(3))
    for _ in range(2):  # join the right edge to the left, then the bottom to the top
        start, end = out[:, :lap], out[:, n:]
        m = seam(((start - end) ** 2).sum(2))[..., None]
        out = np.concatenate([start * m + end * (1 - m), out[:, lap:n]], 1).transpose(1, 0, 2)
    save(1.25 * out + np.array([44.6, 45.1, 47.9]), "graphite.webp")


def unlit(img):
    """Take the lamp's glow off the grey housing. Orange light barely reaches blue."""
    return img[..., 2:] * np.array([1.0, 0.985, 1.0])


def clean_plate(art, c, rng):
    """The housing with the slot and stripes filled in with its own grain."""
    x0, y0, x1, y1 = c["slot"]
    hole = np.zeros(art.shape[:2])
    hole[y0 - 6 : y1 + 7, x0 - 8 : x1 + 9] = 1
    if c["stripes"]:
        a, b, d, e = c["stripes"]
        hole[b:e, a:d] = 1
    end = y1 + 24
    art = art.copy()
    art[:end] = unlit(art[:end])
    known = (1 - hole)[..., None].copy()
    known[end:] = 0
    near, far = blur(known, 26), blur(known, 110)
    low = (blur(art * known, 26) + 0.02 * blur(art * known, 110)) / (near + 0.02 * far + 1e-9)
    low = blur(low, 8)
    fill = low.copy()
    fill[:end] += 1.25 * quilt(panel_grain(), end, art.shape[1], rng)
    m = gaussian_filter(hole, 2.5)[..., None]
    m = np.maximum(m, hole[..., None])
    return art * (1 - m) + fill * m


def rim_box(art, c, w, h):
    """The slot's own rim at a new size, around an empty well."""
    x0, y0, x1, y1 = c["slot"]
    pad, k = 6, 46
    s = art[y0 - pad : y1 + pad, x0 - pad : x1 + pad]
    W, H = w + 2 * pad, h + 2 * pad
    mid = s.shape[1] * 3 // 4  # clear of the orange glow
    n = W - 2 * k
    top = s[:k, mid - n // 2 :][:, :n] if mid + n // 2 < s.shape[1] - k else s[:k, -k - n : -k]
    bot = s[-k:, mid - n // 2 :][:, :n] if mid + n // 2 < s.shape[1] - k else s[-k:, -k - n : -k]
    v = H - 2 * k
    m = s.shape[0] // 2 - v // 2
    out = np.zeros((H, W, 3))
    out[:k, :k], out[:k, -k:], out[-k:, :k], out[-k:, -k:] = s[:k, :k], s[:k, -k:], s[-k:, :k], s[-k:, -k:]
    out[:k, k:-k], out[-k:, k:-k] = top, bot
    f = 16  # ease the corners into the straight runs
    t = smooth(f)[None, :, None]
    for rows in (slice(0, k), slice(-k, None)):
        out[rows, k : k + f] = s[rows, k : k + f] * (1 - t) + out[rows, k : k + f] * t
        out[rows, -k - f : -k] = out[rows, -k - f : -k] * (1 - t) + s[rows, -k - f : -k] * t
    out[k:-k, :k], out[k:-k, -k:] = s[m : m + v, :k], s[m : m + v, -k:]
    yy, xx = np.mgrid[:H, :W]

    def inside(inset, r):
        dx = np.maximum(np.abs(xx - (W - 1) / 2) - (W / 2 - inset - r), 0)
        dy = np.maximum(np.abs(yy - (H - 1) / 2) - (H / 2 - inset - r), 0)
        return np.clip(r - np.hypot(dx, dy) + 0.5, 0, None)

    # Drop the colour that the lamp and keys threw on the walls.
    out = np.where(inside(pad - 1, 30)[..., None] > 0, out.min(2, keepdims=True), unlit(out))
    deep = np.clip(inside(pad + 7, 24) / 5, 0, 1)[..., None]
    well = np.array([3, 3, 5.0]) + 9 * np.exp(-np.maximum(yy - pad - 6, 0) / 9)[..., None]
    out = out * (1 - deep) + well * deep
    alpha = np.clip(inside(0, 36) / 5, 0, 1)[..., None]
    return out, alpha, pad


def key_master(art, c):
    x0, y0, x1, y1 = c["key"]
    k = art[y0:y1, x0:x1]
    h = k.shape[0]
    if c["shear"]:
        k = np.stack(
            [affine_transform(k[..., i], [[1, 0], [c["shear"] / h, 1]], (0, -c["shear"] / 2), order=3, mode="nearest") for i in range(3)], 2
        )
    k = np.clip(k, 0, 255)
    k[..., 0] = np.minimum(k[..., 0], k[..., 1])  # orange spill from the next key
    s = c["scale"]
    k = np.stack([zoom(gaussian_filter(k[..., i], 0.3), s, order=3) for i in range(3)], 2)
    a, b = (round((v - y0) * s) for v in c["plain"])
    return np.clip(cut(k, (a + b - c["trim"]) // 2 - 7, c["trim"], 0), 0, 255)


def paint_orange(key, art, c):
    """Give the same key the tones of the artwork's orange plastic."""
    x0, y0, x1, y1 = c["lit"]
    lum = np.array([0.2, 0.35, 0.45])
    ref = art[y0:y1, x0:x1].reshape(-1, 3)
    ref = ref[ref.max(1) > 24]
    ref = ref[np.argsort(ref @ lum)]
    n = len(ref) // 512
    ramp = ref[: n * 512].reshape(512, n, 3).mean(1)
    ramp = gaussian_filter(ramp, (5, 0), mode="nearest")
    v = key @ lum
    # Match a few points only. Matching every tone turns faint grain into stains.
    q = np.array([0, 0.12, 0.5, 0.93, 0.985, 1])
    tones = np.quantile(v[key.max(2) > 24], q)
    q = np.interp(v, tones, q) * 511
    out = np.stack([np.interp(q, np.arange(512), ramp[:, i]) for i in range(3)], 2)
    dark = tones[1]
    fade = np.clip(v / dark, 0, 1)[..., None] ** 0.8
    out = np.where(v[..., None] < dark, ramp[int(0.12 * 511)] * fade, out)
    base = gaussian_filter(v, 5)
    grain = np.clip((v - base) / np.maximum(base, 20), -0.12, 0.3)[..., None]
    return out * (1 + 0.5 * grain) + 55 * np.maximum(grain, 0) * np.array([0.3, 1, 0.7])


def cell(key, w, h, top):
    yy = np.arange(h)[:, None, None]
    out = np.zeros((h, w, 3)) + np.array([3, 3, 5.0]) + 9 * np.exp(-yy / 9)
    kh, kw = key.shape[:2]
    kh = min(kh, h - top)
    x = (w - kw) // 2
    key = key[:kh]
    m = np.clip(np.minimum(np.arange(kw), np.arange(kw)[::-1]) / 5, 0, 1)[None, :, None]
    m = m * np.clip(np.arange(kh) / 4, 0, 1)[:, None, None]
    out[top : top + kh, x : x + kw] = key * m + out[top : top + kh, x : x + kw] * (1 - m)
    return out


def narrow(key, w):
    return cut(key, w // 2 - 7, key.shape[1] - w, 1)


def plain_key(key, c, width, less):
    """A shorter, narrower key in plain charcoal, without the ridges."""
    lo, hi, end = c["face"]
    k, n = key.copy(), hi - lo
    for r in range(hi, end + 8):  # mirror the plain face so that its grain runs on
        t = (r - lo) % (2 * n)
        f = max(0, (r - end) / 8)
        k[r] = key[lo + min(t, 2 * n - 1 - t)] * (1 - f) + key[r] * f
    k = narrow(cut(k, 26, less, 0), width)
    v = k @ np.array([0.2, 0.35, 0.45])
    h, w = v.shape
    g = 60 * (v / np.median(v[h // 5 : h // 3, w // 3 : -w // 3])) ** 0.8
    g = np.where(g > 120, 120 + (g - 120) * 0.5, g)
    return g[..., None] * np.array([0.98, 0.99, 1.05])


def sink(key, c, w, h, top):
    """Push a key straight down: less front wall, more shade from the lip."""
    d = c["press"]
    out = cell(key, w, h, top + d)
    y = np.arange(h)[:, None, None] - top - d
    x = np.arange(w)[None, :, None]
    side = np.minimum(x, w - 1 - x) - 4
    out *= 0.95 - 0.6 * np.exp(-((np.maximum(y, 0) / 15) ** 1.3))
    out *= 1 - 0.85 * np.exp(-((np.maximum(side, 0) / 6) ** 1.5))
    out *= 1 - 0.85 * np.clip((np.arange(h)[:, None, None] - (c["wall"] + d - 9)) / 10, 0, 1)
    return out


def pressed(key, art, c, w, h, top):
    """A sunk key with the lamp lit above it."""
    out, d = sink(key, c, w, h, top), c["press"]
    x0, y0, x1, y1 = c["lamp"]
    s = c["lamp_scale"]
    lamp = np.clip(np.stack([zoom(art[y0:y1, x0:x1, i], s, order=3) for i in range(3)], 2), 0, 255)
    lh, lw = lamp.shape[:2]
    ly, lx = max((top + d - lh) // 2 + 2, 0), (w - lw) // 2
    fx = np.clip(np.minimum(np.arange(lw), np.arange(lw)[::-1]) / 12, 0, 1)
    fy = np.clip(np.minimum(np.arange(lh), np.arange(lh)[::-1]) / 4, 0, 1)
    m = (fy[:, None] * fx[None])[..., None]
    box = out[ly : ly + lh, lx : lx + lw]
    out[ly : ly + lh, lx : lx + lw] = np.maximum(lamp * m, box * (1 - m))
    yy, xx = np.mgrid[:h, :w]
    r = np.hypot((xx - w / 2) / (w * 0.24), (yy - ly - lh / 2) / (h * 0.15))
    glow = np.exp(-r * r)[..., None] * np.array([150, 62, 4.0])
    return 255 - (255 - np.clip(out, 0, 255)) * (1 - glow / 255)


def paged_slot(plate, art, c, h, old_w):
    """A slot with a lower one at each end for the arrows, over the plate's own slot."""
    y0, slot_h, W = c["slot"][1], h + 6, plate.shape[1]
    edge, aw, ah = 9, c["arrow"], round(h * ARROW_STEP)
    plate, alpha = plate.copy(), np.zeros(plate.shape[:2] + (1,))
    _, old, pad = rim_box(art, c, old_w, slot_h)
    ox = (W - old_w) // 2
    alpha[y0 - pad : y0 + slot_h + pad, ox - pad : ox + old_w + pad] = old
    alpha[..., 0] = gaussian_filter(maximum_filter(alpha[..., 0], 7), 1)

    def put(rim, m, x, y):
        at = slice(y, y + rim.shape[0]), slice(x, x + rim.shape[1])
        plate[at] = rim * m + plate[at] * (1 - m)
        alpha[at] = np.maximum(alpha[at], m)

    main_w = 5 * c["paged_tag"] + 2 * edge
    mx = (W - main_w) // 2
    rim, m, _ = rim_box(art, c, main_w, slot_h)
    put(rim, m, mx - pad, y0 - pad)
    sy, lx = y0 + (h - ah) // 2, mx - aw
    rim, m, _ = rim_box(art, c, aw + 160, ah + 6)
    n = mx + 7 - (lx - pad)  # end just inside the main slot's wall, which opens it up
    fade = np.clip((n - np.arange(n)) / 5, 0, 1)[None, :, None]
    put(rim[:, :n], m[:, :n] * fade, lx - pad, sy - pad)
    put(rim[:, -n:], m[:, -n:] * fade[:, ::-1], W - (lx - pad) - n, sy - pad)

    x, y = lx - pad - 4, y0 - pad - 4
    w, bh = W - 2 * x, slot_h + 2 * pad + 8
    img = np.concatenate([plate, alpha * 255], 2)[y : y + bh, x : x + w]
    return img, dict(box=(x, y, w, bh), arrow=(lx + edge - x, sy + 3 - y, aw, ah), keys=(mx + edge, 5 * c["paged_tag"]))


def knob_frames(plate, c):
    """Turn the ridges by one place while the light, the shadows and the rim stay put.

    The knob is drawn at an angle and its ridges are not evenly spaced, so the picture
    cannot simply rotate. Each frame slides every ridge along the ring towards the
    place of the next one and blends it into that ridge as it arrives.
    """
    x0, y0, w, h = c["box"]
    (cx, cy, r), (ox, oy, big) = c["cap"], c["rim"]
    n = len(c["inner"])
    pitch = 360 / n

    def angles(marks):
        extra = np.array(marks) - pitch * np.arange(n)
        curve = CubicSpline(np.arange(n + 1), np.append(extra, extra[0]), bc_type="periodic")
        return lambda ridge: pitch * ridge + curve(ridge % n)

    def pick(x, y):
        return np.stack([map_coordinates(plate[..., i], [y, x], order=3, mode="nearest") for i in range(3)], 2)

    # Find how far out each pixel is, from 0 at the cap to 1 at the rim, and on which ridge.
    yy, xx = np.mgrid[y0 : y0 + h, x0 : x0 + w].astype(float)
    out = np.full(xx.shape, 0.7)
    for _ in range(60):
        dx, dy = xx - (cx + out * (ox - cx)), yy - (cy + out * (oy - cy))
        out = np.clip((out + (np.hypot(dx, dy) - r) / (big - r)) / 2, -1.5, 2.5)
    theta = np.degrees(np.arctan2(dy, dx)) % 360
    inner, outer = angles(c["inner"]), angles(c["outer"])
    lean = np.clip((out - 0.42) / 0.54, -0.3, 1.15)
    angle = lambda ridge: (1 - lean) * inner(ridge) + lean * outer(ridge)
    ridge = theta / pitch
    for _ in range(40):
        ridge = ridge - (angle(ridge) - theta) / pitch

    def slid(by):
        a = np.radians(angle(ridge + by))
        reach = r + out * (big - r)
        return pick(cx + out * (ox - cx) + reach * np.cos(a), cy + out * (oy - cy) + reach * np.sin(a))

    # The cap turns on its own in receiver.css, so take its marker off this picture.
    a, reach = np.arctan2(yy - cy, xx - cx), np.hypot(yy - cy, xx - cx)
    off = np.abs((np.degrees(a) + 108 + 180) % 360 - 180)
    m = (ease((17 - off * np.clip(reach / 50, 0.3, 1)) / 4) * ease((r + 5 - reach) / 4))[..., None]
    a = a - np.radians(42)
    still = plate[y0 : y0 + h, x0 : x0 + w] * (1 - m) + pick(cx + reach * np.cos(a), cy + reach * np.sin(a)) * m

    moves = ease((out - 0.06) / 0.22) * ease((1.16 - out) / 0.08)
    frames = []
    for t in np.arange(KNOB_FRAMES) / KNOB_FRAMES:
        b = ease((t - 0.25) / 0.5)
        turned = slid(-t * moves) * (1 - b) + slid((1 - t) * moves) * b
        frames.append(np.where(moves[..., None] > 0, turned, still))
    # Keep the parts that never show plain: under the cap and outside the round clip.
    corner = np.hypot((xx - x0 + 0.5) / w - 0.5, (yy - y0 + 0.5) / h - 0.5) > 0.51
    hidden = ease((0.88 * r - reach) / 6)[..., None]
    plain = still[reach < 0.8 * r].mean(0)
    frames = [np.where(corner[..., None], 0, f * (1 - hidden) + plain * hidden) for f in frames]
    return np.concatenate(frames, 1)


def add_rows(plate, clean, c):
    """Make the housing taller above the tag slot, matching the light at both joins."""
    y, f, rows = 60, 28, c["extra"]
    new = clean[90 : 90 + rows + f]
    light = lambda part: gaussian_filter(part.mean(0), (12, 0), mode="nearest")
    above = light(plate[y - f : y + f]) - light(new[: 2 * f])
    below = light(plate[y - 8 : y + 10]) - light(new[-f:])
    t = np.linspace(0, 1, len(new))[:, None, None]
    new = new + above * (1 - t) ** 2 + below * t**3
    w = np.linspace(0, 1, f)[:, None, None]
    join = plate[y : y + f]
    return np.concatenate([plate[:y], join * (1 - w) + new[:f] * w, new[f:-f], new[-f:] * (1 - w) + join * w, plate[y + f :]])


# Clean runs of small ticks between the big ones, each starting and ending before a tall tick.
TICKS = [(135, 275), (560, 701), (1011, 1117), (1232, 1371), (387, 495), (781, 889)]
BIG_TICKS = [317, 528, 744, 977, 1414]


def printed(art, x0, x1, rows=44):
    """Lift the cream print off the glass, with the baseline on the last rows."""
    part = art[:, x0:x1]
    # The baseline is not quite level in the drawing.
    y = np.arange(52, 66)
    line = np.clip(part[52:66].min(2) - 120, 0, None)
    base = np.polyval(np.polyfit(np.arange(x1 - x0), (line * y[:, None]).sum(0) / line.sum(0), 1), np.arange(x1 - x0))
    part = np.stack([[np.interp(np.arange(rows) + b + 2.5 - rows, np.arange(len(part)), part[:, i, j]) for i, b in enumerate(base)] for j in range(3)], 2)
    part = part.transpose(1, 0, 2)
    alpha = np.clip((part.min(2) - 45) / 120, 0, 1)[..., None]
    ink = np.where(alpha > 0.7, part, np.array([233, 214, 184.0]))
    return np.concatenate([ink, alpha * 255], 2)


def dial_scale(width, margin, marks, name):
    """Print a scale with the big ticks at marks, in percent between the margins."""
    art = np.asarray(Image.open(HERE / "03-dial.png").convert("RGB")).astype(float)
    runs = [printed(art, *t) for t in TICKS]
    out = np.concatenate(runs + runs[2:] + runs[:2], 1)[:, :width]
    for i, mark in enumerate(marks):
        x = round(margin + (width - 2 * margin) * mark / 100)
        big = BIG_TICKS[i % len(BIG_TICKS)]
        near = out[:-6, x - 7 : x + 8]
        near[..., 3] = 0
        tick = printed(art, big - 5, big + 6)
        out[:, x - 5 : x + 6] = tick
    save(out, name)


def needle():
    art = np.asarray(Image.open(HERE / "03-dial.png").convert("RGB")).astype(float)
    x0, y0, w, h, k = 1132, 8, 40, 134, 8
    yy, xx = (np.mgrid[: h * k, : w * k] + 0.5) / k
    stem = np.hypot(xx - 19.5, np.minimum(yy - 5.6, 0)) < 3.1
    side = (yy - 101) / 31
    foot = (side > 0) & (side < 1) & (np.abs(xx - 19.6) < 1 + 14.6 * side)
    alpha = ((stem & (yy < 110)) | foot).reshape(h, k, w, k).mean((1, 3))
    save(np.concatenate([art[y0 : y0 + h, x0 : x0 + w], alpha[..., None] * 255], 2), "needle.webp")


def save(img, name, quality=90):
    im = Image.fromarray(np.clip(img + 0.5, 0, 255).astype("uint8"))
    im.save(OUT / name, quality=quality, method=6)


def build(suffix):
    c = PLATES[suffix]
    art = np.asarray(Image.open(HERE / c["src"]).convert("RGB")).astype(float)
    rng = np.random.default_rng(7)
    key = key_master(art, c)
    lit = paint_orange(key, art, c)
    top, bottom = c["margin"]
    w, h = key.shape[1], key.shape[0] + top + bottom
    up, down = cell(key, w, h, top), pressed(lit, art, c, w, h, top)

    x0, y0, x1, y1 = c["slot"]
    edge = 9
    slot_w, slot_h = 5 * w + 2 * edge, h + 6
    removed = (y1 - y0) - slot_h
    clean = clean_plate(art, c, rng)
    plate = cut(clean, c["cut_from"], removed, 0)
    H, W = plate.shape[:2]
    blank = plate.copy()
    sx = (W - slot_w) // 2
    rim, alpha, pad = rim_box(art, c, slot_w, slot_h)
    box = plate[y0 - pad : y0 + slot_h + pad, sx - pad : sx + slot_w + pad]
    box[:] = rim * alpha + box * (1 - alpha)
    kx, ky = sx + edge, y0 + 3
    # The same corner radius as .tag in receiver.css, clear of the slot's corners.
    yy, xx = np.mgrid[:h, :w] + 0.5
    r = 26
    dx, dy = (np.maximum(np.abs(v - n / 2) - n / 2 + r, 0) for v, n in ((xx, w), (yy, h)))
    m = np.clip(r - np.hypot(dx, dy) + 0.5, 0, 1)[..., None]
    for i in range(5):
        box = plate[ky : ky + h, kx + i * w : kx + (i + 1) * w]
        box[:] = up * m + box * (1 - m)
    full = add_rows(plate, clean, c) if c["extra"] else plate
    save(full, f"cassette{suffix}.webp")
    save(knob_frames(full, c["knob"]), f"knob{suffix}.webp", 84)
    save(np.concatenate([up, down], 1), f"keys{suffix}.webp")

    less = h - round(h * ARROW_STEP)
    short = dict(c, press=round(c["press"] * ARROW_STEP), wall=c["wall"] - less)
    arrow = plain_key(key, c, c["arrow"], less)
    size = c["arrow"], h - less, top
    save(np.concatenate([cell(arrow, *size), sink(arrow, short, *size)], 1), f"arrows{suffix}.webp")

    aw, ah = c["action"]
    less = h - ah
    short = dict(c, press=round(c["press"] * 0.7), wall=c["wall"] - less)
    action = plain_key(key, c, aw, less)
    lit = paint_orange(action * np.array([0.35, 0.6, 1.4]), art, c)
    size = aw, ah, top
    save(np.concatenate([cell(action, *size), sink(action, short, *size), sink(lit, short, *size)], 1), f"actions{suffix}.webp")
    rim, alpha, _ = rim_box(art, c, 2 * aw + 2 * edge, ah + 6)
    save(np.concatenate([rim, alpha * 255], 2), f"slot-actions{suffix}.webp")

    if c["paged_tag"] != w:
        k, size = narrow(key, c["paged_tag"]), (c["paged_tag"], h, top)
        lit = paint_orange(k, art, c)
        save(np.concatenate([cell(k, *size), pressed(lit, art, c, *size)], 1), f"keys-paged{suffix}.webp")
    img, paged = paged_slot(blank, art, c, h, slot_w)
    save(img, f"slot-paged{suffix}.webp")
    paged["box"] = paged["box"][0], paged["box"][1] + c["extra"], *paged["box"][2:]
    print(suffix or "desktop", "paged", paged)
    print(suffix or "desktop", "actions", dict(box=rim.shape[1::-1], key=(edge + 6, 9, aw, ah)))
    print(suffix or "desktop", dict(w=W, h=H + c["extra"], removed=removed, keys=(kx, ky + c["extra"], 5 * w, h), press=c["press"], slot=(sx, y0 + c["extra"], slot_w, slot_h)))


if __name__ == "__main__":
    with Pool(len(PLATES) + 1) as pool:
        cabinet = pool.apply_async(tile)
        pool.map(build, PLATES)
        cabinet.get()
    dial_scale(1254, 46.4, [0, 15.3, 27.5, 43.5, 64.5, 92.4, 100], "scale.webp")
    dial_scale(700, 16.7, [0, 27.5, 43.5, 64.5, 100], "scale-mobile.webp")
    needle()
