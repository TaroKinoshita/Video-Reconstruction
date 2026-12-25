"""07C local recipe metadata with straight-interval and source/version conditions."""
import json
from pathlib import Path
from build_layout_metadata import validate, sha, HERE, ROOT


def build():
    from checkpoint_trim import PAGES
    base='evidence/trim_summary_5_2_0.json#/'
    render='evidence/trim_renders_5_2_0.json#/records/'
    def claim(cid,text,ref,extra=None,visual=False):
        value={'id':cid,'statement':text,'documented':False,'api_checked':True,
            'numerically_checked':True,'visually_checked':visual,'evidence_ref':base+ref}
        if extra:value['supporting_evidence_refs']=extra
        return value
    hashes={p:json.loads((ROOT/'runs/manual_5_2/pages'/Path(p).with_suffix('.json')).read_text(encoding='utf-8'))['source_sha256'] for p in PAGES}
    specs=[
        ('curve_fixed_intervals',['trim','spacing','count','per-spline length','remainder'],
         ['等間隔','指定間隔','端の余り','スプライン長'],
         ['Length target does not give desired spacing','Different splines get inconsistent intervals'],
         ['Positive step, straight open POLY splines, unit scale/local metres; 2e-6 m tolerance, not arbitrary analytic arc distances.',
          'Capture per-spline interval count before trim, use explicit Count and omit tail; threshold/animation/general input policy pending.'],
         [claim('trim-explicit-count','Trimming to 1.05 m then Count=4 gave .35 m steps; raw Length=.35 gave .4 m on same 1.2 m line.',
             'cases/exact_120',extra=[base+'cases/line_length_raw',render+'0',render+'1'],visual=True),
          claim('per-spline-domain','Per-spline lengths gave .35 m steps on 1.2/.8 m lines; global 2 m length gave .24/.16 m steps.',
             'cases/multi_exact',extra=[base+'cases/multi_global_wrong']),
          claim('count-boundary','Length crossing 1.4 m added one sample; short .2 m source yielded one start point in the tested policy.',
             'cases/exact_boundary_above',extra=[base+'cases/exact_boundary_below',base+'cases/exact_short'])]),
        ('curve_direction_seam',['reverse','trim','cyclic','seam','endpoint','profile winding'],
         ['反転','閉じた曲線','継ぎ目','端点','法線反転'],
         ['Opening curve changes trimmed portion','Endpoint Selection selects controls on a closed loop'],
         ['Selected cyclic square trimmed to open section despite source unsupported warning; preserve tested version/fixture scope.',
          'Direction/order, cyclic topology and control endpoint selection are separate; general wrapped/seam/Bezier/NURBS cases pending.'],
         [claim('cyclic-operation-order','Direct cyclic trim and Open-then-Trim produced different open sections and lengths in the square fixture.',
             'cases/cyclic_trim',extra=[base+'cases/open_then_trim',render+'2',render+'3'],visual=True),
          claim('cyclic-endpoints','Default Endpoint Selection selected first/last control points even on cyclic=true square.',
             'cases/cyclic_raw'),
          claim('profile-winding','Profile reversal preserved sorted positions and boundary counts but flipped signed volume for the simple capped sweep.',
             'profile_reversal')]),
    ]
    entries=[]
    for rid,tags,aliases,symptoms,conditions,claims in specs:
        entries.append({'id':rid,'card':'cards/'+rid+'.md','card_sha256':sha(HERE/'cards'/f'{rid}.md'),
            'tags':tags,'japanese_aliases':aliases,'symptoms':symptoms,'target_manual_version':'5.2',
            'tested_runtime':'5.2.0 LTS','tested_engine':'CYCLES',
            'mechanism_probe_engine_scope':'21 numeric POLY cases and two profile orientation controls; four Cycles CPU renders. Boundary/reverse/multi-spline/profile checks numeric-only.',
            'mandatory_conditions':conditions,'source_sha256':hashes,'claims':claims,
            'detail_notes':'CURVE_TRIM_READING.md','pitfalls_and_checks':'CURVE_TRIM_PITFALLS.md'})
    return {'schema_version':'1.0-draft','batch':'07C','status':'local_metadata_only_no_server',
        'coverage':'Two new records; total 24 of 55 cards normalized across ten registries.',
        'alias_status':'Project vocabulary, not model/retrieval-quality evaluated.','entries':entries}


if __name__=='__main__':
    data=build();checks=validate(data,expected_records=2)
    for name,value in [('trim_recipe_metadata_v1.json',data),('evidence/trim_metadata_validation_v1.json',checks)]:
        (HERE/name).write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(checks,indent=2))
