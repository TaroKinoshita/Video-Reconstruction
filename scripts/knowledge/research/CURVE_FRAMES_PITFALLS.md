# Sampling and frame pitfalls

Evidence: `CURVE_FRAMES_READING.md`, `evidence/frames_probe_5_2_0.json`, compact
`evidence/frames_summary_5_2_0.json`, four renders in the frames manifest.

| Failure | Check / specific repair |
|---|---|
| Count is correct but samples miss intended curve | Inspect upstream evaluation resolution before increasing only output count |
| “Even” spacing differs around bends | Distinguish arc intervals from chords; inspect actual mode and source approximation |
| Length target treated as exact maximum interval | Measure spacing; .35 m produced .4 m on tested 1.2 m line; exact multiples need separate trimming policy |
| Evaluated mode produces clustered parts | It uses existing evaluation points, not uniform arc redistribution; choose Count/Length deliberately |
| Control-point vectors reused as sampled tangent | Capture context/interpolation matters; evaluate the intended field after representation changes |
| Factor confused with index fraction | Use length-based Spline Parameter Factor; test cumulative distances on irregular points |
| Parts positioned correctly but all face one way | Connect sampled Rotation and model intended local axes; tested Z follows tangent, X follows normal |
| Circular profile hides unwanted roll | Inspect a nonsymmetric marker/profile, desired normal method and tilt |
| Z Up assumed stable at vertical segments | Documented fallback exists; exact vertical/singular cases need dedicated controls |
| Free normal assumed invariant under later rotations | Source requires setting custom normals after rotations; no stack-order test here |
| Uppercase mode assignment or missing socket | Dynamic Menu strings differ from node enums; set mode, then inspect actual socket availability |

## Yes/no questions with repairs

- Do repeated parts follow the path in orientation as well as position? If no,
  inspect Rotation connection and prototype axes. Aligned/unaligned renders checked.
- Is the visible roll intentional around the curve? If no, choose normal method
  and tilt with a nonsymmetric marker. Minimum Twist/Z Up/tilt renders checked.
- Are parts spaced adequately for their size without unintended clustering? If
  no, inspect sample mode, source resolution and actual intervals; this question
  is proposed, not a general collision or spacing certificate.
- Does increasing detail preserve intended placement? If no, inspect upstream
  evaluated geometry rather than just increasing instance count. Numeric control only.

A circular tube can conceal roll and a good screenshot cannot prove exact arc
distances. The frame probes used open nondegenerate paths; closed seams, abrupt
direction changes, branch junctions, animated paths and world-transform interaction
remain pending. Prototype origin and local axes are part of the assembly contract.
