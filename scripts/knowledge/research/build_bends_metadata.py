"""Local 07D primitive/fillet metadata, preserving numeric-only and repair scopes."""
import json
from pathlib import Path
from build_layout_metadata import validate, sha, HERE, ROOT


def build():
    from checkpoint_bends import PAGES
    base='evidence/bends_summary_5_2_0.json#/'
    render='evidence/bends_renders_5_2_0.json#/records/'
    def claim(cid,text,ref,extra=None,visual=False):
        value={'id':cid,'statement':text,'documented':False,'api_checked':True,
            'numerically_checked':True,'visually_checked':visual,'evidence_ref':base+ref}
        if extra:value['supporting_evidence_refs']=extra
        return value
    hashes={p:json.loads((ROOT/'runs/manual_5_2/pages'/Path(p).with_suffix('.json')).read_text(encoding='utf-8'))['source_sha256'] for p in PAGES}
    specs=[
        ('rounded_curve_path',['fillet','arc','bend radius','clearance','zero-length edge'],
         ['角を丸める','曲げ半径','円弧','フィレット','継ぎ目の乱れ'],
         ['Bend still faceted','Limit Radius leaves a seam','Bezier mode does not gain samples'],
         ['Path bend radius and section radius are separate; selected local-space corner fixtures only.',
          'Limit Radius did not guarantee clean sweep; inspect zero edges/clearance. Bezier mode requires actual source-type checks.'],
         [claim('poly-count','Higher Poly Fillet Count rounded the rendered corner silhouette with fixed profile radius.',
             'cases/fillet_poly_high',extra=[base+'cases/fillet_poly_low',render+'0',render+'1'],visual=True),
          claim('limiter-and-clearance','Limit Radius removed backtracking but left a zero edge/seam; .18 m radius removed selected defects.',
             'cases/fillet_limit_on',extra=[base+'cases/fillet_limit_off',base+'cases/fillet_radius_fit',render+'2',render+'3',render+'4'],visual=True),
          claim('source-type','Bezier-mode Poly input stayed four-point Poly; actual Bezier input evaluated to 5/19 points at resolutions 2/16.',
             'cases/fillet_poly_source_bezier_mode',extra=[base+'cases/fillet_bezier_low',base+'cases/fillet_bezier_high'])]),
        ('controlled_bezier_path',['bezier','handles','offset','quadratic','nonplanar path'],
         ['ベジェ','ハンドル位置','オフセット','曲線が膨らむ'],
         ['Correct endpoints but wrong bulge','Curve does not pass through middle control'],
         ['Position and Offset handles use different coordinate conventions; node-local coordinates, no general transform proof.',
          'Cubic/quadratic/Arc controls numeric-only, no branch/junction/animation certificate.'],
         [claim('handle-equivalence','Equivalent Position/Offset handles matched exactly; reusing absolute End Handle as offset overshot x.',
             'analytic_checks/position_offset_max_difference',extra=[base+'cases/bezier_offset_wrong']),
          claim('cubic-3d','Despite source 2D wording, tested handles produced a nonplanar path matching cubic formula.',
             'analytic_checks/cubic_max_distance_from_start_mid_end_plane',extra=[base+'analytic_checks/cubic_max_formula_error']),
          claim('quadratic-control','Quadratic samples matched the quadratic formula rather than interpolating the supplied Middle control.',
             'analytic_checks/quadratic_max_formula_error',extra=[base+'cases/quadratic_high'])]),
    ]
    entries=[]
    for rid,tags,aliases,symptoms,conditions,claims in specs:
        entries.append({'id':rid,'card':'cards/'+rid+'.md','card_sha256':sha(HERE/'cards'/f'{rid}.md'),
            'tags':tags,'japanese_aliases':aliases,'symptoms':symptoms,'target_manual_version':'5.2',
            'tested_runtime':'5.2.0 LTS','tested_engine':'CYCLES',
            'mechanism_probe_engine_scope':'21 numeric primitive/fillet cases; five Cycles CPU Poly-fillet renders including smaller-radius repair. Other controls numeric-only.',
            'mandatory_conditions':conditions,'source_sha256':hashes,'claims':claims,
            'detail_notes':'CURVE_BENDS_READING.md','pitfalls_and_checks':'CURVE_BENDS_PITFALLS.md'})
    return {'schema_version':'1.0-draft','batch':'07D','status':'local_metadata_only_no_server',
        'coverage':'Two new records; total 26 of 57 cards normalized across eleven registries.',
        'alias_status':'Project vocabulary, not model/retrieval-quality evaluated.','entries':entries}


if __name__=='__main__':
    data=build();checks=validate(data,expected_records=2)
    for name,value in [('bends_recipe_metadata_v1.json',data),('evidence/bends_metadata_validation_v1.json',checks)]:
        (HERE/name).write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(checks,indent=2))
