# Handoff: experiment 2 (paused 2026-11-30)

State: code for experiment 2 is committed (19d78cb). Nothing is running.

Done
- Mask2Former with a `sky` group run on all 10 exp1 shots; `sky_px` patched into each
  `work/<shot>/evidence_da3_m2f.npz` (backup: `evidence_da3_m2f.nosky.npz`). Only R173 has sky (0.757).
- New checks: structure that would hide a visible person may be justified (`hides_if_built`, 300 px);
  primitive on labelled sky is a non-justifiable error (`in_sky`, 15 %).
- Furniture props (SAM text prompts -> oriented boxes) in `v11_parts.py`, `prims.py`, `mave_blend.py`.
- Tests: 203 passed.

Stopped mid-way
- SAM props on R195 (`work/R195/rc/props.masks.npz` not written; it was at frame 2/28, ~48 s/frame).

Resume (Git Bash)
1. Props test on R195: rerun the SAM + v11_parts command at the top of `scripts/exp2.sh` for R195 only,
   check props count and a render of `parts2_da3.npz`.
2. `bash "$LOCALAPPDATA/vrecon/work/exp2.sh"` in the background (10 shots x {noagent, system r1-3,
   empty r1-3}; uses Claude quota; several hours). It ends with `exp1_score.sh exp2`.
3. Compare with exp1: `exp1_table.py`, `exp1_sheet.py`; write PLAN_v1_1 12.8, README, STATUS.
4. Later phases: MAVE code release / 50 shots, multi-cut (Matrix S3-S5), comparisons.
   Ask the user first for: OpenAI API (CineRecon scoring), RunPod (V2V), MAVE weight downloads.
