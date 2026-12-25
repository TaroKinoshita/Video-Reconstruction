"""Normalize two 08C cards with compact metric references, not raw vertex dumps."""
import json
from pathlib import Path
from build_layout_metadata import validate, sha, HERE, ROOT


def build():
    manifest=json.loads((HERE/'evidence/cushion_renders_5_2_0.json').read_text(encoding='utf-8'))
    def image(case,view='front'):
        index=next(i for i,r in enumerate(manifest['records']) if r['case']==case and r['view']==view)
        return 'evidence/cushion_renders_5_2_0.json#/records/'+str(index)
    def claim(cid,statement,ref,numeric=True,visual=False,documented=False,extra=None):
        item={'id':cid,'statement':statement,'documented':documented,'api_checked':True,
            'numerically_checked':numeric,'visually_checked':visual,'evidence_ref':ref}
        if extra:item['supporting_evidence_refs']=extra
        return item
    probe='evidence/cushion_probe_5_2_0.json#/'
    render='evidence/cushion_renders_5_2_0.json#/'
    specs=[
        ('pressure_cushion',['cushion','pressure','closed mesh','target volume'],['クッション','圧力','目標体積'],
         ['Pressure target change has no effect','Volume matches but cushion shape differs'],
         ['Known closed oriented seam-pinned shell, zero gravity/24-frame fixture; no foam/fluid/contact/material calibration.',
          'Return automatic/custom volume mode with target value. Raw metrics precede display subdivision and floor offset.'],
         ['physics/cloth/settings/physical_properties.html','modeling/meshes/editing/edge/subdivide.html',
          'modeling/meshes/editing/face/grid_fill.html','modeling/meshes/editing/face/fill.html'],
         [claim('pressure-shape-response','Regular pressure changed the selected shell shape; strong uniform pressure did not conserve the initial signed volume.',
             render+'numeric_case_summary',visual=True,extra=[image('pressure_on'),image('pressure_strong')]),
          claim('inactive-target-mode','Changing stored target volume while automatic mode remained active produced identical final vertices.',
             probe+'inactive_target_change_max_vertex_error',documented=True,
             extra=[probe+'cases/pressure_auto_target_changed/settings',probe+'cases/pressure_on/settings']),
          claim('custom-auto-shape-difference','Custom measured initial target and solver-auto reference produced similar signed volumes but different corresponding vertices.',
             probe+'custom_vs_auto_max_vertex_difference',extra=[render+'numeric_case_summary']),
          claim('closed-fixture-topology','The base cube-derived shell had 386 vertices/384 quads, no boundary/nonmanifold edges and positive signed volume.',
             probe+'cases/pressure_off/initial_topology')]),
        ('cloth_internal_springs',['internal springs','eligibility','normal','length','cushion stiffness'],['内部ばね','作成距離','ばねが効かない'],
         ['Enabled internal springs have no effect','Pressure cushion stays too box-like'],
         ['Creation length/diversion/normal rules and stiffness matter together; actual spring count/connectivity was not inspected.',
          'Selected zero-gravity closed shell only; no weighted spring groups, physical filling or cross-topology calibration.'],
         ['physics/cloth/settings/physical_properties.html'],
         [claim('internal-response','The .2 m eligible-length control changed geometry and reduced raw height compared with the no-spring pressure control.',
             probe+'internal_vs_no_springs_max_vertex_difference',visual=True,
             extra=[render+'numeric_case_summary',image('pressure_internal','side')]),
          claim('short-limit-match','The .04 m creation limit matched final no-spring vertices exactly in this shell; no universal spring-count conclusion follows.',
             probe+'short_springs_vs_no_springs_max_vertex_error',extra=[probe+'cases/pressure_short_springs/settings']),
          claim('unlimited-length-doc','The source/RNA describes zero maximum creation length as unlimited; enabled zero-length behavior was not tested.',
             'evidence/cushion_rna_5_2_0.json#/properties/internal_spring_max_length',numeric=False,documented=True)]),
    ]
    entries=[]
    for rid,tags,aliases,symptoms,conditions,pages,claims in specs:
        hashes={}
        for page in pages:
            data=json.loads((ROOT/'runs/manual_5_2/pages'/Path(page).with_suffix('.json')).read_text(encoding='utf-8'))
            hashes[page]=data['source_sha256']
        entries.append({'id':rid,'card':'cards/'+rid+'.md','card_sha256':sha(HERE/'cards'/f'{rid}.md'),
            'tags':tags,'japanese_aliases':aliases,'symptoms':symptoms,'target_manual_version':'5.2',
            'tested_runtime':'5.2.0 LTS','tested_engine':'CYCLES',
            'mechanism_probe_engine_scope':'One zero-gravity seam-pinned closed shell; selected frozen-pose Cycles CPU renders. Compact summaries reference full raw geometry only on demand.',
            'mandatory_conditions':conditions,'source_sha256':hashes,'claims':claims,
            'detail_notes':'CUSHION_READING.md','pitfalls_and_checks':'CUSHION_PITFALLS.md'})
    return {'schema_version':'1.0-draft','batch':'08C','status':'local_metadata_only_no_server',
        'coverage':'Two 08C cards plus eleven prior records; 31 of 44 cards remain unnormalized.',
        'alias_status':'Project vocabulary, not model/retrieval-quality evaluated.','entries':entries}


if __name__=='__main__':
    data=build();checks=validate(data,expected_records=2)
    for name,value in [('cushion_recipe_metadata_v1.json',data),('evidence/cushion_metadata_validation_v1.json',checks)]:
        (HERE/name).write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(checks,indent=2))
