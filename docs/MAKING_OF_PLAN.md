# メイキング映像の構成案（2026-12-24）

**保留（2026-12-24）：利用者が「テニスは関係ない、廃墟に戻って」と決めた。廃墟のメイキングは Film_rebuild/docs/MAKING_OF_INSTRUCTIONS_2026-12-24.md。**

利用者の希望：プロジェクトのメイキング。正解データとテニスを見せる。制作工程が細かく分かるアニメーション。画面の文字は英語で最小限。廃墟（Film_rebuild）は出さない。
**構成に「進めて」が出るまで本編は作らない。** 絵コンテ `runs/making_of/storyboard.jpg`、試作 `runs/making_of/test/test_tennis.mp4`（17.6秒）。1920x1080、24 fps、約3分。

| # | 時間 | 画面の文字 | 見せるもの（動き） | 素材 |
|---|---|---|---|---|
| 1 | 0:00 | ONE VIDEO, ANY CAMERA | 元の映像が止まり、横へ回り込んだ生成映像に変わる | `runs/human/tennis/tennis.mp4`、`runs/tennis/main/orbit90__clay_inv__s43` |
| 2 | 0:10 | VIDEO > 3D > NEW VIDEO | 3つの絵が線でつながる。以後の場面の目次になる | 同上、clay の動画 |
| 3 | 0:20 | KNOWN ANSWER | Blenderで作った、答えの分かる映像。白い線=正解、橙=こちらの復元。ずれた状態から直って重なる | `evaluation/synthetic_v2/syn2_08`、`runs/rq1/S1/syn2_08/snapshots`（重なり 0.71 → 0.88、6コマおきの物全体） |
| 4 | 0:45 | 12 TESTS / SIDE VIEW | 12本が並ぶ → 横から見ると、まだずれている | `syn2_01`〜`12`、`gt_passes/novel`（横から30度は6本で 0.11〜0.51） |
| 5 | 0:55 | OBJECTS | 選手、ラケット、球、ネット、人、客席が順に塗られる | `masks.npz`、`props_masks.npz`、`recut/ball_masks.npz` |
| 6 | 1:07 | BODY MOTION | 骨が腰から伸び、体の形になって動く | `gvhmr_skeleton.npz`、clay の動画 |
| 7 | 1:22 | CAMERA | コートの白線が伸びる → 映像が空間に浮かび、カメラの位置が見える | `court/calibration.json`、`scripts/making_of/fly_out.py` |
| 8 | 1:37 | RACKET + BALL | 輪郭にラケットの形を合わせる。球の道筋は、見えた所を実線、推定を点線 | `runs/recipes/tennis_scene/props` |
| 9 | 1:52 | BEYOND THE FRAME | 画面の外を画像生成で描く → LLMが配置を書く → 客席が立ち上がる | `runs/venue/tennis/outside`、`fal2c/layout.json` |
| 10 | 2:10 | ONE SCENE, MANY LAYERS | 同じ場面が、色、灰色、奥行き、輪郭、色分けに切り替わる | `props/final/controls_*` |
| 11 | 2:22 | GENERATED | 灰色の3Dを縦の線がなぞり、実写のような映像に変わる。3つのカメラ | `runs/tennis/main` |
| 12 | 2:42 | BEFORE / AFTER | LLMだけの初稿と、測って直した版を、同じ生成設定で比べる | `runs/p5/tennis/s1_orbit45_side_by_side.mp4` |
| 13 | 2:52 | SAME SERVE, 3 CAMERAS | 3つのカメラを同時に再生して終わる | `runs/tennis/main` |

## 守ること
- 生成した映像には必ず GENERATED と出す。元の映像には VIDEO と出す。
- 推定した所（打った後の球、画面の外の客席）は、見えた所と違う描き方にする。
- うまくいっていない所（4 の横からの絵）を抜かない。数字は記録にあるものだけ使う。
- 12 の左は「LLMだけの初稿」、右ではなく上下の並びに注意（上=初稿、下=改良版）。本編では自分で並べ直して札を付ける。
- 新しい生成はしない。今ある映像だけで作る。GPUもお金も使わない。

## 作り方
Pythonで1コマずつ描き、3Dの動きはBlender、つなぎは ffmpeg。試作の道具は `scripts/making_of/`。編集ソフトは必須ではない。音や最後の細かい調整が要る時だけ Premiere Pro / After Effects を使う。
