# マニュアル全ページの役割

> 採点側だけの資料。カード名や機能名が載っているので、作る側のOpusには知識あり・なしのどちらにも見せない。
> `scripts/knowledge/plan_all_knowledge_scene.py` が生成する。直すときはスクリプトと`all_knowledge_map.txt` を直す。

全2,361ページ。作品の説明は [構想](BLENDER_ALL_KNOWLEDGE_SCENE.md) にある。同じ行のページは、同じ物の中でまとめて使う。

## 0. 絵コンテ

| 場所 | 扱い | 作品での役割 | ページ |
|---|---|---|---|
| `grease_pencil` | 画面に出る | 絵コンテの線画の仕組み、複数コマの同時編集 | introduction, multiframe, primitives, structure |
| `grease_pencil/modes` | 裏方で使う（設定とファイルで確認） | 描く、直す、塗るの切り替え | index |
| `grease_pencil/modes/draw` | 画面に出る（筆や手作業で作る） | 絵コンテを紙の面に描く | drawing_planes, editing, introduction, stroke_placement, tools |
| `grease_pencil/modes/draw/brushes` | 画面に出る（筆や手作業で作る） | 鉛筆の線と色付け | draw, tint |
| `grease_pencil/modes/draw/tool_settings` | 画面に出る（筆や手作業で作る） | 筆の太さと色 | brush_settings, brushes, color |
| `grease_pencil/modes/draw/tools` | 画面に出る（筆や手作業で作る） | 枠、円、矢印、塗り、消し、中割り | arc, box, brush, circle, curve, erase, eyedropper, fill, interpolate, line, polyline, trim |
| `video_editing/storyboarding` | 画面に出る | 絵コンテを仮の音と並べて長さを決める | app_template, index |

## 1. 夕方の書斎

| 場所 | 扱い | 作品での役割 | ページ |
|---|---|---|---|
| `animation/drivers` | 画面に出る | 扇風機のつまみで回転速度、机のつまみで電灯の明るさが変わる | drivers_panel, introduction, troubleshooting, usage, workflow_examples |
| `files/import_export` | 画面に出る | 小物と標本の形の受け渡し | obj, ply, stl |
| `modeling/curves` | 画面に出る | 配管、コード、椅子の縁のひも | curve_display, introduction, primitives, selecting, structure |
| `modeling/curves/editing` | 画面に出る | 配管とコードの点と曲がり | control_points, curve, other, segments, transform_panel |
| `modeling/curves/properties` | 画面に出る | 配管の太さ、先細り、電灯のコード | active_spline, geometry, shape |
| `modeling/curves/tools` | 画面に出る（筆や手作業で作る） | コードの手描き調整 | draw, pen, toolbar |
| `modeling/meshes` | 画面に出る | 部屋と家具の形、絵はがき、壊れた面の点検 | import_images_as_planes, introduction, mesh_analysis, primitives, structure |
| `modeling/meshes/editing` | 画面に出る | 家具の形作り | introduction, uv |
| `modeling/meshes/editing/edge` | 画面に出る | 扉のへこみ、椅子の縁、ねじ、支えの線 | bevel, bridge_edge_loops, edge_data, edge_slide, extrude_edges, loopcut_slide, offset_edge_slide, rotate_edge, screw, subdivide, subdivide_edge_ring, unsubdivide |
| `modeling/meshes/editing/face` | 画面に出る | 引き出し、鏡板、ランプのかさ、扇風機の網 | beautify_faces, extrude_faces, extrude_faces_normal, extrude_individual_faces, face_data, fill, grid_fill, inset_faces, intersect_boolean, intersect_knife, poke_faces, shading, solidify_faces, triangles_quads, triangulate_faces, weld_edges_faces, wireframe |
| `modeling/meshes/editing/mesh` | 画面に出る | 棚の切り欠き、椅子の左右対称、部品の分離 | bisect, cleanup, convex_hull, delete, duplicate, extrude, knife_project, knife_topology_tool, merge, mirror, normals, separate, set_attribute, shading, snap_symmetry, sort_elements, split, symmetrize, weights |
| `modeling/meshes/editing/mesh/transform` | 画面に出る | 座面の丸み、曲がった取っ手、石の不ぞろい | basic, bend, flatten, push_pull, randomize, shear, shrink-fatten, skin_resize, space_edge_loops_evenly, to_circle, to_sphere, warp |
| `modeling/meshes/editing/vertex` | 画面に出る | 鞄の金具の追従、額の角、布端のほつれ | bevel_vertices, blend_shape, connect_vertex_pairs, connect_vertex_path, extrude_cursor, extrude_vertices, hooks, laplacian_smooth, make_face_edge, make_vertex_parent, propagate_shapes, rip_vertices, rip_vertices_extend, rip_vertices_fill, slide_vertices, smooth_vertices, vertex_crease, vertex_groups |
| `modeling/meshes/properties` | 裏方で使う（設定とファイルで確認） | 布と模様に使うデータの整理 | custom_data, object_data |
| `modeling/meshes/properties/vertex_groups` | 裏方で使う（設定とファイルで確認） | 布の留め位置と重みの範囲 | assigning_vertex_group, introduction, vertex_groups, vertex_weights |
| `modeling/meshes/selecting` | 裏方で使う（設定とファイルで確認） | 扉の面、縁、同じ形をまとめて選ぶ | all_by_trait, by_attribute, checker_deselect, introduction, linked, loops, mirror, more_less, random, sharp_edges, side_of_active, similar |
| `modeling/meshes/tools` | 画面に出る | 壁の押し出し、丸テーブルの回転体、欠けた面の描き足し | extrude_cursor, extrude_manifold, extrude_region, loop, poly_build, spin, tool_settings, toolbar |
| `modeling/modifiers` | 画面に出る | 家具を後から直せる順番で組み立てる | common_options, geometry_nodes, introduction |
| `modeling/modifiers/deform` | 画面に出る | 暖炉の石の凹凸 | displace |
| `modeling/modifiers/generate` | 画面に出る | 椅子の対称、壁の厚み、瓶の回転体、鋲の列、網の枠 | array, array_legacy, bevel, booleans, curve_to_tube, edge_split, mirror, scatter_on_surface, screw, skin, solidify, subdivision_surface, triangulate, weld, wireframe |
| `modeling/modifiers/modify` | 画面に出る | 絵はがきと壁紙の貼り込み、近くほど濃いほこり | data_transfer, uv_project, uv_warp, weight_edit, weight_mix, weight_proximity |
| `modeling/modifiers/normals` | 画面に出る | 扉の縁と平らな面の見え方 | normal_edit, smooth_by_angle, weighted_normal |
| `modeling/texts` | 画面に出る | 本の題名、標本の札、瓶のラベル | editing, introduction, properties, selecting |
| `physics/cloth` | 画面に出る | カーテン、毛布、食卓の布 | examples, introduction |
| `physics/cloth/settings` | 画面に出る | 布の重さ、曲がりにくさ、留め方、空気で膨らむ座面 | cache, collisions, field_weights, index, physical_properties, property_weights, shape |
| `physics/particles/hair` | 画面に出る | 敷物のふさと猫の首輪の毛 | children, display, dynamics, emission, introduction, render, shape |
| `render` | 画面に出る | 全景と寄りのカメラ | cameras |
| `render/color_management` | 画面に出る | 夕日からランプまで明暗が残る表示 | color_spaces, displays_views |
| `render/cycles` | 画面に出る | 書斎の光、素材、外の空 | index, light_settings, material_settings, world_settings |
| `render/cycles/object_settings` | 画面に出る | ガラスの影と、映り込みにだけ出る物 | object_data |
| `render/cycles/render_settings` | 画面に出る | 扇風機の羽根のぶれ、石の細かい凹凸 | motion_blur, subdivision |
| `render/lights` | 画面に出る | 夕日、ランプ、暖炉、特定の標本だけを照らす光 | light_linking, light_object, world |
| `render/materials` | 裏方で使う（設定とファイルで確認） | 素材の見本表示 | preview |
| `render/materials` | 画面に出る | 家具の素材の割り当てと使い回し | assignment, introduction, settings |
| `render/materials/components` | 画面に出る | 表面、中身の色、凹凸の組み合わせ | displacement, surface, volume |
| `render/shader_nodes` | 裏方で使う（設定とファイルで確認） | 素材の使い回し部品 | groups, introduction |
| `render/shader_nodes/color` | 画面に出る | 本の色違い、炎の色、壁紙の色あせ | blackbody, bright_contrast, color_ramp, combine_color, gamma, hue_saturation, invert_color, light_falloff, mix, rgb_curves, rgb_to_bw, separate_color |
| `render/shader_nodes/displacement` | 画面に出る | 革の型押しと石の凹凸 | bump, displacement, normal_map |
| `render/shader_nodes/input` | 画面に出る | 溝の汚れ、塗装の欠け、ガラスの反射、本ごとの色 | ao, attribute, bevel, fresnel, geometry, layer_weight, light_path, object_info, raycast, tangent, texture_coordinate, uv_map |
| `render/shader_nodes/input/constant` | 裏方で使う（設定とファイルで確認） | 素材の調整値 | boolean, color, integer, menu, value, vector |
| `render/shader_nodes/output` | 画面に出る | 素材、光、空への接続と、合成用の層 | aov, light, material, world |
| `render/shader_nodes/shader` | 画面に出る | 木、布、革、金属、ガラス、電球、カーテン、もや | add, background, diffuse, emission, glass, glossy, metallic, mix, principled, refraction, sheen, translucent, transparent, volume_absorption, volume_coefficients |
| `render/shader_nodes/textures` | 画面に出る | れんが、タイル、木目、壁紙、空、ランプの配光 | brick, checker, environment, gabor, gradient, ies, image, magic, noise, sky, voronoi, wave, white_noise |
| `render/shader_nodes/utilities` | 裏方で使う（設定とファイルで確認） | 素材の切り替え、繰り返し、差し替え、スクリプト | closure, evaluate_closure, implicit_conversion, menu_switch, repeat, script |
| `render/shader_nodes/utilities/bundle` | 裏方で使う（設定とファイルで確認） | 素材の設定をまとめて渡す | combine_bundle, join_bundle, separate_bundle |
| `render/shader_nodes/utilities/math` | 画面に出る | 汚れとつやの範囲 | clamp, float_curve, map_range, math, mix |
| `render/shader_nodes/utilities/vector` | 画面に出る | 木目と壁紙の向き、丸い敷物の柄 | combine_cylindrical, combine_spherical, combine_xyz, curves, mapping, mix_vector, normal, radial_tiling, separate_cylindrical, separate_spherical, separate_xyz, transform, vector_math, vector_rotate |
| `scene_layout/object/properties/instancing` | 画面に出る | 窓の外の建物と、鏡板の飾りを面や点に並べる | collection, faces, index, verts |

## 2. 収集家と猫

| 場所 | 扱い | 作品での役割 | ページ |
|---|---|---|---|
| `addons/rigify` | 画面に出る | 収集家と猫の骨組みを作り、体に合わせて操作用の骨を生成する | basics, bone_positioning, feature_sets, introduction, metarigs, rig_features |
| `addons/rigify/rig_types` | 画面に出る | 収集家の手足、背骨と猫のしっぽ、指 | basic, limbs, spines |
| `addons/rigify/rig_types` | 画面に出る | 収集家の表情とまばたき、頬の皮膚 | face, faces, skin |
| `animation` | 画面に出る | 収集家と猫の歩き、驚き、拾う動作。中間姿勢と軌跡を整える | actions, animation_editors, in_betweens, introduction, motion_paths |
| `animation/armatures` | 画面に出る | 収集家と猫の骨 | introduction, structure |
| `animation/armatures/bones` | 画面に出る | 骨の追加、分類、選択、つながり | add_bones, bone_collections, introduction, selecting, structure |
| `animation/armatures/bones/editing` | 画面に出る | 猫の骨を伸ばす、分ける、左右対称にする、名前をそろえる | bone_roll, delete, duplicate, duplicate_rename, extrude, fill_between_joints, introduction, naming, parenting, properties, separate_bones, split, subdivide, switch_direction, symmetrize, transform |
| `animation/armatures/bones/properties` | 画面に出る | 猫のしっぽのしなり、動かす範囲、操作用の値と表示 | bendy_bones, custom_properties, deform, display, inverse_kinematics, relations, transform |
| `animation/armatures/bones/tools` | 裏方で使う（設定とファイルで確認） | 骨の太さやひねりを整える道具 | tool_settings, toolbar |
| `animation/armatures/posing` | 画面に出る | 収集家の姿勢づけ | introduction, selecting, tool_settings |
| `animation/armatures/posing/bone_constraints` | 画面に出る | 手を瓶に固定し、目を猫へ向ける | introduction |
| `animation/armatures/posing/bone_constraints/inverse_kinematics` | 画面に出る | 足を床に固定した歩き | introduction |
| `animation/armatures/posing/editing` | 画面に出る | 姿勢の保存、左右反転の貼り付け、次の動きへの引き継ぎ | apply, clear, copy_paste, flip_quats, introduction, inverse_kinematics, pose_library, propagate, show_hide |
| `animation/armatures/properties` | 裏方で使う（設定とファイルで確認） | 骨のまとまりと表示、選択セット | bone_collections, display, introduction, selection_sets |
| `animation/armatures/skinning` | 画面に出る | 骨に合わせて体と毛皮が曲がる | introduction, parenting |
| `animation/constraints/relationship` | 画面に出る | 猫が椅子に乗る、瓶を手から棚へ渡す、足が床を抜けない | action, armature, child_of, floor |
| `animation/constraints/tracking` | 画面に出る | 収集家と猫の視線と首 | damped_track, ik_solver, locked_track, track_to |
| `animation/keyframes` | 画面に出る | 演技のキーと登録セット | editing, introduction, keying_sets |
| `animation/shape_keys` | 画面に出る | 収集家の口の形と表情 | introduction, shape_keys_panel, workflow |
| `editors/dope_sheet` | 画面に出る | 演技のタイミング | editing, introduction, navigating, sidebar |
| `editors/dope_sheet/display` | 裏方で使う（設定とファイルで確認） | 固定した姿勢の表示 | overlays |
| `editors/dope_sheet/modes` | 画面に出る | 口の形のタイミング | action, shape_key |
| `editors/nla` | 画面に出る | 歩き、呼吸、驚きを重ねてつなぐ | introduction, sidebar, strips, tracks |
| `editors/nla/editing` | 画面に出る | 動きの切り替わりをなめらかにする | strip, track |
| `files/import_export` | 画面に出る | 収集家の動きと体の受け渡し | bvh, fbx, fbx_legacy |
| `files/linked_libraries` | 画面に出る | 別ファイルの収集家を読み込み、章ごとに動きだけ変える | library_overrides, link_append |
| `modeling/curves_new` | 画面に出る | 猫の毛と収集家の髪の元の線 | curve_display, primitives, properties, selecting, structure |
| `modeling/curves_new/editing` | 画面に出る | 髪の分け目と長さ | control_points, curves, segments |
| `modeling/curves_new/tools` | 画面に出る（筆や手作業で作る） | 前髪を手で描き足す | draw, pen, toolbar |
| `modeling/geometry_nodes/hair/deformation` | 画面に出る | 猫の毛の縮れ、寝ぐせ、椅子に触れた毛のつぶれ | blend_hair_curves, displace_hair_curves, frizz_hair_curves, hair_curves_noise, roll_hair_curves, rotate_hair_curves, shrinkwrap_hair_curves, smooth_hair_curves, straighten_hair_curves, trim_hair_curves |
| `modeling/geometry_nodes/hair/generation` | 画面に出る | 猫の全身に毛を増やす | duplicate_hair_curves, generate_hair_curves, interpolate_hair_curves |
| `modeling/geometry_nodes/hair/guides` | 画面に出る | 猫の毛束、収集家の三つ編みのひげと巻き毛 | braid_hair_curves, clump_hair_curves, create_guide_index_map, curl_hair_curves |
| `modeling/geometry_nodes/hair/read` | 画面に出る | 毛先だけ白くする | curve_info, curve_root, curve_segment, curve_tip, hair_attachment_info |
| `modeling/geometry_nodes/hair/utility` | 画面に出る | 動いても毛が肌から離れない | attach_hair_curves_to_surface, redistribute_curve_points, restore_curve_segment_length |
| `modeling/geometry_nodes/hair/write` | 画面に出る | 毛の先細り | set_hair_curve_profile |
| `modeling/modifiers/deform` | 画面に出る | 収集家の体、太った猫の腹、服のしわ | armature, corrective_smooth, laplacian_deform, mesh_deform, shrinkwrap, surface_deform |
| `physics/particles` | 画面に出る（筆や手作業で作る） | 猫の古い首輪の毛を手でとかす | mode |
| `render/cycles/render_settings` | 画面に出る | 猫の毛の見え方 | hair |
| `render/shader_nodes/input` | 画面に出る | 毛先の色 | hair_info |
| `render/shader_nodes/shader` | 画面に出る | 猫の毛、収集家の髪と肌 | hair, hair_principled, sss |
| `sculpt_paint/curves_sculpting` | 画面に出る（筆や手作業で作る） | 収集家の髪をとかす | introduction, tools_settings |
| `sculpt_paint/curves_sculpting/brushes` | 画面に出る（筆や手作業で作る） | 髪を足す、切る、ふくらませる、つまむ | add_curves, comb_curves, delete_curves, density_curves, grow_shrink_curves, pinch_curves, puff_curves, selection_paint, slide_curves, smooth_curves, snake_hook_curves |
| `sculpt_paint/weight_paint` | 画面に出る（筆や手作業で作る） | 猫の関節の曲がる範囲 | brushes, editing, introduction, tools, usage |
| `sculpt_paint/weight_paint/tool_settings` | 画面に出る（筆や手作業で作る） | 関節の塗りの左右対称と合計の調整 | brush_settings, index, options, symmetry |

## 3. 机の上の連鎖

| 場所 | 扱い | 作品での役割 | ページ |
|---|---|---|---|
| `advanced/appendices` | 画面に出る | 転がる玉の回転がひっくり返らないように回転の方式を選ぶ | rotations |
| `animation` | 画面に出る | 潰れて伸びるゴム玉 | lattice |
| `animation/constraints` | 画面に出る | 仕掛けの部品同士を数式なしで連動させる | introduction |
| `animation/constraints/interface` | 裏方で使う（設定とファイルで確認） | 連動の順番、強さ、座標の基準 | common, header, stack |
| `animation/constraints/relationship` | 画面に出る | 玉の通り道、壁に沿う紙、振り子の支点 | follow_path, pivot, shrinkwrap |
| `animation/constraints/tracking` | 画面に出る | 滑車のひもと伸びるばね、レール | clamp_to, spline_ik, stretch_to |
| `animation/constraints/transform` | 画面に出る | ゴム玉が潰れても体積を保つ。箱の伸縮 | copy_scale, copy_transforms, limit_scale, maintain_volume |
| `animation/constraints/transform` | 画面に出る | 歯車、はかり、ダイヤルの連動と動く範囲 | copy_location, copy_rotation, limit_distance, limit_location, limit_rotation, transformation |
| `editors/3dview/animation` | 画面に出る | 玉の動きを別の物へ写す | copy_global_transform |
| `editors/graph_editor` | 画面に出る | 仕掛けの速さの変化 | introduction |
| `editors/graph_editor/channels` | 裏方で使う（設定とファイルで確認） | 動きの項目の整理 | editing, introduction |
| `editors/graph_editor/fcurves` | 画面に出る | 弾みの減り方、繰り返し、電灯のちらつき | editing, introduction, modifiers, properties |
| `modeling` | 画面に出る | 仕掛けの基準になる見えない印 | empties |
| `modeling/curves/properties` | 画面に出る | 玉が転がる線路 | path_animation |
| `modeling/metas` | 画面に出る | ろうそくの垂れたろうと、床で合わさるインクのしずく | editing, introduction, primitives, properties, structure |
| `modeling/modifiers/deform` | 画面に出る | ゴム玉、丸まる紙、たわむ板、旗、つぶれる箱 | cast, curve, hooks, laplacian_smooth, lattice, simple_deform, smooth, warp, wave |
| `modeling/modifiers/generate` | 画面に出る | 仕掛けの最後に組み上がる箱の塔 | build, mask |
| `modeling/modifiers/physics` | 画面に出る | 割れる瓶、布、軟らかい玉、粒子が置く破片 | cloth, collision, dynamic_paint, explode, particle_instance, particle_system, soft_body |
| `physics` | 画面に出る | 仕掛け全体の計算順、衝突、結果の保存 | baking, collision, introduction, simulation_nodes |
| `physics/dynamic_paint` | 画面に出る | 猫の足跡、ぬれ跡、水面の輪 | brush, canvas, introduction |
| `physics/fluid` | 画面に出る | 倒れたインク瓶と、ろうそくの煙 | introduction, material |
| `physics/fluid/type` | 画面に出る | インクの出口と、流れを止める皿 | effector, flow |
| `physics/fluid/type/domain` | 画面に出る | インクと煙の計算範囲と保存 | cache, collections, field_weights, guides, settings |
| `physics/fluid/type/domain/gas` | 画面に出る | ろうそくの煙の細かい渦 | adaptive_domain, noise, viewport_display |
| `physics/fluid/type/domain/liquid` | 画面に出る | インクのねばり、表面、しぶき | diffusion, mesh, particles |
| `physics/forces` | 画面に出る | 瓶の中だけ重力を変える | gravity |
| `physics/forces/force_fields` | 画面に出る | 仕掛けに働く見えない力 | introduction |
| `physics/forces/force_fields/types` | 画面に出る | 扇風機の風、磁石、ばねの力、弾き飛ばす力、水の抵抗 | charge, drag, force, harmonic, lennard_jones, magnetic, wind |
| `physics/particles` | 画面に出る | 割れた瓶の粉と、舞い上がるほこり | introduction, particle_system_panel |
| `physics/rigid_body` | 画面に出る | 本のドミノ倒しと玉の落下 | introduction, tips, world |
| `physics/rigid_body/constraints` | 画面に出る | 仕掛けのつなぎ目 | introduction |
| `physics/rigid_body/constraints/types` | 画面に出る | ちょうつがい、滑り台、振り子、ばね、回る軸、壊れる留め具 | fixed, generic, generic_spring, hinge, motor, piston, point, slider |
| `physics/rigid_body/properties` | 画面に出る | 玉と本の重さ、摩擦、弾み | collisions, dynamics, settings |
| `physics/soft_body` | 画面に出る | ゴム玉と揺れる吊り輪 | collision, examples, introduction |
| `physics/soft_body/forces` | 画面に出る | ゴム玉の張りと空気抵抗 | exterior, interior |
| `physics/soft_body/settings` | 画面に出る | ゴム玉の硬さと自分同士の衝突 | cache, edges, goal, object, self_collision, simulation, solver |
| `render/output/audio` | 画面に出る | 転がる玉から聞こえ、通り過ぎると変わる音 | introduction, speaker |

## 4. 瓶から出た嵐

| 場所 | 扱い | 作品での役割 | ページ |
|---|---|---|---|
| `animation/constraints/transform` | 画面に出る | 外部に保存した船の動きを読む | transform_cache |
| `editors/texture_node` | 画面に出る | 船の古い紙の海図に旧式の模様を使う | introduction |
| `editors/texture_node/types` | 裏方で使う（設定とファイルで確認） | 海図の模様をまとめる | groups |
| `editors/texture_node/types/color` | 画面に出る | 海図の紙の色むら | combine_color, hue_saturation, invert_color, mix_rgb, rgb_curves, separate_color |
| `editors/texture_node/types/converter` | 画面に出る | 海図の等深線 | color_ramp, distance, math, rgb_to_bw, value_to_normal |
| `editors/texture_node/types/distort` | 画面に出る | 海図の折れとゆがみ | at, rotate, scale, translate |
| `editors/texture_node/types/input` | 画面に出る | 海図の模様の位置と時間変化 | coordinates, image, texture, time |
| `editors/texture_node/types/output` | 画面に出る | 筆と粒子へ渡す模様 | output, viewer |
| `editors/texture_node/types/patterns` | 画面に出る | 海図の枠の市松と石積み | bricks, checker |
| `editors/texture_node/types/textures` | 画面に出る | 海図の海、雲、木枠、大理石の模様 | blend, clouds, distorted_noise, magic, marble, musgrave, noise, stucci, voronoi, wood |
| `files/import_export` | 画面に出る | 船の動きを保存して読み戻す | alembic, usd |
| `modeling/modifiers/deform` | 画面に出る | 嵐の雲のちぎれ | volume_displace |
| `modeling/modifiers/generate` | 画面に出る | 雲を形から作り、氷の塊へ戻す | mesh_to_volume, volume_to_mesh |
| `modeling/modifiers/modify` | 画面に出る | 保存した帆と船の動きを読む | mesh_cache, mesh_sequence_cache |
| `modeling/modifiers/physics` | 画面に出る | 嵐の海とこぼれる水 | fluid, ocean |
| `modeling/point_cloud` | 画面に出る | 波しぶきと雨粒の点の群れ | editing, properties, selecting, tools |
| `modeling/surfaces` | 画面に出る | 船体のなめらかな曲面 | introduction, primitives, selecting, structure |
| `modeling/surfaces/editing` | 画面に出る | 船首の反り | control_points, segments, surface |
| `modeling/surfaces/properties` | 画面に出る | 船体の重みと細かさ | active_spline, shape, transform_panel |
| `modeling/volumes` | 画面に出る | 読み込んだ嵐の雲 | introduction, properties |
| `physics/forces/force_fields/types` | 画面に出る | 竜巻、乱れた雲、鳥の群れの反応、流れる泡 | boid, curve_guide, fluid_flow, texture, turbulence, vortex |
| `physics/particles` | 画面に出る | 雨の濃い所と薄い所を模様で決める | texture_influence |
| `physics/particles/emitter` | 画面に出る | 雨、しぶき、泡の出方と見え方 | cache, children, display, emission, force_field, render, rotation, velocity, vertex_groups |
| `physics/particles/emitter/physics` | 画面に出る | カモメの群れ、魚の群れ、雨、しずく、集まって船になる光の粒 | boids, fluid, introduction, keyed, newtonian |
| `render/cycles/render_settings` | 画面に出る | 嵐の雲の濃さと段差 | volumes |
| `render/materials/legacy_textures` | 画面に出る | 海図と、粒子や変形に使う旧式の模様 | colors, introduction |
| `render/materials/legacy_textures/types` | 画面に出る | 海図の紙、波のむら、雨の濃淡 | blend, clouds, distorted_noise, image_movie, magic, marble, musgrave, noise, stucci, voronoi, wood |
| `render/shader_nodes/input` | 画面に出る | 雨粒の寿命、しぶきの大きさ、雲の濃さ、遠くのかすみ | camera_data, particle_info, point_info, scene_time, volume_info |
| `render/shader_nodes/shader` | 画面に出る | 嵐の雲と稲光 | volume_principled, volume_scatter |

## 5. ガラス玉の中の島

| 場所 | 扱い | 作品での役割 | ページ |
|---|---|---|---|
| `addons` | 画面に出る | 浮島の360度版をVRで見回す確認 | vr_scene_inspection |
| `animation/constraints/relationship` | 画面に出る | 島のノードが作った位置に旗を付ける | geometry_attribute |
| `compositing/types/utilities` | 画面に出る | 浮島の立体視版で左右の像を分ける | switch_stereo_view |
| `interface/controls/nodes/types/utilities/bundles` | 裏方で使う（設定とファイルで確認） | 島の地形、道、家の情報を1本にまとめて渡す | combine_bundle, get_bundle_item, get_nested_bundle_paths, index, join_bundle, separate_bundle, store_bundle_item, typed_bundle |
| `interface/controls/nodes/types/utilities/closure` | 裏方で使う（設定とファイルで確認） | 家の作り方を差し替え部品として渡す | closure, evaluate_closure |
| `modeling/geometry_nodes` | 画面に出る | 浮島の町を数値だけで作り替えられる仕組み | attributes_reference, baking, fields, gizmos, group, inspection, instances, introduction, performance, tools |
| `modeling/geometry_nodes/attribute` | 画面に出る | 標高、湿り気、家の番号を地形に持たせて後で使う | attribute_statistic, blur_attribute, capture_attribute, domain_size, get_attribute_names, remove_named_attribute, rename_attribute, store_named_attribute, transfer_attributes |
| `modeling/geometry_nodes/color` | 画面に出る | 標高で草、岩、雪の色が変わる。窓明かりの色温度 | blackbody, color_ramp, combine_color, gamma, mix_rgb, rgb_curves, separate_color |
| `modeling/geometry_nodes/curve/operations` | 画面に出る | 坂道、手すり、塀、塗りつぶした看板 | curve_to_mesh, curve_to_points, curves_to_grease_pencil, deform_curves_on_surface, fill_curve, fillet_curve, interpolate_curves, resample_curve, reverse_curve, subdivide_curve, trim_curve |
| `modeling/geometry_nodes/curve/primitives` | 画面に出る | 橋の弓形、灯台のらせん階段、星の旗、石畳の枠 | arc, bezier_segment, curve_circle, curve_line, curve_spiral, quadratic_bezier, quadrilateral, star |
| `modeling/geometry_nodes/curve/read` | 画面に出る | 坂道の長さと向きを読んで街灯を置く | curve_handle_positions, curve_length, curve_tangent, curve_tilt, endpoint_selection, handle_type_selection, is_spline_cyclic, nurbs_order, nurbs_weight, spline_length, spline_parameter, spline_resolution |
| `modeling/geometry_nodes/curve/sample` | 画面に出る | 路面電車が線路に沿って走る | sample_curve |
| `modeling/geometry_nodes/curve/topology` | 画面に出る | つたの前後の節の太さを続ける | curve_of_point, offset_point_in_curve, points_of_curve |
| `modeling/geometry_nodes/curve/write` | 画面に出る | 道の太さと傾き、滑らかさ | set_curve_normal, set_curve_radius, set_curve_tilt, set_handle_positions, set_handle_type, set_nurbs_order, set_nurbs_weight, set_spline_cyclic, set_spline_resolution, set_spline_type |
| `modeling/geometry_nodes/generate` | 画面に出る | 桟橋の杭の並び、手すり、草の散らし | array, curve_to_tube, scatter_on_surface |
| `modeling/geometry_nodes/geometry` | 画面に出る | 家の部品をまとめて1軒にする | geometry_input, geometry_to_instance, join_geometry |
| `modeling/geometry_nodes/geometry/material` | 画面に出る | 屋根だけ色を替える | material_index, material_selection, replace_material, set_material, set_material_index |
| `modeling/geometry_nodes/geometry/operations` | 画面に出る | 土台の切り分け、家の複製、地形の起伏、計算結果の保存 | bake, bounding_box, convex_hull, delete_geometry, displace_geometry, duplicate_elements, get_geometry_components, merge_by_distance, merge_points, separate_components, separate_geometry, smooth_geometry, sort_elements, split_to_instances, transform_geometry |
| `modeling/geometry_nodes/geometry/read` | 画面に出る | 斜面の向きと番号で置き場所を決める | active_element, get_geometry_bundle, id, input_index, named_attribute, normal, position, radius, selection |
| `modeling/geometry_nodes/geometry/sample` | 画面に出る | 家が地面に接し、つたが近い壁を探す | geometry_principal_components, geometry_proximity, index_of_nearest, raycast, sample_index, sample_nearest |
| `modeling/geometry_nodes/geometry/selection` | 画面に出る | 崖、頂上、港だけを選ぶ | box_selection, normal_selection, sphere_selection |
| `modeling/geometry_nodes/geometry/write` | 画面に出る | 散らした物の番号と位置を決める | set_geometry_bundle, set_geometry_name, set_id, set_position, set_selection |
| `modeling/geometry_nodes/grease_pencil` | 画面に出る | 島の古地図が線から地形に変わる | index |
| `modeling/geometry_nodes/grease_pencil/operations` | 画面に出る | 古地図の線を道に変える | grease_pencil_to_curves, merge_layers |
| `modeling/geometry_nodes/grease_pencil/read` | 画面に出る | 道の線だけを選ぶ | named_layer_selection |
| `modeling/geometry_nodes/grease_pencil/write` | 画面に出る | 古地図の線の色とにじみ | set_grease_pencil_color, set_grease_pencil_depth, set_grease_pencil_softness |
| `modeling/geometry_nodes/input/constant` | 裏方で使う（設定とファイルで確認） | 島の調整項目 | boolean, collection, color, font, image, integer, material, menu, object, rotation, string, value, vector |
| `modeling/geometry_nodes/input/gizmo` | 裏方で使う（設定とファイルで確認） | 島の高さ、灯台の角度、町の位置のつまみ | dial_gizmo, linear_gizmo, transform_gizmo |
| `modeling/geometry_nodes/input/import` | 画面に出る | 店の名前、人口、地形、雲を外部の資料から読む | csv, obj, ply, stl, txt, vdb |
| `modeling/geometry_nodes/input/scene` | 裏方で使う（設定とファイルで確認） | 編集中のカーソルと表示の位置 | 3d_cursor, is_viewport, mouse_position, viewport_transform |
| `modeling/geometry_nodes/input/scene` | 画面に出る | カメラから遠い家を簡略にする。旗と灯台の時間変化 | active_camera, bone_info, camera_info, collection_children, collection_info, image_info, object_info, scene_time, self_object |
| `modeling/geometry_nodes/instances` | 画面に出る | 同じ窓、石、木を向きと大きさを変えて並べる | instance_bounds, instance_on_elements, instance_on_points, instance_reference, instance_rotation, instance_scale, instance_transform, instances_to_points, randomize_transforms, realize_instances, rotate_instances, scale_instances, set_instance_transform, translate_instances |
| `modeling/geometry_nodes/mesh/operations` | 画面に出る | 家の壁に窓を開け、屋根を押し出し、道を地形から取り出す | dual_mesh, edge_paths_to_curves, edge_paths_to_selection, extrude_mesh, flip_faces, mesh_bevel, mesh_boolean, mesh_to_curve, mesh_to_density_grid, mesh_to_points, mesh_to_sdf_grid, mesh_to_volume, scale_elements, split_edges, subdivide_mesh, subdivision_surface, triangulate |
| `modeling/geometry_nodes/mesh/primitives` | 画面に出る | 家、塔、樽の元の形 | cone, cube, cylinder, grid, icosphere, mesh_circle, mesh_line, uv_sphere |
| `modeling/geometry_nodes/mesh/read` | 画面に出る | 平らな面を広場に、最短の道を坂道にする。崖の縁を見つける | cluster_by_connected, edge_angle, edge_length, edge_neighbors, edge_vertices, edges_to_face_groups, face_area, face_corner_angle, face_group_boundaries, face_is_planar, face_neighbors, face_set, is_edge_boundary, is_edge_loose, is_edge_manifold, is_edge_smooth, is_face_smooth, is_uv_split, mesh_island, shortest_edge_paths, vertex_neighbors |
| `modeling/geometry_nodes/mesh/sample` | 画面に出る | 看板と窓明かりを壁に貼る | sample_nearest_surface, sample_uv_surface |
| `modeling/geometry_nodes/mesh/topology` | 画面に出る | 壁の角ごとに柱を立てる | corners_of_edge, corners_of_face, corners_of_vertex, edges_of_corner, edges_of_vertex, face_of_corner, offset_corner_in_face, vertex_of_corner |
| `modeling/geometry_nodes/mesh/uv` | 画面に出る | 自動で作った家にも壁の模様を貼る | pack_uv_islands, uv_tangent, uv_unwrap |
| `modeling/geometry_nodes/mesh/write` | 画面に出る | 丸屋根は丸く、壁は平らに見せる | set_face_set, set_mesh_normal, set_shade_smooth |
| `modeling/geometry_nodes/normals` | 画面に出る | 家の角を角のまま見せる | smooth_by_angle |
| `modeling/geometry_nodes/output` | 裏方で使う（設定とファイルで確認） | 途中の値の確認と、条件不足の警告 | enable_output, viewer, warning |
| `modeling/geometry_nodes/point` | 画面に出る | 木、草、雲の粒を重ならずに置く | distribute_points_in_grid, distribute_points_in_volume, distribute_points_on_faces, points, points_to_curves, points_to_sdf_grid, points_to_vertices, points_to_volume, set_point_radius |
| `modeling/geometry_nodes/simulation` | 画面に出る | 旗と洗濯物が風になびき、つたが伸びる | cloth_dynamics, collider, custom_effector, custom_force, hair_dynamics, set_effector, simulation_zone, xpbd_solver |
| `modeling/geometry_nodes/texture` | 画面に出る | 地形の起伏、石畳、畑、岩の割れ目 | brick, checker, gabor, gradient, image, magic, musgrave, noise, voronoi, wave, white_noise |
| `modeling/geometry_nodes/utilities` | 画面に出る | 家ごとに階数と窓の数を変え、階段を段数だけ繰り返す | for_each_geometry_zone, implicit_conversion, index_switch, menu_switch, random_rotation, random_value, repeat_zone, switch |
| `modeling/geometry_nodes/utilities/bundle` | 裏方で使う（設定とファイルで確認） | 家1軒の設定をひとまとめに渡す | combine_bundle, get_bundle_item, get_nested_bundle_paths, join_bundle, separate_bundle, store_bundle_item, typed_bundle |
| `modeling/geometry_nodes/utilities/closure` | 裏方で使う（設定とファイルで確認） | 店と民家の作り方を差し替える | closure, evaluate_closure |
| `modeling/geometry_nodes/utilities/deprecated` | 裏方で使う（設定とファイルで確認） | 旧式の回転を今の方式に直す | align_euler_to_vector, rotate_euler |
| `modeling/geometry_nodes/utilities/field` | 画面に出る | 積み木の高さの合計、町のまとまり、地形の平均 | accumulate_field, cluster_by_distance, evaluate_at_index, evaluate_on_domain, field_average, field_min_max, field_variance, principal_components |
| `modeling/geometry_nodes/utilities/list` | 画面に出る | 店の名前の一覧を並べ替えて看板に割り当てる | closure_to_list, field_to_list, filter_list, get_list_item, list_length, sort_list |
| `modeling/geometry_nodes/utilities/math` | 画面に出る | 標高の段々、家の間隔、ランダムの固定 | bit_math, boolean_math, clamp, compare, float_curve, float_to_integer, hash_value, integer_math, map_range, math, mix |
| `modeling/geometry_nodes/utilities/matrix` | 画面に出る | 斜面ごとの傾きに家を合わせる | combine_matrix, combine_transform, invert_matrix, matrix_determinant, matrix_svd, multiply_matrices, project_point, separate_matrix, separate_transform, transform_direction, transform_point, transpose_matrix |
| `modeling/geometry_nodes/utilities/rotation` | 画面に出る | 家を道へ向け、風車を回す | align_rotation_to_vector, axes_to_rotation, axis_angle_to_rotation, euler_to_rotation, invert_rotation, mix_rotation, quaternion_to_rotation, rotate_rotation, rotate_vector, rotation_to_euler, rotation_to_quaternion |
| `modeling/geometry_nodes/utilities/sound` | 画面に出る | 雷の音に合わせて窓明かりが瞬く | sample_sound_frequencies |
| `modeling/geometry_nodes/utilities/text` | 画面に出る | 看板の文字を作り、英字の大小と空白をそろえる | find_in_string, format_string, join_strings, match_string, replace_string, reverse_string, set_string_case, slice_string, special_characters, split_string, string_length, string_to_curves, string_to_value, tag_filter, trim_string, value_to_string |
| `modeling/geometry_nodes/utilities/vector` | 画面に出る | 円形の港、波、遠近に合わせた細かさ | 3d_to_screen_space, combine_cylindrical, combine_spherical, combine_xyz, mix_vector, project_with_depth, radial_tiling, screen_space_to_3d, separate_cylindrical, separate_spherical, separate_xyz, transform_and_project, vector_curves, vector_math, vector_rotate |
| `modeling/geometry_nodes/volume/operations` | 画面に出る | 島の底の岩を溶けたように丸め、洞窟をくり抜く | clip_grid, field_to_grid, grid_dilate_erode, grid_mean, grid_median, grid_to_mesh, grid_to_points, prune_grid, sdf_grid_boolean, sdf_grid_fillet, sdf_grid_laplacian, sdf_grid_mean, sdf_grid_mean_curvature, sdf_grid_median, sdf_grid_offset, volume_to_mesh, voxelize_grid |
| `modeling/geometry_nodes/volume/primitives` | 画面に出る | 島を包む雲の元 | cube_grid_topology, volume_cube |
| `modeling/geometry_nodes/volume/read` | 画面に出る | 読み込んだ雲の濃さ | get_named_grid, grid_info, voxel_index |
| `modeling/geometry_nodes/volume/sample` | 画面に出る | 雲を渦の向きに流す | advect_grid, grid_curl, grid_divergence, grid_gradient, grid_laplacian, sample_grid, sample_grid_index |
| `modeling/geometry_nodes/volume/write` | 画面に出る | 雲の濃さを保存して素材へ渡す | set_grid_background, set_grid_transform, store_named_grid |
| `render/cycles/object_settings` | 画面に出る | 浮島を360度で写す特殊カメラ | cameras |
| `render/cycles/osl` | 画面に出る | ガラス玉のゆがみを持つ自作カメラ | camera |
| `render/cycles/osl` | 画面に出る | ガラス玉の虹色をスクリプトで作る | index |
| `render/output/properties/stereoscopy` | 画面に出る | 浮島の立体視版 | introduction, usage |
| `render/shader_nodes/color` | 画面に出る | ガラス玉の虹 | wavelength |
| `render/shader_nodes/shader` | 画面に出る | 書斎からガラス玉の中の世界へ抜ける窓 | ray_portal |

## 6. 海の竜

| 場所 | 扱い | 作品での役割 | ページ |
|---|---|---|---|
| `animation/armatures/posing/bone_constraints/inverse_kinematics` | 画面に出る | 竜の長い首と触手を曲線に沿わせる | spline_ik |
| `editors/image` | 裏方で使う（設定とファイルで確認） | 焼き付けた画像と塗りの確認 | editing, image_settings, introduction, navigating, overlays, sidebar |
| `editors/uv` | 裏方で使う（設定とファイルで確認） | 貼り込みの重なりと伸びの確認 | introduction, navigating, overlays, selecting, sidebar |
| `editors/uv/controls` | 裏方で使う（設定とファイルで確認） | 貼り込みの角をそろえる | snapping |
| `modeling/meshes` | 画面に出る | 彫った竜を動かせる少ない面で張り直す | retopology |
| `modeling/meshes/uv` | 画面に出る | 竜のうろこの絵を貼る | applying_image, editing, uv_texture_spaces |
| `modeling/meshes/uv/tools` | 画面に出る（筆や手作業で作る） | うろこの貼り込みの伸びを直す | grab, pinch, relax, rip, toolbar |
| `modeling/meshes/uv/unwrapping` | 画面に出る | 竜を腹側の切れ目で開く | introduction, seams |
| `modeling/meshes/uv/workflows` | 画面に出る | 頭と胴で画像を分けて細部を残す | layout, udims |
| `modeling/modifiers/generate` | 画面に出る | 竜の細部、遠景用の軽い竜、張り直し | decimate, multiresolution, remesh |
| `render/cycles` | 画面に出る | 竜の彫りを画像に焼き付ける | baking |
| `render/shader_nodes/displacement` | 画面に出る | 竜の反ったとげとうろこ | vector_displacement |
| `render/shader_nodes/input` | 画面に出る | 竜に塗った色 | vertex_color |
| `sculpt_paint` | 画面に出る（筆や手作業で作る） | 竜を彫る、塗る | introduction, navigation, selection_visibility |
| `sculpt_paint/brush` | 画面に出る（筆や手作業で作る） | 彫る筆の強さ、ぼかし、模様、線のなめらかさ | brush_management, brush_settings, cursor, falloff, introduction, stroke, texture |
| `sculpt_paint/sculpting` | 画面に出る（筆や手作業で作る） | 竜の頭を彫る | controls, index, toolbar |
| `sculpt_paint/sculpting/brushes` | 画面に出る（筆や手作業で作る） | 竜の骨格、筋肉、しわ、うろこ、ひれのひだ、ポーズ | blob, blur, boundary, brush_types, brushes, clay, clay_strips, clay_thumb, cloth, crease, draw, draw_facesets, draw_sharp, elastic_deform, grab, inflate, layer, mask, multiplane_scrape, multires_displacement_eraser, multires_displacement_smear, nudge, paint, pinch, plane, pose, rotate, scene_project, simplify, slide_relax, smear, smooth, snake_hook, thumb |
| `sculpt_paint/sculpting/editing` | 画面に出る（筆や手作業で作る） | 頭、首、ひれを分けて彫る | expand, face_sets, mask, sculpt |
| `sculpt_paint/sculpting/introduction` | 画面に出る（筆や手作業で作る） | 大きな形から細部へ進み、ひれは布として曲げる | adaptive, brush, cloth_sculpting, filters, gesture_tools, multiple_objects, painting, transforming, visibility_masking_face_sets |
| `sculpt_paint/sculpting/tool_settings` | 画面に出る（筆や手作業で作る） | 左右対称と面の細かさ | brush_settings, dyntopo, options, remesh, symmetry |
| `sculpt_paint/sculpting/tools` | 画面に出る（筆や手作業で作る） | 口を切り開き、首の切断面を平らにし、全体のざらつきを付ける | add_object_tools, brush_tool, cloth_filter, color_filter, edit_face_set, face_set_tools, hide_tools, line_project, mask_by_color, mask_tools, mesh_filter, transforms, trim_tools |
| `sculpt_paint/texture_paint` | 画面に出る（筆や手作業で作る） | 竜の腹の模様と苔 | brushes, editing, introduction |
| `sculpt_paint/texture_paint/tool_settings` | 画面に出る（筆や手作業で作る） | 模様の型紙、左右対称、塗る画像の選択 | brush_settings, mask, options, symmetry, texture_slots, tiling |
| `sculpt_paint/vertex_paint` | 画面に出る（筆や手作業で作る） | くぼみの汚れと背びれの色 | brushes, editing, introduction, tools |
| `sculpt_paint/vertex_paint/tool_settings` | 画面に出る（筆や手作業で作る） | 背びれの色の筆 | brush_settings, symmetry |

## 7. テレビと設計図

| 場所 | 扱い | 作品での役割 | ページ |
|---|---|---|---|
| `compositing/types/creative` | 画面に出る | 図鑑の挿絵風、ドット絵、古写真の見せ方 | kuwahara, pixelate, posterize, sepia |
| `editors/dope_sheet/modes` | 画面に出る | 漫画の線のタイミング | grease_pencil |
| `files/import_export` | 画面に出る | 図面とスケッチを線のまま書き出し、題字の線画を読む | grease_pencil_pdf, grease_pencil_svg, svg_curve |
| `grease_pencil/animation` | 画面に出る | 漫画の猫の動きの中割り | interpolation, introduction, tools |
| `grease_pencil/materials` | 画面に出る | 漫画の線と塗りの設定 | index, properties |
| `grease_pencil/modes/edit` | 画面に出る（筆や手作業で作る） | 漫画の線の点を直す | grease_pencil_menu, introduction, point_menu, selecting, stroke_menu |
| `grease_pencil/modes/edit/tools` | 画面に出る（筆や手作業で作る） | 漫画の輪郭をペンで直す | pen, toolbar |
| `grease_pencil/modes/object` | 画面に出る | 猫の写真風画像を線に変える | trace_image |
| `grease_pencil/modes/sculpting` | 画面に出る（筆や手作業で作る） | 漫画の線を押して整える | brushes, introduction, tools |
| `grease_pencil/modes/sculpting/tool_settings` | 画面に出る（筆や手作業で作る） | 線を整える筆 | brush |
| `grease_pencil/modes/vertex_paint` | 画面に出る（筆や手作業で作る） | 漫画の頬と空に色むらを塗る | brushes, editing, introduction, tools |
| `grease_pencil/modes/vertex_paint/tool_settings` | 画面に出る（筆や手作業で作る） | 色むらの筆 | brush |
| `grease_pencil/modes/weight_paint` | 画面に出る（筆や手作業で作る） | 漫画の猫の曲がる範囲を塗る | brushes, introduction, tools, weights_menu |
| `grease_pencil/modes/weight_paint/tool_settings` | 画面に出る（筆や手作業で作る） | 曲がる範囲の筆 | brush, options |
| `grease_pencil/modifiers` | 画面に出る | 漫画の線に効果を重ねる | introduction |
| `grease_pencil/modifiers/color` | 画面に出る | 夜の場面の色替えと消え際 | hue_saturation, opacity, tint |
| `grease_pencil/modifiers/deform` | 画面に出る | 漫画の猫の骨、しなるしっぽ、手描きの揺れ、物に沿う線 | armature, hook, lattice, noise, offset, shrinkwrap, smooth, thickness |
| `grease_pencil/modifiers/edit` | 画面に出る | 線の質感、繰り返し再生、向きと近さで変わる太さ | texture_mapping, time_offset, weight_angle, weight_proximity |
| `grease_pencil/modifiers/generate` | 画面に出る | 線が伸びて描かれる、点線の航路、3Dの船から抜く輪郭線 | array, build, dash, envelope, length, line_art, mirror, multiple_strokes, outline, simplify, subdivide |
| `grease_pencil/properties` | 画面に出る | 線の層、前後のコマの透かし、重なり順 | curve_data, data, layers, object, onion_skinning, strokes |
| `grease_pencil/visual_effects` | 画面に出る | 電源を入れた瞬間の光、渦、波、ドット化 | blur, colorize, flip, glow, introduction, pixelate, rim, shadow, swirl, wave_distortion |
| `render/cycles/render_settings` | 画面に出る | 机の上のスケッチを部屋の光の中に写す | grease_pencil |
| `render/eevee` | 画面に出る | テレビの中の人形アニメ | index, light_settings, material_settings, scene_settings, world_settings |
| `render/eevee/light_probes` | 画面に出る | 人形アニメの床の反射と部屋の照り返し | plane, sphere, volume |
| `render/eevee/limitations` | 裏方で使う（設定とファイルで確認） | 書斎と同じ素材を使うときの違いの点検 | limitations, nodes_support |
| `render/eevee/object_settings` | 画面に出る | 人形アニメの影と反射の有無 | object_data |
| `render/eevee/render_settings` | 画面に出る | 人形アニメの毛、ぼけ、霧、反射、ぶれ | curves, depth_of_field, film, grease_pencil, light_paths, motion_blur, performance, raytracing, sampling, volumes |
| `render/freestyle` | 画面に出る | 仕掛けの設計図を線だけで描く | introduction, material, render |
| `render/freestyle` | 画面に出る | 設計図の線の選び方をスクリプトで決める | python |
| `render/freestyle/view_layer` | 画面に出る | 見える輪郭と隠れた線を別に描く | freestyle, line_set |
| `render/freestyle/view_layer/line_style` | 画面に出る | 実線、破線、インクの質感 | alpha, color, geometry, strokes, texture, thickness |
| `render/freestyle/view_layer/line_style/modifiers/alpha` | 画面に出る | 奥の線を薄くする。描き始めをかすれさせる | along_stroke, crease_angle, curvature_3d, distance_from_camera, distance_from_object, material, noise, tangent |
| `render/freestyle/view_layer/line_style/modifiers/color` | 画面に出る | 部品と距離で線の色を変える | along_stroke, crease_angle, curvature_3d, distance_from_camera, distance_from_object, material, noise, tangent |
| `render/freestyle/view_layer/line_style/modifiers/geometry` | 画面に出る | はみ出す製図線、震え、角ばり、波線 | 2d_offset, 2d_transform, backbone_stretcher, bezier_curve, blueprint, guiding_lines, perlin_noise_1d, perlin_noise_2d, polygonization, sampling, simplification, sinus_displacement, spatial_noise, tip_remover |
| `render/freestyle/view_layer/line_style/modifiers/thickness` | 画面に出る | 手前と曲がり角の線を太くする | along_stroke, calligraphy, crease_angle, curvature_3d, distance_from_camera, distance_from_object, material, noise, tangent |
| `render/materials` | 画面に出る | 素材ごとの漫画の輪郭線 | line_art |
| `render/shader_nodes/color` | 画面に出る | 人形アニメの段のある影 | shader_to_rgb |
| `render/shader_nodes/input` | 画面に出る | 設計図の網目の線 | wireframe |
| `render/shader_nodes/shader` | 画面に出る | 人形アニメの漫画風の面 | specular_bsdf, toon |
| `render/workbench` | 画面に出る | 設計図の部品を色分けした断面図 | color, display_settings, grease_pencil, index, lighting, options, performance, sampling |
| `scene_layout/object/properties` | 画面に出る | 設計図の輪郭線に入れる物と外す物 | line_art |

## 8. 天気予報

| 場所 | 扱い | 作品での役割 | ページ |
|---|---|---|---|
| `animation/constraints/motion_tracking` | 画面に出る | 追跡したカメラ、標識、動く箱に3Dの物を固定する | camera_solver, follow_track, object_solver |
| `compositing` | 裏方で使う（設定とファイルで確認） | 合成の画面、仕組み、実行範囲、画像の畳み込みの考え方 | compositing_workspace, compositor_system, image_kernels, introduction, limitations, sidebar, usage |
| `compositing/types` | 裏方で使う（設定とファイルで確認） | 繰り返す仕上げをまとめる | groups |
| `compositing/types/camera_lens_effects` | 画面に出る | 天気予報を古い放送映像に見せる粒子、周辺減光、色ずれ | chromatic_aberration, film_grain, sensor_noise, vignette |
| `compositing/types/color` | 裏方で使う（設定とファイルで確認） | 素材と表示の色の扱いをそろえる | convert_colorspace, convert_to_display |
| `compositing/types/color` | 画面に出る | 放送員、3Dの嵐、背景を透明度と奥行きで重ねる | alpha_convert, alpha_over, depth_combine, set_alpha |
| `compositing/types/color` | 画面に出る | 雲の衛星画像を作る色変換 | blackbody, color_ramp, combine_color, invert_color, mix_color, rgb_to_bw, separate_color |
| `compositing/types/color/adjust` | 画面に出る | 放送員の肌と3Dの光の色を合わせる | bright_contrast, color_balance, color_correction, exposure, gamma, hue_correct, hue_saturation, rgb_curves, tone_map |
| `compositing/types/filter` | 画面に出る | 切り抜きの縁の調整 | anti_aliasing, dilate_erode, mask_to_sdf |
| `compositing/types/filter` | 画面に出る | 稲妻のにじみ、ノイズ取り、標識の消し込み | convolve, denoise, despeckle, filter, glare, inpaint |
| `compositing/types/filter/blur` | 画面に出る | 玉ぼけ、後ろのぼけ、速い雲の流れ | bilateral_blur, blur, bokeh_blur, defocus, directional_blur, vector_blur |
| `compositing/types/input` | 裏方で使う（設定とファイルで確認） | 画像の大きさと座標、編集帯の情報、まとめの入力 | group_input, image_coordinates, image_info, sequencer_strip_info |
| `compositing/types/input` | 画面に出る | 撮影風の素材、地図、輪郭、画面内の文字を読み込む | blank_image, bokeh_image, image, mask, movie_clip, string_to_image |
| `compositing/types/input/constant` | 裏方で使う（設定とファイルで確認） | 合成の調整値 | boolean, font, integer, integer_vector, menu, normal, object, rgb, rotation, string, value, vector |
| `compositing/types/input/scene` | 画面に出る | 3Dの嵐の層、カメラと標識の位置、時刻に合わせた変化 | active_camera, camera_info, object_info, render_layers, scene_time, time_curve |
| `compositing/types/keying` | 画面に出る | 緑の背景を抜き、服に映った緑を取る。方式ごとの縁も比べる | channel_key, chroma_key, color_key, color_spill, difference_key, distance_key, keying, keying_screen, luminance_key |
| `compositing/types/mask` | 画面に出る | 雲、地図、稲妻を別々に選ぶ切り抜き | box_mask, cryptomatte, cryptomatte_legacy, double_edge_mask, ellipse_mask, id_mask |
| `compositing/types/output` | 裏方で使う（設定とファイルで確認） | 層ごとの保存と確認用の出力 | enable_output, file_output, group_output, viewer, warning |
| `compositing/types/texture` | 画面に出る | 予報図の模様、走査線、雲の粒 | brick, checker, gabor, gradient, magic, noise, voronoi, wave, white_noise |
| `compositing/types/tracking` | 画面に出る | 手ぶれを直し、スタジオの板に予報図を貼る | plane_track_deform, stabilize_2d, track_position |
| `compositing/types/transform` | 画面に出る | 予報図の拡大と移動、四隅の合わせ、レンズのゆがみ、貼り直し | corner_pin, crop, displace, flip, lens_distortion, map_uv, movie_distortion, rotate, scale, transform, translate |
| `compositing/types/utilities` | 裏方で使う（設定とファイルで確認） | 比べる案の切り替え、値の整理、相対位置 | implicit_conversion, index_switch, levels, menu_switch, normalize, relative_to_pixel, split, switch |
| `compositing/types/utilities` | 画面に出る | 雲の流れを遅くする | retime |
| `compositing/types/utilities/math` | 画面に出る | 霧の濃さ、光、切り抜きの計算 | clamp, float_curve, map_range, math, mix |
| `compositing/types/utilities/matrix` | 画面に出る | 3Dの標識を画面上の位置へ写す | combine_matrix, invert_matrix, matrix_determinant, multiply_matrices, project_point, separate_matrix, transform_direction, transform_point, transpose_matrix |
| `compositing/types/utilities/rotation` | 画面に出る | 風向きの矢印を向ける | align_rotation_to_vector, axes_to_rotation, axis_angle_to_rotation, euler_to_rotation, invert_rotation, mix_rotation, quaternion_to_rotation, rotate_rotation, rotate_vector, rotation_to_euler, rotation_to_quaternion |
| `compositing/types/utilities/text` | 画面に出る | 気温と時刻の文字を作る | find_in_string, format_string, match_string, replace_string, reverse_string, slice_string, special_characters, string_length, string_to_value, trim_string, value_to_string |
| `compositing/types/utilities/vector` | 画面に出る | 予報図の渦と、画面上の印の位置 | 3d_to_screen_space, combine_cylindrical, combine_spherical, combine_xyz, mix_vector, project_with_depth, radial_tiling, screen_space_to_3d, separate_cylindrical, separate_spherical, separate_xyz, transform_and_project, vector_curves, vector_math, vector_rotate |
| `editors/clip` | 裏方で使う（設定とファイルで確認） | 追跡と切り抜きの画面 | introduction, sidebar |
| `editors/clip/display` | 裏方で使う（設定とファイルで確認） | 追跡のずれと切り抜きの表示 | clip_display, gizmo, mask_display |
| `editors/dope_sheet/modes` | 画面に出る | 切り抜きの輪郭のタイミング | mask |
| `movie_clip` | 画面に出る | 天気予報の撮影風素材 | movie_clips |
| `movie_clip/masking` | 画面に出る | 放送員の手の前後を分ける輪郭 | editing, introduction, scurve, selecting, sidebar |
| `movie_clip/tracking` | 画面に出る | 追跡の誤差を見て悪い点を外す | dope_sheet, graph, introduction |
| `movie_clip/tracking/clip` | 画面に出る | スタジオの標識を追う | introduction, marker, selecting |
| `movie_clip/tracking/clip/editing` | 画面に出る | カメラの動きの復元と床の向き合わせ | clip, reconstruction, track |
| `movie_clip/tracking/clip/sidebar` | 裏方で使う（設定とファイルで確認） | 追跡の拡大表示 | view |
| `movie_clip/tracking/clip/sidebar/stabilization` | 画面に出る | 手ぶれの補正 | introduction, panel, workflow |
| `movie_clip/tracking/clip/sidebar/track` | 画面に出る | レンズの設定、動く箱と平らな板の追跡 | camera, marker, objects, plane_track, track |
| `movie_clip/tracking/clip/toolbar` | 画面に出る | カメラの動きの計算 | solve, track |
| `render/layers` | 画面に出る | 影だけ受ける床、層ごとの素材替え、光と奥行きの分け出し | filter, introduction, override, passes, view_layer |
| `render/shader_nodes/shader` | 画面に出る | 合成で抜く穴 | holdout |

## 9. 仕上げと題名

| 場所 | 扱い | 作品での役割 | ページ |
|---|---|---|---|
| `advanced/command_line` | 裏方で使う（設定とファイルで確認） | 画面を開かずに最終の連番を書き出す | arguments, render |
| `advanced/command_line/launch` | 裏方で使う（設定とファイルで確認） | Windowsから書き出しを起動する | windows |
| `animation` | 画面に出る | 目印に合わせてカメラを切り替える | markers |
| `compositing/types/creative` | 画面に出る | 嵐は青く、書斎は暖かく仕上げる | split_toning, tune_image, unsharp_mask |
| `editors/video_sequencer` | 裏方で使う（設定とファイルで確認） | 編集の画面 | introduction, sequencer_preview |
| `editors/video_sequencer/preview` | 裏方で使う（設定とファイルで確認） | 題字と字幕の位置合わせ | header, introduction, sidebar, toolbar |
| `editors/video_sequencer/preview/controls` | 裏方で使う（設定とファイルで確認） | 題字の回転中心と吸着 | pivot_point, snapping |
| `editors/video_sequencer/preview/display` | 裏方で使う（設定とファイルで確認） | 白飛びと安全枠の確認 | display_mode, gizmos, overlays |
| `editors/video_sequencer/sequencer` | 裏方で使う（設定とファイルで確認） | 編集帯の段と移動 | channels, display, introduction, navigating, toolbar |
| `editors/video_sequencer/sequencer/sidebar` | 裏方で使う（設定とファイルで確認） | 軽い代用映像で編集する | cache, proxy |
| `files/media` | 裏方で使う（設定とファイルで確認） | 連番画像と最終動画の形式 | image_formats, video_formats |
| `render/color_management` | 裏方で使う（設定とファイルで確認） | 最終動画の色を別の画面でも保つ | opencolorio, system_configuration |
| `render/cycles` | 裏方で使う（設定とファイルで確認） | このPCのGPUで描く | gpu_rendering |
| `render/cycles/optimizations` | 裏方で使う（設定とファイルで確認） | ノイズと時間を減らす | nodes, reducing_noise |
| `render/cycles/render_settings` | 裏方で使う（設定とファイルで確認） | 描画の品質と時間 | film, index, light_paths, performance, sampling, simplify |
| `render/output` | 裏方で使う（設定とファイルで確認） | 連番の書き出しと再生確認 | animation, animation_player, introduction |
| `render/output/properties` | 裏方で使う（設定とファイルで確認） | 画面の大きさ、範囲、保存先、書き込む情報 | format, frame_range, metadata, output, post_processing |
| `video_editing` | 画面に出る | 章を1本の映画につなぐ | sequencer_scene |
| `video_editing/edit/montage` | 画面に出る | カットの長さ、重なり、まとめ | editing, meta, selecting |
| `video_editing/edit/montage/modifiers` | 画面に出る | カットごとの色合わせと、嵐の場面の音の響き | brightness_contrast, color_balance, compositor, curves, echo, hue_correct, index, mask, pitch, sound_equalizer, tone_map, white_balance |
| `video_editing/edit/montage/modifiers/camera_lens_effects` | 画面に出る | 題名の場面を古いフィルム風にする | chromatic_aberration, film_grain, sensor_noise, vignette |
| `video_editing/edit/montage/modifiers/creative` | 画面に出る | 回想の色と、全体の仕上げ | sepia, split_toning, tune_image, unsharp_mask |
| `video_editing/edit/montage/strips` | 画面に出る | 場面、動画、静止画、切り抜き、音、題字をつなぐ | adjustment, clip, color, compositor, image, introduction, mask, movie, scene, sound, strip_properties, text |
| `video_editing/edit/montage/strips/effects` | 画面に出る | 稲妻の重ね、字幕の影、早送り、複数カメラの切り替え | add, alpha_over_under, blur, color_mix, glow, multicam, multiply, speed_control, subtract |
| `video_editing/edit/montage/strips/transitions` | 画面に出る | 書斎から瓶へ溶けるつなぎと、本のページ風のふき取り | cross, gamma_cross, index, sound_crossfade, wipe |
| `video_editing/setup` | 裏方で使う（設定とファイルで確認） | 編集用ファイルと素材の置き場所 | app_template, directory_structure |

## 制作ファイル

| 場所 | 扱い | 作品での役割 | ページ |
|---|---|---|---|
| `addons` | 裏方で使う（設定とファイルで確認） | 組み立てに使う追加機能 | node_wrangler, scene_gltf2 |
| `advanced` | 裏方で使う（設定とファイルで確認） | 制作用テンプレート、設定場所、規模の上限 | app_templates, blender_directory_layout, limits |
| `advanced` | 裏方で使う（設定とファイルで確認） | 組み立てスクリプトから操作を呼ぶ | operators |
| `advanced/scripting` | 裏方で使う（設定とファイルで確認） | 組み立て用スクリプトと、その安全な読み込み | addon_tutorial, introduction, security |
| `editors` | 裏方で使う（設定とファイルで確認） | 組み立て中の確認と編集に使う画面 | asset_browser, compositor, drivers_editor, file_browser, geometry_node, info_editor, properties_editor, python_console, shader_editor, spreadsheet, text_editor, timeline |
| `editors/3dview` | 裏方で使う（設定とファイルで確認） | 組み立て中の表示、選択、仮の書き出し | 3d_cursor, introduction, modes, selecting, sidebar, startup_scene, viewport_render |
| `editors/3dview/controls` | 裏方で使う（設定とファイルで確認） | 部品を吸着させて置く、周りごとなだらかに動かす | orientation, proportional_editing, snapping |
| `editors/3dview/controls/pivot_point` | 裏方で使う（設定とファイルで確認） | 回す中心を選ぶ | 3d_cursor, active_element, bounding_box_center, individual_origins, median_point |
| `editors/3dview/display` | 裏方で使う（設定とファイルで確認） | 裏返った面や隠れた物を見つける表示 | gizmo, overlays, shading, visibility |
| `editors/3dview/navigate` | 裏方で使う（設定とファイルで確認） | 裏側や別の角度からの点検 | align, camera_view, introduction, local_view, navigation, projections, regions, viewpoint, views, walk_fly |
| `editors/3dview/toolbar` | 裏方で使う（設定とファイルで確認） | 基本の形の追加と寸法測り | add_cone, add_cube, add_cylinder, add_icosphere, add_uvsphere, measure |
| `editors/outliner` | 裏方で使う（設定とファイルで確認） | 物の整理 | editing, interface, introduction, selecting, usage |
| `editors/preferences` | 裏方で使う（設定とファイルで確認） | 小物の置き場所の登録と、描画に使うGPUの選択 | asset_libraries, file_paths, system |
| `files` | 裏方で使う（設定とファイルで確認） | 章ごとのファイルをつなぐ参照、管理用の値 | custom_properties, data_blocks, file_paths, introduction |
| `files/asset_libraries` | 裏方で使う（設定とファイルで確認） | 書斎の小物を棚分けして章をまたいで使う | catalogs, introduction, remote_asset_libraries |
| `files/blend` | 裏方で使う（設定とファイルで確認） | 画像込みの保存、版の互換、見出し画像 | compatibility, open_save, packed_data, previews, rename |
| `glossary` | 裏方で使う（設定とファイルで確認） | 指示書と採点で使う言葉の定義 | index |
| `interface` | 裏方で使う（設定とファイルで確認） | 確認で見つけた不具合に印を付ける | annotate_tool |
| `interface/controls/nodes` | 裏方で使う（設定とファイルで確認） | ノードの整理とまとめ | arranging, editing, groups, node_editors, parts, selecting |
| `interface/controls/nodes/types/layout` | 裏方で使う（設定とファイルで確認） | ノードの見出しと線の整理 | frame, reroute |
| `interface/controls/nodes/types/output` | 裏方で使う（設定とファイルで確認） | 比較用の出力の切り替え | enable_output |
| `interface/controls/nodes/types/utilities` | 裏方で使う（設定とファイルで確認） | 型の自動変換に頼らない確認 | implicit_conversion |
| `modeling` | 裏方で使う（設定とファイルで確認） | 形作りの入口 | introduction |
| `modeling/transform` | 裏方で使う（設定とファイルで確認） | 寸法どおりの配置 | introduction, modal_map |
| `render` | 裏方で使う（設定とファイルで確認） | 章ごとに描画の方式を選ぶ | introduction, render_engines |
| `scene_layout/collections` | 裏方で使う（設定とファイルで確認） | 章と部屋ごとの物の整理 | collections, introduction |
| `scene_layout/object` | 裏方で使う（設定とファイルで確認） | 物の種類、原点、選択 | introduction, origin, selecting, types |
| `scene_layout/object/editing` | 裏方で使う（設定とファイルで確認） | 親子、複製、変換、吸着、片付け | apply, asset, cleanup, clear, constraints, convert, delete, duplicate, duplicate_linked, join, mirror, modifiers, parent, rigid_body, shading, show_hide, snap, track |
| `scene_layout/object/editing/link_transfer` | 裏方で使う（設定とファイルで確認） | 貼り込みと重みを似た形へ移す | link_data, transfer_mesh_data, transfer_mesh_data_layout |
| `scene_layout/object/editing/relations` | 裏方で使う（設定とファイルで確認） | 主役の小物だけ独立させる | make_single_user |
| `scene_layout/object/editing/transform` | 裏方で使う（設定とファイルで確認） | 家具をそろえて並べ、本を少しずつ傾ける | align_objects, align_transform_orientation, introduction, move, randomize, rotate, scale, texture_space |
| `scene_layout/object/editing/transform/control` | 裏方で使う（設定とファイルで確認） | 寸法を数値で入れる | axis_locking, numeric_input, precision |
| `scene_layout/object/properties` | 裏方で使う（設定とファイルで確認） | 表示と親子関係の点検 | display, relations, transforms, visibility |
| `scene_layout/object/tools` | 裏方で使う（設定とファイルで確認） | 大きさの調整 | scale_cage, tool_settings, toolbar |
| `scene_layout/scene` | 裏方で使う（設定とファイルで確認） | 章ごとの場面、単位、重力、音の設定 | introduction, properties |
| `troubleshooting` | 裏方で使う（設定とファイルで確認） | 落ちたとき、起動しないとき、スクリプト失敗時に見る | 3d_view, crash, python, recover, startup |
| `troubleshooting/gpu/_common` | 裏方で使う（設定とファイルで確認） | ノートPCで正しいGPUが使われているかの確認 | laptops |
| `troubleshooting/gpu/windows` | 裏方で使う（設定とファイルで確認） | このPCのGPUドライバーの確認 | nvidia |

## 作品に出ないページと目次

| 場所 | 扱い | 作品での役割 | ページ |
|---|---|---|---|
| `(最上位)` | 作品に出番なし | 案内、索引、著作権、検索のページ | 404, copyright, genindex, search, versions |
| `(最上位)` | 目次だけのページ | 目次 | index |
| `addons` | 作品に出番なし | 画面の翻訳 | ui_translations |
| `addons` | 目次だけのページ | 目次 | index |
| `addons/rigify` | 目次だけのページ | 目次 | index |
| `addons/rigify/rig_types` | 目次だけのページ | 目次 | index |
| `advanced` | 作品に出番なし | 会社への配布とキー設定の編集 | deploying_blender, keymap_editing |
| `advanced` | 目次だけのページ | 目次 | index |
| `advanced/appendices` | 目次だけのページ | 目次 | index |
| `advanced/command_line` | 作品に出番なし | 拡張機能の配布用コマンド | extension_arguments |
| `advanced/command_line` | 目次だけのページ | 目次 | index |
| `advanced/command_line/launch` | 作品に出番なし | このPCでは使わないOS | linux, macos |
| `advanced/command_line/launch` | 目次だけのページ | 目次 | index |
| `advanced/extensions` | 作品に出番なし | 拡張機能の開発と配布 | addons, getting_started, licenses, python_wheels, tags, version_number_guidelines |
| `advanced/extensions` | 目次だけのページ | 目次 | index |
| `advanced/extensions/creating_repository` | 作品に出番なし | 拡張機能の配布元作り | dynamic_repository, static_repository |
| `advanced/extensions/creating_repository` | 目次だけのページ | 目次 | index |
| `advanced/scripting` | 目次だけのページ | 目次 | index |
| `animation` | 目次だけのページ | 目次 | index |
| `animation/armatures` | 目次だけのページ | 目次 | index |
| `animation/armatures/bones` | 目次だけのページ | 目次 | index |
| `animation/armatures/bones/editing` | 目次だけのページ | 目次 | index |
| `animation/armatures/bones/properties` | 目次だけのページ | 目次 | index |
| `animation/armatures/bones/tools` | 目次だけのページ | 目次 | index |
| `animation/armatures/posing` | 目次だけのページ | 目次 | index |
| `animation/armatures/posing/bone_constraints` | 目次だけのページ | 目次 | index |
| `animation/armatures/posing/editing` | 目次だけのページ | 目次 | index |
| `animation/armatures/properties` | 目次だけのページ | 目次 | index |
| `animation/armatures/skinning` | 目次だけのページ | 目次 | index |
| `animation/constraints` | 目次だけのページ | 目次 | index |
| `animation/constraints/interface` | 目次だけのページ | 目次 | index |
| `animation/constraints/motion_tracking` | 目次だけのページ | 目次 | index |
| `animation/constraints/relationship` | 目次だけのページ | 目次 | index |
| `animation/constraints/tracking` | 目次だけのページ | 目次 | index |
| `animation/constraints/transform` | 目次だけのページ | 目次 | index |
| `animation/drivers` | 目次だけのページ | 目次 | index |
| `animation/keyframes` | 目次だけのページ | 目次 | index |
| `animation/shape_keys` | 目次だけのページ | 目次 | index |
| `compositing` | 目次だけのページ | 目次 | index |
| `compositing/types` | 目次だけのページ | 目次 | index |
| `compositing/types/camera_lens_effects` | 目次だけのページ | 目次 | index |
| `compositing/types/color` | 目次だけのページ | 目次 | index |
| `compositing/types/color/adjust` | 目次だけのページ | 目次 | index |
| `compositing/types/creative` | 目次だけのページ | 目次 | index |
| `compositing/types/filter` | 目次だけのページ | 目次 | index |
| `compositing/types/filter/blur` | 目次だけのページ | 目次 | index |
| `compositing/types/input` | 目次だけのページ | 目次 | index |
| `compositing/types/input/constant` | 目次だけのページ | 目次 | index |
| `compositing/types/input/scene` | 目次だけのページ | 目次 | index |
| `compositing/types/keying` | 目次だけのページ | 目次 | index |
| `compositing/types/layout` | 目次だけのページ | 目次 | index |
| `compositing/types/mask` | 目次だけのページ | 目次 | index |
| `compositing/types/output` | 目次だけのページ | 目次 | index |
| `compositing/types/texture` | 目次だけのページ | 目次 | index |
| `compositing/types/tracking` | 目次だけのページ | 目次 | index |
| `compositing/types/transform` | 目次だけのページ | 目次 | index |
| `compositing/types/utilities` | 目次だけのページ | 目次 | index |
| `compositing/types/utilities/math` | 目次だけのページ | 目次 | index |
| `compositing/types/utilities/matrix` | 目次だけのページ | 目次 | index |
| `compositing/types/utilities/rotation` | 目次だけのページ | 目次 | index |
| `compositing/types/utilities/text` | 目次だけのページ | 目次 | index |
| `compositing/types/utilities/vector` | 目次だけのページ | 目次 | index |
| `contribute` | 作品に出番なし | Blender自体の翻訳 | translate_blender |
| `contribute` | 目次だけのページ | 目次 | index |
| `contribute/manual` | 作品に出番なし | マニュアルの書き方 | new_features, todo_list |
| `contribute/manual` | 目次だけのページ | 目次 | index |
| `contribute/manual/getting_started` | 作品に出番なし | マニュアルの書き方 | online_editing |
| `contribute/manual/getting_started` | 目次だけのページ | 目次 | index |
| `contribute/manual/getting_started/local_editing` | 作品に出番なし | マニュアルの書き方 | build, editing, pull_requests |
| `contribute/manual/getting_started/local_editing` | 目次だけのページ | 目次 | index |
| `contribute/manual/getting_started/local_editing/install` | 作品に出番なし | マニュアルの書き方 | linux, macos, windows |
| `contribute/manual/getting_started/local_editing/install` | 目次だけのページ | 目次 | index |
| `contribute/manual/guides` | 作品に出番なし | マニュアルの書き方 | commit_guide, icons, maintenance_guide, markup_guide, templates, writing_guide |
| `contribute/manual/guides` | 目次だけのページ | 目次 | index |
| `contribute/translate_manual` | 作品に出番なし | マニュアルの翻訳 | add_language, contribute, style_guide |
| `contribute/translate_manual` | 目次だけのページ | 目次 | index |
| `editors` | 目次だけのページ | 目次 | index |
| `editors/3dview` | 目次だけのページ | 目次 | index |
| `editors/3dview/animation` | 目次だけのページ | 目次 | index |
| `editors/3dview/controls` | 目次だけのページ | 目次 | index |
| `editors/3dview/controls/pivot_point` | 目次だけのページ | 目次 | index |
| `editors/3dview/display` | 目次だけのページ | 目次 | index |
| `editors/3dview/navigate` | 目次だけのページ | 目次 | index |
| `editors/3dview/toolbar` | 目次だけのページ | 目次 | index |
| `editors/clip` | 目次だけのページ | 目次 | index |
| `editors/clip/display` | 目次だけのページ | 目次 | index |
| `editors/dope_sheet` | 目次だけのページ | 目次 | index |
| `editors/dope_sheet/display` | 目次だけのページ | 目次 | index |
| `editors/dope_sheet/modes` | 目次だけのページ | 目次 | index |
| `editors/graph_editor` | 目次だけのページ | 目次 | index |
| `editors/graph_editor/channels` | 目次だけのページ | 目次 | index |
| `editors/graph_editor/fcurves` | 目次だけのページ | 目次 | index |
| `editors/image` | 目次だけのページ | 目次 | index |
| `editors/nla` | 目次だけのページ | 目次 | index |
| `editors/nla/editing` | 目次だけのページ | 目次 | index |
| `editors/outliner` | 目次だけのページ | 目次 | index |
| `editors/preferences` | 作品に出番なし | アプリの個人設定 | addons, animation, developer_tools, editing, experimental, extensions, input, interface, introduction, keymap, lights, navigation, save_load, themes, viewport |
| `editors/preferences` | 目次だけのページ | 目次 | index |
| `editors/texture_node` | 目次だけのページ | 目次 | index |
| `editors/texture_node/types` | 目次だけのページ | 目次 | index |
| `editors/texture_node/types/color` | 目次だけのページ | 目次 | index |
| `editors/texture_node/types/converter` | 目次だけのページ | 目次 | index |
| `editors/texture_node/types/distort` | 目次だけのページ | 目次 | index |
| `editors/texture_node/types/input` | 目次だけのページ | 目次 | index |
| `editors/texture_node/types/output` | 目次だけのページ | 目次 | index |
| `editors/texture_node/types/patterns` | 目次だけのページ | 目次 | index |
| `editors/texture_node/types/textures` | 目次だけのページ | 目次 | index |
| `editors/uv` | 目次だけのページ | 目次 | index |
| `editors/uv/controls` | 目次だけのページ | 目次 | index |
| `editors/video_sequencer` | 目次だけのページ | 目次 | index |
| `editors/video_sequencer/preview` | 目次だけのページ | 目次 | index |
| `editors/video_sequencer/preview/controls` | 目次だけのページ | 目次 | index |
| `editors/video_sequencer/preview/display` | 目次だけのページ | 目次 | index |
| `editors/video_sequencer/sequencer` | 目次だけのページ | 目次 | index |
| `editors/video_sequencer/sequencer/sidebar` | 目次だけのページ | 目次 | index |
| `files` | 目次だけのページ | 目次 | index |
| `files/asset_libraries` | 目次だけのページ | 目次 | index |
| `files/blend` | 目次だけのページ | 目次 | index |
| `files/import_export` | 目次だけのページ | 目次 | index |
| `files/linked_libraries` | 目次だけのページ | 目次 | index |
| `files/media` | 目次だけのページ | 目次 | index |
| `getting_started` | 作品に出番なし | 入門の案内 | help |
| `getting_started` | 目次だけのページ | 目次 | index |
| `getting_started/about` | 作品に出番なし | Blenderの紹介と使用許諾 | community, history, license |
| `getting_started/about` | 目次だけのページ | 目次 | index |
| `getting_started/configuration` | 作品に出番なし | 最初の設定 | defaults, hardware, introduction |
| `getting_started/configuration` | 目次だけのページ | 目次 | index |
| `getting_started/installing` | 作品に出番なし | インストール | linux, linux_windowing_environment, macos, steam, windows |
| `getting_started/installing` | 目次だけのページ | 目次 | index |
| `grease_pencil` | 目次だけのページ | 目次 | index |
| `grease_pencil/animation` | 目次だけのページ | 目次 | index |
| `grease_pencil/modes/draw` | 目次だけのページ | 目次 | index |
| `grease_pencil/modes/draw/brushes` | 目次だけのページ | 目次 | index |
| `grease_pencil/modes/draw/tool_settings` | 目次だけのページ | 目次 | index |
| `grease_pencil/modes/draw/tools` | 目次だけのページ | 目次 | index |
| `grease_pencil/modes/edit` | 目次だけのページ | 目次 | index |
| `grease_pencil/modes/edit/tools` | 目次だけのページ | 目次 | index |
| `grease_pencil/modes/object` | 目次だけのページ | 目次 | index |
| `grease_pencil/modes/sculpting` | 目次だけのページ | 目次 | index |
| `grease_pencil/modes/vertex_paint` | 目次だけのページ | 目次 | index |
| `grease_pencil/modes/weight_paint` | 目次だけのページ | 目次 | index |
| `grease_pencil/modes/weight_paint/tool_settings` | 目次だけのページ | 目次 | index |
| `grease_pencil/modifiers` | 目次だけのページ | 目次 | index |
| `grease_pencil/modifiers/color` | 目次だけのページ | 目次 | index |
| `grease_pencil/modifiers/deform` | 目次だけのページ | 目次 | index |
| `grease_pencil/modifiers/edit` | 目次だけのページ | 目次 | index |
| `grease_pencil/modifiers/generate` | 目次だけのページ | 目次 | index |
| `grease_pencil/properties` | 目次だけのページ | 目次 | index |
| `grease_pencil/visual_effects` | 目次だけのページ | 目次 | index |
| `interface` | 作品に出番なし | 画面の一般的な使い方 | operators, selecting, tool_system, tools_operators, undo_redo |
| `interface` | 目次だけのページ | 目次 | index |
| `interface/controls` | 目次だけのページ | 目次 | index |
| `interface/controls/buttons` | 作品に出番なし | 画面の部品 | buttons, decorators, eyedropper, fields, menus |
| `interface/controls/nodes` | 目次だけのページ | 目次 | index |
| `interface/controls/nodes/types` | 目次だけのページ | 目次 | index |
| `interface/controls/nodes/types/layout` | 目次だけのページ | 目次 | index |
| `interface/controls/nodes/types/output` | 目次だけのページ | 目次 | index |
| `interface/controls/nodes/types/utilities` | 目次だけのページ | 目次 | index |
| `interface/controls/nodes/types/utilities/closure` | 目次だけのページ | 目次 | index |
| `interface/controls/templates` | 作品に出番なし | 画面の部品 | color_palette, color_picker, color_ramp, curve, data_block, list_view, tree_view |
| `interface/keymap` | 作品に出番なし | キー設定 | blender_default, industry_compatible |
| `interface/keymap` | 目次だけのページ | 目次 | index |
| `interface/window_system` | 作品に出番なし | 窓や枠の使い方 | areas, introduction, regions, splash, status_bar, tabs_panels, topbar, workspaces |
| `interface/window_system` | 目次だけのページ | 目次 | index |
| `modeling` | 目次だけのページ | 目次 | index |
| `modeling/curves` | 目次だけのページ | 目次 | index |
| `modeling/curves/editing` | 目次だけのページ | 目次 | index |
| `modeling/curves/properties` | 目次だけのページ | 目次 | index |
| `modeling/curves/tools` | 目次だけのページ | 目次 | index |
| `modeling/curves_new` | 目次だけのページ | 目次 | index |
| `modeling/curves_new/editing` | 目次だけのページ | 目次 | index |
| `modeling/curves_new/tools` | 目次だけのページ | 目次 | index |
| `modeling/geometry_nodes` | 目次だけのページ | 目次 | index |
| `modeling/geometry_nodes/attribute` | 目次だけのページ | 目次 | index |
| `modeling/geometry_nodes/color` | 目次だけのページ | 目次 | index |
| `modeling/geometry_nodes/curve` | 目次だけのページ | 目次 | index |
| `modeling/geometry_nodes/curve/operations` | 目次だけのページ | 目次 | index |
| `modeling/geometry_nodes/curve/primitives` | 目次だけのページ | 目次 | index |
| `modeling/geometry_nodes/curve/read` | 目次だけのページ | 目次 | index |
| `modeling/geometry_nodes/curve/sample` | 目次だけのページ | 目次 | index |
| `modeling/geometry_nodes/curve/topology` | 目次だけのページ | 目次 | index |
| `modeling/geometry_nodes/curve/write` | 目次だけのページ | 目次 | index |
| `modeling/geometry_nodes/generate` | 目次だけのページ | 目次 | index |
| `modeling/geometry_nodes/geometry` | 目次だけのページ | 目次 | index |
| `modeling/geometry_nodes/geometry/material` | 目次だけのページ | 目次 | index |
| `modeling/geometry_nodes/geometry/operations` | 目次だけのページ | 目次 | index |
| `modeling/geometry_nodes/geometry/read` | 目次だけのページ | 目次 | index |
| `modeling/geometry_nodes/geometry/sample` | 目次だけのページ | 目次 | index |
| `modeling/geometry_nodes/geometry/selection` | 目次だけのページ | 目次 | index |
| `modeling/geometry_nodes/geometry/write` | 目次だけのページ | 目次 | index |
| `modeling/geometry_nodes/grease_pencil/operations` | 目次だけのページ | 目次 | index |
| `modeling/geometry_nodes/grease_pencil/read` | 目次だけのページ | 目次 | index |
| `modeling/geometry_nodes/grease_pencil/write` | 目次だけのページ | 目次 | index |
| `modeling/geometry_nodes/hair` | 目次だけのページ | 目次 | index |
| `modeling/geometry_nodes/hair/deformation` | 目次だけのページ | 目次 | index |
| `modeling/geometry_nodes/hair/generation` | 目次だけのページ | 目次 | index |
| `modeling/geometry_nodes/hair/guides` | 目次だけのページ | 目次 | index |
| `modeling/geometry_nodes/hair/read` | 目次だけのページ | 目次 | index |
| `modeling/geometry_nodes/hair/utility` | 目次だけのページ | 目次 | index |
| `modeling/geometry_nodes/hair/write` | 目次だけのページ | 目次 | index |
| `modeling/geometry_nodes/input` | 目次だけのページ | 目次 | index |
| `modeling/geometry_nodes/input/constant` | 目次だけのページ | 目次 | index |
| `modeling/geometry_nodes/input/gizmo` | 目次だけのページ | 目次 | index |
| `modeling/geometry_nodes/input/import` | 目次だけのページ | 目次 | index |
| `modeling/geometry_nodes/input/scene` | 目次だけのページ | 目次 | index |
| `modeling/geometry_nodes/instances` | 目次だけのページ | 目次 | index |
| `modeling/geometry_nodes/mesh` | 目次だけのページ | 目次 | index |
| `modeling/geometry_nodes/mesh/operations` | 目次だけのページ | 目次 | index |
| `modeling/geometry_nodes/mesh/primitives` | 目次だけのページ | 目次 | index |
| `modeling/geometry_nodes/mesh/read` | 目次だけのページ | 目次 | index |
| `modeling/geometry_nodes/mesh/sample` | 目次だけのページ | 目次 | index |
| `modeling/geometry_nodes/mesh/topology` | 目次だけのページ | 目次 | index |
| `modeling/geometry_nodes/mesh/uv` | 目次だけのページ | 目次 | index |
| `modeling/geometry_nodes/mesh/write` | 目次だけのページ | 目次 | index |
| `modeling/geometry_nodes/normals` | 目次だけのページ | 目次 | index |
| `modeling/geometry_nodes/output` | 目次だけのページ | 目次 | index |
| `modeling/geometry_nodes/point` | 目次だけのページ | 目次 | index |
| `modeling/geometry_nodes/simulation` | 目次だけのページ | 目次 | index |
| `modeling/geometry_nodes/texture` | 目次だけのページ | 目次 | index |
| `modeling/geometry_nodes/utilities` | 目次だけのページ | 目次 | index |
| `modeling/geometry_nodes/utilities/bundle` | 目次だけのページ | 目次 | index |
| `modeling/geometry_nodes/utilities/closure` | 目次だけのページ | 目次 | index |
| `modeling/geometry_nodes/utilities/deprecated` | 目次だけのページ | 目次 | index |
| `modeling/geometry_nodes/utilities/field` | 目次だけのページ | 目次 | index |
| `modeling/geometry_nodes/utilities/list` | 目次だけのページ | 目次 | index |
| `modeling/geometry_nodes/utilities/math` | 目次だけのページ | 目次 | index |
| `modeling/geometry_nodes/utilities/matrix` | 目次だけのページ | 目次 | index |
| `modeling/geometry_nodes/utilities/rotation` | 目次だけのページ | 目次 | index |
| `modeling/geometry_nodes/utilities/sound` | 目次だけのページ | 目次 | index |
| `modeling/geometry_nodes/utilities/text` | 目次だけのページ | 目次 | index |
| `modeling/geometry_nodes/utilities/vector` | 目次だけのページ | 目次 | index |
| `modeling/geometry_nodes/volume` | 目次だけのページ | 目次 | index |
| `modeling/geometry_nodes/volume/operations` | 目次だけのページ | 目次 | index |
| `modeling/geometry_nodes/volume/primitives` | 目次だけのページ | 目次 | index |
| `modeling/geometry_nodes/volume/read` | 目次だけのページ | 目次 | index |
| `modeling/geometry_nodes/volume/sample` | 目次だけのページ | 目次 | index |
| `modeling/geometry_nodes/volume/write` | 目次だけのページ | 目次 | index |
| `modeling/meshes` | 目次だけのページ | 目次 | index |
| `modeling/meshes/editing` | 目次だけのページ | 目次 | index |
| `modeling/meshes/editing/edge` | 目次だけのページ | 目次 | index |
| `modeling/meshes/editing/face` | 目次だけのページ | 目次 | index |
| `modeling/meshes/editing/mesh` | 目次だけのページ | 目次 | index |
| `modeling/meshes/editing/mesh/transform` | 目次だけのページ | 目次 | index |
| `modeling/meshes/editing/vertex` | 目次だけのページ | 目次 | index |
| `modeling/meshes/properties` | 目次だけのページ | 目次 | index |
| `modeling/meshes/properties/vertex_groups` | 目次だけのページ | 目次 | index |
| `modeling/meshes/selecting` | 目次だけのページ | 目次 | index |
| `modeling/meshes/tools` | 目次だけのページ | 目次 | index |
| `modeling/meshes/uv` | 目次だけのページ | 目次 | index |
| `modeling/meshes/uv/tools` | 目次だけのページ | 目次 | index |
| `modeling/meshes/uv/unwrapping` | 目次だけのページ | 目次 | index |
| `modeling/meshes/uv/workflows` | 目次だけのページ | 目次 | index |
| `modeling/metas` | 目次だけのページ | 目次 | index |
| `modeling/metas/toolbar` | 目次だけのページ | 目次 | index |
| `modeling/modifiers` | 目次だけのページ | 目次 | index |
| `modeling/modifiers/deform` | 目次だけのページ | 目次 | index |
| `modeling/modifiers/generate` | 目次だけのページ | 目次 | index |
| `modeling/modifiers/modify` | 目次だけのページ | 目次 | index |
| `modeling/modifiers/normals` | 目次だけのページ | 目次 | index |
| `modeling/modifiers/physics` | 目次だけのページ | 目次 | index |
| `modeling/point_cloud` | 目次だけのページ | 目次 | index |
| `modeling/surfaces` | 目次だけのページ | 目次 | index |
| `modeling/surfaces/editing` | 目次だけのページ | 目次 | index |
| `modeling/surfaces/properties` | 目次だけのページ | 目次 | index |
| `modeling/surfaces/toolbar` | 目次だけのページ | 目次 | index |
| `modeling/texts` | 目次だけのページ | 目次 | index |
| `modeling/transform` | 目次だけのページ | 目次 | index |
| `modeling/volumes` | 目次だけのページ | 目次 | index |
| `movie_clip` | 目次だけのページ | 目次 | index |
| `movie_clip/masking` | 目次だけのページ | 目次 | index |
| `movie_clip/tracking` | 目次だけのページ | 目次 | index |
| `movie_clip/tracking/clip` | 目次だけのページ | 目次 | index |
| `movie_clip/tracking/clip/editing` | 目次だけのページ | 目次 | index |
| `movie_clip/tracking/clip/sidebar` | 目次だけのページ | 目次 | index |
| `movie_clip/tracking/clip/sidebar/stabilization` | 目次だけのページ | 目次 | index |
| `movie_clip/tracking/clip/sidebar/track` | 目次だけのページ | 目次 | index |
| `movie_clip/tracking/clip/toolbar` | 目次だけのページ | 目次 | index |
| `physics` | 目次だけのページ | 目次 | index |
| `physics/cloth` | 目次だけのページ | 目次 | index |
| `physics/dynamic_paint` | 目次だけのページ | 目次 | index |
| `physics/fluid` | 目次だけのページ | 目次 | index |
| `physics/fluid/type` | 目次だけのページ | 目次 | index |
| `physics/fluid/type/domain` | 目次だけのページ | 目次 | index |
| `physics/fluid/type/domain/gas` | 目次だけのページ | 目次 | index |
| `physics/fluid/type/domain/liquid` | 目次だけのページ | 目次 | index |
| `physics/forces` | 目次だけのページ | 目次 | index |
| `physics/forces/force_fields` | 目次だけのページ | 目次 | index |
| `physics/forces/force_fields/types` | 目次だけのページ | 目次 | index |
| `physics/particles` | 目次だけのページ | 目次 | index |
| `physics/particles/emitter` | 目次だけのページ | 目次 | index |
| `physics/particles/emitter/physics` | 目次だけのページ | 目次 | index |
| `physics/particles/hair` | 目次だけのページ | 目次 | index |
| `physics/rigid_body` | 目次だけのページ | 目次 | index |
| `physics/rigid_body/constraints` | 目次だけのページ | 目次 | index |
| `physics/rigid_body/constraints/types` | 目次だけのページ | 目次 | index |
| `physics/rigid_body/properties` | 目次だけのページ | 目次 | index |
| `physics/soft_body` | 目次だけのページ | 目次 | index |
| `physics/soft_body/forces` | 目次だけのページ | 目次 | index |
| `physics/soft_body/settings` | 目次だけのページ | 目次 | index |
| `render` | 目次だけのページ | 目次 | index |
| `render/color_management` | 目次だけのページ | 目次 | index |
| `render/cycles/object_settings` | 目次だけのページ | 目次 | index |
| `render/cycles/optimizations` | 目次だけのページ | 目次 | index |
| `render/eevee/light_probes` | 目次だけのページ | 目次 | index |
| `render/eevee/limitations` | 目次だけのページ | 目次 | index |
| `render/eevee/object_settings` | 目次だけのページ | 目次 | index |
| `render/eevee/render_settings` | 目次だけのページ | 目次 | index |
| `render/freestyle` | 目次だけのページ | 目次 | index |
| `render/freestyle/view_layer` | 目次だけのページ | 目次 | index |
| `render/freestyle/view_layer/line_style` | 目次だけのページ | 目次 | index |
| `render/freestyle/view_layer/line_style/modifiers` | 目次だけのページ | 目次 | index |
| `render/freestyle/view_layer/line_style/modifiers/alpha` | 目次だけのページ | 目次 | index |
| `render/freestyle/view_layer/line_style/modifiers/color` | 目次だけのページ | 目次 | index |
| `render/freestyle/view_layer/line_style/modifiers/geometry` | 目次だけのページ | 目次 | index |
| `render/freestyle/view_layer/line_style/modifiers/thickness` | 目次だけのページ | 目次 | index |
| `render/layers` | 目次だけのページ | 目次 | index |
| `render/lights` | 目次だけのページ | 目次 | index |
| `render/materials` | 目次だけのページ | 目次 | index |
| `render/materials/components` | 目次だけのページ | 目次 | index |
| `render/materials/legacy_textures` | 目次だけのページ | 目次 | index |
| `render/materials/legacy_textures/types` | 目次だけのページ | 目次 | index |
| `render/output` | 目次だけのページ | 目次 | index |
| `render/output/audio` | 目次だけのページ | 目次 | index |
| `render/output/properties` | 目次だけのページ | 目次 | index |
| `render/output/properties/stereoscopy` | 目次だけのページ | 目次 | index |
| `render/shader_nodes` | 目次だけのページ | 目次 | index |
| `render/shader_nodes/color` | 目次だけのページ | 目次 | index |
| `render/shader_nodes/displacement` | 目次だけのページ | 目次 | index |
| `render/shader_nodes/input` | 目次だけのページ | 目次 | index |
| `render/shader_nodes/input/constant` | 目次だけのページ | 目次 | index |
| `render/shader_nodes/output` | 目次だけのページ | 目次 | index |
| `render/shader_nodes/shader` | 目次だけのページ | 目次 | index |
| `render/shader_nodes/textures` | 目次だけのページ | 目次 | index |
| `render/shader_nodes/utilities` | 目次だけのページ | 目次 | index |
| `render/shader_nodes/utilities/math` | 目次だけのページ | 目次 | index |
| `render/shader_nodes/utilities/vector` | 目次だけのページ | 目次 | index |
| `scene_layout` | 目次だけのページ | 目次 | index |
| `scene_layout/collections` | 目次だけのページ | 目次 | index |
| `scene_layout/object` | 目次だけのページ | 目次 | index |
| `scene_layout/object/editing` | 目次だけのページ | 目次 | index |
| `scene_layout/object/editing/link_transfer` | 目次だけのページ | 目次 | index |
| `scene_layout/object/editing/relations` | 目次だけのページ | 目次 | index |
| `scene_layout/object/editing/transform` | 目次だけのページ | 目次 | index |
| `scene_layout/object/editing/transform/control` | 目次だけのページ | 目次 | index |
| `scene_layout/object/properties` | 目次だけのページ | 目次 | index |
| `scene_layout/object/tools` | 目次だけのページ | 目次 | index |
| `scene_layout/scene` | 目次だけのページ | 目次 | index |
| `sculpt_paint` | 目次だけのページ | 目次 | index |
| `sculpt_paint/brush` | 目次だけのページ | 目次 | index |
| `sculpt_paint/curves_sculpting` | 目次だけのページ | 目次 | index |
| `sculpt_paint/curves_sculpting/brushes` | 目次だけのページ | 目次 | index |
| `sculpt_paint/sculpting/brushes` | 目次だけのページ | 目次 | index |
| `sculpt_paint/sculpting/editing` | 目次だけのページ | 目次 | index |
| `sculpt_paint/sculpting/introduction` | 目次だけのページ | 目次 | index |
| `sculpt_paint/sculpting/tool_settings` | 目次だけのページ | 目次 | index |
| `sculpt_paint/sculpting/tools` | 目次だけのページ | 目次 | index |
| `sculpt_paint/texture_paint` | 目次だけのページ | 目次 | index |
| `sculpt_paint/texture_paint/tool_settings` | 目次だけのページ | 目次 | index |
| `sculpt_paint/vertex_paint` | 目次だけのページ | 目次 | index |
| `sculpt_paint/vertex_paint/tool_settings` | 目次だけのページ | 目次 | index |
| `sculpt_paint/weight_paint` | 目次だけのページ | 目次 | index |
| `troubleshooting` | 作品に出番なし | 不具合の報告と通信の設定 | network, report_bug |
| `troubleshooting` | 目次だけのページ | 目次 | index |
| `troubleshooting/gpu` | 目次だけのページ | 目次 | index |
| `troubleshooting/gpu/_common` | 作品に出番なし | GPUの故障時の案内 | introduction, mesa, other |
| `troubleshooting/gpu/apple` | 作品に出番なし | このPCでは使わない機種 | amd, common, intel, nvidia, other |
| `troubleshooting/gpu/apple` | 目次だけのページ | 目次 | index |
| `troubleshooting/gpu/linux` | 作品に出番なし | このPCでは使わないOS | amd, intel, nvidia, other |
| `troubleshooting/gpu/linux` | 目次だけのページ | 目次 | index |
| `troubleshooting/gpu/windows` | 作品に出番なし | このPCでは使わない機種 | amd, intel, other |
| `troubleshooting/gpu/windows` | 目次だけのページ | 目次 | index |
| `video_editing` | 目次だけのページ | 目次 | index |
| `video_editing/edit` | 目次だけのページ | 目次 | index |
| `video_editing/edit/montage` | 目次だけのページ | 目次 | index |
| `video_editing/edit/montage/modifiers/camera_lens_effects` | 目次だけのページ | 目次 | index |
| `video_editing/edit/montage/modifiers/creative` | 目次だけのページ | 目次 | index |
| `video_editing/edit/montage/strips` | 目次だけのページ | 目次 | index |
| `video_editing/edit/montage/strips/effects` | 目次だけのページ | 目次 | index |
| `video_editing/setup` | 目次だけのページ | 目次 | index |
