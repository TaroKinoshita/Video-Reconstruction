"""Measure chip coverage from a camera-matched lossless RGB diagnostic."""

import argparse
import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from vrecon.scene.check_tablecloth_drape import emit


def check(path, min_face_paint=.98, min_edge_chip=.05, max_edge_chip=.65, max_face_leak=.005):
    if not (0 <= min_edge_chip <= max_edge_chip <= 1 and 0 <= min_face_paint <= 1 and 0 <= max_face_leak <= 1):
        return dict(status='review', reasons=['Supply valid fractional coverage thresholds.'])
    image = bpy.data.images.load(str(path), check_existing=False)
    try:
        image.colorspace_settings.name = 'Non-Color'
        pixels = image.pixels[:]
    finally:
        bpy.data.images.remove(image)
    face = edge = face_chips = edge_chips = 0
    for r, g, b, _ in zip(pixels[::4], pixels[1::4], pixels[2::4], pixels[3::4]):
        if b < .9:
            continue
        if g >= .9:
            edge += 1
            edge_chips += r >= .5
        elif g <= .1:
            face += 1
            face_chips += r >= .5
    if min(face, edge) < 20:
        return dict(status='review', reasons=['Supply the RGB emission diagnostic with at least 20 clean pixels per face and edge region.'], face_pixels=face, edge_pixels=edge)
    painted = 1 - face_chips / face
    edge_share = edge_chips / edge
    reasons = []
    if painted < min_face_paint or face_chips / face > max_face_leak:
        reasons.append('Exposed metal reaches broad faces. Check mask polarity, edge-band gating and face assignments.')
    if not min_edge_chip <= edge_share <= max_edge_chip:
        reasons.append('Edge coverage is outside the chosen interval. Retune chip threshold and inspect continuity.')
    return dict(status='fail' if reasons else 'pass', reasons=reasons, face_pixels=face,
                edge_pixels=edge, broad_face_paint_share=painted, edge_chip_share=edge_share,
                outside_band_chip_share=face_chips / face)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mask', type=Path, required=True)
    parser.add_argument('--min-face-paint', type=float, default=.98)
    parser.add_argument('--min-edge-chip', type=float, default=.05)
    parser.add_argument('--max-edge-chip', type=float, default=.65)
    parser.add_argument('--max-face-leak', type=float, default=.005)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    emit(check(args.mask, args.min_face_paint, args.min_edge_chip, args.max_edge_chip,
               args.max_face_leak), args.output)


if __name__ == '__main__':
    main()
