"""Test a chosen light and dark band pair in the final display PNG."""

import argparse
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np


def check(path, light, dark, minimum):
    if not path.is_file() or path.suffix.lower() != '.png':
        return dict(status='review', reason='Supply a final PNG render.')
    if not math.isfinite(minimum) or not 0 < minimum <= 255:
        return dict(status='review', reason='Choose a minimum display luma gap in (0, 255].')
    image = bpy.data.images.load(str(path.resolve()), check_existing=False)
    try:
        image.colorspace_settings.name = 'Non-Color'
        width, height = image.size
        pixels = np.empty(width * height * 4, dtype=np.float32)
        image.pixels.foreach_get(pixels)
        frame = pixels.reshape(height, width, 4)[::-1]
        medians = []
        for x, y, w, h in (light, dark):
            if x < 0 or y < 0 or w < 1 or h < 1 or x + w > width or y + h > height:
                return dict(status='review', reason='Choose two in-frame rectangles.')
            crop = frame[y:y+h, x:x+w]
            if (crop[:, :, 3] < .999).any():
                return dict(status='review', reason='Select opaque fabric pixels.')
            medians.append(float(np.median(crop[:, :, :3] @ [.2126, .7152, .0722]) * 255))
        gap = medians[0] - medians[1]
        return dict(status='pass' if gap >= minimum else 'fail', light=light, dark=dark,
                    median_display_luma=medians, gap=gap, minimum=minimum, resolution=[width, height],
                    scope='Local band contrast only. Confirm crop placement, texture and folds visually.')
    finally:
        bpy.data.images.remove(image)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--image', type=Path, required=True)
    parser.add_argument('--light', nargs=4, type=int, required=True)
    parser.add_argument('--dark', nargs=4, type=int, required=True)
    parser.add_argument('--minimum', type=float, required=True)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    result = check(args.image, args.light, args.dark, args.minimum)
    payload = json.dumps(result, indent=2, allow_nan=False)
    if args.output:
        args.output.write_text(payload + '\n', encoding='utf-8')
    print(payload)
