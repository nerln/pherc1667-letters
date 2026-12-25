"""Write the labels as the two images per segment that the official ink trainer reads.

    python tools/label_images.py out                 all segments, 9.596 um per pixel
    python tools/label_images.py out --um 2.399 w030 one segment, full resolution

Makes out/PHerc1667/pherc1667-w030/pherc1667-w030_inklabels.tif and ..._supervision_mask.tif, 0 and 255, on the canvas of
the official surface volume `surface-volumes/2.399um-0.22m-78keV-volume-20251217075048-t2.zarr` at that pixel size.
Ink is value 1 of labels/, the supervision mask covers values 1 to 5; stroke edges (6) and unknown (0) stay outside it.
The official converter takes it from there (ScrollPrize/villa, vesuvius/docs/ink_detection.md):

    python -m vesuvius.ink_detection.preprocessing.create_label_zarrs out

`validate_segments out` then asks only for the surface volume, as pherc1667-w030/pherc1667-w030.zarr.

Needs numpy and Pillow.
"""
import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image

Image.MAX_IMAGE_PIXELS = None
ROOT = Path(__file__).resolve().parent.parent
ENLARGE = {19.192: 1, 9.596: 2, 4.798: 4, 2.399: 8}


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("out", type=Path)
    p.add_argument("segments", nargs="*", help="w013 ... w038; default: all")
    p.add_argument("--um", type=float, choices=sorted(ENLARGE), default=9.596, help="pixel size (default 9.596)")
    a = p.parse_args()
    k = ENLARGE[a.um]
    canvas = json.load(open(ROOT / "data/labels_summary.json"))["canvas_2399nm"]
    for file in sorted((ROOT / "labels").glob("*.png")):
        short = file.stem.split("-")[1].split("_")[0]
        if a.segments and short not in a.segments:
            continue
        height, width = (-(-n * k // 8) for n in canvas[file.stem])        # rounded up, as in the official pyramid
        values = np.asarray(Image.open(file))
        if values.shape != tuple(-(-n // 8) for n in canvas[file.stem]):
            raise SystemExit(f"{file.name}: {values.shape} does not fit the canvas {canvas[file.stem]}")
        name = f"pherc1667-{short}"
        folder = a.out / "PHerc1667" / name
        folder.mkdir(parents=True, exist_ok=True)
        for kind, mask in (("inklabels", values == 1), ("supervision_mask", (values >= 1) & (values <= 5))):
            image = (mask * np.uint8(255)).repeat(k, 0).repeat(k, 1)[:height, :width]
            Image.fromarray(image).save(folder / f"{name}_{kind}.tif", compression="tiff_lzw")
        print(f"{name}: {height} x {width} pixels, {(values == 1).sum() / ((values >= 1) & (values <= 5)).sum():.0%} of the supervised area is ink", flush=True)


if __name__ == "__main__":
    main()
