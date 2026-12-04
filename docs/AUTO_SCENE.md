# 映画の 1 場面を、編集できる Blender の場面にする手順

2026-12-05 に作り直した。**完成の条件**：すべて別々の物でできている。映画に映らない所も簡単な物で作ってある。人は体・髪・服・靴・小物に分かれ、外せる。映画の絵は貼らない。

## 使い方

    .venv/Scripts/python.exe scripts/stage_make.py 動画.mp4 名前

1. **計測**（自動、12〜20 分）：カット、カメラ、人の動き、奥行き、物の名前。
2. **間取り**（自動）：`scripts/stage_plan.py` が `runs/auto/名前/plan.png`（上から見た図）と `plan.json`（物の一覧、位置、大きさ、重要度 1〜3）を作る。壁の向きに軸をそろえる。
3. ここで止まる。**LLM が計画して組む**：
   - 映画のコマ、plan.png、plan.json を見て、`evaluation/recipes/名前/set.py` を書く。冒頭に計画を書く（大きく映る物／小さく映る物／映らない所）。
   - 見本は `evaluation/recipes/F062/set.py`（室内）と `matrix_A/set.py`（屋上）。
   - 共通の部品は `src/vrecon/scene/set_props.py`：壁と窓、カーテン、椅子、机、ソファ、鉢植え、額、壁の灯り、ろくろ形、柄の材質。足りない部品はここに足す。
   - 映らない側の壁、天井、窓の外も作って、空間を閉じる。
   - `runs/auto/名前/place.json` の `people` に服を書く（見本 `evaluation/recipes/F062/place.json`）。見間違いの人はここから消し、`stage.npz` を消して次へ。
4. 同じコマンドをもう一度動かすと `scene.blend` と `compare.mp4`（左が映画、右が場面）ができる。
5. **確認**：映画の角度だけでなく、横・後ろ・上からも見る。直して 4 に戻る。

## プロの場面から取り入れた決まり

Blender 公式のスプラッシュ画面の場面 5 つ（2.91、3.5、4.1、4.5、5.3）を `scripts/blend_report.py` で読んだ。特に 4.1（家の内部）と 3.5（ローポリの台所）。

1. 置き場を役割で分ける：`h.section("Build" / "Furniture" / "Decorations" / "Lighting" / "Outside")`。1 つの物は 1 つの親にまとめる（`whole`）。
2. 角は必ず少し丸める：最後に `h.soft_edges()`。
3. 大きい物は単純に、小物を多く。棚・机・暖炉の上を空にしない。
4. 映らない外側も単純な箱で閉じる。
5. 強い灯り 1 つではなく、弱い暖色の灯りを多く。窓の内側にも弱い面の灯りを置く。

新しい手本の .blend が手に入ったら、同じ道具で読んでここに足す。

## 人の服（`analysis/garment.py` の `outfit`）

素の体の上に、top、trousers、shoes、jacket、coattail、lapels、tie、skirt、petticoat、sash、ボタンやリボンを別の物として着せる。スカートの広がりは映画の輪郭から測る（`skirt_fit.py`）。

## 分かっている弱点

- 表情と口は動かない。髪は簡単な形。
- スカートは輪郭の幅だけ合わせるので、蹴ったときの細かいひるがえりは出ない。背広の裾も大きな蹴りで広がりすぎる。
- 一度に追える人は 4 人まで。
- 3 の計画と組み立ては LLM の仕事で、場面ごとに `set.py` を 1 つ書く。プログラムだけでは終わらない。

## やめた方式

奥行きを面にして映画の色を貼る方式（`stage_autoset.py`、`stage_skin.py`、`scene/auto_set.py`、`plan_set.lowpoly`）。映画のカメラの角度でしか成り立たず、「編集できる場面」にならない。コードは残してあるが、この手順では使わない。
