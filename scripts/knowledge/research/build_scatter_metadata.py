"""Normalize three 06B cards using existing local metadata validation; no server."""
import json
from pathlib import Path
from build_layout_metadata import validate, sha, HERE, ROOT


def build():
    specs=[
        ('surface_scatter',['scatter','density','poisson','surface','spacing'],['配置','散布','点間距離'],
         ['Random objects overlap','Poisson density assignment has no effect'],
         ['Needs mesh faces; set method before choosing active density sockets.',
          'Poisson center spacing is not a shape collision guarantee; physical units/owner transforms must be established.'],
         ['point/distribute_points_on_faces','instances/instance_on_points','instances/rotate_instances','instances/scale_instances'],
         [('poisson-distance','The local Poisson fixture met its .34-unit center spacing target.',False,True,False,'probe:distribution/poisson'),
          ('same-seed-points','Unchanged Random graph/seed generated identical positions in repeated evaluations.',True,True,False,'probe:distribution')]),
        ('stable_random_variation',['random','id','index','field context','delete'],['乱数','要素ID','削除後の変化'],
         ['Remaining objects change size after deleting one','All random values match'],
         ['ID falls back to Index when absent; field evaluation stage/domain matters.',
          'Set ID from Index before deletion preserves that established order, not semantic identity across arbitrary regeneration.'],
         ['fields','utilities/random_value','geometry/write/set_id','geometry/read/id','geometry/read/input_index','attribute/store_named_attribute'],
         [('survivor-variation','Five survivors retained exact values with pre-deletion IDs, but all five changed without IDs.',True,True,False,'probe:identity_fields'),
          ('saved-before-delete','Storing the random value before deletion preserved the survivor values without IDs.',True,True,False,'probe:identity_fields/samples/captured_before_delete')]),
        ('gn_editable_output',['realize','separate objects','geometry nodes','editable','generator'],['実体化','個別編集','二重生成'],
         ['Make Instances Real leaves duplicate generated geometry','Realize node leaves only one Object'],
         ['Realize Instances node produces geometry in the owner; separate Objects require a different operation.',
          'GN remained active after Object extraction in this local fixture; disable generator output and copy required meshes.'],
         ['instances/instance_on_points','instances/realize_instances','input/scene/object_info'],
         [('one-realized-owner','GN realization produced one 192-vertex owner mesh, not separate prop Objects.',False,True,False,'probe:node_realization'),
          ('gn-generator-retained','Object extraction left 24 generated instances until the retained modifier was disabled.',False,True,False,'probe:objects_from_instances'),
          ('editable-output-preserved','Repaired output used 24 unique prop meshes with preserved matrices and visually matching arrangement.',False,True,True,'render:appearance_comparisons/scatter_objects')]),
    ]
    entries=[]
    for rid,tags,aliases,symptoms,conditions,pages,claims in specs:
        hashes={}
        for rel in pages:
            p='modeling/geometry_nodes/'+rel+'.html'
            data=json.loads((ROOT/'runs/manual_5_2/pages'/Path(p).with_suffix('.json')).read_text(encoding='utf-8'))
            hashes[p]=data['source_sha256']
        normalized=[]
        for cid,statement,documented,numeric,visual,pointer in claims:
            kind,section=pointer.split(':',1)
            file='scatter_probe_5_2_0.json' if kind=='probe' else 'scatter_renders_5_2_0.json'
            normalized.append({'id':cid,'statement':statement,'documented':documented,'api_checked':True,
                'numerically_checked':numeric,'visually_checked':visual,'evidence_ref':'evidence/'+file+'#/'+section})
            if cid=='editable-output-preserved':
                normalized[-1]['supporting_evidence_refs']=['evidence/scatter_probe_5_2_0.json#/objects_from_instances/explicit_repair']
        entries.append({'id':rid,'card':'cards/'+rid+'.md','card_sha256':sha(HERE/'cards'/f'{rid}.md'),
            'tags':tags,'japanese_aliases':aliases,'symptoms':symptoms,'target_manual_version':'5.2',
            'tested_runtime':'5.2.0 LTS','tested_engine':'CYCLES',
            'mechanism_probe_engine_scope':'Static local GN/data-API fixtures; only selected Cycles CPU renders checked. No cross-version/semantic identity certification.',
            'mandatory_conditions':conditions,'source_sha256':hashes,'claims':normalized,
            'detail_notes':'SCATTER_READING.md','pitfalls_and_checks':'SCATTER_PITFALLS.md'})
    return {'schema_version':'1.0-draft','batch':'06B','status':'local_metadata_only_no_server',
        'coverage':'Only three new 06B cards; separate 06A registry has three more. Remaining cards not normalized.',
        'alias_status':'Project vocabulary, not model/retrieval-quality evaluated.','entries':entries}


if __name__=='__main__':
    data=build();checks=validate(data)
    for name,value in [('scatter_recipe_metadata_v1.json',data),('evidence/scatter_metadata_validation_v1.json',checks)]:
        (HERE/name).write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(checks,indent=2))
