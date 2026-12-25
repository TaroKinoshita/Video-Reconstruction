"""Normalize 09A ownership claims without pretending they are render evidence."""
import json
from pathlib import Path
from build_layout_metadata import validate, sha, HERE, ROOT


def build():
    probe='evidence/library_probe_5_2_0.json#/'
    def claim(cid, text, suffix):
        return {'id':cid,'statement':text,'documented':False,'api_checked':True,
                'numerically_checked':True,'visually_checked':False,'evidence_ref':probe+suffix}
    specs=[
        ('library_editable_import',['append','link','asset','shared mesh','local data'],
         ['アセット','リンク','アペンド','個別編集'],
         ['Changing one prop changes another','Local Object still has linked geometry'],
         ['Check Object, Mesh and Material ownership/identity separately.',
          'One original local static fixture; nested libraries, packing and persistence not tested.'],
         [claim('append-sharing','A clean append kept two Objects sharing one Mesh/Material; vertex editing propagated.', 'cases/append'),
          claim('mesh-vs-material','Copying Mesh broke Mesh sharing but retained Material sharing.', 'cases/unique_mesh'),
          claim('reuse-dependencies','Reuse-enabled repeated loads created distinct Collections/Objects with shared Mesh/Material.', 'cases/reuse_enabled_from_start'),
          claim('copied-dependencies','Explicit Object/Mesh/Material copies were local; vertex edit left original source Mesh unchanged.', 'cases/local_dependencies')]),
        ('library_override_scope',['override','edit mode','library','editable dependencies'],
         ['ライブラリオーバーライド','編集モード','編集できない'],
         ['Override moves but Edit Mode fails','Poll succeeds but operation fails'],
         ['Supported property overrides do not promise arbitrary Mesh edits.',
          'Save/reopen, source reload, resync and animation were not tested.'],
         [claim('override-boundary','Fixture override Collection/Objects were local overrides, but Mesh/Material stayed linked.', 'cases/override'),
          claim('mode-attempt','Object location changed with unchanged source location; mode_set poll passed but entering Edit Mode raised linked-Mesh error.', 'cases/override_edit')]),
    ]
    pages=['files/asset_libraries/introduction.html','files/linked_libraries/link_append.html',
           'files/linked_libraries/library_overrides.html']
    hashes={p:json.loads((ROOT/'runs/manual_5_2/pages'/Path(p).with_suffix('.json')).read_text(encoding='utf-8'))['source_sha256'] for p in pages}
    entries=[]
    for rid,tags,aliases,symptoms,conditions,claims in specs:
        entries.append({'id':rid,'card':'cards/'+rid+'.md','card_sha256':sha(HERE/'cards'/f'{rid}.md'),
            'tags':tags,'japanese_aliases':aliases,'symptoms':symptoms,'target_manual_version':'5.2',
            'tested_runtime':'5.2.0 LTS','tested_engine':'not applicable: data ownership, no renders',
            'mechanism_probe_engine_scope':'Blender data identity/editability and an actual Edit Mode attempt; no renderer or persistence test.',
            'mandatory_conditions':conditions,'source_sha256':hashes,'claims':claims,
            'detail_notes':'LIBRARY_READING.md','pitfalls_and_checks':'LIBRARY_PITFALLS.md'})
    return {'schema_version':'1.0-draft','batch':'09A','status':'local_metadata_only_no_server',
        'coverage':'Two new records; total 15 of 46 cards normalized across six registries.',
        'alias_status':'Project vocabulary, not model/retrieval-quality evaluated.','entries':entries}


if __name__=='__main__':
    data=build();checks=validate(data,expected_records=2)
    for name,value in [('library_recipe_metadata_v1.json',data),('evidence/library_metadata_validation_v1.json',checks)]:
        (HERE/name).write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(checks,indent=2))
