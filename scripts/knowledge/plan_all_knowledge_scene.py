"""Plan one short film that gives every knowledge card and every manual page a job.

Cards are placed below in OBJECTS; pages are placed in all_knowledge_map.txt.
Writes docs/BLENDER_ALL_KNOWLEDGE_SCENE.md (the concept) and
docs/BLENDER_ALL_KNOWLEDGE_PAGES.md (page by page). Exits 1 if a card or a page is
missing, unknown or placed twice.
Run: .venv/Scripts/python.exe -X utf8 scripts/knowledge/plan_all_knowledge_scene.py
"""
import collections
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
INVENTORY = ROOT / 'runs/knowledge_pilot/full_knowledge_evaluation/inventory.json'
MAP = Path(__file__).with_name('all_knowledge_map.txt')
OUT = ROOT / 'docs/BLENDER_ALL_KNOWLEDGE_SCENE.md'
OUT_PAGES = ROOT / 'docs/BLENDER_ALL_KNOWLEDGE_PAGES.md'

# (area, object, what must be right, cards)
OBJECTS = [
    ('窓と光', '窓の壁と木枠', '壁に厚みのある穴が開き、枠の角に細い光が乗る',
     'wall_opening cut_solid_part hard_panel profile_trim'),
    ('窓と光', 'ガラス4枚', '外が見え、反射もあり、床の日なたが消えない',
     'solid_glass window_glazing_daylight'),
    ('窓と光', '外の建物2棟（手前はレンガ）', 'カメラを動かすと手前と奥がずれて見える',
     'layered_window_exterior brick_pattern linked_parts'),
    ('窓と光', '空と太陽', '太陽は1つだけ。床に窓の形の日なたができる',
     'procedural_sky window_sun_patch window_key_practical_balance'),
    ('窓と光', '花柄カーテン（左は寄せた布、右は整ったひだ）', '上端からひだが生まれ、柄が布に沿って曲がり、光が透ける',
     'gathered_curtain_header pleated_window_curtains half_drop_floral_repeat backlit_sheet '
     'curtains_and_glazing_daylight cloth_cache_static_pose'),
    ('窓と光', '光の中の薄いもや', 'うっすら見えるが画面は白けない', 'bounded_window_haze'),
    ('窓と光', '部屋全体の明るさ', '日なた、ランプ、暗がりの差が残る',
     'room_exposure_vs_fill room_world_vs_local_fill room_preview_bounce_budget linear_color_output area_light'),
    ('壁と暖炉', '壁紙と傷んだ漆喰、幅木', '柄の縦横比が正しく、傷みは壁の下側だけに出る',
     'printed_wallpaper local_plaster_wear curve_direction_seam'),
    ('壁と暖炉', '石の暖炉と床タイル', '石の凹凸が輪郭と影にも出る。目地がそろう',
     'displaced_slab shader_displacement adaptive_subdivision cell_surface'),
    ('壁と暖炉', '動くドア', '蝶番を軸に開く。鏡板は本当にへこみ、細い縁が残る',
     'hinged_door recessed_panel bevel_preserve_narrow_panel_strip'),
    ('壁と暖炉', '暖房の配管', '曲がり角が丸く、継ぎ目が途切れない',
     'rounded_curve_path connected_curve_path loop_connector'),
    ('壁と暖炉', '壁掛けの布地図', '留めた上端は動かず、下が自然に垂れる', 'pinned_cloth_panel'),
    ('壁と暖炉', '掛けた革かばん', '持ち手を引くと革が滑らかに変形し、金具がついてくる',
     'hook_and_vertex_parent_attachment laplacian_deform_anchor_transfer'),
    ('椅子', '椅子の本体', '左右対称で、丸い所は丸く、平らな所は平らに見える',
     'symmetric_part mesh_symmetry_repair subdivided_panel support_loop_surface normal_geometry_policy'),
    ('椅子', '玉をつかむ爪の脚と貝の彫刻', '爪が玉に触れ、彫りの筋が読める',
     'weighted_claw_surface_contact scallop_knee_relief_depth shape_key_transfer_preserve_variation'),
    ('椅子', '縁のひもと真ちゅうの鋲', 'ひもが布から浮かず、鋲が重ならず両端の余白がそろう',
     'armrest_piping_surface_seam circular_trim_end_clearance curve_fixed_intervals'),
    ('椅子', '深緑のベルベット座面', '本の重みで沈み、こすれた所だけ毛並みのつやが落ちる',
     'pressure_cushion cushion_compression_under_load cloth_internal_springs velvet_local_nap_wear sheen_surface'),
    ('椅子', '肘掛けの格子の毛布', '両側に垂れ、突き抜けず、縞が読める',
     'armrest_throw_collision woven_textile_appearance uv_mapped_surface physics_vertex_groups'),
    ('椅子', '柄の敷物', '縁取りと模様が部屋のカメラから読める', 'ornamental_rug'),
    ('本棚', '作り付けの本棚', '木目が部材の向きに沿い、板の細いすき間が残る',
     'editable_bookshelf_arrangement straight_veneer mesh_weld_preserve_panel_gaps'),
    ('本棚', '本80冊', '色が1冊ずつ違い、角だけ擦れ、題名が背に収まる。横積みは浮かない',
     'bookbinding_dye_corner_scuff book_spine_lettering_fit book_stack_supported_clearance shared_material_variation'),
    ('本棚', '地球儀', '緯度の帯が正しい高さにあり、軸が傾き、ニスと金属が別物に見える',
     'spherical_elevation_band coated_surface metal_surface rotation_space_and_axis_alignment'),
    ('本棚', '折りたたんだ布', '重なった布が互いを突き抜けない', 'cloth_self_contact'),
    ('本棚', 'ガラスケースの枝サンゴ', '枝の根元が自然につながる。専用の環境光で撮る',
     'branch_skeleton environment_world environment_sampling'),
    ('机', '引き出し付きの机', '木目が自然で、溝だけに汚れがたまる', 'procedural_wood crevice_grime_local_ao'),
    ('机', '緑の扇風機', '通気口が本当に貫通し、塗装は縁だけ欠け、羽根が回ってぶれる',
     'through_cut_motor_vents painted_metal_edge_chips motion_blur_transform_and_deformation '
     'repeated_structure gn_profile_sweep'),
    ('机', '電気スタンドとコード', 'かさに厚みがあり、光が近くの壁に落ち、コードが滑らか',
     'shell_panel thin_transmission_sheet cable_tube bezier_handle_controls'),
    ('机', '色つきガラス瓶', '厚い所ほど色が濃く、口と内側の壁がある。ラベルは切り抜き',
     'absorbing_glass lathed_vessel straight_transparency'),
    ('机', '型押しの革マット', '光の向きに合った細かい凹凸が出る', 'normal_mapped_surface'),
    ('食卓と植物', 'クロスをかけた四角い食卓', '布が天板に乗り、両側に垂れ、縫い目が縁の内側を通る',
     'tablecloth_drape cloth_inset_stitch_path'),
    ('食卓と植物', '広い葉の鉢植え', '葉に折れと垂れがあり、茎は先細りで、葉が枝につながる',
     'broadleaf_houseplant tapered_stem controlled_bezier_path curve_aligned_parts point_groups_to_paths curve_spacing'),
    ('食卓と植物', '鉢の小石と落ち葉', '重ならず散り、一部を消しても残りの形が変わらない',
     'surface_scatter stable_random_variation transfer_attributes_by_stable_id gn_editable_output'),
    ('全体の作り', '小物の取り込みと整理', '小物を別ファイルから取り込み、開き直しても画像が残り、1つずつ直せる',
     'assemble_reading_room_props asset_catalog_identity library_editable_import library_override_scope '
     'portable_textured_prop collection_prefab'),
    ('全体の作り', 'カメラ', '指定の構図と一致し、主役にピントが合い、見せる物が隠れない',
     'camera_projection camera_focus camera_raycast_visibility camera_screen_depth_roundtrip matrix_point_direction_inverse'),
]

# code: (title, seconds, fields, what is on screen, what must be right)
CHAPTERS = {
    '0': ('絵コンテ', 4, '2Dの線画、絵コンテ',
          '机の紙に鉛筆の線が走り、これから起きる話が数コマの絵になる。',
          '線が紙の面に乗る。絵の構図が後のカットと一致する'),
    '1': ('夕方の書斎', 12, '形作り、布、素材、光、カメラ',
          '古い物の収集家の部屋。窓、暖炉、椅子、本棚、机、鉢植え。扇風機が回り、ドアが開く。',
          '下の表の34項目'),
    '2': ('収集家と猫', 14, '骨組み、演技、表情、毛、髪',
          '収集家が嵐の入った瓶を棚に置く。猫が椅子に飛び乗り、瓶に気づいて手を伸ばす。',
          '足が滑らない。瓶が手から棚へ飛ばずに渡る。毛が肌から離れず、関節がつぶれない'),
    '3': ('机の上の連鎖', 12, '剛体、軟体、液体、煙、力、音',
          '猫が玉を落とす。本が倒れ、滑車が回り、ゴム玉が弾み、インクがこぼれ、最後に瓶が割れる。',
          '前の動きが次の原因になる。突き抜けない。インクは皿の縁で止まる'),
    '4': ('瓶から出た嵐', 14, '海、雲、雨、群れ、曲面、読み込み',
          '割れた瓶から海と雲があふれ、帆船が波にもまれる。カモメと魚の群れが逃げる。',
          '船が波の高さに合わせて傾く。雲の中で稲妻が光る。群れ同士がぶつからない'),
    '5': ('ガラス玉の中の島', 12, 'ノードによる自動生成、立体データ、特殊カメラ',
          '収集家が嵐をガラス玉に移す。玉の中へカメラが入ると、空に浮く島と港町がある。',
          '家が斜面に正しく立ち、道でつながる。数値を変えると町が作り直される'),
    '6': ('海の竜', 8, '彫刻、塗り、貼り込み、細部の焼き付け',
          '島の下の雲から、うろこと触手を持つ竜が顔を出す。',
          '骨格としわが読める。細部を画像に移した軽い竜でも、見た目が大きく変わらない'),
    '7': ('テレビと設計図', 8, '高速描画、漫画、線画、図面',
          '書斎のテレビで人形アニメと線画の漫画が流れる。連鎖の仕掛けが設計図に変わる。',
          '設計図で見える線と隠れた線が分かれ、線がちらつかない'),
    '8': ('天気予報', 8, '撮影素材の追跡、切り抜き、合成',
          'テレビの放送員の後ろと手前に、3Dの嵐が重なる。',
          '3Dの標識が床から滑らない。緑の縁が残らない。放送員の手が嵐の前に出る'),
    '9': ('仕上げと題名', 6, '編集、色、音、書き出し',
          '棚に戻ったガラス玉に題名と名前が重なり、雷の音が遠ざかる。',
          '音と動きが合う。題名が枠内に収まる。最後まで色が飛ばない'),
}
FILES = ('F', '制作ファイル', '小物の取り込み、整理、寸法、保存、スクリプト。画面には出ないが、開き直しても壊れないかで確かめる')
KINDS = {'V': '画面に出る', 'H': '画面に出る（筆や手作業で作る）', 'B': '裏方で使う（設定とファイルで確認）',
         'N': '作品に出番なし', 'T': '目次だけのページ'}


def read_map(pages):
    """Return {page: (kind, chapter, use)} and the problems found."""
    folders = collections.defaultdict(set)
    for page in pages:
        folder, _, name = page.removesuffix('.html').rpartition('/')
        folders[folder].add(name)
    placed, rest, problems = {}, {}, collections.defaultdict(list)
    for number, line in enumerate(MAP.read_text(encoding='utf-8').splitlines(), 1):
        if not line.strip() or line.startswith('#'):
            continue
        fields = [f.strip() for f in line.split('|')]
        if len(fields) != 5 or fields[1] not in 'VHBN' or fields[2] not in {*CHAPTERS, 'F', '-'}:
            problems['bad_line'].append(number)
            continue
        folder, *job, names = fields
        for name in names.split():
            key = (folder, name)
            if name == '*':
                if folder in rest or folder not in folders:
                    problems['bad_line'].append(number)
                rest[folder] = tuple(job)
            elif name not in folders.get(folder, ()):
                problems['unknown_page'].append('/'.join(key))
            elif key in placed:
                problems['duplicate_page'].append('/'.join(key))
            else:
                placed[key] = tuple(job)
    for folder, names in folders.items():
        for name in names:
            if (folder, name) in placed:
                continue
            if name == 'index':
                placed[folder, name] = ('T', '-', '目次')
            elif folder in rest:
                placed[folder, name] = rest[folder]
            else:
                problems['missing_page'].append(f'{folder}/{name}')
    return placed, dict(problems)


def main():
    inventory = json.loads(INVENTORY.read_text(encoding='utf-8'))
    known = {r['id'] for r in inventory['recipes']}
    used = collections.Counter(c for *_, cards in OBJECTS for c in cards.split())
    placed, problems = read_map([p['id'].removeprefix('source:') for p in inventory['pages']])
    workflow_ids = {s['id'] for w in inventory['workflows'].values() for s in w['steps']}
    problems |= dict(missing_card=sorted(known - set(used)), unknown_card=sorted(set(used) - known),
                     duplicate_card=sorted(c for c, n in used.items() if n > 1),
                     workflow_missing=sorted(workflow_ids - set(used)))
    kinds = collections.Counter(job[0] for job in placed.values())
    by_chapter = collections.Counter((job[1], job[0]) for job in placed.values())
    print(json.dumps(dict(cards=len(used), known=len(known), pages=len(placed), all_pages=len(inventory['pages']),
                          kinds={KINDS[k]: kinds[k] for k in KINDS}, seconds=sum(c[1] for c in CHAPTERS.values()),
                          problems=problems), ensure_ascii=False, indent=1))
    if any(problems.values()):
        sys.exit(1)

    total, seconds = len(placed), sum(c[1] for c in CHAPTERS.values())
    note = ['> 採点側だけの資料。カード名や機能名が載っているので、作る側のOpusには知識あり・なしのどちらにも見せない。',
            '> `scripts/knowledge/plan_all_knowledge_scene.py` が生成する。直すときはスクリプトと'
            '`all_knowledge_map.txt` を直す。', '']
    lines = [
        '# 全知識を使う作品の構想: 短編映画「嵐を集める家」', '', *note,
        f'対象の知識は版 `{inventory["corpus_revision"]}`。', '',
        '## どんな作品か', '',
        '古い物の収集家が、嵐を閉じ込めた瓶を棚に置く。猫がいたずらをして机の上の物が次々に倒れ、瓶が割れる。'
        'あふれた嵐は帆船を飲み込み、テレビの天気予報にまで映り込む。収集家は嵐をガラス玉に移し、'
        'その中に島と海の竜がいるのを見つける。', '',
        f'全10章、{seconds}秒。960 × 540、24 fps、{seconds * 24:,}フレーム。静止した1部屋では動き、音、合成、編集の知識を'
        '使えないので、1つの物語の中に性質の違う場面を並べた。', '',
        '| 章 | 秒 | 主に使う分野 | 画面で起きること | 正しくできた状態 |', '|---|---:|---|---|---|']
    lines += [f'| {k}. {t} | {sec} | {field} | {story} | {goal} |'
              for k, (t, sec, field, story, goal) in CHAPTERS.items()]
    lines += [f'| {FILES[1]} | – | ファイル管理 | {FILES[2]} | 取り込んだ物と画像が残り、1つずつ直せる |', '',
              '## 場面同士のつながり', '',
              '- 第1章の書斎が全体の舞台になる。第2、3、7、9章も同じ部屋で撮る。',
              '- 第3章の仕掛けを、第7章では設計図として描き直す。同じ形を別の描き方で比べられる。',
              '- 第4章の嵐を、第8章の天気予報に重ねる。',
              '- 第5章の島と第6章の竜は、第9章の棚に置いたガラス玉の中に残る。',
              '- 第8章の撮影素材は自作する。カメラの動きが分かっている場面を描画し、ゆがみ、ざらつき、緑の背景を加える。'
              '正解が分かるので、追跡のずれを測れる。', '',
              '## 見た目に出ない知識の使い方', '',
              '左右対称の修復や番号を使ったデータの引き継ぎは、完成画像だけでは使ったか分からない。'
              '両方のOpusに同じ「壊れた部品セット」を渡して直してもらう。', '',
              '| 渡す部品 | 直すこと |', '|---|---|',
              '| 左右がずれた椅子の枠 | 正しい側に合わせて対称に戻す |',
              '| 継ぎ目が開いた本棚の板 | 継ぎ目だけつなぎ、意図したすき間は残す |',
              '| 点の順番が入れ替わった小石のデータ | 番号を頼りに正しい色と大きさを戻す |',
              '| 別の形が混ざった爪の変形データ | 必要な修正だけ移し、ほかの形を残す |',
              '| 画像が外部にある小物ファイル | 取り込んで画像ごと保存し、開き直しても残るようにする |',
              '| 関節の重みが崩れた猫の脚 | 曲げてもつぶれないように直す |',
              '| 途中の設定が変わったのに古い計算結果が残る布 | 古い結果を捨てて計算し直す |', '',
              f'## 実践カード{len(used)}枚の置き場所', '',
              f'カードは{len(OBJECTS)}項目に1回ずつ割り当てた。形と素材の知識が中心なので、舞台になる書斎に集まっている。', '']
    for area in dict.fromkeys(o[0] for o in OBJECTS):
        lines += [f'### {area}', '', '| 物 | 正しくできた状態 | カード |', '|---|---|---|']
        lines += [f'| {name} | {goal} | {", ".join(f"`{c}`" for c in cards.split())} |'
                  for a, name, goal, cards in OBJECTS if a == area]
        lines.append('')
    lines += [f'## マニュアル{total:,}ページの扱い', '',
              '全ページの役割は [ページ別の一覧](BLENDER_ALL_KNOWLEDGE_PAGES.md) にある。', '',
              '| 扱い | ページ数 |', '|---|---:|']
    lines += [f'| {KINDS[k]} | {kinds[k]:,} |' for k in KINDS]
    lines += ['', '| 章 | 画面に出る | 筆や手作業 | 裏方 |', '|---|---:|---:|---:|']
    lines += [f'| {t} | {by_chapter[k, "V"]} | {by_chapter[k, "H"]} | {by_chapter[k, "B"]} |'
              for k, t in [*((k, f'{k}. {c[0]}') for k, c in CHAPTERS.items()), FILES[:2]]]
    lines += ['', '「出番なし」は、インストール、別のOS、マニュアルの書き方、キー設定など。作品に入れても意味がないので外した。', '',
              '## まだ決まっていないこと', '',
              '- 役割を決めただけで、どの章もまだ作っていない。ページの役割が実際に画面で読めるかは、作って確かめる。',
              '- 似た機能は同じ物にまとめて割り当てた。例えば計算用のノードは、島の家の間隔や高さでまとめて使う。',
              '- 筆で彫る作業は画面操作が前提になる。Opusがスクリプトや外部操作で同じ形を作れるかは、先に小さく試す。',
              '- 海、煙、毛を8 GBのGPUで描けるかも、章ごとに先に試す。', '',
              '## 比較で守ること', '',
              '- 1本を一気に作らせず、章ごとに知識なしと知識ありで作って比べる。どの分野で差が出るかも分かる。',
              '- 両方に同じモデル、見本、部品セット、時間、描画回数を渡す。違いは知識を使えるかどうかだけにする。',
              '- 指示書には見える結果だけを書く。カード名や「この機能を使え」という指示は書かない。',
              '- この作品は知識に合わせて選んだので、知識ありに有利。勝っても「知識が当てはまる場面で効く」までしか言えない。',
              '- 一般的に効くかを見るには、知識を見ずに決めた別のシーンも1つ必要。', '']
    OUT.write_text('\n'.join(lines), encoding='utf-8')

    names = {k: f'{k}. {c[0]}' for k, c in CHAPTERS.items()} | {'F': FILES[1], '-': '–'}
    groups = collections.defaultdict(list)
    for (folder, name), job in placed.items():
        groups[job[1], folder, job].append(name)
    lines = ['# マニュアル全ページの役割', '', *note,
             f'全{total:,}ページ。作品の説明は [構想](BLENDER_ALL_KNOWLEDGE_SCENE.md) にある。'
             '同じ行のページは、同じ物の中でまとめて使う。', '']
    for k, title in names.items():
        rows = sorted((folder, job, sorted(v)) for (c, folder, job), v in groups.items() if c == k)
        lines += [f'## {title if k != "-" else "作品に出ないページと目次"}', '',
                  '| 場所 | 扱い | 作品での役割 | ページ |', '|---|---|---|---|']
        lines += [f'| `{folder or "(最上位)"}` | {KINDS[job[0]]} | {job[2]} | {", ".join(v)} |'
                  for folder, job, v in rows]
        lines.append('')
    OUT_PAGES.write_text('\n'.join(lines), encoding='utf-8')


if __name__ == '__main__':
    main()
