"""Normalize 07A scope-specific curve claims with explicit source/runtime limits."""
import json
from pathlib import Path
from build_layout_metadata import validate, sha, HERE, ROOT


def build():
    base='evidence/curves_probe_5_2_0.json#/'
    render='evidence/curves_renders_5_2_0.json#/records/'
    def claim(cid,text,ref,extra=None,visual=False):
        value={'id':cid,'statement':text,'documented':False,'api_checked':True,
            'numerically_checked':True,'visually_checked':visual,'evidence_ref':base+ref}
        if extra:value['supporting_evidence_refs']=extra
        return value
    pages=['modeling/curves/properties/geometry.html','modeling/curves/properties/shape.html',
        'modeling/geometry_nodes/curve/operations/curve_to_mesh.html',
        'modeling/geometry_nodes/curve/write/set_curve_radius.html',
        'modeling/geometry_nodes/curve/primitives/curve_circle.html']
    hashes={p:json.loads((ROOT/'runs/manual_5_2/pages'/Path(p).with_suffix('.json')).read_text(encoding='utf-8'))['source_sha256'] for p in pages}
    specs=[
        ('tapered_stem',['taper','stem','rod','curve radius'],['テーパー','茎','先細り','太さ'],
         ['Taper is constant','Taper mode changes size unexpectedly'],
         ['One straight 1.2 m path and positive taper graph; fixture radii are not botanical presets.',
          'Descending X failed in both tested graph types despite source instruction; measure intended endpoint response.'],
         [claim('taper-modes','Override/Multiply/Add combined graph scale and point radii differently in the selected fixture.',
             'cases/legacy_taper_multiply/endpoint_rings',extra=[base+'cases/legacy_taper_override/endpoint_rings',base+'cases/legacy_taper_add/endpoint_rings',render+'2',render+'3'],visual=True),
          claim('taper-order','Ascending X varied section radius; descending order with the same coordinates stayed constant in both POLY and Bezier controls.', 'taper_controls')]),
        ('profile_trim',['trim','profile','tilt','bevel object'],['縁取り','モールディング','断面','傾き'],
         ['Trim section faces wrong direction','Profile modifiers do not affect sweep'],
         ['Straight legacy Curve with a rectangular local-XY profile; no trim render or arbitrary frame certification.',
          'Legacy bevel ignored evaluated profile modifier; end-to-end GN workaround remains unimplemented.'],
         [claim('profile-tilt','pi/2 point tilt swapped rectangular section x/y widths.',
             'cases/legacy_profile_tilt/endpoint_rings',extra=[base+'cases/legacy_profile/endpoint_rings']),
          claim('profile-modifier-ignore','Sweep coordinates matched the unmodified-profile control exactly, although the profile evaluated mesh moved +.2 m in x.',
             'profile_modifier_path_exact_match',extra=[base+'cases/legacy_profile_modifier/profile_modifier_evaluated'])]),
        ('gn_profile_sweep',['curve to mesh','radius field','scale','caps'],['カーブをメッシュに','半径が効かない','断面スケール','端面'],
         ['Set Curve Radius has no size effect','Fill Caps does not close an open profile'],
         ['Current built-in Curve to Mesh Scale=1 did not implicitly use stored radius; explicitly connect the intended field.',
          'One straight path and circle/open profile; no arbitrary solid, branches, UV/material or interpolation guarantee.'],
         [claim('explicit-radius-field','Stored radius .5 left Scale=1 output at .08 m; Radius -> Scale produced .04 m in the fixture.',
             'cases/gn_radius_field',extra=[base+'cases/gn_radius_half',base+'cases/gn_set_radius_half',render+'4',render+'5'],visual=True),
          claim('profile-and-caps','Cyclic Circle+caps had zero boundary/nonmanifold edges; open profile stayed open, and no profile emitted a loose edge.',
             'cases/gn_open_profile',extra=[base+'cases/gn_default',base+'cases/gn_no_profile'])]),
    ]
    entries=[]
    for rid,tags,aliases,symptoms,conditions,claims in specs:
        entries.append({'id':rid,'card':'cards/'+rid+'.md','card_sha256':sha(HERE/'cards'/f'{rid}.md'),
            'tags':tags,'japanese_aliases':aliases,'symptoms':symptoms,'target_manual_version':'5.2',
            'tested_runtime':'5.2.0 LTS','tested_engine':'CYCLES',
            'mechanism_probe_engine_scope':'20 numeric cases, 4 taper-order controls, welded-cap copy, 6 Cycles CPU renders. Trim/tilt/modifier controls numeric-only.',
            'mandatory_conditions':conditions,'source_sha256':hashes,'claims':claims,
            'detail_notes':'CURVE_SWEEP_READING.md','pitfalls_and_checks':'CURVE_SWEEP_PITFALLS.md'})
    return {'schema_version':'1.0-draft','batch':'07A','status':'local_metadata_only_no_server',
        'coverage':'Three new records; total 20 of 51 cards normalized across eight registries.',
        'alias_status':'Project vocabulary, not model/retrieval-quality evaluated.','entries':entries}


if __name__=='__main__':
    data=build();checks=validate(data,expected_records=3)
    for name,value in [('curves_recipe_metadata_v1.json',data),('evidence/curves_metadata_validation_v1.json',checks)]:
        (HERE/name).write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(checks,indent=2))
