# 映画の 1 場面を、編集できる Blender の場面にする手順

2026-12-05 に作り直した。**完成の条件**：すべて別々の物でできている。映画に映らない所も簡単な物で作ってある。人は体・髪・服・靴・小物に分かれ、外せる。映画の絵は貼らない。

## 使い方

    .venv/Scripts/python.exe scripts/stage_make.py 動画.mp4 名前

1. **計測**（自動、12〜20 分）：カット、カメラ、人の動き、奥行き、物の名前。
2. **間取り**（自動）：`scripts/stage_plan.py` が `runs/auto/名前/plan.png`（上から見た図）と `plan.json`（物の一覧、位置、大きさ、重要度 1〜3）を作る。壁の向きに軸をそろえる。
3. ここで止まる。**LLM が計画して組む**：
   - 映画のコマ、plan.png、plan.json を見て、`evaluation/recipes/名前/set.py` を書く。冒頭に計画を書く（大きく映る物／小さく映る物／映らない所）。
   - 見本は `evaluation/recipes/F062/set.py`（室内）と `matrix_A/set.py`（屋上）。
   - 共通の部品は `src/vrecon/scene/set_props.py`：壁と窓、カーテン、椅子、机、ソファ、鉢植え、額、壁の灯り、ろくろ形、戸棚（`cabinet`：扉と引き出しの並びを書くだけ）、浮き出し扉（`raised`）、縁の段（`moulding`）、彫り模様（`carving`）、取っ手（`handle`）。足りない部品はここに足す。
   - 映らない側の壁、天井、窓の外も作って、空間を閉じる。
   - `runs/auto/名前/place.json` の `people` に服を書く（見本 `evaluation/recipes/F062/place.json`）。見間違いの人はここから消し、`stage.npz` を消して次へ。
4. 同じコマンドをもう一度動かすと、光と色を映画に合わせ（`set.tone.json`）、`scene.blend` と `compare.mp4`（左が映画、右が場面）を作り、直す所の一覧（`CHECK` の行）を出す。
   灯りや材質を変えたら `set.tone.json` を消してから動かす。光と色は `view_transform = "Standard"` の場面だけ。
5. **確認**：映画の角度だけでなく、横・後ろ・上からも見る。直して 4 に戻る。

## プロの場面から取り入れた決まり

Blender 公式のスプラッシュ画面の場面 5 つ（2.91、3.5、4.1、4.5、5.3）を `scripts/blend_report.py` で読んだ。特に 4.1（家の内部）と 3.5（ローポリの台所）。

1. 置き場を役割で分ける：`h.section("Build" / "Furniture" / "Decorations" / "Lighting" / "Outside")`。1 つの物は 1 つの親にまとめる（`whole`）。
2. 角は必ず少し丸める：最後に `h.soft_edges()`。
3. 大きい物は単純に、小物を多く。棚・机・暖炉の上を空にしない。
4. 映らない外側も単純な箱で閉じる。
5. 強い灯り 1 つではなく、弱い暖色の灯りを多く。窓の内側にも弱い面の灯りを置く。

新しい手本の .blend が手に入ったら、同じ道具で読んでここに足す。

## 質感（`scene/materials.py`）

`h.stuff(名前, 種類, 色)`。種類は wood、lacquer、fabric、velvet、carpet、plaster、paint、metal、gilt、ceramic、leaf、stone、marble、leather、paper、concrete。1 つのむらから、近い色 2〜3 色・つや・細かい凹凸を作る。

花柄（`h.materials.blooms`）と金の絵（`painted`）は、花びら 1 枚ずつ計算で描いた柄（`scene/prints.py`）。カーテンに使うときは `along="UV"`（柄がひだに沿う）。

人の肌・髪・服・唇の質感は自動で付く（`skin`、`hair`、`cloth`、`lips`）。口紅は place.json の `lips` に色を書く。

## 光と色（`scripts/stage_tone.py`）

灯りを 1 つずつ描き、足し合わせが映画になるように強さを決める。残った差は材質の色、フィルムのコントラストは表示の gamma に入れる。保存するのは数字だけ。奥の壁は `P.lamp(..., only=(...))` で壁だけを照らす灯りを置くと合いやすい。

## 検査（`scene/stage_check.py`）

missing（映画にあるのに無い）、floating（浮いている）、bare（上に何も無い机や棚）、plain（大きく映るのに形が単純）、open（空間が閉じていない）。目安なので、見て判断する。机の上は `P.scatter` で埋める。

## LOD（重要度に応じた作り込み、2026-12-05）

検査は、場面のカメラから光線を飛ばし、それぞれの物が実際に画面のどれだけを占めるか（手前の物に隠れた分は除く）を測って LOD を付ける。
1 = 4% 超（細部まで）、2 = 0.8〜4%（主な部品）、3 = それ未満（形と色だけ）、U = 一度も映らない（閉じた空間にするための簡単な形）。
結果は `runs/auto/名前/lod.json` と、LOD で色分けした絵 `lod/view_film.png`（映画のカメラ）・`view_top.png`（真上）。
赤 = 1、橙 = 2、黄 = 3、青 = 映らない。`plain`（大きく映るのに形が単純）と `overbuilt`（映らないのに重い）を CHECK に出す。
何をどこまで作るかは `scripts/knowledge/GUIDE.md` の 10。

## 人の服（`analysis/tailor.py`）

体をまっすぐ立たせた形で一度だけ服を作り、体の動きで全コマに運ぶ。背広・襟・ネクタイ・ワンピース・髪型の書き方は `evaluation/recipes/F062/place.json` を見本にする。長いコートは新しい作り方では試していない。以下は前からの決まり。

素の体の上に、top、trousers、shoes、jacket、coattail、lapels、tie、skirt、petticoat、sash、ボタンやリボンを別の物として着せる。スカートの広がりは映画の輪郭から測る（`skirt_fit.py`）。

## 手と体の接触（`analysis/contact.py`）

単眼の計測は、腕の左右上下は合うが奥行きが外れる。そのままだと手が体に沈む。`stage_prep.py` が自動で直す。

- 手と前腕を体・服・相手から外に出す。なるべくカメラの方向に動かすので、映画との重なりは変わらない。骨の長さは守る。
- 左右どちらの腕が前かはコマごとに変えない。前後のコマと違う側に抜けた手は、同じ側に戻す。
- コマとコマの途中も調べる（速い動きはここで突き抜ける）。
- スカートは手の所でへこみ、上げた脚の上では裾が上がる。

## 分かっている弱点

- 表情と口は動かない。髪は簡単な形。
- スカートは輪郭の幅だけ合わせるので、蹴ったときの細かいひるがえりは出ない。背広の裾も大きな蹴りで広がりすぎる。
- 一度に追える人は 4 人まで。
- 3 の計画と組み立ては LLM の仕事で、場面ごとに `set.py` を 1 つ書く。プログラムだけでは終わらない。

## やめた方式

奥行きを面にして映画の色を貼る方式。映画のカメラの角度でしか成り立たず、「編集できる場面」にならない。コードは 2026-12-05 に消した（commit c7f23d3 にある）。複数カットの古い方式（`multishot_*`、`multicut_*`。今も使う `multishot_prep`、`multishot_cuts` は残した）も同じ。
