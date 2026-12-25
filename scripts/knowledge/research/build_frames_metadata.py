"""Normalize 07B cards using compact frame/sampling summaries and explicit scope."""
import json
from pathlib import Path
from build_layout_metadata import validate, sha, HERE, ROOT


def build():
    base='evidence/frames_summary_5_2_0.json#/'
    render='evidence/frames_renders_5_2_0.json#/records/'
    def claim(cid,text,ref,extra=None,visual=False):
        value={'id':cid,'statement':text,'documented':False,'api_checked':True,
            'numerically_checked':True,'visually_checked':visual,'evidence_ref':base+ref}
        if extra:value['supporting_evidence_refs']=extra
        return value
    from checkpoint_frames import PAGES
    hashes={p:json.loads((ROOT/'runs/manual_5_2/pages'/Path(p).with_suffix('.json')).read_text(encoding='utf-8'))['source_sha256'] for p in PAGES}
    specs=[
        ('curve_spacing',['resample','curve to points','spacing','resolution','field context'],
         ['再サンプリング','等間隔','点が偏る','制御点と評価点'],
         ['Point count is correct but placement changes with resolution','Length target differs from actual spacing'],
         ['One open POLY/Bezier fixture; Count/Length sample approximate evaluated path, not exact analytic arc distances.',
          'Field capture before resampling is not equivalent to evaluating a field in the new point context; no sampling renders.'],
         [claim('sampling-contract','On the 1.2 m line, Count=7 gave .2 m steps while Length=.35 gave four samples at .4 m.', 'sampling'),
          claim('upstream-resolution','Same Bezier Count=13 moved sample locations by up to .03147 m between source resolutions 2/32.', 'sampling/low_high_count_max_position_difference'),
          claim('control-field-context','Captured/interpolated control tangents differed from direct sampled tangents and were not all unit length.', 'control_tangent_capture')]),
        ('curve_aligned_parts',['curve frame','rotation','tangent','normal','tilt','instances'],
         ['曲線に沿う向き','接線','法線','ねじれ','部品の向き'],
         ['Parts follow positions but keep world orientation','Parts roll to an unintended face'],
         ['Prototype local Z follows tangent, X follows normal in the tested Rotation connection; model axes/origin deliberately.',
          'Open nondegenerate path only; no universal no-flip, closed-seam, exact-vertical or custom-normal transform certificate.'],
         [claim('frame-axes','Connected Rotation matched local Z/T and X/N; disconnected control retained positions but failed frame alignment.',
             'cases/frames_minimum/metrics',extra=[base+'cases/frames_unaligned/metrics',render+'0',render+'3'],visual=True),
          claim('tilt-frame','pi/2 tilt left positions/tangents unchanged and turned the sampled normal frame approximately a quarter turn.',
             'tilt_comparison',extra=[render+'0',render+'2'],visual=True),
          claim('normal-method-roll','Minimum Twist and Z Up changed sampled roll with unchanged positions on the selected 3D path.',
             'normal_mode_comparison',extra=[render+'0',render+'1'],visual=True)]),
    ]
    entries=[]
    for rid,tags,aliases,symptoms,conditions,claims in specs:
        entries.append({'id':rid,'card':'cards/'+rid+'.md','card_sha256':sha(HERE/'cards'/f'{rid}.md'),
            'tags':tags,'japanese_aliases':aliases,'symptoms':symptoms,'target_manual_version':'5.2',
            'tested_runtime':'5.2.0 LTS','tested_engine':'CYCLES',
            'mechanism_probe_engine_scope':'14 numeric sampling/frame cases; four Cycles CPU live-instance renders. Sampling/field-capture/Free cases numeric-only.',
            'mandatory_conditions':conditions,'source_sha256':hashes,'claims':claims,
            'detail_notes':'CURVE_FRAMES_READING.md','pitfalls_and_checks':'CURVE_FRAMES_PITFALLS.md'})
    return {'schema_version':'1.0-draft','batch':'07B','status':'local_metadata_only_no_server',
        'coverage':'Two new records; total 22 of 53 cards normalized across nine registries.',
        'alias_status':'Project vocabulary, not model/retrieval-quality evaluated.','entries':entries}


if __name__=='__main__':
    data=build();checks=validate(data,expected_records=2)
    for name,value in [('frames_recipe_metadata_v1.json',data),('evidence/frames_metadata_validation_v1.json',checks)]:
        (HERE/name).write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(checks,indent=2))
