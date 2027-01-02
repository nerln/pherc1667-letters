"""Put a published text on an ink map: which of its columns are there, where, and where every letter falls.

    python tools/place_text.py MAP [MAP ...] --weights WEIGHTS [--um 19.192] [--columns 10,11] [--text TEXT.json] [--taught TAUGHT.npz] [--labels] [--out FOLDER]

Nobody tells it where a line, a column or a letter is. MAP is the picture of an ink map, ink bright (--invert if it is dark), upright
and not mirrored. --um is the size of one pixel in micrometres; for the official maps it is read from the file name. WEIGHTS is the
folder of letterclass-v1 (see read_letters.py). TEXT is data/edition_lines.json unless you give another: a list of {"column", "line",
"letters"}, with the letters as you write them: small or capital, with or without accents and brackets, "·" or "." for each one that
cannot be read, in a gap too. "line" is the place of the line in the column: if you cannot read a line, leave its number out. --columns names columns that you already know to be on the
map: then a faint one is placed too, if only one place fits it.

How it works
  1. Lines. In upright slices of the map, the slope and the distance of the lines that repeat best; then a height that changes
     little from slice to slice.
  2. Reading. letterclass-v1 looks at a square of 4.6 mm every 0.7 mm along every line (for lines 6.6 mm apart; the map is scaled).
     It never sees the text.
  3. Columns. For a letter c at a place, the evidence is how much likelier the reader's answer is for a c than for the letters that
     come after the one before. It knows the reader's usual mistakes (a theta is read as omicron in 17% of cases). On letters drawn
     with the usual frequencies the mean of this ratio at a place is 1, however well or badly the reader reads, which is why a high
     product over a column seldom comes by chance. How seldom was measured, not proved (docs/place-text.md). All ways of spacing the
     letters are added up (forward algorithm), the left margin may move a little from line to line, and every place on the map is
     tried. A column is placed when the evidence beats the number of places tried (score >= 0, in powers of ten). Then the columns
     before and after it are looked for 72 mm away, and placed when nine tenths of the probability sit on one spot; this second
     rule, and --columns, ask for no score.
  4. Letters. The mean place of each letter given the whole line, then moved onto the ink around it.

To check a reading of yours, give it with --text. For every letter the program writes which other letter the reader likes best there
(prefers) and how many times more (times). Above a limit it counts as one to look at again; build_viewer.py --placed shows them. With
letters changed on purpose, this found 39% of the wrong ones and blamed 7.2% of the right ones; 56% and 6.5% with --taught, a reader that
has studied other columns of the same scroll (teach_reader.py). See docs/place-text.md.

Writes, in FOLDER (default place_text_out), letters.csv with one row per letter (boxes in pixels of MAP and centres in mm; on_map is 0
where the map has no papyrus), columns.json, text.json (the text as it was understood), and for each map a picture with the letters drawn on it. --labels also writes labels/<map>.png, ink labels for
training made from these letters by label() of build_labels.py (19.192 um per pixel; needs scipy; "no ink" between lines only where
they are 5.2 to 8.3 mm apart). --check compares the result with the boxes of data/letters.csv (official maps of PHerc. 1667 only).
What it has to know, letter widths, usual misreadings and letter frequencies, is in data/place_text.json, learned by
learn_place_text.py from the odd columns. Needs numpy, Pillow, torch and timm.
"""
import argparse
import csv
import json
import re
import sys
import time
import unicodedata
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
import read_letters as RL  # noqa: E402

Image.MAX_IMAGE_PIXELS = None
ROOT = Path(__file__).resolve().parent.parent
PX = 0.038384                                     # mm in one pixel of the grid the reader works on
WINDOW, STEP, LOWER = 4.6, 0.7, 0.2               # mm, for lines 6.6 mm apart; the letters sit 0.2 mm below the line that is found
REACH, PAD = 14, 80                               # steps from one letter to the next, at most; empty steps added on the left
COLUMN, PLAY, SURE = 72.0, 8.0, 0.9               # mm from one column to the next; how far to look around; probability on one spot
LEARNED = json.loads((ROOT / "data/place_text.json").read_text(encoding="utf-8"))
ALPHABET, DISTANCE = LEARNED["alphabet"], LEARNED["line_distance_mm"]
WIDTH = np.array([LEARNED["letter_width_mm"][c] for c in ALPHABET] + [LEARNED["unknown_letter_width_mm"]])     # last: unknown
LATIN = dict(zip("ABEZHIKMNOPTYXC", "ΑΒΕΖΗΙΚΜΝΟΡΤΥΧΣ"))               # Latin capitals that look like Greek ones
SIGNS, SKIPPED = "[](){}\u02cb\u02ca", set("<>⟨⟩⟦⟧|,;:!'\"’‘ʼ᾽᾿῾`´-–—‐/")      # brackets kept for the page; signs left out
ALONE = np.array(LEARNED["letter_frequency"])
AFTER = np.vstack([np.array(LEARNED["next_letter"]), ALONE])                                                  # last: unknown letter before
READ_AS = np.array(LEARNED["read_as"])            # [c, k]: how often a letter c is read as k
ANSWERS = READ_AS / (ALONE @ READ_AS)             # the same, over how often k is read at all


def spacing():
    """Probability of every distance, in steps, from a letter to the next: rows and columns 0..23, 24 for an unknown letter"""
    far, out = np.arange(1, 30) * STEP, np.zeros((25, 25, REACH))
    for a in range(25):
        for b in range(25):
            s = max(LEARNED["spread_mm"] * (1.5 if 24 in (a, b) else 1), .5)
            g = np.exp(-.5 * ((far - (WIDTH[a] + WIDTH[b]) / 2) / s) ** 2)
            g = (.93 * g / g.sum() + .07 / len(far))[:REACH]
            out[a, b] = g / g.sum()
    return out


SPACING = spacing()
DRIFT = np.arange(-3, 4)                          # how the left margin may move from one line to the next, in steps
DRIFT_COST = np.log10(np.exp(-.5 * (DRIFT / 1.3) ** 2) / np.exp(-.5 * (DRIFT / 1.3) ** 2).sum())


# ---------------------------------------------------------------- 1. lines

def smooth(a, sigma):
    """Gaussian along the last axis, zeros outside"""
    r = int(4 * sigma + .5)
    k = np.exp(-np.arange(-r, r + 1) ** 2 / (2 * sigma * sigma))
    n, size = a.shape[-1], a.shape[-1] + 4 * r
    b = np.pad(a, [(0, 0)] * (a.ndim - 1) + [(r, r)])
    return np.fft.irfft(np.fft.rfft(b, size) * np.fft.rfft(k / k.sum(), size), size)[..., 2 * r:2 * r + n]


def full_scale(a):
    """1 for a map of probabilities, 255, 1023, 4095 or 65535 for whole numbers of 8, 10, 12 or 16 bits"""
    high = float(a.max())
    return 1 if high <= 1.5 else next((t for t in (255, 1023, 4095, 65535) if high <= t), high)


def open_map(path, invert=False):
    """The picture as 8-bit grey, ink bright. Other numbers are scaled by the smallest usual full scale that holds them"""
    image = Image.open(path)
    if image.mode not in ("L", "RGB", "RGBA", "LA", "P", "1"):
        a = np.asarray(image, np.float64)
        image = Image.fromarray(np.clip(a * 255 / full_scale(a), 0, 255).round().astype(np.uint8))
    image = image.convert("L")
    return Image.fromarray(255 - np.asarray(image)) if invert else image


def pixel_size(name):
    """Micrometres in one pixel, from the file name of an official map; None for other names"""
    size, level, small = re.search(r"-(\d\.\d+)um-", name), re.search(r"-L(\d)-", name), re.search(r"-ds(\d+)\.", name)
    return float(size[1]) * 2 ** int(level[1] if level else 0) * int(small[1] if small else 1) if size else None


def empty(m, level=2, mm2=4.0):
    from score_map import large_blobs
    return large_blobs(m <= level, mm2 / PX ** 2)


def find_lines(m, low=3.6, high=9.0, wide=24.0, step=4.0):
    """m: the map, 0..255. Distance between lines (mm), slope, x of the slices (mm), height of every line in every slice (mm or nan)"""
    d, known = 4, ~empty(m)
    h, w = m.shape[0] // d * d, m.shape[1] // d * d
    block = lambda a: a[:h, :w].reshape(h // d, d, w // d, d).mean((1, 3))
    ink, seen, p = block(np.minimum(m / 255., .9) * known), block(known), PX * d
    H, W = ink.shape
    across, left = int(wide / p), np.arange(0, max(1, W - int(wide / p) // 2), max(1, int(step / p)))

    def profiles(slope):
        """Ink along lines of this slope, one row per slice, without its slow changes"""
        A, B = np.zeros((len(left), H)), np.zeros((len(left), H))
        for i, x0 in enumerate(left):
            x = np.arange(x0, min(W, x0 + across))
            down = np.round((x - (x0 + across / 2)) * slope).astype(int)
            for s in np.unique(down):
                c, y0, y1 = x[down == s], max(0, -s), min(H, H - s)
                A[i, y0:y1] += ink[y0 + s:y1 + s, c].sum(1)
                B[i, y0:y1] += seen[y0 + s:y1 + s, c].sum(1)
        good = B > .25 * across
        q = np.where(good, A / np.maximum(B, 1), 0)
        q = np.where(good, q - smooth(q, 3 / p) / np.maximum(smooth(good.astype(float), 3 / p), 1e-3), 0)
        return q / np.maximum(np.sqrt((q ** 2).sum(1) / np.maximum((q != 0).sum(1), 1)), 1e-6)[:, None]

    far, best = np.arange(low, high + .01, .05), None
    wave = np.exp(-2j * np.pi * np.outer(np.arange(H) * p, 1 / far))
    for slope in np.arange(-.10, .1001, .01):
        q = profiles(slope)
        power = (np.abs(q @ wave) ** 2 / np.maximum((q != 0).sum(1), 1)[:, None]).mean(0) / np.sqrt(far)
        k = int(power.argmax())
        if best is None or power[k] > best[0]:
            best = power[k], slope, far[k]
    strength, slope, pitch = best
    q = smooth(profiles(slope), .10 * pitch / p)
    n = int(round(pitch / p))
    fit = np.zeros((len(left), n))                                             # how well lines at each phase fit each slice
    for j in range(n):
        for off, sign in ((0, 1), (.5, -1)):
            y = np.arange(j * pitch / n + off * pitch, H * p, pitch) / p
            y = y[y < H - 1]
            i = y.astype(int)
            fit[:, j] += sign * (q[:, i] * (1 - (y - i)) + q[:, i + 1] * (y - i)).sum(1)
    move, off = int(round(slope * step / pitch * n)), np.arange(-4, 5)
    total, back = fit[0].copy(), []
    for i in range(1, len(left)):
        c = np.stack([total[(np.arange(n) - move - o) % n] - .35 * o * o for o in off])
        back.append(c.argmax(0))
        total = c.max(0) + fit[i]
    j = int(total.argmax())
    path = [j]
    for b in back[::-1]:
        j = (j - move - off[b[j]]) % n
        path.append(j)
    phase = np.unwrap(np.array(path[::-1]) / n * 2 * np.pi) / (2 * np.pi) * pitch
    k = int(H * p / pitch)
    y = phase[None] + np.arange(-k - 3, k + 4)[:, None] * pitch
    y = np.where((y > 0) & (y < H * p), y, np.nan)
    return float(pitch), float(slope), (left + across / 2) * p, y[np.isfinite(y).any(1)], float(strength)


# ---------------------------------------------------------------- 2. reading

class Reader:
    """letterclass-v1. Its three networks are loaded one after the other, to stay under about 2 GB. taught: what teach_reader.py wrote"""
    def __init__(self, weights, taught=None):
        self.weights, self.taught = Path(weights), taught
        if taught:
            RL.lesson(taught, "names")
        missing = [f for run in RL.RUNS for f in (f"letterclass-v1-{run}-config.json", f"letterclass-v1-{run}-model.pt") if not (self.weights / f).exists()]
        if missing:
            raise SystemExit(f"not in {weights}: {', '.join(missing)}. See read_letters.py for where to get them")

    def __call__(self, crops):
        """Log probability of the 24 letters for every crop"""
        return RL.ask(crops, self.weights, self.taught)


def read_lines(image, x, y, pitch, reader):
    """The reader's answer every STEP along every line. Returns (line, mm from the left on the scaled map) and the log probabilities of
    the 24 letters, one row per square"""
    k = DISTANCE / pitch
    big = np.array(image.resize((round(image.size[0] * k), round(image.size[1] * k)), Image.BOX if k < 1 else Image.BICUBIC), np.float32)
    hole, half, crops, where = empty(big), WINDOW / 2, [], []
    big /= 255
    for line, heights in enumerate(y):
        fine = np.isfinite(heights)
        if fine.sum() < 2:
            continue
        xs, ys = x[fine] * k, heights[fine] * k
        for u in np.arange(max(0, xs[0] - 12), min(big.shape[1] * PX, xs[-1] + 12), STEP):
            v = float(np.interp(u, xs, ys)) + LOWER
            x0, y0, x1, y1 = (int(round(q / PX)) for q in (u - half, v - half, u + half, v + half))
            if x0 < 0 or y0 < 0 or x1 > big.shape[1] or y1 > big.shape[0] or hole[y0:y1, x0:x1].mean() > .5:
                continue
            crop = RL.cut(big, [q / PX * RL.GRID for q in (u - half, v - half, u + half, v + half)])
            if crop is not None:
                crops.append(crop.astype(np.uint8))                            # whole numbers already
                where.append((line, u))
    return np.array(where).reshape(-1, 2), reader(crops)


def windows(path, reader, um=None, invert=False):
    """Every square that read_lines reads on a map: found line, x and y of its middle in mm on the map, and what the reader says"""
    image, um = open_map(path, invert), um or pixel_size(Path(path).name)
    k = um / 1000 / PX
    image = image.resize((max(1, round(image.size[0] * k)), max(1, round(image.size[1] * k))), Image.BOX if k < 1 else Image.BILINEAR)
    pitch, _, x, y, _ = find_lines(np.asarray(image, np.float32))
    where, said = read_lines(image, x, y, pitch, reader)
    unit, line, u = pitch / DISTANCE, where[:, 0].astype(int), where[:, 1] * (pitch / DISTANCE)
    v = np.zeros(len(u))
    for f in np.unique(line):
        t, fine = line == f, np.isfinite(y[f])
        v[t] = np.interp(u[t], x[fine], y[f][fine]) + LOWER * unit
    return line, u, v, said


# ---------------------------------------------------------------- 3. columns

def evidence(where, logp, width_mm):
    """Three dictionaries by line. [step, 24]: how much likelier the answer there is for each letter than for any; 1 where nothing was
    read. [step, 24]: the answer itself, the probability of each letter according to the reader. And the fraction of a step by which
    the squares of this line stand to the right of the whole steps"""
    ratio, said, rest, steps = {}, {}, {}, int(width_mm / STEP) + 40 + PAD
    for line in np.unique(where[:, 0]):
        k = where[:, 0] == line
        p = np.exp(logp[k].astype(float))
        p /= p.sum(1, keepdims=True)
        first = where[k, 1].min() / STEP
        rest[int(line)] = float(first - round(first))
        at = np.round(where[k, 1] / STEP - rest[int(line)]).astype(int) + PAD
        ratio[int(line)], said[int(line)] = np.ones((steps, 24)), np.zeros((steps, 24))
        ratio[int(line)][at] = p @ ANSWERS.T
        said[int(line)][at] = p
    return ratio, said, rest


def backward(r, mean, text):
    """log10 evidence for the whole line of text, for every step where its first letter may stand"""
    n, total = len(r), 0.
    b = np.ones(n + REACH + 1)
    for j in range(len(text) - 1, -1, -1):
        c, before = text[j], text[j - 1] if j else 24
        here = np.ones(n) if c == 24 else r[:, c] / mean[:, before]
        after = np.ones(n) if j == len(text) - 1 else np.lib.stride_tricks.sliding_window_view(b, REACH)[1:n + 1] @ SPACING[c, text[j + 1]]
        b = np.ones(n + REACH + 1)
        b[:n] = here * after
        top = b[:n].max()
        if top > 1e30:
            b /= top
            total += np.log10(top)
    return np.log10(np.maximum(b[:n], 1e-12)) + total


def shifted(s, by):
    return np.concatenate([np.full(max(by, 0), -99.), s[max(0, -by):len(s) - max(by, 0)], np.full(max(-by, 0), -99.)])


def column_scores(r, mean, lines):
    """{shift of the lines: (score for every margin of the last line, way back)}: line l of the text on found line l + shift, with at
    least three lines of the text on the map, or all of them if there are fewer"""
    order, found = sorted(lines), sorted(r)
    least = min(3, len(order))
    n = max(len(v) for v in r.values())
    one = {(l, f): np.pad(backward(r[f], mean[f], lines[l]), (0, n - len(r[f]))) for l in order for f in found}
    out = {}
    for shift in range(found[0] - order[-1] + least - 1, found[-1] - order[0] - least + 2):
        s, back = np.zeros(n), []
        for i, l in enumerate(order):
            if i:
                c = np.stack([shifted(s, d) + DRIFT_COST[k] for k, d in enumerate(DRIFT)])
                back.append(c.argmax(0))
                s = c.max(0)
            s = s + one.get((l, l + shift), 0.)
        out[shift] = s, back
    return out


def best_place(scores, order, near=None):
    """near = (margin, play, shift, play) to look only there. Returns score (log10, minus the price of the places tried), probability
    on the best spot, shift, {line: margin}"""
    part = {}
    for shift, (s, _) in scores.items():
        if near is None or abs(shift - near[2]) <= near[3]:
            a, b = (0, len(s)) if near is None else (max(0, int(near[0] - near[1])), max(0, int(near[0] + near[1]) + 1))
            if len(s[a:b]):
                part[shift] = a, s[a:b]
    if not part:
        return None
    shift = max(part, key=lambda q: part[q][1].max())
    a, s = part[shift]
    w, top = int(s.argmax()), float(s.max())
    everything = sum(float((10. ** (v - top)).sum()) for _, v in part.values())
    spot = float((10. ** (s[max(0, w - 3):w + 4] - top)).sum()) / everything
    w += a
    margins = {order[-1]: w}
    for b, l in zip(scores[shift][1][::-1], order[::-1][1:]):
        w -= int(DRIFT[b[w]])
        margins[l] = w
    return top - np.log10(sum(len(v) for _, v in part.values())), spot, shift, margins


def place_columns(r, text, known=()):
    """{column: (score, shift, {line: margin}, how it was found)}"""
    mean = {l: np.stack([v @ AFTER[p] for p in range(25)], 1) for l, v in r.items()}
    scores = {c: column_scores(r, mean, lines) for c, lines in text.items()}
    middle = lambda margins: float(np.median(list(margins.values())))
    found = {}
    for c, lines in text.items():
        b = best_place(scores[c], sorted(lines))
        if b and b[0] >= 0:
            found[c] = (b[0], *b[2:], "alone")
    for c in sorted(found, key=lambda q: -found[q][0]):                        # two columns cannot share a place: keep the surer
        for d in list(found):
            if d != c and c in found and abs(middle(found[d][2]) - middle(found[c][2])) * STEP < 50 and found[d][0] < found[c][0]:
                del found[d]
    while True:
        new = None
        for c in sorted(found):
            for d in (c - 1, c + 1):
                if new is None and d in text and d not in found:
                    b = best_place(scores[d], sorted(text[d]), (middle(found[c][2]) + (d - c) * COLUMN / STEP, PLAY / STEP, found[c][1], 1))
                    new = (d, (b[0], *b[2:], "next to a placed column")) if b and b[1] >= SURE else None
        for c in known:
            if new is None and c in text and c not in found:
                b = best_place(scores[c], sorted(text[c]))
                new = (c, (b[0], *b[2:], "known to be here")) if b and b[1] >= SURE else None
        if new is None:
            return found, mean
        found[new[0]] = new[1]


# ---------------------------------------------------------------- 4. letters

def other(said, step, letter):
    """The letter that the reader likes best there instead of the one written, and how many times more; ("", "") without papyrus"""
    near = [k for k in range(max(0, step - 1), min(len(said), step + 2)) if said[k].any()]
    if not near:
        return "", ""
    p = said[max(near, key=lambda k: said[k, letter])].copy()
    own, p[letter] = p[letter], 0
    return ALPHABET[int(p.argmax())], float(p.max() / max(own, 1e-9))


def spread(r, mean, text, margin):
    """Mean step and its spread for every letter of a line whose first letter stands near `margin`"""
    n = len(r)
    start = np.exp(-.5 * ((np.arange(n) - margin) / 3.) ** 2)
    here = [np.ones(n) if c == 24 else r[:, c] / mean[:, text[j - 1] if j else 24] for j, c in enumerate(text)]
    f = start / start.sum() * here[0]
    ahead = [f / f.sum()]
    for j in range(1, len(text)):
        g, f = SPACING[text[j - 1], text[j]], np.zeros(n)
        for k in range(1, REACH + 1):
            f[k:] += g[k - 1] * ahead[-1][:n - k]
        f = f * here[j]
        ahead.append(f / max(f.sum(), 1e-300))
    b, out = np.ones(n), [None] * len(text)
    for j in range(len(text) - 1, -1, -1):
        q = ahead[j] * b
        q /= max(q.sum(), 1e-300)
        m = float(q @ np.arange(n))
        out[j] = m, float(np.sqrt(q @ (np.arange(n) - m) ** 2))
        if j:
            g, h, b = SPACING[text[j - 1], text[j]], b * here[j], np.zeros(n)
            for k in range(1, REACH + 1):
                b[:n - k] += g[k - 1] * h[k:]
            b /= max(b.max(), 1e-300)
    return out


def onto_ink(m, x, y, width):
    """Move a point (mm) to the middle of the ink around it, 1.5 mm at most"""
    x0, y0, sx, sy = x, y, .3 * width, 1.3
    for _ in range(2):
        a, b, c, d = int(max(0, (y - 2.2 * sy) / PX)), int((y + 2.2 * sy) / PX) + 1, int(max(0, (x - 2.2 * sx) / PX)), int((x + 2.2 * sx) / PX) + 1
        z = m[a:b, c:d] / 255
        if not z.size:
            break
        v, u = (np.arange(a, a + z.shape[0]) + .5) * PX, (np.arange(c, c + z.shape[1]) + .5) * PX
        w = np.maximum(z - .25, 0) * np.exp(-.5 * ((v - y) / sy) ** 2)[:, None] * np.exp(-.5 * ((u - x) / sx) ** 2)
        if w.sum() < 3:
            break
        x, y = x + 1.6 * ((w.sum(0) @ u) / w.sum() - x), y + 1.6 * ((w.sum(1) @ v) / w.sum() - y)
        x, y = x0 + np.clip(x - x0, -1.5, 1.5), y0 + np.clip(y - y0, -1.5, 1.5)
    return x, y


def box_of(m, x, y, width):
    """Bounds (mm) of the ink in the room of one letter, and the share of it that is ink"""
    hx, hy = width / 2 + .25, 1.9
    a, b, c, d = max(int((y - hy) / PX), 0), int((y + hy) / PX), max(int((x - hx) / PX), 0), int((x + hx) / PX)
    ink = m[a:b, c:d] >= 127.5
    if ink.sum() <= 12:
        return (x - hx, y - 1.5, x + hx, y + 1.5), float(ink.mean()) if ink.size else 0.
    v, u = np.nonzero(ink)
    return ((c + u.min()) * PX, (a + v.min()) * PX, (c + u.max() + 1) * PX, (a + v.max() + 1) * PX), float(ink.mean())


def place(path, text, reader, um=None, invert=False, known=()):
    """Everything for one map. Returns (rows, columns, facts)"""
    image, name = open_map(path, invert), Path(path).name
    um = um or pixel_size(name)
    k = um / 1000 / PX
    image = image.resize((max(1, round(image.size[0] * k)), max(1, round(image.size[1] * k))), Image.BOX if k < 1 else Image.BILINEAR)
    facts = {"map": name, "um_per_pixel": round(um, 3)}
    if min(image.size) * PX < 20:
        return [], {}, facts | {"problem": f"only {image.size[0] * PX:.0f} x {image.size[1] * PX:.0f} mm: too small to find lines (is --um right?)"}
    m = np.asarray(image, np.float32)
    pitch, slope, x, y, strength = find_lines(m)
    where, logp = read_lines(image, x, y, pitch, reader)
    facts |= {"line_distance_mm": round(pitch, 2), "slope": round(slope, 2), "squares_read": len(logp)}
    if len(np.unique(where[:, 0])) < 4:
        return [], {}, facts | {"problem": "fewer than four lines of papyrus to read"}
    r, said, rest = evidence(where, logp, image.size[0] * PX * DISTANCE / pitch)
    found, mean = place_columns(r, text, known)
    rows, unit, hole = [], pitch / DISTANCE, empty(m)                          # from the scaled map back to this one
    for c, (score, shift, margins, how) in sorted(found.items()):
        for l, letters in sorted(text[c].items()):
            f = l + shift
            if f not in r:
                continue
            fine = np.isfinite(y[f])
            for i, (step, sd) in enumerate(spread(r[f], mean[f], letters, margins[l])):
                u = (step - PAD + rest[f]) * STEP * unit
                if letters[i] == 24 or not 1 < u < image.size[0] * PX - 1:
                    continue
                width = WIDTH[letters[i]] * unit
                u, v = onto_ink(m, u, float(np.interp(u, x[fine], y[f][fine])) + LOWER, width)
                box, share = box_of(m, u, v, width)
                room = hole[max(0, int((v - 1.5) / PX)):int((v + 1.5) / PX) + 1, max(0, int((u - width / 2) / PX)):int((u + width / 2) / PX) + 1]
                s = int(round(step))
                prefers, times = other(said[f], s, letters[i])
                rows.append({"map": name, "column": c, "line": l, "index": i, "letter": ALPHABET[letters[i]], "x_mm": round(u, 3), "y_mm": round(v, 3), "spread_mm": round(sd * STEP * unit, 2),
                             **{f"box_{q}": round(z * 1000 / um, 1) for q, z in zip(("x0", "y0", "x1", "y1"), box)}, "ink_share": round(share, 3), "on_map": int(room.size > 0 and room.mean() <= .5),
                             "reader": round(float(said[f][max(0, s - 1):s + 2, letters[i]].max()), 3), "prefers": prefers, "times": f"{times:.3g}" if prefers else ""})
    return rows, {str(c): {"score": round(v[0], 1), "found": v[3], "letters": sum(q["column"] == c for q in rows), "on_map": sum(q["on_map"] for q in rows if q["column"] == c)} for c, v in sorted(found.items())}, facts


def draw(path, rows, target, font, invert=False, width=2400):
    """The map, dark ink on light, with every placed letter above its box: green where the reader alone gives it at least even odds,
    orange where it does not, grey where the map has no papyrus"""
    image = Image.fromarray(255 - np.asarray(open_map(path, invert)))
    k = min(1, width / image.size[0])
    image = image.resize((round(image.size[0] * k), round(image.size[1] * k)), Image.BOX).convert("RGB")
    d = ImageDraw.Draw(image)
    if rows:
        face = ImageFont.truetype(font, max(9, round(float(np.median([q["box_y1"] - q["box_y0"] for q in rows])) * k * .8)))
        for q in rows:
            colour = (150, 150, 150) if not q["on_map"] else (0, 122, 61) if q["reader"] >= .5 else (221, 112, 0)
            b = [q[f"box_{z}"] * k for z in ("x0", "y0", "x1", "y1")]
            d.rectangle(b, outline=colour)
            d.text(((b[0] + b[2]) / 2, b[1] - 1), q["letter"], fill=colour, font=face, anchor="mb")
    image.save(target)


def ink_labels(path, rows, um, target, text_file, invert=False):
    """Ink labels from the placed letters, as label() of build_labels.py makes them from letters.csv. Its last step, which looks at
    the letters of overlapping segments, is not done here"""
    import build_labels as B
    pixel = 19.192
    image, k = open_map(path, invert), um / pixel
    image = image if abs(k - 1) < 1e-3 else image.resize((round(image.size[0] * k), round(image.size[1] * k)), Image.BOX if k < 1 else Image.BILINEAR)
    edition = {(e["column"], e["line"]): e for e in entries(text_file)}
    letters, lines = {}, {}
    for q in rows:
        key = q["column"], q["line"]
        state = edition[key]["states"][q["index"]]
        letters.setdefault(key, []).append({"index": q["index"], "box": [q[f"box_{z}"] * k for z in ("x0", "y0", "x1", "y1")], "state": state,
                                            "ink": "clear" if q["reader"] >= .5 and q["spread_mm"] < 1.3 else "damaged", "at": (q["x_mm"] * 1000 / pixel, q["y_mm"] * 1000 / pixel)})
    for key, line in letters.items():
        if len(line) >= 3:
            x, y = np.array([r["at"] for r in line]).T
            fit = np.polyfit(x, y, 1) if np.ptp(x) > 800 else (0., np.median(y))
            lines[key] = [[float(u), float(np.polyval(fit, u))] for u in np.linspace(x.min(), x.max(), 4)]
    out = B.label(np.asarray(image), {key: v for key, v in letters.items() if key in lines}, lines, edition)
    target.parent.mkdir(exist_ok=True)
    Image.fromarray(out).save(target, optimize=True)
    return {n: round(float((out == v).sum() * B.CM2), 2) for v, n in B.KINDS.items()}


def letters_of(line):
    """A line as a person writes it: (capitals, with · for what cannot be read; x for each of them, with the brackets where they are; the
    state of each; characters that are no Greek letter; Latin letters taken for the Greek ones). Accents, breathings, spaces, commas and
    hyphens are left out, an iota below is written out, a dot below makes a letter uncertain, and alone it is a letter not read"""
    chars, letters, signs, states, odd, latin, lost = unicodedata.normalize("NFD", line), "", "", [], "", "", False
    for i, ch in enumerate(chars):
        if ch == "\u0345":
            c = "Ι"
        elif ch == "\u0323":
            j = i - 1
            while j >= 0 and unicodedata.combining(chars[j]):
                j -= 1
            if j >= 0 and chars[j].isalpha():
                states[-1:] = ["uncertain" if q == "certain" else q for q in states[-1:]]
                continue
            c = "·"
        elif ch in "·.?":
            c = "·"
        elif ch in SIGNS:
            lost, signs = ch == "[" if ch in "[]" else lost, signs + ch
            continue
        elif unicodedata.combining(ch) or ch.isspace() or ch in SKIPPED:
            continue
        else:
            c = "Σ" if ch.upper() == "Ϲ" else ch.upper()
            if c in LATIN:
                latin, c = latin + c, LATIN[c]
            if c not in ALPHABET:
                odd += ch
                continue
        letters, signs = letters + c, signs + "x"
        states.append("trace" if c == "·" else "restored" if lost else "certain")
    return letters, signs, states, odd, latin


def entries(file):
    """The lines of a text file, checked: a list of {"column", "line", "letters", "signs", "states", "text"}. Says what is wrong, and where"""
    example = '[{"column": 12, "line": 4, "letters": "ΚΑΙΤ·ΔΕ"}, ...]'
    try:
        raw = Path(file).read_bytes()
        data = json.loads(raw.decode("utf-16" if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8-sig"))
    except OSError as error:
        raise SystemExit(f"{file}: {error.strerror}")
    except UnicodeDecodeError:
        raise SystemExit(f"{file}: save it as UTF-8 text")
    except json.JSONDecodeError as error:
        raise SystemExit(f"{file}: not valid JSON at line {error.lineno}: {error.msg}. It has to look like {example}")
    if not isinstance(data, list) or not data or not all(isinstance(e, dict) for e in data):
        raise SystemExit(f"{file}: it has to be a list like {example}")
    out, seen, latin = [], {}, {}
    for k, e in enumerate(data, 1):
        if missing := [q for q in ("column", "line", "letters") if q not in e]:
            raise SystemExit(f"{file}: entry {k} has no {' and no '.join(missing)}. It has to look like {example}")
        try:
            c, n = int(e["column"]), int(e["line"])
        except (TypeError, ValueError):
            raise SystemExit(f"{file}: entry {k}: column and line have to be whole numbers, not {e['column']!r} and {e['line']!r}")
        if (c, n) in seen:
            raise SystemExit(f"{file}: column {c}, line {n} is there twice, in entries {seen[c, n]} and {k}")
        seen[c, n] = k
        letters, signs, states, odd, foreign = letters_of(str(e["letters"]))
        if odd:
            raise SystemExit(f"{file}: column {c}, line {n}: not a Greek letter: {' '.join(dict.fromkeys(odd))}")
        if foreign:
            latin[c, n] = foreign
        given = e.get("states") or []
        out.append(e | {"column": c, "line": n, "letters": letters, "signs": signs, "states": given if len(given) == len(letters) else states, "text": e.get("text") or str(e["letters"])})
    if latin:
        print(f"{file}: Latin letters taken for the Greek ones that look like them: " + "; ".join(f"column {c}, line {n}: {''.join(dict.fromkeys(v))}" for (c, n), v in latin.items()))
    return out


def load_text(file):
    """{column: {line: [number of each letter, 24 for one that cannot be read]}}. Lines without letters are left out"""
    out, number = {}, {c: i for i, c in enumerate(ALPHABET)}
    for e in entries(file) if isinstance(file, (str, Path)) else file:
        if e["letters"]:
            out.setdefault(e["column"], {})[e["line"]] = [number.get(c, 24) for c in e["letters"]]
    return out


def columns_asked(given, text):
    """"9,11-13" -> [9, 11, 12, 13], all of them in the text"""
    out = []
    for part in filter(None, given.replace(" ", "").split(",")):
        ends = re.fullmatch(r"(\d+)(?:-(\d+))?", part)
        if not ends:
            raise SystemExit(f"--columns {given}: give numbers such as 10,11 or 9-12")
        if ends[2] and int(ends[2]) < int(ends[1]):
            raise SystemExit(f"--columns {given}: the smaller number first")
        out += range(int(ends[1]), int(ends[2] or ends[1]) + 1)
    if set(out) - set(text):
        raise SystemExit(f"--columns {given}: the columns here are {', '.join(map(str, sorted(text)))}")
    return out


def check(rows, maps):
    """Distance, in mm, from every placed letter to the box drawn for it in data/letters.csv"""
    drawn = {}
    for r in csv.DictReader(open(ROOT / "data/letters.csv", encoding="utf-8")):
        if r["state"] in ("certain", "uncertain", "above_line") and r["ink"] != "none" and r["letter"] in ALPHABET:
            centre = [(float(r[f"box_{q}0"]) + float(r[f"box_{q}1"])) / 2 * 0.002399 for q in "xy"]
            drawn.setdefault((r["segment"], int(r["column"])), {})[int(r["line"]), int(r["index"])] = centre
    segment, far = {Path(m).name: Path(m).name.split("__")[0] for m in maps}, {}
    for q in rows:
        here = drawn.get((segment[q["map"]], q["column"]), {})
        d = far.setdefault((q["map"], q["column"]), [])
        if (q["line"], q["index"]) in here:
            x, y = here[q["line"], q["index"]]
            d.append(float(np.hypot(q["x_mm"] - x, q["y_mm"] - y)))
    there = sum((s, n) in drawn for s in segment.values() for n in range(100))
    if not there:
        print("\ncheck: no map here has the file name of a segment of data/letters.csv, so there is nothing to compare")
        return
    v = np.array([d for k in far for d in far[k]])
    print(f"\ncheck: {there} times a column with drawn letters is on these maps; placed {len(far)} times, {sum(bool(d) and np.median(d) < 2 for d in far.values())} in the right place (median under 2 mm)")
    for (m, n), d in sorted(far.items(), key=lambda q: (q[0][0], q[0][1])):
        print(f"  {m.split('__')[0]}{f' ({pixel_size(m):.3f} um in a pixel)' if pixel_size(m) else ''} column {n}: " + (f"{len(d)} letters to compare, median {np.median(d):.2f} mm, within 1 mm {np.mean(np.array(d) <= 1):.0%}" if d else "no drawn letter to compare"))
    if len(v):
        print(f"  all: {len(v)} letters, median {np.median(v):.2f} mm, within 1 mm {np.mean(v <= 1):.0%}, within 2 mm {np.mean(v <= 2):.0%}")


def main():
    a = argparse.ArgumentParser(description="Put a published text on an ink map, letter by letter.")
    a.add_argument("maps", nargs="+", type=Path)
    a.add_argument("--weights", required=True, help="folder with letterclass-v1")
    a.add_argument("--text", type=Path, default=ROOT / "data/edition_lines.json", help='JSON list of {"column": 5, "line": 3, "letters": "ΤΟΜ·"}; default: the published text')
    a.add_argument("--taught", type=Path, help="what teach_reader.py wrote: the reader after studying other columns of this scroll")
    a.add_argument("--um", type=float, help="micrometres in one pixel of the picture; read from the name of the official maps")
    a.add_argument("--columns", default="", help="columns you know to be on the map, for example 10,11 or 9-12")
    a.add_argument("--invert", action="store_true", help="ink is dark on the picture")
    a.add_argument("--labels", action="store_true", help="also write ink labels for training (needs scipy)")
    a.add_argument("--check", action="store_true", help="compare with the boxes of data/letters.csv")
    a.add_argument("--out", type=Path, default=Path("place_text_out"))
    a.add_argument("--font", default="/System/Library/Fonts/Supplemental/Arial Unicode.ttf", help="any font with Greek, for the pictures")
    a = a.parse_args()
    if missing := [str(m) for m in a.maps if not m.is_file()]:                 # everything that can go wrong early goes wrong here
        raise SystemExit(f"no such file: {', '.join(missing)}")
    if nameless := [m.name for m in a.maps if not (a.um or pixel_size(m.name))]:
        raise SystemExit(f"{', '.join(nameless)}: give --um, the size of one pixel in micrometres")
    if len({m.name for m in a.maps}) < len(a.maps):
        raise SystemExit("two of the maps have the same file name: run them one at a time, each with its own --out")
    if a.labels:
        import build_labels  # noqa: F401
    written = entries(a.text)
    text = load_text(written)
    if a.text.resolve() != (ROOT / "data/edition_lines.json").resolve():       # a text of the user: say how it was understood
        for c, lines in sorted(text.items()):
            hole = sorted(set(range(min(lines), max(lines))) - set(lines))
            print(f"text, column {c}: lines {min(lines)} to {max(lines)}, {sum(map(len, lines.values()))} letters, {sum(q == 24 for v in lines.values() for q in v)} of them not read"
                  + (f". No line {', '.join(map(str, hole))}: if it is on the papyrus and you cannot read it, that is right" if hole else ""))
    if a.taught:
        studied = RL.lesson(a.taught, "names")["columns"]
        print(f"the letter reader has studied columns {', '.join(map(str, studied))}: it is not an independent check of a reading of those")
    known, reader, everything, summary = columns_asked(a.columns, text), Reader(a.weights, a.taught), [], []
    short = [m.name.split("__")[0].rsplit(".", 1)[0] if "__" not in m.name else m.name.split("__")[0] for m in a.maps]
    short = [s if short.count(s) == 1 else m.stem for s, m in zip(short, a.maps)]
    short = [s if short.count(s) == 1 else f"{s}-{i + 1}" for i, s in enumerate(short)]
    RL.writable(a.out)
    fields = ["map", "column", "line", "index", "letter", "x_mm", "y_mm", "spread_mm", "box_x0", "box_y0", "box_x1", "box_y1", "ink_share", "on_map", "reader", "prefers", "times"]
    for path, name in zip(a.maps, short):
        start = time.time()
        rows, columns, facts = place(path, text, reader, a.um, a.invert, known)
        everything += rows
        if a.labels and rows:
            facts["labels_cm2"] = ink_labels(path, rows, facts["um_per_pixel"], a.out / "labels" / f"{name}.png", a.text, a.invert)
        summary.append(facts | {"taught": bool(a.taught), "columns": columns})
        found = ", ".join(f"column {c} ({v['letters']} letters, {v['on_map']} of them on papyrus, score {v['score']}, {v['found']})" for c, v in columns.items())
        print(f"{name}: " + facts.get("problem", f"lines {facts.get('line_distance_mm')} mm apart; " + (found or "no column of this text found. Is this text on this map, and more than a few lines long? Is the ink bright, and the map upright and not mirrored?")) + f"; {time.time() - start:.0f} s", flush=True)
        try:
            draw(path, rows, a.out / f"{name}.jpg", a.font, a.invert)
        except OSError as error:
            print("no picture:", error, file=sys.stderr)
        with open(a.out / "letters.csv", "w", encoding="utf-8", newline="") as f:  # after every map, so that nothing is lost
            w = csv.DictWriter(f, fields, lineterminator="\n")
            w.writeheader()
            w.writerows(everything)
        (a.out / "text.json").write_text(json.dumps([{k: e[k] for k in ("column", "line", "letters", "signs", "states", "text")} for e in written], ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        (a.out / "columns.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(len(everything), "letters in", a.out / "letters.csv")
    if a.check:
        check(everything, a.maps)


if __name__ == "__main__":
    main()
