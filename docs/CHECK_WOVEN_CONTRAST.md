# Display contrast on woven bands

Choose a final opaque PNG and two rectangles inside light and dark bands under comparable lighting. Each rectangle uses x, y, width, height in pixels from the top left. Use the reference image to choose the minimum acceptable difference in display luma on a 0–255 scale. Here 25 is a fixture threshold.

```powershell
& "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b --factory-startup scene.blend --python-exit-code 1 --python src/vrecon/scene/check_woven_contrast.py -- --image runs/knowledge_pilot/gpt_woven_validation_2026_12_14/woven.png --light 306 248 8 4 --dark 334 248 8 4 --minimum 25
```

The checker reads encoded RGB, computes median display luma in each rectangle and subtracts dark from light. Move the crops if they include seams, highlights or shadows. Record the image and scene together. Verify the PNG belongs to the intended scene and camera. The check measures local contrast only. Solid fabrics and similar-luma color patterns need a different visual criterion.
