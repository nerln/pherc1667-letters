"""3D ink strokes for the official 3D trainer (ScrollPrize/villa, vesuvius.ink_detection.stos), from this package's labels.

    python tools/build_3d.py depth w030      find the written face of the sheet in the official surface volume
    python tools/build_3d.py strokes w030    draw the strokes and carry them into both scans
    python tools/build_3d.py check           keep in the older scan only the strokes whose face shows there too
    python tools/build_3d.py write           stos/*.parquet, with one manifest per scan

What each step does:

depth    The official surface wanders up to 20 voxels off the papyrus, too far for a 3D label. The scan itself shows the
         face: along the normal it jumps from dark (air) to bright (papyrus). The strongest jump within 20 voxels of the
         surface is taken, every 38 um. Reads the surface volume over the network, about 1 GB for a large segment.
strokes  Ink: the centre lines of the strokes in labels/, cut where they cross, each tied to its letter. No ink: one
         stroke of up to 1 mm in every square millimetre between lines and between columns, and the centre lines of the
         gaps between letters. Every point is moved to the face, plus 2.2 voxels into the sheet, which is where the
         team's own strokes sit. Points without a clear face are dropped. The surfaces of the two scans share one grid,
         so the same point has a place in both.
check    Reads the 7.91 um volume at half resolution around every stroke, about 5 GB over the network. A stroke stays if the
         papyrus just inside the face is brighter than what lies just outside it by at least 12 grey levels, and if no
         point of it falls where that scan is blank.
write    One row per stroke, in the columns the trainer reads (scroll, scribble_id, label, grown, parent_id, points_zyx)
         and a few it ignores (segment, column, line, index, letter, ink, where).

depth, strokes and check need numpy, scipy, scikit-image, Pillow and tifffile; write needs numpy and pyarrow.
"""
import argparse
import csv
import io
import json
import time
import urllib.error
import urllib.request
import warnings
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
WORK = ROOT / "work"                                   # intermediate files, not part of the package
BUCKET = "https://vesuvius-challenge-open-data.s3.us-east-1.amazonaws.com/PHerc1667"
SCANS = {
    "2.399um": {"surface": "20251217075048-2.399um-t2", "voxel": 2.399,
                "volume": f"{BUCKET}/volumes/20251217075048-2.399um-0.2m-78keV-masked.zarr"},
    "7.91um": {"surface": "20231117161658-7.91um", "voxel": 7.91,
               "volume": "https://data.aws.ash2txt.org/samples/PHerc1667/volumes/20231117161658-7.910um-53keV-masked.zarr"},
}
LAYERS, TILE, PIXEL = 109, 128, 16                     # surface volume: layers, chunk side; one pixel of level 4 is 16 voxels
REACH, WINDOW, MIN_JUMP = 20, 7, 12.                   # search range and averaging window in voxels; smallest jump in grey levels
INTO_SHEET = 2.2                                       # voxels from the jump to the team's strokes, measured on w018 alone
BLANK_791 = 4223, 4605                                 # z of the 7.91 um scan between which the published volume holds no data
MAX_OFFSET, MAX_STEP = 18., 6.                         # voxels: farthest trusted face, largest change between two points
CELL, SHORTEST = 52, 4                                 # label pixels of 19.192 um: 1 mm, 77 um
WHERE = {1: "stroke", 2: "between_lines", 3: "between_columns", 4: "between_letters", 5: "inside_letter"}
AROUND = [(-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)]


def fetch(url):
    """Bytes of a public file, None if it does not exist"""
    for wait in (1, 4, 15, None):
        try:
            return urllib.request.urlopen(url, timeout=60).read()
        except urllib.error.HTTPError as e:
            if e.code in (403, 404):
                return None
            if wait is None:
                raise
        except OSError:
            if wait is None:
                raise
        time.sleep(wait)


def load_labels(segment):
    from PIL import Image
    Image.MAX_IMAGE_PIXELS = None
    return np.asarray(Image.open(ROOT / "labels" / f"{segment}.png"))


class Surface:
    """An official surface: grid position (row, column) -> z, y, x in the scan and the unit normal, which points into the sheet"""

    def __init__(self, segment, scan):
        folder = f"{BUCKET}/segments/{segment}/mesh/{segment.split('-')[0]}-on-{SCANS[scan]['surface']}.tifxyz"
        file = WORK / "surfaces" / f"{segment}_{scan}.npy"
        if not file.exists():
            import tifffile
            file.parent.mkdir(parents=True, exist_ok=True)
            np.save(file, np.stack([tifffile.imread(io.BytesIO(fetch(f"{folder}/{c}.tif"))) for c in "zyx"], -1).astype(np.float32))
        grid = np.load(file).astype(np.float64)
        known = (grid > 0).all(-1)
        grid[~known] = np.nan
        normal = np.cross(np.gradient(grid, axis=0), np.gradient(grid, axis=1))
        with np.errstate(invalid="ignore", divide="ignore"):
            normal /= np.linalg.norm(normal, axis=-1, keepdims=True)
        self.known = known & np.isfinite(normal).all(-1)
        self.grid, self.normal = np.nan_to_num(grid), np.nan_to_num(normal)
        self.tree = None

    def take(self, values, position):
        from scipy.ndimage import map_coordinates
        return np.stack([map_coordinates(values[..., k], position.T, order=1, mode="nearest") for k in range(3)], -1)

    def at(self, position, inwards):
        """z, y, x of points on the grid, moved `inwards` voxels into the sheet, and whether the surface is known there"""
        from scipy.ndimage import map_coordinates
        point, normal = self.take(self.grid, position), self.take(self.normal, position)
        normal /= np.maximum(np.linalg.norm(normal, axis=-1, keepdims=True), 1e-9)
        good = map_coordinates(self.known.astype(np.float32), position.T, order=1, mode="constant") > .999
        return point + normal * np.asarray(inwards)[:, None], good

    def find(self, points, reach=80.):
        """The other way round, for points z, y, x: the place on the grid under each one, how far into the sheet it lies,
        and whether there is a place under it at all"""
        from scipy.spatial import cKDTree
        if self.tree is None:
            self.nodes, self.tree = np.argwhere(self.known), cKDTree(self.grid[self.known])
        near, node = self.tree.query(points, distance_upper_bound=reach)
        found = np.isfinite(near)
        target, place = points[found], self.nodes[node[found]].astype(np.float64)
        end, h = np.array(self.known.shape) - 1., .25
        for _ in range(6):                                                                  # Gauss-Newton on the bilinear surface
            rest = target - self.take(self.grid, place)
            a, b = ((self.take(self.grid, np.clip(place + d, 0, end)) - self.take(self.grid, np.clip(place - d, 0, end))) / (2 * h)
                    for d in ([h, 0], [0, h]))
            aa, bb, ab, ar, br = ((u * v).sum(-1) for u, v in ((a, a), (b, b), (a, b), (a, rest), (b, rest)))
            det = np.maximum(aa * bb - ab * ab, 1e-9)
            place = np.clip(place + np.clip(np.stack([(bb * ar - ab * br) / det, (aa * br - ab * ar) / det], -1), -1.5, 1.5), 0, end)
        foot, good = self.at(place, np.zeros(len(place)))
        rest, normal = target - foot, self.take(self.normal, place)
        normal /= np.maximum(np.linalg.norm(normal, axis=-1, keepdims=True), 1e-9)
        depth = (rest * normal).sum(-1)
        good &= np.linalg.norm(rest - depth[:, None] * normal, axis=-1) < 8                 # beside the edge of the surface
        position, inwards = np.zeros((len(points), 2)), np.zeros(len(points))
        position[found], inwards[found] = place, depth
        found[found] = good
        return position, inwards, found


def find_face(block):
    """Position of the face in voxels from the surface (positive: into the sheet) and the size of its jump, for (layers, y, x)"""
    from scipy.ndimage import gaussian_filter1d, median_filter
    middle = LAYERS // 2
    empty = (block > 0).mean(0) < .5
    v = gaussian_filter1d(block[::-1].astype(np.float32), 1., axis=0)                       # layers run against the normal
    v = gaussian_filter1d(gaussian_filter1d(v, .7, axis=1), .7, axis=2)
    total = np.concatenate([np.zeros((1, *v.shape[1:]), np.float32), v.cumsum(0)])
    i = np.arange(middle - REACH, middle + REACH + 1)
    jump = (total[i + WINDOW] - total[i]) / WINDOW - (total[i] - total[i - WINDOW]) / WINDOW
    best = jump.argmax(0)
    size = np.take_along_axis(jump, best[None], 0)[0]
    inner = np.clip(best, 1, len(i) - 2)
    a, b, c = (np.take_along_axis(jump, (inner + o)[None], 0)[0] for o in (-1, 0, 1))
    bend = a - 2 * b + c
    peak = np.where((best == inner) & (bend < -1e-3), .5 * (a - c) / np.where(bend < -1e-3, bend, -1), 0)
    return median_filter(inner + peak - REACH - .5, 3, mode="nearest"), np.where(empty, 0, size)


def depth(segment, short, canvas):
    """work/depth/<w>.npz: the face in hundredths of a voxel on a 38 um grid, -32768 where it is not clear"""
    volume = f"{BUCKET}/segments/{segment}/surface-volumes/2.399um-0.22m-78keV-volume-20251217075048-t2.zarr/4/0"
    height, width = (-(-n // PIXEL) for n in canvas)
    y, x = np.nonzero(np.isin(load_labels(segment), list(WHERE)))
    wanted = set(zip((y // 2 // TILE).tolist(), (x // 2 // TILE).tolist()))
    out, margin, cache = np.full((height, width), -32768, np.int16), 8, {}
    last = (height - 1) // TILE, (width - 1) // TILE
    for row in sorted({r for r, _ in wanted}):
        columns = sorted(c for r, c in wanted if r == row)
        need = {(row + a, c + b) for c in columns for a in (-1, 0, 1) for b in (-1, 0, 1) if 0 <= row + a <= last[0] and 0 <= c + b <= last[1]}
        cache = {k: v for k, v in cache.items() if k[0] >= row - 1}
        new = [k for k in need if k not in cache]
        with ThreadPoolExecutor(16) as pool:
            for k, data in zip(new, pool.map(lambda k: fetch(f"{volume}/{k[0]}/{k[1]}"), new)):
                cache[k] = None if data is None else np.frombuffer(data, np.uint8).reshape(LAYERS, TILE, TILE)
        for column in columns:
            block = np.zeros((LAYERS, TILE + 2 * margin, TILE + 2 * margin), np.uint8)
            source = {-1: slice(TILE - margin, TILE), 0: slice(0, TILE), 1: slice(0, margin)}
            target = {-1: slice(0, margin), 0: slice(margin, margin + TILE), 1: slice(margin + TILE, None)}
            for a in source:
                for b in source:
                    if cache.get((row + a, column + b)) is not None:
                        block[:, target[a], target[b]] = cache[row + a, column + b][:, source[a], source[b]]
            face, size = (v[margin:-margin, margin:-margin] for v in find_face(block))
            place = out[row * TILE:(row + 1) * TILE, column * TILE:(column + 1) * TILE]
            h, w = place.shape
            place[:] = np.where(size >= MIN_JUMP, np.rint(face * 100), -32768)[:h, :w]
    (WORK / "depth").mkdir(parents=True, exist_ok=True)
    np.savez_compressed(WORK / "depth" / f"{short}.npz", d=out)
    print(f"{short}: face found on {(out > -32768).sum() / (len(wanted) * TILE * TILE):.0%} of the tiles with labels")


def centre_lines(mask):
    """The skeleton of a mask, cut at crossings, as ordered lines of (y, x)"""
    from scipy.ndimage import label
    from skimage.morphology import skeletonize
    thin = np.pad(skeletonize(mask), 1)
    simple = thin & (sum(np.roll(thin, o, (0, 1)) for o in AROUND) <= 2)
    piece, _ = label(simple, np.ones((3, 3)))
    y, x = np.nonzero(simple)
    order = np.argsort(piece[y, x], kind="stable")
    y, x = y[order], x[order]
    cuts = np.flatnonzero(np.diff(piece[y, x])) + 1
    lines = []
    for ys, xs in zip(np.split(y, cuts), np.split(x, cuts)):
        left = set(zip(ys.tolist(), xs.tolist()))
        if len(left) < SHORTEST:
            continue
        near = lambda p: [(p[0] + a, p[1] + b) for a, b in AROUND if (p[0] + a, p[1] + b) in left]
        ends = [p for p in left if len(near(p)) <= 1]
        p = min(ends) if ends else min(left)
        line = [p]
        left.discard(p)
        while near(p):
            p = min(near(p), key=lambda q: abs(q[0] - p[0]) + abs(q[1] - p[1]))
            line.append(p)
            left.discard(p)
        if len(line) >= SHORTEST:
            raw = np.array(line, np.float64) - 1
            smooth = raw.copy()
            smooth[1:-1] = (raw[:-2] + raw[1:-1] + raw[2:]) / 3
            lines.append(smooth + .5)
    return lines


def spread_lines(mask):
    """One straight line of up to 1 mm in each square millimetre of a mask, across and down in turn"""
    from scipy.ndimage import binary_erosion
    mask, lines = binary_erosion(mask, np.ones((5, 5))), []
    for i in range(mask.shape[0] // CELL):
        for j in range(mask.shape[1] // CELL):
            cell, across = mask[i * CELL:(i + 1) * CELL, j * CELL:(j + 1) * CELL], (i + j) % 2 == 0
            if cell.sum() < 200:
                continue
            cell = cell if across else cell.T
            row = int((cell.sum(1) - .2 * np.abs(np.arange(CELL) - CELL / 2)).argmax())
            runs = np.flatnonzero(np.diff(np.concatenate([[0], cell[row].astype(np.int8), [0]]))).reshape(-1, 2)
            start, stop = runs[(runs[:, 1] - runs[:, 0]).argmax()]
            if stop - start < 10:
                continue
            line = np.stack([np.full(stop - start, row + .5), np.arange(start, stop) + .5], -1)
            lines.append((line if across else line[:, ::-1]) + [i * CELL, j * CELL])
    return lines


def on_the_face(face, line):
    """Pieces of a line with a trusted face under them, and the depth of that face along them"""
    y, x = (np.clip((line[:, k] / 2).astype(int), 0, face.shape[k] - 1) for k in (0, 1))
    d = np.where(face[y, x] > -32768, face[y, x] / 100., np.nan)
    d[np.abs(d) > MAX_OFFSET] = np.nan
    padded = np.pad(d, 1, mode="edge")
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)                                      # a point with no known neighbour
        d = np.where(np.isfinite(d), np.nanmean(np.stack([padded[:-2], d, padded[2:]]), 0), np.nan)
    good = np.isfinite(d)
    cuts = np.flatnonzero((good[1:] != good[:-1]) | (np.abs(np.nan_to_num(np.diff(d), nan=99.)) > MAX_STEP)) + 1
    return [(a, b) for a, b in zip(np.split(line, cuts), np.split(d, cuts)) if len(a) >= SHORTEST and np.isfinite(b).all()]


def strokes(segment, short, canvas):
    """work/strokes/<w>.npz: the strokes of one segment in both scans"""
    labels, face = load_labels(segment), np.load(WORK / "depth" / f"{short}.npz")["d"]
    letters = [r for r in csv.DictReader(open(ROOT / "data/letters.csv", encoding="utf-8")) if r["segment"] == segment]
    boxes = np.array([[int(r[k]) for k in ("box_y0", "box_x0", "box_y1", "box_x1")] for r in letters]) / 8
    boxes += [-6, -6, 6, 6]                                                                 # the margin of build_labels.py
    found = []
    for value in WHERE:
        for line in (spread_lines if value in (2, 3) else centre_lines)(labels == value):
            for piece, d in on_the_face(face, line):
                y, x = np.median(piece, 0)
                inside = np.flatnonzero((boxes[:, 0] <= y) & (y < boxes[:, 2]) & (boxes[:, 1] <= x) & (x < boxes[:, 3])) if value in (1, 5) else []
                middle = (boxes[inside, :2] + boxes[inside, 2:]) / 2 if len(inside) else None
                letter = int(inside[np.abs(middle - [y, x]).sum(1).argmin()]) if len(inside) else -1
                if value == 1 and (letter < 0 or letters[letter]["ink"] == "none"):          # ink that belongs to no visible letter
                    continue
                found.append((piece, d, value, letter))
    pixel, d = np.concatenate([f[0] for f in found]), np.concatenate([f[1] for f in found]) + INTO_SHEET
    out = {"pixel": pixel.astype(np.float32), "length": np.array([len(f[0]) for f in found]),
           "value": np.array([f[2] for f in found]), "letter": np.array([f[3] for f in found])}
    for scan, s in SCANS.items():
        surface = Surface(segment, scan)
        position = pixel * 8 * np.array(surface.known.shape) / np.array(canvas)
        point, good = surface.at(position, d * SCANS["2.399um"]["voxel"] / s["voxel"])
        out[scan] = np.where(good[:, None], point, np.nan).astype(np.float32)
    (WORK / "strokes").mkdir(parents=True, exist_ok=True)
    np.savez_compressed(WORK / "strokes" / f"{short}.npz", **out)
    ink = np.repeat(out["value"], out["length"]) == 1
    print(f"{short}: {(out['value'] == 1).sum()} ink strokes, {ink.sum() * .019192:.0f} mm; {(out['value'] > 1).sum()} without ink, {(~ink).sum() * .019192:.0f} mm")


def jump_791(points, inwards):
    """How much brighter the 7.91 um scan is just inside the face than just outside it, in grey levels, for stroke points
    (z, y, x) and the direction into the sheet at each one. NaN where the published scan is blank. Reads the scan at half
    resolution, voxels of 15.82 um"""
    from scipy.ndimage import map_coordinates
    volume, side = SCANS["7.91um"]["volume"] + "/1", 128
    points, inwards = (points - .5) / 2, inwards / 2
    code = np.floor(points).astype(np.int64) // side @ np.array([1 << 20, 1 << 10, 1])
    order, jump = np.argsort(code, kind="stable"), np.full(len(points), np.nan)
    codes = code[order]

    def one(c):
        block = c >> 20, (c >> 10) & 1023, c & 1023
        data = fetch(f"{volume}/{block[0]}/{block[1]}/{block[2]}")
        if data is None:
            return
        v = np.frombuffer(data, np.uint8).reshape(side, side, side).astype(np.float32)
        mine = order[np.searchsorted(codes, c):np.searchsorted(codes, c, side="right")]
        here = points[mine] - np.array(block) * side
        grey = lambda steps: np.mean([map_coordinates(v, (here + inwards[mine] * (a - INTO_SHEET * 2.399 / 7.91)).T, order=1, mode="nearest")
                                      for a in steps], 0)                                    # steps in voxels of 7.91 um from the face
        inside, outside = grey((1, 2, 3)), grey((-4, -3, -2))
        jump[mine] = np.where(inside + outside > 0, inside - outside, np.nan)

    with ThreadPoolExecutor(16) as pool:
        list(pool.map(one, [int(c) for c in np.unique(codes)]))
    return jump


def seen_791(z, segment, canvas, wanted=None):
    """For the strokes of one segment: does the face show in the older scan, with no point where that scan is blank?"""
    surface, stroke = Surface(segment, "7.91um"), np.repeat(np.arange(len(z["length"])), z["length"])
    placed = np.isfinite(z["7.91um"]).all(-1)
    use = placed if wanted is None else placed & wanted[stroke]
    position = z["pixel"][use].astype(np.float64) * 8 * np.array(surface.known.shape) / np.array(canvas)
    zero = np.zeros(len(position))
    jump = np.full(len(stroke), np.nan)
    jump[use] = jump_791(z["7.91um"][use].astype(np.float64), surface.at(position, zero + 1)[0] - surface.at(position, zero)[0])
    jump[(z["7.91um"][:, 0] > BLANK_791[0]) & (z["7.91um"][:, 0] < BLANK_791[1])] = np.nan
    return np.array([np.isfinite(part).all() and np.median(part) >= MIN_JUMP for part in np.split(jump, np.cumsum(z["length"])[:-1])])


def check(canvases):
    """keep_7.91um in work/strokes/<w>.npz"""
    for segment, canvas in canvases.items():
        short = segment.split("-")[1].split("_")[0]
        z = dict(np.load(WORK / "strokes" / f"{short}.npz"))
        z["keep_7.91um"] = seen_791(z, segment, canvas)
        np.savez_compressed(WORK / "strokes" / f"{short}.npz", **z)
        print(f"{short}: the face shows in the older scan under {z['keep_7.91um'].mean():.0%} of the strokes", flush=True)


def write(canvases):
    """stos/ink_strokes_<scan>.parquet and stos/manifest_<scan>.json"""
    import pyarrow as pa
    import pyarrow.parquet as pq
    letters = list(csv.DictReader(open(ROOT / "data/letters.csv", encoding="utf-8")))
    (ROOT / "stos").mkdir(exist_ok=True)
    for scan, s in SCANS.items():
        columns, points = {k: [] for k in ("scroll", "scribble_id", "label", "grown", "parent_id", "segment", "where", "column", "line", "index", "letter", "ink")}, []
        for segment in canvases:
            short = segment.split("-")[1].split("_")[0]
            z, own = dict(np.load(WORK / "strokes" / f"{short}.npz")), [r for r in letters if r["segment"] == segment]
            keep = z.get(f"keep_{scan}", np.ones(len(z["length"]), bool))
            for n, place in enumerate(np.split(z[scan], np.cumsum(z["length"])[:-1])):
                if not keep[n] or not np.isfinite(place).all():
                    continue
                value, r = int(z["value"][n]), own[z["letter"][n]] if z["letter"][n] >= 0 else None
                points.append(np.round(place * 16) / 16)                                    # a sixteenth of a voxel
                row = {"scroll": "PHerc1667", "scribble_id": f"letters:{short}:{n:05d}", "label": "ink" if value == 1 else "no_ink",
                       "grown": False, "parent_id": None, "segment": segment, "where": WHERE[value],
                       **{k: int(r[k]) if r else None for k in ("column", "line", "index")}, **{k: r[k] if r else None for k in ("letter", "ink")}}
                for k, v in row.items():
                    columns[k].append(v)
        kind = {"grown": pa.bool_(), "column": pa.int16(), "line": pa.int16(), "index": pa.int16()}
        table = {k: pa.array(v, kind.get(k, pa.string())) for k, v in columns.items()}
        flat = pa.FixedSizeListArray.from_arrays(pa.array(np.concatenate(points).astype(np.float32).ravel()), 3)
        table["points_zyx"] = pa.ListArray.from_arrays(pa.array(np.r_[0, np.cumsum([len(q) for q in points])], pa.int32()), flat)
        order = ["scroll", "scribble_id", "label", "grown", "parent_id", "points_zyx", "segment", "where", "column", "line", "index", "letter", "ink"]
        file = ROOT / "stos" / f"ink_strokes_{scan}.parquet"
        pq.write_table(pa.table({k: table[k] for k in order}), file, compression="zstd", compression_level=15, use_byte_stream_split=["points_zyx.list.element.list.element"], use_dictionary=[k for k in order if k != "points_zyx"])
        manifest = [{"name": "PHerc1667", "scroll": "PHerc1667", "volume": s["volume"], "labels": file.name, "resolution": 0, "weight": 1.0}]
        (ROOT / "stos" / f"manifest_{scan}.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
        print(f"{file.name}: {columns['label'].count('ink')} ink and {columns['label'].count('no_ink')} no-ink strokes, {file.stat().st_size / 1e6:.1f} MB")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("step", choices=("depth", "strokes", "check", "write"))
    p.add_argument("segments", nargs="*", help="w013 ... w038; default: all. check and write always take all of them")
    a = p.parse_args()
    canvases = json.load(open(ROOT / "data/labels_summary.json", encoding="utf-8"))["canvas_2399nm"]
    names = [segment.split("-")[1].split("_")[0] for segment in canvases]
    if set(a.segments) - set(names):
        p.error(f"unknown segments: {' '.join(sorted(set(a.segments) - set(names)))}")
    before = {"depth": None, "strokes": "depth", "check": "strokes", "write": "strokes"}[a.step]
    wanted = names if a.step in ("check", "write") else a.segments or names
    missing = [n for n in wanted if before and not (WORK / before / f"{n}.npz").exists()]
    if missing:
        raise SystemExit(f"{a.step}: run '{before}' first for {' '.join(missing)}")
    if a.step in ("check", "write"):
        return {"check": check, "write": write}[a.step](canvases)
    for segment, canvas in canvases.items():
        short = segment.split("-")[1].split("_")[0]
        if not a.segments or short in a.segments:
            {"depth": depth, "strokes": strokes}[a.step](segment, short, canvas)


if __name__ == "__main__":
    main()
