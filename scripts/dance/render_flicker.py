"""Does the picture flicker? render_flicker.py REF DIR [DIR ...]  (Film_rebuild python). Frame-to-frame change of (test - reference), so real movement cancels out.
REF: the same frames with many samples. Values in steps of 255, after a small blur (what the eye sees as shimmer)."""
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter
D = Path("runs/dance"); ref = D / sys.argv[1]; F = sorted(int(p.stem) for p in ref.glob("[0-9]*.png")); g = lambda d, f: np.asarray(Image.open(d / f"{f:04d}.png").convert("RGB").filter(ImageFilter.GaussianBlur(2))).astype(np.float32)
R = {f: g(ref, f) for f in F}
for q in sys.argv[2:]:
    E = {f: g(D / q, f) - R[f] for f in F}; d = np.concatenate([np.abs(E[b] - E[c]).max(2).ravel() for c, b in zip(F, F[1:]) if b == c + 1]); m = np.abs(E[F[1]] - E[F[0]]).max(2); H = m.shape[0]
    print(f"FLICKER {q:14s} mean {d.mean():.2f}  99% {np.percentile(d, 99):.1f}  max {d.max():.0f}   |  distance from reference {np.mean([np.abs(e).mean() for e in E.values()]):.2f}  | wall corner {m[:H // 3, :150].mean():.2f} floor {m[-H // 6:].mean():.2f}")
