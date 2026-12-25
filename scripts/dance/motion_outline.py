"""distance of the bare body's outline inside the person's film mask, by body part: motion_outline.py FILE (env body)"""
import sys, os, json, numpy as np, cv2
P = np.load(sys.argv[1]); d = np.load(os.environ["LOCALAPPDATA"] + "/vrecon/work/F062/F062_shot00.masks.npz"); M = d["masks"]; ids = {l: int(n) for n, l in json.loads(str(d["id_map"])).items()}; f = float(P["lens"]) / float(P["sensor"]) * 1280
for w, l in (("man_0", "obs_1"), ("woman_0", "obs_2")):
    B = P[w + "_body_v"]; F = P[w + "_body_f"]; z0 = B[240][:, 2] / B[240][:, 2].max(); R = {}
    for i in (49, 63, 101, 115, 157, 199, 205, 235, 241, 253, 259):
        C = P["cam"][i]; x = (B[i] - C[:3, 3]) @ C[:3, :3]; uv = np.stack([640 - f * x[:, 0] / x[:, 2], 467 + f * x[:, 1] / x[:, 2]], 1); s = np.zeros((934, 1280), np.uint8); cv2.fillPoly(s, np.round(uv[F]).astype(np.int32), 1) if 0 else [cv2.fillConvexPoly(s, q, 1) for q in np.round(uv[F]).astype(np.int32)]
        m = (M[i] == ids[l]).astype(np.uint8); sd = cv2.distanceTransform(m, cv2.DIST_L2, 5) - cv2.distanceTransform(1 - m, cv2.DIST_L2, 5); e = s - cv2.erode(s, np.ones((3, 3), np.uint8)); r, c = np.nonzero(e); near = np.argmin(((uv[None, ::7] - np.stack([c, r], 1)[::4, None]) ** 2).sum(-1), 1) * 7; mm = sd[r, c][::4] * (-x[near, 2]) / f * 1000; ok = (r[::4] < 925) & (c[::4] > 5) & (c[::4] < 1275)
        for a, b, n in ((0, .28, "lower leg"), (.28, .5, "thigh/hands"), (.5, .62, "hips/belly"), (.62, .82, "chest/arms"), (.86, 1.01, "head")): k = (z0[near] >= a) & (z0[near] < b) & ok; R.setdefault(n, []).extend(mm[k])
    print(w, "outline inside the mask by mm, 25/50/75 %:", {n: [int(q) for q in np.percentile(v, [25, 50, 75])] for n, v in R.items()})
