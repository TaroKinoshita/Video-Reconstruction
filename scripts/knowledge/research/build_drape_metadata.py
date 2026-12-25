"""Normalize three 08A Cloth cards; reuse local metadata/reference validation."""
import json
from pathlib import Path
from build_layout_metadata import validate, sha, HERE, ROOT
from checkpoint_materials import write


def build():
    specs=[
        ('tablecloth_drape',['cloth','drape','collision','tablecloth'],['テーブルクロス','布の衝突','布が貫通'],
         ['Cloth passes through support','Contact margins make cloth float','Tablecloth looks like a flat sheet'],
         ['Nonpenetrating initial mesh, Cloth participation and a separate mesh collider are required in the tested setup.',
          'Sequential positive frames and explicit render scene/context; self-collision was off and material values are not calibrated presets.'],
         ['physics/cloth/introduction','physics/cloth/settings/physical_properties','physics/cloth/settings/collisions','physics/collision','modeling/modifiers/physics/cloth'],
         [('object-contact-control','Enabled contact kept the selected center above the .7 m table; disabled contact fell below its top.',True,True,True,'probe:collision'),
          ('per-vertex-mass','The runtime mass property describes each Cloth vertex, not fabric area density.',True,False,False,'rna:settings/mass')]),
        ('pinned_cloth_panel',['pin','vertex group','cloth','support'],['布の固定','ピン留め','固定点が落ちる'],
         ['Cloth falls away from intended support','Pin assignment does not affect the cloth'],
         ['Assign current vertex group name and explicit weights; ordinary full-weight static edge pins only are verified.',
          'Animated zero-to-nonzero goals, character modifiers and moving pins require separate evidence.'],
         ['physics/cloth/settings/shape','physics/cloth/settings/property_weights','physics/cloth/examples'],
         [('full-weight-edge','The tested full-weight pin row stayed fixed at frame 24.',True,True,False,'probe:pin'),
          ('pin-render-control','The corrected frame-36 pinned control visibly retains its support attachment.',False,False,True,'render:records/3')]),
        ('cloth_cache_static_pose',['cache','bake','frame','static mesh','render context'],['布のキャッシュ','静的化','計算とレンダーの不一致'],
         ['Jumped frame has an inexact cloth pose','Render shows initial cloth despite evaluated deformation','Baked flag mistaken for fresh output'],
         ['Explicit cache start/end, sequential evaluation, exact scene/frame/render context and configuration provenance.',
          'Memory-only unsaved local fixture; disk/persistence/library/animated-mesh preservation are not certified.'],
         ['physics/cloth/settings/cache','physics/particles/emitter/cache','physics/baking'],
         [('memory-bake-free','A scoped unsaved memory cache was protected, freed and recomputed under the checked reset sequence.',False,True,False,'probe:memory_bake'),
          ('jump-inexact','Jumping 1 to 24 set frame-skip/inexact cache state in this fixture.',True,True,False,'probe:jump'),
          ('static-pose-match','Selected evaluated static extraction matched vertices and corrected final rendered pose.',False,True,True,'render:freeze_comparison')]),
    ]
    entries=[]
    files={'probe':'drape_probe_5_2_0.json','render':'drape_renders_5_2_0.json','rna':'drape_rna_5_2_0.json'}
    for rid,tags,aliases,symptoms,conditions,pages,claims in specs:
        hashes={}
        for rel in pages:
            page=rel+'.html';extracted=json.loads((ROOT/'runs/manual_5_2/pages'/Path(page).with_suffix('.json')).read_text(encoding='utf-8'))
            hashes[page]=extracted['source_sha256']
        normalized=[]
        for cid,statement,documented,numeric,visual,pointer in claims:
            kind,section=pointer.split(':',1)
            claim={'id':cid,'statement':statement,'documented':documented,'api_checked':True,
                'numerically_checked':numeric,'visually_checked':visual,'evidence_ref':'evidence/'+files[kind]+'#/'+section}
            if cid=='static-pose-match':claim['supporting_evidence_refs']=['evidence/drape_probe_5_2_0.json#/memory_bake']
            if cid=='object-contact-control':claim['supporting_evidence_refs']=['evidence/drape_probe_5_2_0.json#/no_collision','evidence/drape_renders_5_2_0.json#/records/1','evidence/drape_renders_5_2_0.json#/records/2']
            normalized.append(claim)
        entries.append({'id':rid,'card':'cards/'+rid+'.md','card_sha256':sha(HERE/'cards'/f'{rid}.md'),
            'tags':tags,'japanese_aliases':aliases,'symptoms':symptoms,'target_manual_version':'5.2',
            'tested_runtime':'5.2.0 LTS','tested_engine':'CYCLES',
            'mechanism_probe_engine_scope':'Small local actual Cloth/memory-cache probes; selected Cycles CPU renders. Self-collision/pressure/disk/characters not certified.',
            'mandatory_conditions':conditions,'source_sha256':hashes,'claims':normalized,
            'detail_notes':'DRAPE_READING.md','pitfalls_and_checks':'DRAPE_PITFALLS.md'})
        if rid == 'tablecloth_drape':
            entries[-1]['search_phrases'] = ['tablecloth looks like a flat sheet', 'tablecloth clips through table']
    return {'schema_version':'1.0-draft','batch':'08A','status':'local_metadata_only_no_server',
        'coverage':'Three new 08A cards; six other records in 06A/06B registries, 31 remaining cards not normalized.',
        'alias_status':'Project vocabulary, not model/retrieval-quality evaluated.','entries':entries}


if __name__=='__main__':
    data=build();checks=validate(data)
    for name,value in [('drape_recipe_metadata_v1.json',data),('evidence/drape_metadata_validation_v1.json',checks)]:
        write(HERE/name, value)
    print(json.dumps(checks,indent=2))
