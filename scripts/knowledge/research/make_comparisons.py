"""Arrange original diagnostic renders for inspection; no new dependencies.

Usage: .venv/Scripts/python.exe scripts/knowledge/research/make_comparisons.py
Requires the project's existing control extras (numpy and OpenCV).
"""
from pathlib import Path
import cv2
import numpy as np


def make():
    base = Path(__file__).resolve().parents[3] / "runs/manual_5_2/experiments"
    assemble(base / "modifiers_02", {
        "bevel_comparison": (3, "front", ["bevel_none", "bevel_1_flat", "bevel_3_smooth", "bevel_3_harden", "bevel_3_weighted"]),
        "solidify_comparison": (2, "front", ["solidify_scaled", "solidify_unit", "solidify_simple_rim", "solidify_complex_rim"]),
        "rear_comparison": (2, "rear", ["bevel_3_smooth", "bevel_3_harden", "solidify_scaled", "solidify_unit"]),
    })
    assemble(base / "wood_light_02", {
        "wood_comparison": (3, "front", ["wood_flat", "wood_along", "wood_cross", "wood_bump", "wood_excess_bump"]),
        "area_comparison": (2, "front", ["area_small_normalized", "area_large_normalized", "area_small_unnormalized", "area_large_unnormalized"]),
        "area_exposure": (2, "front", ["area_large_normalized", "area_exposure_plus1"]),
        "wood_revision": (2, "front", ["wood_along_initial_periodic", "wood_along"]),
    })
    assemble(base / "construction_03", {
        "mirror_comparison": (2, "front", ["mirror_welded", "mirror_gap"]),
        "array_comparison": (3, "front", ["array_line", "array_circle", "array_seeded"]),
        "boolean_comparison": (3, "front", ["boolean_index", "boolean_transfer", "boolean_cutter_visible"]),
    })
    assemble(base / "surfaces_03", {
        "subdivision_comparison": (3, "front", ["subdiv_simple", "subdiv_rounded", "subdiv_supported"]),
        "displace_comparison": (3, "front", ["displace_coarse", "displace_before", "displace_after"]),
        "construction_comparison": (2, "front", ["screw_8", "screw_48", "skin_raw", "skin_subdiv"]),
        "curve_comparison": (3, "front", ["curve_low", "curve_high", "tube_asset"]),
    })
    assemble(base / "materials_04", {
        "coordinates_comparison": (2, "front", ["coord_generated", "coord_object"]),
        "cells_comparison": (2, "front", ["tile_regular", "stone_irregular"]),
        "lobes_comparison": (2, "front", ["metal_smooth", "metal_rough", "dielectric_gray", "coat_roughbase"]),
        "object_variation_comparison": (2, "front", ["object_colors", "object_random"]),
    })
    assemble(base / "glass_04", {
        "transmission_comparison": (2, "front", ["transparent_white", "transparent_gray", "glass_solid", "glass_thinwall"]),
        "glass_controls_comparison": (2, "front", ["glass_solid", "glass_rough", "glass_absorption", "glass_limited"]),
        "pane_comparison": (3, "front", ["pane_open", "pane_thinwall", "pane_solid"]),
    })
    assemble(base / "cloth_04", {
        "sheen_comparison": (3, "front", ["sheen_none", "sheen_low", "sheen_high"]),
        "translucency_comparison": (3, "front", ["cloth_opaque", "cloth_translucent", "cloth_transparent"]),
        "normal_comparison": (3, "front", ["normal_zero", "normal_gl", "normal_dx_wrong", "normal_srgb_wrong", "normal_uv_wrong"]),
        "normal_convention_comparison": (2, "front", ["normal_gl_asymmetric", "normal_dx_wrong_asymmetric"]),
    })
    assemble(base / "camera_color_05", {
        "perspective_comparison": (3, "front", ["lens_35", "lens_70", "lens_70_dolly"]),
        "orientation_comparison": (3, "front", ["lens_35", "shift_vertical", "tilt_up"]),
        "projection_focus_comparison": (3, "front", ["orthographic", "lens_70", "dof_front"]),
        "view_comparison": (2, "front", ["chart_agx", "chart_standard", "chart_neutral", "chart_aces2"]),
        "exposure_comparison": (3, "front", ["chart_agx", "chart_agx_plus1", "chart_agx_gamma2"]),
    })
    assemble(base / "world_05", {
        "environment_comparison": (3, "front", ["env_base", "env_rotated", "camera_background"]),
        "strength_shadow_comparison": (3, "front", ["env_base", "env_strength2", "world_no_shadow"]),
        "sky_comparison": (2, "front", ["sky_low", "sky_high"]),
        "world_sampling_comparison": (2, "front", ["sampling_none", "sampling_manual"]),
    })


def assemble(root, groups):
    for name, (columns, view, cases) in groups.items():
        rows = (len(cases) + columns - 1) // columns
        canvas = np.full((430 * rows, 480 * columns, 3), 235, np.uint8)
        for i, case in enumerate(cases):
            path = root / f"{case}_{view}.png"
            image = cv2.imdecode(np.frombuffer(path.read_bytes(), np.uint8), cv2.IMREAD_COLOR)
            if image is None or image.shape != (400, 480, 3):
                raise ValueError(f"Missing or unexpected diagnostic image: {path}")
            x, y = (i % columns) * 480, (i // columns) * 430
            canvas[y + 30:y + 430, x:x + 480] = image
            label = case + (" rear" if view == "rear" else "")
            cv2.putText(canvas, label, (x + 12, y + 21), cv2.FONT_HERSHEY_SIMPLEX, .57, (0, 0, 0), 1, cv2.LINE_AA)
        ok, encoded = cv2.imencode(".png", canvas)
        if not ok:
            raise RuntimeError(f"Could not encode {name}")
        output = root / f"{name}.png"
        output.write_bytes(encoded.tobytes())
        print(output)


if __name__ == "__main__":
    make()
