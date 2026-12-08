# 複数カットの設計（2026-11-30）：一つの空間にまとめる・写っていない所を補う・作り込みを配分する

PLAN_v1_1 の S3〜S5 の中身。Claude の調査と GPT の調査を合わせたもの。研究で確かめられていることと、このプロジェクト向けの案（未検証）を分けて書く。

## 0. 前回（GPT の独立実装、`%LOCALAPPDATA%\vrecon\multicut_gpt_20261130`）の失敗から

- Matrix A の 8 カットのうち、セットが写るのは 0・1・4・7 だけ。2・3（銃のアップ）、5・6（コートのアップ）も同じ重みで混ぜ、1 カット 2 コマだけで共同推定した → 隠したカットのカメラは 8 回とも決まらず、セットに人が残った。
- 点群をまとめて出力するところで終わっていて、全カットで描き直して直す工程、人の動きを使う工程がなかった。
- 使える部品：受け渡しの約束（`HANDOFF_CONTRACT.json`）、ハッシュで固定してから隠したカットで評価する流れとテスト、編集・制御動画・採点の道具。

## 1. 複数カットを一つの整合した空間にする

参考になる研究（確認済み、概要のみ）：
- MASt3R-SfM、VGGT、FLARE：重なりの少ない写真から、カメラと形をまとめて推定し、再投影の誤差で直す。
- Multi-THuMBS：カットをまたいで同じ人を 3D で追う（ただし同じ場所が前提）。ShowMak3r：背景のステージと人を部品として復元し、カット間で人を追う。
- MOVER、JOSH：人と物の前後関係、人が通れる空間、接触面を使って、背景の配置と人とカメラをまとめて直す。
- Höllein ら：食い違う画像を、少し曲げてでも一つの座標にそろえる。
- カットをまたいで背景のセットまでそろえる研究は見つからなかった（空白）。

このプロジェクトでの手順（案）：
1. **カットを分ける**：セットが写る引きのカット（空間を組む材料）と、アップ（位置だけ決める）。アップは人を手がかりに置く。
2. **動く物を外す**：人・持ち物（銃・手）・煙をセットから除く。マスクは広めに取る。
3. **同じ物の対応候補を集める**：窓・柱・扉・床の角・手すり。繰り返し模様は候補を複数残す。共通の物がないカットは「未接続」として返し、無理につながない。
4. **共通のセットとカットごとのカメラを一緒に直す**：同じ物が、元の絵と同じ位置・大きさ・前後関係で映るように。
5. **人の動きを制約にする**：足が着いた所が床、歩いた所に壁はない、座った所の高さ、手が触れた物の位置。人の大きさはカットをまたいでそろえる。
6. **撮り方の決まりを手がかりにする**：180 度ルール（会話の場面ではカメラは人と人を結ぶ線の片側）で、カメラ位置の候補を絞る。
7. **カットの時間関係も推定する**：同じ動作の続きか、時間が飛んだか、別の瞬間か。背景は共通、人は時間で変わる。
8. **全カットで描き直して確かめる**：あるカットを直したせいで別のカットが壊れていないか。

終わりの条件：引きのカット（0・1・4・7）を一つのシーンから描き直して、原画と背景が合う。アップのカメラも人の位置から置ける。

## 2. 写っていない所を、元のカットに近づけて補う

参考になる研究：
- 空間：Voyager、GTA、Fillerbuster（動画生成で写っていない所の絵を描き、3D に戻す。形を先、見た目を後）。Holodeck（物どうしの関係を制約にして配置を解く）。
- 物：SceneComplete（分割・補完・画像から 3D・姿勢合わせを組み、観測に合わせる）、MIDI・WorldSculpt（部分しか見えない物の形を補う）。映画の推定深度での精度は未確認。

補う順番（安くて確かなものから）：
1. **別のカットから持ってくる**：あるカットで見えない所が、別のカットに写っていれば、それを使う。
2. **規則で延ばす**：壁・床・手すりの続き、柱の間隔。
3. **同じ種類の物を写す**：同じビルの窓の並び、同じ形の椅子。
4. **生成モデル**：1〜3 で埋まらない所だけ（GPU、使うなら事前に確認）。

どの補完にも課す条件：

| 元映像から分かること | 補ったものに課す条件 |
|---|---|
| 見えている表面・輪郭 | 補った後も一致したまま。見えている縁や足元を動かして帳尻を合わせない |
| カメラから見えている空間 | 新しい物で塞がない |
| 人が通った経路 | 通れる幅と高さを残す |
| 接地・接触 | 床や支える物の位置を合わせる |
| 別カットの観測 | 同じ形・配置で説明する |
| 建物・物の種類 | 分からない部分の形の候補を絞る |

- 全く写っていない所は一つに決まらない。候補を複数作り、元のカットでの一致、人の動きとの整合、予定する新しいカメラでの見た目で比べる。
- 部品ごとに印を残す：観測／別カットで確認／推測（どの順番の方法か）。
- 採点は印ごとに分け、隠したカットのうち「他のカットに写っていない部分」だけでも採点する（既知の床が合っただけで補完が成功して見えるのを防ぐ）。

終わりの条件：隠したカットのテストで、補完なしより良くなる。

## 3. 物ごとに作り込みを配分する

参考になる研究：PUP 3D-GS（各要素を簡単にしたら画像の誤差がどれだけ変わるかで残す物を選ぶ）、用途に応じた選択的な描画、物語・美観・機能から細かさを割り当てる研究。WorldGen・WorldCraft（LLM でおおまかな形を先に作り、後から細部）。映画の演出を基準に作り込みを分けた研究は見つからなかった（空白、ここが独自性になりうる）。

考え方：**その物を簡単にしたら、何がどれだけ崩れるか**で決める。

| 判断の軸 | 優先度が上がる条件 |
|---|---|
| 動作への影響（一番上） | 人が触る・乗る・座る・持つ・通り抜ける（R195 のベンチ） |
| 見た目への影響 | 輪郭、前後関係（人の手前／後ろ）、影が変わる |
| カット間の位置合わせ | 複数カットを結ぶ目印になる |
| 演出 | 何度も映る、アップで映る、映っている時間が長い |
| 編集への影響 | 動かす予定の物、新しいカメラで大きく映る |

- **位置の精度と形の細かさは別々に決める**。床は高さと傾きが大事だが形は平面で足りる。手の小物は小さくても向きと接触が大事。遠くのビルは外形で足りる。壁は飾りより、人を隠す位置と位置合わせの目印として大事。
- 物ごとに「箱」「粗い形」「細かい形」を用意し、全カットと予定の新しいカメラで描いて比べる。細かくする手間に対して、見た目・接触・前後関係の誤差が一番減る物から順に手間を配る（重みは未検証）。
- 確かさも別に持つ。重要で形が分からない物には、別カットの確認や形の候補比べに手間をかける。

終わりの条件：同じ手間で、全部同じ細かさ・画面の大きさで配分、より元の映画に近い（または同じ近さで手間が減る）。

## 4. 進める順番

1. カットを分ける・動く物を外す・対応候補（1 の 1〜3）。GPU は DA3 などの推定で少し使う。
2. 共通セットとカメラを一緒に直す、人の動きを制約に（1 の 4〜8）。ここが成り立たないと 2・3 は評価できない。
3. 補完（2）。まず生成モデルなしの 1〜3 番。
4. 作り込み配分（3）。
5. 隠したカットのテストで比べる（GPT の評価の流れを使う）。新しいカメラでの撮り直し・V2V はその後。

参考：MASt3R-SfM https://arxiv.org/html/2409.19152v1 ／ Multi-THuMBS https://arxiv.org/html/2607.01626 ／ MOVER https://mover.is.tue.mpg.de/ ／ Höllein ら https://arxiv.org/pdf/2603.16736 ／ VGGT https://arxiv.org/pdf/2503.11651 ／ FLARE https://arxiv.org/pdf/2502.12138v7 ／ Voyager https://arxiv.org/pdf/2506.04225 ／ GTA https://arxiv.org/html/2605.12957 ／ Fillerbuster https://www.computer.org/csdl/proceedings-article/3dv/2026/731200a532/2gPtPeeJuve ／ SceneComplete https://scenecomplete.github.io/ ／ WorldSculpt https://arxiv.org/html/2609.05416.pdf ／ Holodeck https://yueyang.ai/holodeck/ ／ PUP 3D-GS https://pup3dgs.github.io/ ／ WorldGen https://arxiv.org/pdf/2511.16825 ／ WorldCraft https://arxiv.org/html/2502.15601v2 ／ 180 度ルール https://en.wikipedia.org/wiki/180-degree_rule
（ShowMak3r・JOSH・MIDI は GPT の調査による。こちらでは未確認。）

## 5. S3 の最初の確認（2026-12-01）
材料：前に回した 4RC の共同推定 `runs/movie/A_pipe/rc_A_joint`（引きのカット 0・1・4・7 から 30 コマ）。`scripts/multicut_check.py` で、あるカットの静的な点（人を広めに外す）を別のカットのカメラに映し、そのカットの奥行きと比べた（一致＝差 10% 以内、突き抜け＝手前に出て見えている面を隠す）。

| 組 | 相手に映る点 | 一致 | 突き抜け |
|---|---|---|---|
| 1 → 4 | 17093 | 0.70 | 0.05 |
| 4 → 1 | 25590 | 0.64 | 0.22 |
| 4 → 7 | 2037 | 0.99 | 0.00 |
| 7 → 4 | 1808 | 0.97 | 0.04 |
| 0 → 4 | 1702 | 0.00 | 0.89 |
| 0 と 1、0 と 7、1 と 7 | 0 | — | — |

わかったこと（絵：`runs/movie/s3/joint_check/top.jpg`、`cut*.jpg`）：
- 1・4・7 は一つの空間におおむね乗っている。4 と 7 はよく合う（重なりは小さい）。1 と 4 は床が重なるが、3 割ほどずれる（4 から 1 で 22% が手前に突き抜ける）。
- 0（エージェントを下から、背後にガラスのビル）は、他のカットと合っていない。4 に映すと 89% が突き抜ける。上から見ると、0 の点は 4 の部屋の中に弧の形で浮いている。0 は他のカットとの共通の物がほとんど映らないので、設計どおり「未接続」として扱い、人の位置（下から見上げた人）で置くのが筋。
- 次：1 と 4 のずれを、床の面と人の足（足が着いた所は床）で直す。0 は人を手がかりに置く方法を作る。

### 5.1 カットごとに丸ごと動かす（2026-12-01）：効かない
`scripts/multicut_align.py`：動かすカットの静的な点と、基準カット（4）が同じ画素に見ている点を組にして、カット全体を一つの相似変換（縮尺・回転・平行移動）で合わせる（上位 70% の組で Umeyama、繰り返し）。
- 1 → 4：一致 0.77 → 0.74、縮尺 0.86・回転 4 度。4 から 1 に映すと突き抜けが 0.22 → 0.37 に増えた。7 もほぼ変わらず。採用しない（`runs/movie/s3/aligned` は比較用に残す）。
- 絵（`runs/movie/s3/aligned_check/cut1.jpg`）では、4 の床を 1 のカメラから見た位置は、1 の映像の煙の下の床とおおむね合う。ずれはカット全体の置き場所ではなく、カットの中で形が違う（奥行きのゆがみ、煙の奥行き）ことから来ている。
- 次：カット丸ごとではなく、床の面をカットごとに合わせ、人の足（GVHMR）を床に着ける。煙の画素を静的な点から外す（煙のマスクが要る）。

### 5.2 煙を外すと 1 と 4 は合う（2026-12-01）
SAM 3 で 30 コマに「smoke／fog／mist／steam」を切り抜き（`%LOCALAPPDATA%\vrecon\work\s3\smoke.masks.npz`、画素の約 7%）、`multicut_check.py` の 4 番目の引数で静的な点から外した。

| 組 | 煙あり 一致／突き抜け | 煙なし 一致／突き抜け |
|---|---|---|
| 1 → 4 | 0.70 ／ 0.05 | 0.88 ／ 0.02 |
| 4 → 1 | 0.64 ／ 0.22 | 0.85 ／ 0.09 |
| 4 ↔ 7 | 0.99・0.97 | 変わらず |
| 0 → 4 | 0.00 ／ 0.89 | 変わらず |

- 1 と 4 のずれの大部分は煙だった（煙の奥行きを床や壁として比べていた）。共同推定そのものは 1・4・7 を一つの空間に置けている。カットを丸ごと動かす直し（5.1）は要らない。
- 残る課題は 0（未接続）。共通の物がほとんど映らないので、人を手がかりに置く。

### 5.3 床と足（2026-12-01、`scripts/multicut_floor.py`、結果 `runs/movie/s3/joint_floor/floor.json`）

カットごとに、人と煙を除いた点から床面を RANSAC で求め（カメラの下向きから 30 度以内）、GVHMR の足を同じ空間に置いて床との距離を見た。足の奥行きは GVHMR の値にカットごとの倍率 k（足の真下の床の 4RC 奥行き ÷ GVHMR の足の奥行き、の中央値）を掛けた。

| | 床面に乗る点の割合 | 足の数 | 足と床の距離（カメラ高さ比、中央値 / 80%点） |
|---|---|---|---|
| 0 | 0.18 | 0（足が画面外か床が見えない） | – |
| 1 | 0.12 | 0（同上） | – |
| 4 | 0.39 | 38 | -0.07 / 0.46 |
| 7 | 0.03 | 2 | 0.14 / 0.14 |

床面どうし: 1–4 は 1.5 度・高さの差 6 %（同じ床として合っている）。7 は床面がほぼ取れておらず（3 %）、4–7 の 30 度は床の取り違えと見る。0 は他と 15–45 度、高さも大きく違う（未接続のまま）。

- 1 と 4 は床も一致。5.2 の結果と合わせ、共同推定は 1・4 を同じ空間・同じ床に置けている。
- 足で床を確かめられたのはカット 4 だけで、ばらつきが大きい（k の四分位幅 36 %、80%点でカメラ高さの半分）。GVHMR の足をそのまま床合わせに使うには弱い。
- カット 0 を人で置く方法には、足ではなく体全体（身長・頭の位置）を使う必要がありそう。次はそこ。

### 5.4 人から分かること（2026-12-01、`scripts/multicut_people.py`、結果 `runs/movie/s3/joint_people/people.json`）

GVHMR の体（関節）を 4RC の同じ画素の奥行きと比べ、カットごとの倍率 k（4RC の奥行き ÷ GVHMR の奥行き）と、GVHMR の重力の向きを 4RC 空間で見た。足だけでなく体全体の関節を使う。

| カット | k | k のばらつき（四分位幅） | 重力の向きのばらつき |
|---|---|---|---|
| 0 | 0.334 | – | – |
| 1 | 0.186 | 12 % | 1.3 度 |
| 4 | 0.168 | 38 % | 7.6 度 |
| 7 | 0.165 | 8 % | 6.3 度 |

（0 の k は between の比 0-4 = 1.98 から。）

- **大きさ**: 1・4・7（背景で同じ空間と確かめたカット）は k が 2〜13 % の差で揃う。体は大きさの手がかりとして使える。カット 0 だけ k が約 2 倍で、4RC はカット 0 を他の約 2 倍の大きさで作っている。人を使えば大きさは直せる。
- **上下の向き**: 0–4 は 1.9 度で揃うが、1–4 は 13 度、7 は 4 と 57 度ずれる。背景では 4–7 がほぼ完全に一致しているので、ずれているのは GVHMR の重力の推定（カット 7）の方。人の重力の向きは、そのままでは信用できない。
- **分からないこと**: 人だけでは、上を軸にした回転と床の上の位置は決まらない（同じ人が部屋のどこに立っているかは、背景を共有しないと分からない）。カット 0 を置くには、話の流れ（同じ人物が同じ場所にいる、など）を前提として足すか、そこを人や LLM が決める項目として残す必要がある。

### 5.5 カット 0 を人で仮置き（2026-12-01、`scripts/multicut_place.py`、`runs/movie/s3/rc_A_placed0`、確認 `runs/movie/s3/placed0_check`）

- 測ったもの: 大きさ 0.50 倍（5.4 の体の倍率）、上下の向き 17.7 度（カットごとの床面を合わせる）。
- 仮定したもの: 位置（カット 0 の人の腰の平均 = カット 4 の同じ人の腰の平均）。上を軸にした回転は 4RC のまま（測れていない）。place.json に「仮定」として残す。
- 結果: 上から見るとカット 0 の点はカット 4 の部屋の中、人のいる辺りに入った（top.jpg）。ただし奥行きで比べると 0→4 は一致 9 %、突き抜け 72 %（置く前は 0 % / 89 %）。少し良くなったが、背景として一致したとは言えない。
- 判断: カット 0 の位置と回転は観測では決まらない。場面には「仮置き・編集可」の項目として持たせ、人か LLM が直す前提にする。仕組みとしては、背景を共有しないカットは (1) 体で大きさ、(2) 床で上下、(3) 同じ人物の位置を仮定、の順で置き、仮定した値を区別して記録する。

### 5.6 上下と回転の取り方を直す（2026-12-01）

- 5.5 の 17.7 度の傾きは誤り。カット 0 は建物の壁を背にした寄りで床がほとんど映らず（床面に乗る点 18 %）、別の面を床として拾っていた。仕組みを「床面は両カットで床が見えるとき（点の 30 % 以上）だけ使い、そうでなければ人の重力の向き」に変えた。カット 0 と 4 は人の上向きが 1.9 度で揃うので、回転はほぼ無し。
- 上を軸にした回転は、仮定「同じ人物が両カットで同じ向きを向いている」を選べるようにした（`--yaw-from-body`）。カット 0 では 179.5 度回る。上から見ると（`runs/movie/s3/placed0_yaw_check/top.jpg`）カット 0 のカメラはカット 4 の人の前からカット 4 のカメラ側を向き、カット 0 の背景の壁はカット 4 のカメラの後ろに来る。いわゆる切り返し（人物の正面から撮った寄り）として筋は通る。
- ただし背景を共有しないので、奥行きの一致では確かめられない（重なる点が 150〜600 点しかなく、一致 0 %）。どちらの置き方も「仮置き・編集可」のまま。見た目で判断するには、Blender の場面に組んでカット 0 のカメラから描いて映画と並べる必要がある（次）。

### 5.7 Blender の場面に組んで映画と並べる（2026-12-01、`scripts/multicut_scene.py` + `src/vrecon/scene/multicut_blend.py`、`runs/movie/s3/scene_yaw/`）

各カットの中央フレームの点を、人と煙を除いて網目にし（色は映画から）、カットごとのコレクションに入れた。カメラはカットごとに 1 台。各カメラから「全カット」と「自分以外のカット」を描いて、映画と並べた（sheet_cut*.jpg）。灰色は何も無いところ。

- 自分のカットを含めた描画は映画と形が合う。カメラの変換（OpenCV → Blender）は正しい。
- カット 1 のカメラから見ると、他のカット（4・7）の屋上のへりが、映画でへりがある右下に来る。同じ屋上として置けている。
- カット 4 のカメラから見ると、他のカットは床の一部を埋めるだけ（中央フレーム 1 枚ずつなので量が少ない）。
- カット 0（切り返しとして仮置き）は、他のカットが画面に何も入らない。他のカットはカット 0 のカメラの後ろにあり、切り返しの置き方と矛盾しない。ただし、正しいと示したわけではない。
- 次: 全フレームの点で網目を作って隙間を減らす。人（GVHMR の体）も同じ場面に入れ、全カットを動画として描いて映画と並べる。

### 5.8 全フレームの網目（2026-12-02、`multicut_scene.py --all-frames`、`runs/movie/s3/scene_yaw_all/`、動画 sheet_cut*.mp4）

カットの全フレーム（4RC に入れた分）の網目を重ねて 1 カット 1 メッシュにし、全フレームのカメラから描いた。

- 見た目は悪くなった。同じカットでもフレームごとに奥行きが少しずつ違うので、網目が何枚も重なり、カット 4 の床は映画のきれいな床ではなく、ずれた板の寄せ集めに見える。隙間は減ったが、重ねるだけでは駄目。次は、フレームの網目をそのまま重ねず、一つの面に融合する（ボクセルで平均する TSDF など）。
- カット 0 の壁（切り返しとして仮置き）が、カット 1・4・7 のカメラから細い青緑の板として見える。カット 4 の右上では、映画ではコンクリートの壁がある所に入り込んでいる。180 度回す仮置きは、少なくともその位置では映画と食い違う。カット 0 は「位置・回転は未確定」として、他のカットのカメラから見える所には置かないという制約を加える必要がある（見えないはずの物が見えたら矛盾）。

### 5.9 回転を「他のカメラに映らない」で探す（2026-12-02、`multicut_place.py --yaw-search --masks`、`runs/movie/s3/scene_search/`）

背景を共有しないカットの、上を軸にした回転を 5 度刻みで全部試し、そのカットの背景の点（人を除く）が他のカットのカメラで「見えている面より手前」に来る数が一番少ない回転を選ぶ。他のカメラに映っていない物は、そこには無いはず、という制約。

- カット 0: 一番少ないのは 170 度（手前に来る点 785、0 度では 7418。180・200 度も近い）。人の向きからの仮定（179.5 度）と、独立な手がかりがほぼ一致した。
- 見た目: 5.8 で他のカットのカメラに見えていたカット 0 の青緑の壁は、中央フレームの描画では見えなくなった（sheet_cut1/4.jpg）。
- 位置はまだ仮定（同じ人物の腰を重ねる）。回転は、映らない制約と人の向きの 2 つで支えられたが、観測で一致を確かめたわけではない。
- 人を除かないと（最初の試し）、カット 0 の人の点が全部の回転で手前に来て差が出なかった。人は別に重ねているので、制約から外す。

### 5.10 フレームの融合（2026-12-02、`multicut_scene.py --fuse`、`runs/movie/s3/scene_fused/`、動画 sheet_cut*.mp4）

カットの中央フレームを基準にし、その網目の奥行きを「カットの全フレームの静止点を基準の画面に投げた奥行きの中央値」に置き換える（2 フレーム以上が見た所だけ）。他のフレームは、基準の画面に入らない所だけを足す。

- カット 4 の床は、5.8 のずれた板の重なりではなく、一枚の面になった（基準以外のフレーム 105 から描いても床の線が続く）。奥の壁と柵は、まだ段々の切れ端が残る。
- 人のいた所は穴のまま（人は別に入れる予定）。
- カット 1 の別フレームからは、カット 0 の青緑の板がまだ細く見える。5.9 の回転探しは点を 16 個に 1 個しか見ておらず、全フレームでの確認ではない。次は回転探しを全フレーム・密な点で行う。
- 追試（点を 4 個に 1 個に増やす）: 回転は同じ 170 度（185 度も同程度）。残る細い板は回転では消えず、位置の仮定（腰を重ねる）から来ている。位置も「他のカメラに映らない」で探すのが次の一手。

### 5.11 位置も探す・人を場面に入れる（2026-12-02）

- 位置（`multicut_place.py --yaw-search --pos-search`、`runs/movie/s3/scene_pos/`）: 仮定の位置（腰を重ねる）の周り、体の高さ 1 つ分の円の中を床に沿って 9×9 で試し、他のカメラの見えている面より手前に来る点が一番少ない所を取る。円で縛らないと「誰にも見えない遠く」が一番になるので、人物のそばという仮定は残す。カット 0 は 2961 → 1583 に減り、カット 1 の別フレームに出ていた青緑の細い板は消えた。ただし選ばれたのは円の端近く（半径の 9 割）で、制約が弱いことの表れ。位置は今も「仮置き・編集可」。
- 人（`multicut_scene.py`、`multicut_blend.py`、`runs/movie/s3/scene_people/`）: 各フレームの人の画素の 4RC の面を「People/Person_<frame>」として入れ、そのフレームのカメラで描くときだけ出す。カット 4 では、融合した床の上に人が映画と同じ形で立つ。体の模型（SMPL など）ではなく、そのフレームから見えた面だけ。

## 6. S3 を 1 本のコマンドに（2026-12-02、`scripts/multicut_pipeline.py`）

カット群 → コマ選び（長さに比例、各カット 3 コマ以上）→ 4RC 共同推定 → 一致の表 → 相互に一致 0.5 以上のカットをつなぐ → 体（GVHMR）がある最大のグループのカットを基準 → 基準グループの外で体があるカットを人で置く（回転と位置は探して「仮定」として記録）→ 融合した場面と映画との比較絵。各段は出力があれば飛ばす（途中で止めても続きから）。

### 6.1 シーン B（地下鉄、4 カット、`runs/movie/s3/B/`）

| 組 | 一致 / 突き抜け |
|---|---|
| 0→1 / 1→0 | 0.64 / 0.05、0.50 / 0.03 |
| 0→2 / 2→0 | 0.74 / 0.02、0.43 / 0.03 |
| 1→2 / 2→1 | 0.56 / 0.23、0.59 / 0.18 |
| 3 と他 | 0.00〜0.08 / 0.24〜0.76 |

- 0・1・2（引きと中くらいの画）は 1 つにつながった（0–2 は片方向 0.43 で、閾値を超えたのは 1 を経由）。3（顔の寄り）はつながらない。A と同じ形：寄りのカットは背景を共有しない。
- 体の倍率：カット 0 と 2（背景でつながる組）で 0.109 と 0.100（差 9 %）、上向きもほぼ同じ。A（1・4・7 で 2〜13 %）に続いて、体が大きさの手がかりになることを 2 つ目のシーンで確かめた。
- カット 3 は体（GVHMR）がまだ無いので置けていない（pipeline.json の not_placed）。GVHMR を回せば同じ手順で置ける。
- 見た目（scene/sheet_cut*.jpg）：カット 0 のカメラから、他のカットだけで地下通路の柱・床・奥行きが映画の配置どおりに埋まる。カット 3 のカメラからは、置いていないので他のカットの面が手前に被る（直した：置けなかったカットは場面から外し、pipeline.json の left_out_of_scene に残す。B では 3 を外した）。

### 6.2 寄りのカットの回転を LLM に選ばせる（2026-12-02、`runs/movie/s3/llm_place/`）

シーン A のカット 0 を 8 通りの回転（45 度刻み、`multicut_place.py --yaw-deg`）で置き、各カメラからの比較絵を描いて、Sonnet のサブエージェントに絵だけを見せて選ばせた（機械の探索結果 170 度は伝えない）。

- 答え：0 度、自信「低い」、次点 180 度。90・135 度は、カット 1 の映画では空と街並みの所にカット 0 の壁が出るので外した、という理由は正しい（機械の探索でも 90〜135 度は悪い側）。
- 残り 6 通りは「どの絵でも同じに見えた」。中央フレーム 1 枚ずつの絵では、カット 0 の壁は他のカメラにほとんど入らないので、絵から差が読み取れない。LLM は本人の申告どおり一部の絵しか開いていない。
- わかったこと：今の絵（中央フレーム、点の面）では、LLM は「明らかに矛盾する回転を外す」ことはできるが、1 つに決めることはできない。決めるには、話の流れ（誰が誰を見ているか、視線の向き）を読ませる材料が要る。機械の探索（他のカメラに映らない）と LLM の除外は同じ向きを指していて、組み合わせるなら「LLM が矛盾を外し、残りから機械が選ぶ」。

### 6.3 シーン B のカット 3 を人で置く（2026-12-02、GVHMR を WSL で回した `runs/movie/B_pipe/gvhmr_B03`）

体ができたので、同じ手順（大きさ 0.82 倍、上は人の重力、回転と位置は探索）で置いた。見た目は失敗：
- カット 3（ネオの顔の寄り）のカメラから見ると、他のカットの面が顔のすぐ前を埋める（sheet_cut3.jpg の 3 枚目）。
- カット 2 のカメラからも、カット 3 の背景の板が手前に出る（sheet_cut2.jpg）。
- 原因の見立て：「同じ人の腰を重ねる」仮定が成り立っていない。カット 2 は 2 人がもみ合う画で、GVHMR が追った人がネオとは限らない。人の同一性を確かめずに重ねると、寄りのカットは誤った所に入る。
- 次：置く前に同じ人物かを確かめる（服の色・顔の見た目の照合、マスクの人物 ID の対応）。確かめられないときは置かずに場面から外す（6.1 の扱い）。今は B のカット 3 は「置いたが誤り」で、場面には入れない方が正しい。
- 直した小さな誤り：place.json の回転の説明が、探索したときも「4RC のまま」と書いていた。
- 同一人物の確かめ（`scripts/multicut_identity.py`、人のマスクの色のヒストグラム、Bhattacharyya 距離）: A 4→0 0.74、A 4→1 0.83、B 2→3 0.76（3 の中で一番近い＝「同じ」と判定）、B 2→0 0.64（別の人の方が近い 0.60）。カットごとに照明と写り方が違うので、同じ人でも距離が 0.6〜0.8 と大きく、B 2→3 の誤りを止められない。色だけでは同一性は判定できない。顔や体形の特徴（専用のモデル）が要る。今は、人で置いたカットは「仮置き・編集可」のまま、映画との比較絵で人が確かめる前提にする。

### 6.4 S3 の区切り（2026-12-02）
- 引きのカットは自動でつながる（A: 0・1・4・7、B: 0・1・2）。寄りのカットは人で「仮置き・編集可」とし、同一人物を見分けるモデルが入るまでは、映画との比較絵で人が確かめる前提で S3 を一区切りにする。

## 7. S4 隠したカットのテスト（2026-12-02、`scripts/s4_fill_test.py`、結果 `runs/movie/s4/`）

1 つのカットを隠し、他のカットの点（①）、床・壁の平面の延長（②、RANSAC、点の広がりの 1.5 倍まで、空いた画素だけ）、鏡写し（③）で、隠したカットのカメラからの奥行きを作る。答えは隠したカット自身の 4RC 奥行き。「他のカットで埋まらない画素」での一致（15 % 以内）を、空いた所を一定の奥行きで埋めただけのものと比べる。乱数 3 通り。

| 隠したカット | ①で埋まる割合 | ②後 | ②の一致（埋めた所） | 一定値の一致 |
|---|---|---|---|---|
| A 4 | 0.23 | 0.43〜0.48 | 0.72〜0.74 | 0.17 |
| A 7（床） | 0.12 | 1.00 | 0.86〜1.00 | 0.38 |
| A 1 | 0.11 | 0.11 | （ほぼ埋まらない） | 0.01 |
| A 0 | 0.99 | 0.99 | — | — |
| B 1 | 0.79 | 0.91〜0.99 | 0.09〜0.29 | 0.30 |
| B 2 | 0.79 | 1.00 | 0.01〜0.07 | 0.12 |

- A：床と壁の延長は、隠したカットの見えなかった床・壁を正しく埋めた（比較絵 `runs/movie/s4/A/hidden_4.jpg`、右端で床が奥まで続く）。終わりの条件「補完なしより良い」を A の 2 カットで満たした。
- B：延長は一定値より悪い。比較絵（`B/hidden_2.jpg`）では、①の時点で他のカットの点が隠したカットの画面に散らばって並び、奥行きの順もほぼ当てずっぽう（0.53）。原因は補い方ではなく、B のカットの重ね合わせ（S3）の粗さ。「2 つ以上のカットで見えている平面だけ延ばす」条件を足しても変わらなかった。
- ③の鏡写し：A 4 で埋まる量は増えるが一致は下がる（0.73→0.57〜0.61）。採らない。同じ種類の物を写すには、物の単位の切り出しが要る。
- 結論：②は、カットがきちんと重なっている場面では効く。補う前に、①の段で他のカットの点が隠したカットとどれだけ合うか（ordinal）を見て、合わない場面では延ばさない、という使い方になる。

## 8. S5 物ごとに作り込みを配分する（2026-12-03、`scripts/s5_allocate.py`、結果 `runs/movie/s5/`）

シーン A（`runs/movie/s3/aligned`）とシーン B（`runs/movie/s3/B/rc`）の静的な点を部品に分ける（SAM の物の名前ごと、平面、残りを 8 つ）。部品ごとに 箱（手間 1）・粗い（4、部品自身の軸で 1/6 のマス、薄い向きには部品より厚くしない）・細かい（16、1/24 のマス）を作り、光線と箱の交差で正しく描く。同じ手間（全部「粗い」と同じ合計）で、配り方 3 通りを比べる。偶数コマで選び、奇数コマで採点する。誤差＝静的な画素のうち、奥行きが 15 % 以上ずれる、または何もない割合（小さいほど良い）。

| 場面・乱数 | 誤差の減り順 | 画面の大きさ順 | 全部同じ | 全部箱（手間 1/4） | 全部細かい（手間 4 倍） |
|---|---|---|---|---|---|
| A 0 | **0.55** | 0.77 | 0.91 | 0.88 | 0.43 |
| A 1 | **0.60** | 0.60 | 0.83 | 0.96 | 0.44 |
| A 2 | **0.54** | 0.74 | 0.92 | 0.82 | 0.42 |
| B 0 | **0.85** | 0.93 | 0.88 | 0.96 | 0.66 |

- 終わりの条件「同じ手間で、全部同じ・画面の大きさ順より映画に近い」は、A の 3 回すべてと B で満たした（A 1 だけは画面の大きさ順とほぼ同じ）。B は全体の誤差が大きく差も小さい（B の重ね合わせが粗い、7 章と同じ理由。カット 3 は置き方が分からないまま入っている）。
- 「全部同じ」が悪いのは、粗くすると壊れる部品が 1 つ（A の chunk1：粗い版が画面の 4 割でカメラの手前に出る）あるだけで全体が崩れるから。誤差の減り順は、その部品にだけ手間をかけて避ける。これが S5 の考え方（簡単にしたら何がどれだけ崩れるか）そのもの。
- 途中で直した所（どれも一般の仕組み）：点をばらまく描き方は穴だらけで比べられないので、箱を光線で描く。カメラを含む箱は描かない。粗いマスを部品の軸で作り、床を厚くしない。映画が見通している点とマス（選ぶ側のコマで 2 回以上）を捨てる（煙や浮いた点が、カメラの前の箱になるのを防ぐ）。
- まだやっていないこと：判断の軸のうち、測っているのは見た目（奥行き）だけ。人が触る・乗る（動作）、カット間の目印、新しいカメラは重みに入っていない。手間は箱の数の段階で、作る時間ではない。

## 9. 同じ人物の確かめ（2026-12-03、`gpu/identity/embed_people.py`（WSL の gvhmr 環境、DINOv2 ViT-L/14、手元にあったもの）、`multicut_identity.choose_anchor`、結果 `runs/movie/s3/identity/`、`runs/movie/s3/B_id/`）

人のマスクごとに、一番大きく写るコマ 12 枚を切り抜き（背景は灰色）、DINOv2 の特徴の平均で比べる（コサイン類似度）。切り抜きの一覧 `identity/people.jpg` を目で見て、誰が誰かを決めてから数字を読んだ。

- 同じ人（ネオ）どうし：A 1・4・7 で 0.63〜0.64、B の顔の寄り 3 と B 0 の全身で 0.43。
- 別の人（A 0 のエージェントとネオ）：0.16〜0.28。
- 例外：B 2 は 2 人がもみ合う画で、ネオとエージェントの切り抜きが重なり 0.75（区別できない）。
- 色のヒストグラム（6.3）では同じ人でも 0.6〜0.8 の距離で区別できなかったのに対し、こちらは A と B の正解を全部当てた。

仕組み（`multicut_pipeline.py` 6 段）：置きたいカットで GVHMR が追う人に一番似ている人を、基準グループの体のあるカットの全部の人から探す。似ている度合いが 0.35 以上（2 シーンの数字から決めた。別の場面では未検証）で、しかもその人がそのカットで GVHMR の追う人なら、そのカットを基準に置く。そうでなければ置かずに場面から外す。

| 置きたいカット | 判断 | 正しいか（目で見て） |
|---|---|---|
| B 3（ネオの顔） | B 0 のネオを基準に置く（0.43。前は B 2 のエージェントに重ねていた） | 正しい |
| A 0（エージェント） | 置かない（一番近くて 0.27。体のある他のカットにエージェントがいない） | 正しい |
| A 7（ネオ） | A 4 のネオ（0.63） | 正しい |
| B 2（追う人はエージェント） | 置かない（一番似ているのは B 0 のエージェント、でも B 0 で GVHMR が追うのはネオ） | 正しい |

見た目（`B_id/scene/sheet_cut3.jpg` と前の `B/scene/sheet_cut3.jpg`）：前は他のカットの面がネオの顔の前を埋めていた。今は顔の前が空き、他のカットの面は奥と脇に回る。まだ右側に少し被りが残る。

## 10. S5 に「人が触れる所」を足す・B の奥行き合わせ（2026-12-03）

### 10.1 触れる所（`s5_allocate.py` の greedy_contact、`runs/movie/s5/Ac_s*`、`Bc`）
人の下 1/4 の周り（足・手がセットに触れる所）の静的な画素での誤差を「触れる所の誤差」とし、画面の誤差＋触れる所の誤差で配る版を足した（判断の軸の「動作」）。採点用のコマの、触れる所の誤差：

| 場面・乱数 | 誤差の減り順（画面だけ） | 画面＋触れる所 | 画面の大きさ順 | 全部同じ | 全部細かい（4 倍） |
|---|---|---|---|---|---|
| A 0 | 0.49 | 0.49 | 0.83 | 0.95 | 0.44 |
| A 1 | 0.52 | 0.52 | 0.52 | 0.69 | 0.51 |
| A 2 | 0.39 | 0.39 | 0.80 | 0.95 | 0.47 |
| B 0 | 0.80 | 0.79 | 0.93 | 0.83 | 0.79 |

- A では両方が同じ配り方を選んだ（触れる所は床で、床は画面の誤差でも一番効く部品）。B ではわずかに良い（0.80→0.79）。今の 2 シーンでは、動作の軸を足しても配り方はほとんど変わらない。座る・持つ物が大きく写る場面（R195 のベンチなど）で差が出るかは未確認。
- 誤差の減り順は、触れる所の誤差でも全部同じ・画面の大きさ順より低く、A 0・2 では 4 倍の手間の「全部細かい」より低い。
- カット間の目印と新しいカメラの軸は、まだ測っていない。

### 10.2 B の奥行き合わせ（`scripts/multicut_depthfit.py`、`runs/movie/s3/B_fit`）
カットごとに、他のカットと重なる画素で z' = a z^b を当てはめ、光線に沿って奥行きを直す。
- 全カットを直すと、全部が一緒に縮んで（a 0.4〜0.6）一致が下がった（S4 の他のカットとの一致 0.39→0.22）。
- 一番長いカットを固定し、一致が上がるときだけ直す版：B の 0 と 2 は、どの当てはめでも一致が上がらず、そのまま。
- わかったこと：B のずれは、カットごとの奥行きの縮み伸び（倍率やべき）ではない。カットの中の形のゆがみか、2 人がもみ合う画で静的な面が少ないことによる。B の重ね合わせを直すには、カットの中の形を局所的に合わせる仕組み（未着手）が要る。

### 10.3 B のカットの中の場所ごとの合わせ／カット全体の置き直し（2026-12-03）
練習は偶数コマ、確かめは奇数コマ（他のカットの点と 15 % 以内で合う割合）。

- 場所ごとの奥行きの曲げ（`scripts/multicut_localfit.py`、log 奥行きの比を画面の位置と奥行きの多項式で当てはめ、2〜3 次）：練習コマでは合っても、確かめコマでは上がらない（カット 0：0.40→0.30〜0.41、カット 2：0.37→0.24〜0.28）。採らない。
- カット全体を 6 自由度で置き直す（`scripts/multicut_rigidfit.py`、パターン探索）：カット 0 は回転 2° ほど・ずらし数 cm で 0.40→0.49（確かめコマ）。カット 2 は上がらず、そのまま（`runs/movie/s3/B_rigid`）。
- 隠したカットのテスト（S4、`runs/movie/s4/B_rigid.json`）：カット 0 を隠したとき、他のカットの点の近さ 0.39→0.48、床・壁を延ばした所の一致 0.02→0.25。カット 1 は延ばした所 0.05→0.13。カット 2 は変わらない（順序 0.53）。比較絵 `runs/movie/s4/B_rigid/hidden_0.jpg`：他のカットの点は廊下の形に並ぶが、まだ粗い。
- わかったこと：B のずれの一部はカットの置き方（回転 1〜2°）で、奥行きの形ではない。カット 2（2 人がもみ合う画、静的な面が少ない）は置き直しでも合わず、使える静的な点が足りないのが原因と見られる。置き直しは「確かめコマで上がるときだけ採る」形で、パイプラインの手順に足せる。

### 10.4 置き直しをパイプラインに入れた／カット 2（2026-12-03）
- `multicut_pipeline.py` の手順 6b：つながった・置いたカットを丸ごと置き直す（確かめコマで上がるときだけ）。B（`runs/movie/s3/B_v2`）：カット 0 0.36→0.46、寄りのカット 3 0.05→0.19、カット 2 はそのまま。絵（`B_v2/scene/sheet_cut3.jpg`）では他のカットの柱が少し多く入る程度。
- カット 2 にコマを増やす：4RC は 1 回 30 枚まで（それ以上は黙って間引き、次の手順が落ちた。パイプラインは 30 超を最初に止めるようにした）。カット 3 を外して 0〜2 だけにしても、カット 2 は 10→11 枚、一致は上下まちまち（`B_012`）。カット 2 が合わないのはコマ数ではなく、静的な面が少ない画のため。ここで止める。

## 2026-12-04: scene B was cut wrongly

All results above for scene B used 4 cuts; the clip has 10 (dark cuts were missed). Measured again with the right cuts: PLAN_v1_1.md 12.25.

## 10. PLAN v3 フェーズ2：手のクリックなしで置く（2026-12-05、地下鉄 B で開発、屋上 A は判定用なので開かない）

- 道具：`scripts/stage_place_view.py`（全カットの点とカメラを真上から重ねる。正しく置けていれば、同じ壁が 1 本の線になる）、
  `stage_place.py --body`（大きさは各カットの人の背丈で決めたメートルのまま。DA3 は回転と位置だけ）、
  `scripts/stage_place_refine.py`（① 壁を共通の直角の軸にそろえる、最大 15 度 ② 壁の点を、置いたカットの壁に滑らせて重ねる）。
- 絵：`runs/movie/stageB/place_view/`（hand = 手で決めた置き方、auto = DA3 のまま、auto_body = 人の背丈、auto_refined = ①②の後）。
- 見た結果：手の置き方は、通路の左右の壁が平行な直線になる。自動はどれも、カットごとに壁が少しずつ曲がって交わる。
  ①②で少し良くなったが、手の置き方にはまだ届かない。通路の長さも自動は手より約 2 割短い（手の値も「柱の間隔 5.9 m」という仮定）。
- 原因の見立て：カットごとの壁の向き（`wall_yaw`）が当てにならないカットがある（カット 6 は 45 度＝向きが決まっていない、カット 0 は他と 10 度ずれる）。
  ①はその値を信じるので、悪いカットを曲げてしまう。

## 11. Test bench with known answers (2026-12-05)
`scripts/synth_bench.py NAME=SCENE.blend ...` makes a test clip from each known scene (synth_cuts.py), measures it,
places the cuts and scores them against the true cameras; the table is runs/synth/bench.md. Finished steps are skipped.
Change placement settings only when the change helps across all places, never for one.
First place F062_a: size 0.98 x truth, views 1-3 deg off, cameras 0.4-0.8 m off.
Bench, 2026-12-05 (24-frame cuts, two camera sets per place):
| place | cuts found | size | cameras off (median m) | worst cut | view off |
|---|---|---|---|---|---|
| F062_a | 4/4 | 0.98 | 0.62 | 0.78 | 2 |
| F062_b | 4/4 | 1.22 | 0.55 | 0.80 | 1 |
| R224_c | 3/4 | 1.13 | 2.03 | 2.36 | 82 |
| R224_d | 4/4 | 2.19 | 0.65 | 1.32 | 10 |
Weak points common to places: (1) cut detection (a person passing the lens made a false cut; two cuts of the same room
merged), (2) size per cut: in R224_d cuts 2 and 3 move several metres where the true camera moves under 0.4 m.
Placement itself (turn) is good when (1) and (2) are right.
Cut detection fixed (2026-12-06, `vrecon.video.tile_changes`, `detect_shots_fine`): every cut must change at least 35 % of
the picture's 6x6 tiles (a person passing the lens changed a part: false cut gone), and a form change standing 2.5x
above its neighbours (form >= 0.45) is a cut when the whole picture changed (two views of the same room: missed cut found).
Redone without per-clip fitting (2026-12-06, `scripts/cut_bench.py`): the numbers were first chosen on the same 5 clips
they were judged on. Now chosen on 10 dev answer clips only (runs/synth_cuts/dev, F062/R224 seeds 3-7, plus the 5): zero
errors for tile_min 0.25-0.35, soft_form 0.45-0.5, soft_peak 2-4; the middle (0.3, 0.45, 3.0) taken. Checked once on
held-out answer clips of another scene never looked at before (splash 3.5/4.1/4.5, 2 seeds each, 18 cuts): 0 misses,
0 false cuts. (splash 2.91 failed to render; not used.) Before this, all 5 test clips gave the true cuts; on the real clips on hand (subway B and the measured dev clips, judge clips
not used) the cuts did not change. Placement of R224_a/R224_c was not measured again (hours of GPU).
Size per cut (2026-12-06, `stage_place.py --body`): a cut whose people did not set its metres (none measured, or their
sizes disagree by more than 25 %) took a silent 1.0 (R224_d cut 0: 4x off). Now such a cut takes its size from the joint
DA3 run, relative to the sure cuts (`size_from` in PLACE.json). F062_a/b unchanged; R224_d not better (0.70 m, size 2.2x):
there the joint DA3 run itself is unsure (plain rendered walls), a separate problem.

R224 measured again with the new cut detection (2026-12-06, runs/synth/R224_c2, R224_d2; same clips and cameras):
| place | cuts found | size | off median (m) | worst (m) | view off (deg) |
|---|---|---|---|---|---|
| R224_c (before) | 3/4 | 1.13 | 2.03 | - | 82 |
| R224_c2 | 4/4 | 1.44 | 1.11 | 2.53 | 12 |
| R224_d (before, size fix) | 4/4 | 2.19 | 0.70 | 1.32 | 10 |
| R224_d2 | 4/4 | 2.21 | 0.70 | 1.29 | 9 |
R224_c: all cuts now found, the turn is right (82 -> 12 deg), cameras about half as far off. Left in both: size 1.4-2.2x,
the joint DA3 run unsure on plain rendered walls (Phase 2's remaining problem).

Room size in R224 (2026-12-06): the people's heights in the answer scenes are right (1.5-1.7 m), so size from people is
not the cause. Found two separate faults:
1. Each cut's own floor was wrong in R224 (plain floors measure warped): camera heights off by up to 2 m, pitch by up to
   24 deg. Fixed (`stage_shots.py`, `up_from` in info): standing people's ankles-to-shoulders show where up is; when the
   floor plane disagrees with them by more than 10 deg (R224: 13-25, F062: under 8) or no floor is found, the people's
   up wins and the floor is put under their ankles. R224_c heights now 1.46/1.96/1.68/1.21 m (true 1.53/1.91/2.30/1.02),
   R224_d 2.22/1.30/1.17 (true 2.57/1.24/1.30). F062 unchanged (its floors agree with the people).
2. Not fixed: the joint DA3 run itself places the cuts badly in the plain room (size 1.5-2.2x, R224_c cut 3 turned
   around): placement scores did not change with the fix above. Needs another way to join cuts where DA3 is unsure
   (shared things seen in both cuts, wall directions), not done.

Tried and not adopted (2026-12-06, `scripts/stage_place_walls.py`, not in the pipeline): joining cuts by their wall maps
seen from above (turns along the wall directions, shift by FFT correlation). In rooms the walls are boxes: the best match
beat other turns/shifts by only 1.01-1.36x, and the matches it took were wrong (R224_d worse: view 11 -> 135 deg;
F062_a with all cuts: 2 -> 127 deg). Walls alone do not tell where a cut is. Next candidates: shared things (the same
labelled thing in two cuts, as stage_plan already links them), or the people (the same person seen in two cuts stands
in one place at the cut).

Tried (2026-12-06, `scripts/stage_place_people.py`, not in the pipeline yet): joining unsure cuts through the people
(floor spot and shoulder direction of each tracked person, now saved per cut as s{k}_people by stage_shots.py). On F062,
where placement is right, the same people from different cuts land within about 0.5 m and 30 deg: the cue is real but
rough. On R224 only 1-2 people are tracked per cut: a single person fits any pairing, so it chose wrong ones
(R224_d: size 2.2 -> 1.1 but view 11 -> 23 deg; R224_c worse: 1.1 -> 1.4 m). Now a cut is joined only when at least two
of its people land on placed people; on the R224 tests that never happens, so nothing changes.
Conclusion for plain rooms: neither walls nor one person tell where a cut is; R224's room size stays off. The
remaining cue is shared things (the same thing seen in two cuts), which needs labels per cut that the test clips do not
have yet.

## 12. Size of a cut from shared things (2026-12-08)
`scripts/stage_place_things.py WORK TAG SHOTS.npz PLACE.json OUT.json` (runs inside `synth_bench.py` when the cuts have
names of things, `TAG_shot{k}.parts.npz`). A cut the people could not size (size_from not "people") takes its size from
things a people-sized cut also sees: same name, landing within 1.2 m of it, top height within 15 %; at least two must agree
(the ceiling counts without a place). Names alone are not enough: F062 has several tables (0.98 / 0.79 / 0.48 m).
Test `scripts/things_bench.py` (one cut made 0.6-1.8x wrong, the others kept): F062_b 8 of 16 put right (within 2 %),
8 kept, 0 made wrong; F062_a 16 kept (its cuts face different sides of the room and share nothing).
R224_c2/d2 unchanged (the old depth-skin test room has nothing with a name and no floor the labeller knows).
So: it repairs a cut when the cuts see some of the same furniture, and leaves it alone otherwise. Plain rooms with
nothing shared stay unsolved.
Usual sizes (2026-12-08): a cut that shares nothing takes its size from the usual top heights of what it sees (door
2.05 m, table 0.75 m, counter 0.92 m, ceiling 2.7 m, ...), only when at least 3 agree within 25 % and they say the size
is more than 30 % off. Seats are left out: chairs, sofas and armchairs are often seen only to the seat (in F062_b four
seats said 1.5x wrong). things_bench now scores against the truth (placed camera height / true camera height), because
the people's sizes themselves are up to 30 % off (F062_a cuts 0 and 1: x1.29, x1.32).
things_bench F062_a + F062_b (32 cases, one cut made 0.6-1.8x wrong): 10 within 12 % of the truth, 4 nearer than before,
18 left alone, 0 made worse. The usual sizes acted on F062_a cut 1 only, both times to x0.99 of the truth.
