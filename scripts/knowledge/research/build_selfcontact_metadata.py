"""Normalize two 08B cards with conditional self-contact/physics-mask evidence."""
import json
from pathlib import Path
from build_layout_metadata import validate, sha, HERE, ROOT


def build():
    manifest=json.loads((HERE/'evidence/selfcontact_renders_5_2_0.json').read_text(encoding='utf-8'))
    def image(case,view='front'):
        index=next(i for i,r in enumerate(manifest['records']) if r['case']==case and r['view']==view)
        return 'evidence/selfcontact_renders_5_2_0.json#/records/'+str(index)
    def claim(cid,statement,pointer,visual=False,extra=None):
        value={'id':cid,'statement':statement,'documented':False,'api_checked':True,'numerically_checked':True,
            'visually_checked':visual,'evidence_ref':'evidence/selfcontact_probe_5_2_0.json#/'+pointer}
        if extra:value['supporting_evidence_refs']=extra
        return value
    specs=[
        ('cloth_self_contact',['cloth','self collision','fold','quality','distance','exclusion'],['自己衝突','布の重なり','折り目の貫通'],
         ['Upper layer ends below lower layer','Wide contact distance inflates fold','Plausible fold still has geometric crossings'],
         ['One pinned planar lower panel/connected return flap, fixed local static geometry; no external collider or general collision certification.',
          'Keep both step/iteration budgets, exclusion membership, raw geometry and distance/mesh scale; conditional samples are not global clearances.'],
         ['physics/cloth/settings/collisions.html'],
         [claim('self-region-order','Selected upper-footprint samples stayed above the pinned panel with regular self-contact, while Off ended below it.',
             'cases',True,[image('self_on'),image('self_off')]),
          claim('wide-fold-response','Wide self distance strongly lifted/crumpled this fold; changed footprint means are not matched-population clearance.',
             'cases/self_wide',True,[image('self_wide','overview'),image('self_on','overview')]),
          claim('joint-budget-crossings','Joint low budgets produced 13 upper-edge/lower-panel intersections; the isolated low-budget controls had none in the sampled frame.',
             'cases',True,[image('self_low_quality','side')]),
          claim('full-exclusion-off-match','Full-weight whole-mesh exclusion matched the Off final vertex positions exactly.',
             'exclude_vs_off_max_vertex_error',True,[image('self_excluded')])]),
        ('physics_vertex_groups',['vertex group','membership','weight','lock','normalization','pin'],['頂点グループ','重み','物理マスク'],
         ['Unrelated physics masks change after normalization','Locked group changes through Python','Zero weight confused with missing membership'],
         ['Physics pin/exclusion roles are separate from bone-deform normalization; consumer semantics determine how weights matter.',
          'Direct data-API tests do not certify every UI/operator/modifier; partial and zero-weight exclusion behavior is not tested.'],
         ['modeling/meshes/properties/vertex_groups/'+p+'.html' for p in ['introduction','vertex_groups','assigning_vertex_group','vertex_weights']],
         [claim('independent-group-sum','One vertex accepted weights 1 in two independent groups, with total 2.','vertex_groups'),
          claim('zero-versus-removed','Stored zero weight read back as 0; removed membership raised a lookup error without deleting vertices.','vertex_groups'),
          claim('lock-api-scope','Direct Python add changed the stored weight to .25 while lock_weight remained true.','vertex_groups'),
          claim('cloth-reference-rename','This Cloth pin reference followed group rename; no universal modifier rename behavior is inferred.','vertex_groups')]),
    ]
    entries=[]
    for rid,tags,aliases,symptoms,conditions,pages,claims in specs:
        hashes={}
        for page in pages:
            extracted=json.loads((ROOT/'runs/manual_5_2/pages'/Path(page).with_suffix('.json')).read_text(encoding='utf-8'))
            hashes[page]=extracted['source_sha256']
        entries.append({'id':rid,'card':'cards/'+rid+'.md','card_sha256':sha(HERE/'cards'/f'{rid}.md'),
            'tags':tags,'japanese_aliases':aliases,'symptoms':symptoms,'target_manual_version':'5.2',
            'tested_runtime':'5.2.0 LTS','tested_engine':'CYCLES',
            'mechanism_probe_engine_scope':'One connected raw Cloth fold plus local group data API; selected static-pose Cycles CPU renders; no global/animated/physical calibration.',
            'mandatory_conditions':conditions,'source_sha256':hashes,'claims':claims,
            'detail_notes':'SELF_CONTACT_READING.md','pitfalls_and_checks':'SELF_CONTACT_PITFALLS.md'})
    return {'schema_version':'1.0-draft','batch':'08B','status':'local_metadata_only_no_server',
        'coverage':'Two 08B cards plus nine prior metadata records; 31 of 42 cards remain unnormalized.',
        'alias_status':'Project vocabulary, not model/retrieval-quality evaluated.','entries':entries}


if __name__=='__main__':
    data=build();checks=validate(data,expected_records=2)
    for name,value in [('selfcontact_recipe_metadata_v1.json',data),('evidence/selfcontact_metadata_validation_v1.json',checks)]:
        (HERE/name).write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(checks,indent=2))
