# Evaluated UV stretch

Use the named UV layer and the actual image width divided by height, assuming square pixels. Choose the largest acceptable ratio of the two local scale factors. The default 1.2 is a diagnostic tolerance. Set a project-specific limit for an intentionally distorted layout.

```powershell
& "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b --factory-startup scene.blend --python-exit-code 1 --python src/vrecon/scene/check_uv_stretch.py -- --object Panel --uv UVMap --aspect 2 --limit 1.2
```

The checker measures singular values of the UV-to-world transform on each evaluated triangle. A missing map or a collapsed UV triangle on a valid face fails. Missing geometry and degenerate surfaces need review. The peak ratio is sensitive to small triangles. Inspect seam placement, node mapping, texel density and atlas overlap separately.
