"""Local 07E metadata distinguishes data grouping, path connectivity and controls."""
import json
from pathlib import Path
from build_layout_metadata import validate, sha, HERE, ROOT


def build():
    from checkpoint_join import PAGES, STRUCTURE
    base='evidence/join_summary_5_2_0.json#/'
    render='evidence/join_renders_5_2_0.json#/records/'
    def claim(cid,text,ref,extra=None,visual=False):
        value={'id':cid,'statement':text,'documented':False,'api_checked':True,
            'numerically_checked':True,'visually_checked':visual,'evidence_ref':base+ref}
        if extra:value['supporting_evidence_refs']=extra
        return value
    hashes={p:json.loads((ROOT/'runs/manual_5_2/pages'/Path(p).with_suffix('.json')).read_text(encoding='utf-8'))['source_sha256'] for p in PAGES+[STRUCTURE]}
    specs=[
        ('connected_curve_path',['join','weld','merge by distance','mesh to curve','branch topology'],
         ['曲線の接続','端点の溶接','同じ場所でもつながらない','分岐'],
         ['Joined curves still have internal seam','Welded branch splits into separate splines'],
         ['Only intended same-prop endpoints should be welded; source Bezier control retention and attribute policy remain explicit responsibilities.',
          'Selected POLY mesh-bridge test only; no smooth branch, hollow-wall, arbitrary curved/closed or surface-union certificate.'],
         [claim('group-vs-connect','Join retained two coincident splines; selected mesh All-merge bridge gave one connected spline and removed the selected rendered seam.',
             'connectivity/join_mesh_all',extra=[base+'connectivity/join_curves',render+'0',render+'1'],visual=True),
          claim('branch-split','Degree-three welded mesh became three separate splines on Mesh to Curve.', 'connectivity/join_branch'),
          claim('eligibility-and-distance','Connected mode and one-side selection did not join loose parts; small gap merged while larger gap remained.',
             'connectivity/join_one_side',extra=[base+'connectivity/join_mesh_connected',base+'connectivity/join_gap_small',base+'connectivity/join_gap_large'])]),
        ('bezier_handle_controls',['bezier handles','auto aligned','free vector','position field','handle selection'],
         ['ハンドル制御','片側を動かすと反対側も動く','位置入力が効かない','自動とフリー'],
         ['One-side handle edit changes opposite side','Assigned Position default does not give intended constant'],
         ['Read back both handle positions/types after edits; Auto/Aligned coupling differs from Free/Vector behavior.',
          'Explicit Position field link tested; local translation only, no general rotation/scale/stack or continuity guarantee.'],
         [claim('visible-type','Auto and Vector controls produced different evaluated and rendered curve shapes.',
             'handles/handles_auto',extra=[base+'handles/handles_vector',render+'2',render+'3'],visual=True),
          claim('post-edit-types','Auto left edit changed both sides to ALIGN and moved right; Vector left edit became FREE, right stayed VECTOR; Free kept the opposite position.',
             'handles/handles_auto_offset',extra=[base+'handles/handles_vector_offset',base+'handles/handles_free_offset']),
          claim('implicit-position','Explicit constant Position plus original relative Offset matched the intended old-context sum; unlinked default assignment did not.',
             'handle_checks',extra=[base+'handles/handles_simultaneous',base+'handles/handles_simultaneous_default'])]),
    ]
    entries=[]
    for rid,tags,aliases,symptoms,conditions,claims in specs:
        entries.append({'id':rid,'card':'cards/'+rid+'.md','card_sha256':sha(HERE/'cards'/f'{rid}.md'),
            'tags':tags,'japanese_aliases':aliases,'symptoms':symptoms,'target_manual_version':'5.2',
            'tested_runtime':'5.2.0 LTS','tested_engine':'CYCLES',
            'mechanism_probe_engine_scope':'21 numeric joining/mesh/handle cases; four Cycles CPU renders. Branch/gaps/attributes/order/default/offset/translation controls numeric-only.',
            'mandatory_conditions':conditions,'source_sha256':hashes,'claims':claims,
            'detail_notes':'CURVE_JOIN_READING.md','pitfalls_and_checks':'CURVE_JOIN_PITFALLS.md'})
    return {'schema_version':'1.0-draft','batch':'07E','status':'local_metadata_only_no_server',
        'coverage':'Two new records; total 28 of 59 cards normalized across twelve registries.',
        'alias_status':'Project vocabulary, not model/retrieval-quality evaluated.','entries':entries}


if __name__=='__main__':
    data=build();checks=validate(data,expected_records=2)
    for name,value in [('join_recipe_metadata_v1.json',data),('evidence/join_metadata_validation_v1.json',checks)]:
        (HERE/name).write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(checks,indent=2))
