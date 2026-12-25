# メイキング映像 構成案（2026-12-24、確認待ち）

下書きまで作った：`runs/making_of_draft/draft.mp4`（3 分 10 秒、1280x720、毎秒 12 コマ、音なし）。
本番も完成：`runs/making_of_final/making_of.mp4`（3 分 10 秒、1920x1080、毎秒 24 コマ、音なし。2026-12-24）。
ユーザーの指示で体・ラケット・ボール（0:48〜1:17）とマトリックス（屋上・地下鉄）を外した第 2 版：`runs/making_of_final/making_of_v2.mp4`（2 分 34 秒）。
さらに 3 つ並べる場面と「他の場面」も外した短い版：`making_of_v2_short.mp4`（1 分 58 秒）。どちらにするかは未定。最初の本番 `making_of.mp4` は残す。
いまの版：`making_of_v3.mp4`（1 分 52 秒、2026-12-24）。ユーザーの指示で 1:52 以降を外し、工程名の下に使った道具の名前を小さく入れた（SAM 3.1、OpenCV、Claude + Blender、GVHMR + Blender、Blender、MiniMax-H3）。最後まで再生できること、急なちらつきがないこと、終わりのフェードを確認した。
同じ日に別のセッションが書いた別案が `docs/MAKING_OF_PLAN.md` と `scripts/making_of/` にある。この文書とは別物。

- 長さ：約 3 分 10 秒、横長 1920x1080
- 音：なし（ナレーション、音楽、効果音とも入れない。ユーザー決定 2026-12-24）
- 主役：テニス。最初から最後まで同じサーブの場面で工程を追う
- 画面の文字：英語、1 画面に 1〜3 語だけ
- 出さないもの：別で作っている廃墟、失敗した映像や途中の崩れた版、点数や表、コードの長い画面

## 全体を通す見せ方

1. **画面を切り替えず、変化させる。** 元の映像の上に線が乗り、線が立体になり、立体に色が付く。同じ構図のまま変わるので、言葉がなくても何が起きたか分かる。
2. **色は 2 色だけ決める。** 水色＝映像から測ったもの、オレンジ＝推測で足したもの。最初に一度見せて、最後まで同じ意味で使う。
3. **画面の下に小さな進行バー。** `WATCH → MEASURE → BUILD → MOVE → GENERATE` の今いる所が光る。

## 構成

| # | 時間 | 画面の文字 | 見えるもの（アニメーション） | 使う素材 |
|---|---|---|---|---|
| 1 | 0:00–0:12 | `ONE VIDEO` → `ANY CAMERA` | 元の映像のサーブ。打つ瞬間に止まり、カメラが横へ回り込むと、同じサーブが別の角度の映像になる | A、K |
| 2 | 0:12–0:20 | `HOW?` | 映像が巻き戻り、灰色の 3D、線、元の映像へと層がはがれて最初に戻る。進行バーが出る | A、G、K |
| 3 | 0:20–0:32 | `FIND` | 選手、ラケット、ボール、コートが 1 つずつ色で塗られ、切り抜きとして浮き上がる | A、B |
| 4 | 0:32–0:48 | `CAMERA` | 白線だけが光る → 線が伸びる → 上から見た正式なコート図が飛んできて、線にぴたりと重なる → 視点が引いて、撮影したカメラの位置が立体で現れる | C |
| 5 | 0:48–1:02 | `BODY` | 選手に骨組みが重なる → 骨に体が付く → 体だけが映像から抜け出し、3D のコートに足を付けて立つ。後ろに動きの残像 | D |
| 6 | 1:02–1:18 | `RACKET + BALL` | ラケットの切り抜きに 3D のラケットが回転しながら合う。ボールは、見えた所が水色の点、見えない所がオレンジの点線でつながる | B、E |
| 7 | 1:18–1:42 | `BEYOND THE FRAME` | カメラの視野の外は真っ黒。コート → ネット → 壁 → 観客席 → 観客の順にせり上がる。最後に上空まで引いて、会場全体を見せる。映っていた所は水色、足した所はオレンジ | F |
| 8 | 1:42–1:54 | `CHECK` | 元の映像と 3D を縦の線で左右にこする。人、線、ネットの位置が重なって見える | A、G |
| 9 | 1:54–2:06 | `MOVE` | 3D の中でカメラだけが動く。通り道が線で描かれ、右の小窓にそのカメラから見た絵が出る | G |
| 10 | 2:06–2:22 | `GENERATE` | 「灰色の 3D 動画」と「元の映像から切った数枚」が左右から中央へ流れ込み、境目の線が通った所から実写のような映像になる | G、H、K |
| 11 | 2:22–2:36 | `SOURCE / 3D / RESULT` | 3 つを同時に再生。横へ回るカメラと、引いて上がるカメラの 2 種類 | A、G、K |
| 12 | 2:36–3:04 | `MORE SCENES` | テニス以外でうまくいった場面。1 つずつ、元の映像 → 縦の線が通って 3D に変わる → 左右に並べて再生。順番と長さは下の表 | L |
| 13 | 3:04–3:10 | タイトル | 全場面が小さな画面で並んで動き、中央にテニスの打つ瞬間が残って終わる | K、L |

### 12 で見せる場面（2026-12-24 に数コマずつ見て選んだ）

| 順 | 場面 | 長さ | 使う映像 |
|---|---|---|---|
| 1 | 部屋のダンス（F062） | 7 秒 | `runs/auto/F062/compare.mp4` |
| 2 | 侍の立ち回り（F076） | 6 秒 | `runs/look/steady_F076.mp4` の FILM と AFTER |
| 3 | ボクシング（F012） | 5 秒 | `runs/look/steady_F012.mp4` の FILM と AFTER |
| 4 | 団地の階段（S056） | 4 秒 | `runs/look/steady_S056.mp4` の FILM と AFTER |
| 5 | 屋上 | 3 秒 | `runs/look/matrix_film_opus_ours.mp4` の左と右。引きのカットだけ |
| 6 | 地下鉄 | 3 秒 | `runs/look/subway_film_ours.mp4`。引きのカットだけ、顔の大写しは使わない |

使わないもの：
- F002（森の棒の立ち回り）：動きは合うが、人が服のない単色の体のまま。
- MAVE の比較実験の絵（`runs/mave/exp1`、`exp2`）：人の点と箱だけで、映画に似ていない。
- R224（中庭）、R089（廊下）：正面は近いが、映画の絵を貼る、もうやめた方式。人が崩れるコマもある。

細かい工程は 3〜10 で見せる。ここが全体の約 6 割。

## 素材の状況

| 記号 | 中身 | 場所 | 状態 |
|---|---|---|---|
| A | 元の映像（812x720、約 10 秒） | `runs/human/tennis/tennis.mp4` | ある |
| B | 選手・ラケット・ボール・床の切り抜き | `runs/human/tennis/masks.npz`、`props_masks.npz`、`recut/ball_masks.npz`、`floor_masks.mask.mp4` | データはある。塗りのアニメーションを作る |
| C | 白線の検出とコートへの合わせ込み | `runs/human/tennis/court/` | 静止画と計算結果がある。動きを作る |
| D | 骨組みと体 | `runs/human/tennis/gvhmr_skeleton.npz`、`runs/venue/tennis/v2v_ready/controls_source/control_pose.mp4` | ある。体が立ち上がる場面を描画する |
| E | ラケットとボールの 3D | `runs/venue/tennis/fal2c_props/` | ある。軌跡を描画する |
| F | 会場全体 | `runs/pipeline/tennis_v2v/controls/scene.blend` | ある。組み上がる場面を描画する |
| G | 灰色の 3D 動画 | `runs/pipeline/tennis_v2v/controls/controls_*/control_clay.mp4` | 元のカメラ、引き、90 度の 3 種類ある |
| H | 生成に渡した参考の絵 | `runs/tennis/refs/` | ある |
| K | 生成した映像（1024x896、約 5 秒） | `runs/tennis/main/{source,dolly,orbit90}__clay_inv__s43/video.mp4` | ある |
| L | 他の場面と元の映像の比較 | 「12 で見せる場面」の表 | ある |

新しい生成は要らない。足りない絵は、このパソコンの Blender で既存の 3D から描画する。

## 正直に見せる所

- 打ったあとのボールの道筋、画面の外の会場は推測。オレンジで示す。
- 他の場面（12）は 3D の描画までで、生成はしていない。`3D` と小さく出す。
- 90 度回った映像は、会場の看板や観客が元と少し違う。きれいな所だけを選んだとは見せず、3 つ並べて通しで流す。

## 作る順番（構成が決まったあと）

1. 静止画だけの下書きを全場面分つないで、流れと長さを確認してもらう
2. いちばん難しい 4、5、7 を先に描画
3. 残りの場面、文字、進行バー
4. つなぎ、書き出し

## 使う道具

動画編集ソフトは使わなくても作れる。
- 立体の動き（カメラ、体が立つ、会場が組み上がる）：Blender
- 映像に重ねる動き（塗り、線、骨組み、軌跡、こする比較、文字、進行バー）：Python で 1 コマずつ描く
- つなぎと書き出し：ffmpeg

場面ごとの動画も残すので、あとから Premiere や After Effects で並べ替えられる。
After Effects 2026 も入っていて、Claude から操作する仕組みもある（12-24 の時点では未起動）。文字の動きなどをあとで自分で直したい場合だけ使う。

## 作り直し方

1. 3D：`.venv/Scripts/python.exe scripts/making_of_draft/render3d.py 場面 --fps 12`（場面は src body cam body3d ball venue move。3 つずつ同時に動かして全部で約 1 分）
2. 合成：`../Film_rebuild/.venv/Scripts/python.exe -B scripts/making_of_draft/compose.py`（約 2 分。`--only 4,5` で一部だけ、`--still` で一覧の静止画）

本番は両方に `--fps 24 --k 1.5 --dir runs/making_of_final` を付ける（3D 約 10 分、合成 約 11 分）。
他の 6 場面の絵は、先に `bash scripts/making_of_draft/more_all.sh`（3D を横 1280 で描き直す。止まっても続きから。約 30 分）と
`bash scripts/making_of_draft/more_film.sh`（元の映像のコマ）で `runs/making_of_draft/more/` に作る。
下書きの `draft.mp4` は、描き直す前の小さい絵で作ったもの。
客席の色は、最初のコマの画面に入っている範囲だけ水色（IN THE VIDEO）、残りはオレンジ（GUESSED）。

## 第 4 版 `making_of_v4.mp4`（2026-12-24、ユーザーの指示）

- 1:24〜1:39（MOVE の場面全部と GENERATE の頭 3 秒）を外した。進行バーからも MOVE を外した。
- 左に英語の短い説明、右に「使った道具と、何に使ったか」。最後に道具の一覧（MADE WITH）。
- 素の Claude との比較（場面 14）。素材は 2026-11-19〜20 に作って生成まで済んでいたもの：
  - 素の Claude の再現：`runs/p1/drafts/tennis/r1/`（Claude Opus 5.5 + blender-mcp、映像だけを渡した。30 分）。
  - 同じカメラ（45 度回り込み）、同じ参考画像、同じ文、同じ乱数の種：`runs/p5/tennis/{bare,improved}_orbit45/control_clay.mp4` と `out/s1_{bare,improved}_orbit45__s43/video.mp4`。
  - `improved` は素の Claude の場面に、このプロジェクトの測った体とラケットの動きを入れたもの。だから動画では「CLAUDE + OUR MEASUREMENTS」と書いた（一からの別の場面ではない）。
  - 見せ場は打った直後（3.12 秒目）で止めた所。元の映像は前に踏み込み、素の Claude は体が起きたまま、測った動きでは踏み込みが残る。
- 道具の裏付け：SAM 3.1 `gpu/observe/run_sam3.py`、ボールの拡大 `scripts/props_recut.py`、白線とカメラ `src/vrecon/analysis/court.py`（OpenCV の HoughLinesP と solvePnP）、4RC と GVHMR + SMPL-X `docs/HANDOFF_EN.md` 6、ラケット `analysis/props.py`、会場の案 `scripts/llm_venue.py`（Claude Opus 5.5）、画面外の絵 `scripts/fal_outside.py`（GPT Image 2.5）、生成 `gpu/h3_control/comfy_jobs.py`（ComfyUI、RunPod、MiniMax-H3）。

## 第 5 版 `making_of_v5.mp4`（英語）と `making_of_v5_ja.mp4`（日本語）（2026-12-24、ユーザーの指示）

- 比較場面の「うちの版」を差し替えた。第 4 版は途中の版（素の Claude の場面に測った動きだけを足したもの）だった。第 5 版は全工程の一番良い結果：3D `runs/pipeline/tennis_v2v/controls/controls_orbit90+dolly-60/`、生成 `runs/tennis/main/orbit90__clay_inv__s43/`。表示は「OUR PIPELINE／このプロジェクト」。
- 3D どうしは同じカメラの動き（90 度の回り込み + 60% 近づく）。素の Claude の場面をこの動きで描き直した：`runs/p5/tennis/bare_orbit90+dolly-60/control_clay_lit.mp4`（`export_clay_blend.py --light=0.35,0.82,0.45`。元の光だと全体が影になって暗い）。
- 生成どうしはカメラが違う（素の Claude は 45 度の生成しか無い）。参考画像と文も同じではない。カメラの違いは画面に書いた。揃えるには素の Claude の 90 度をもう 1 本生成する（借りた GPU が要る。2026-12-24 ユーザーが「このままでいい」と決めた。生成しない）。
- 日本語版：`compose.py --lang ja`、文は `words_ja.py`（英文がキー、「|」は改行してよい所）。部品は `parts_ja/`。

## 日本語版の書き直し `making_of_v6_ja.mp4`（2026-12-24）

- ユーザー：「なんか日本語が不自然」。v5_ja は英文の直訳だった。`words_ja.py` を日本語の字幕として全部書き直した（英語版は v5 のまま）。
- 言葉をそろえた：元の素材 = 動画、作ったもの = 映像、画面の外、カメラワーク、Claude単体、本プロジェクト。
