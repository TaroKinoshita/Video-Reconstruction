"""Local 09B retrieval metadata; no Browser/server/model-quality claims."""
import json
from pathlib import Path
from build_layout_metadata import validate, sha, HERE, ROOT


def build():
    base='evidence/catalog_persistence_5_2_0.json#/'
    def claim(cid,text,ref,extra=None,api=True):
        value={'id':cid,'statement':text,'documented':False,'api_checked':api,
            'numerically_checked':True,'visually_checked':False,'evidence_ref':base+ref}
        if extra:value['supporting_evidence_refs']=[base+r for r in extra]
        return value
    pages=['files/asset_libraries/catalogs.html','editors/asset_browser.html',
           'editors/preferences/asset_libraries.html','files/blend/packed_data.html']
    hashes={p:json.loads((ROOT/'runs/manual_5_2/pages'/Path(p).with_suffix('.json')).read_text(encoding='utf-8'))['source_sha256'] for p in pages}
    specs=[
        ('portable_textured_prop',['pack','texture','append','portability','missing image'],
         ['梱包','テクスチャが消える','画像パック','持ち運び'],
         ['Local geometry survives but image disappears','Packed linked data still cannot be edited'],
         ['One original static Mesh/material/FILE PNG fixture, not a complete dependency-packaging certificate.',
          'Fresh process and source/image-unavailable tests; image pixels checked, no renders.'],
         [claim('append-image-not-embedded','Unpacked Append kept geometry but lost external image pixels with both originals unavailable.', 'missing_source/append_external'),
          claim('explicit-image-persistence','Append plus explicit image packing kept geometry and the 4x4 red image after source/image removal.', 'missing_source/append_packed_image'),
          claim('packed-linked-boundary','load(link=True, pack=True) kept noneditable linked-packed geometry but not external PNG pixels.', 'missing_source/packed_library')]),
        ('asset_catalog_identity',['catalog','uuid','asset metadata','import policy'],
         ['カタログ','UUID','読み込み方式','アセット整理'],
         ['Folder layout mistaken for catalog identity','Catalog hint is empty or read-only'],
         ['CDF format and stored metadata checked; no Browser catalog display, assignment, save or merge test.',
          'One catalog UUID; import policy persisted but UI policy resolution not exercised.'],
         [claim('catalog-uuid-persistence','Stored catalog UUID survived independent opens and a separate CDF path rename.', 'after_source_change/append_packed_image/assets',extra=['baseline/append_packed_image/assets','catalog_before','catalog_after']),
          claim('preferred-method-persistence','Enabled preferred APPEND method survived a saved-file reopen; no UI behavior is inferred.', 'baseline/append_packed_image/assets')]),
    ]
    entries=[]
    for rid,tags,aliases,symptoms,conditions,claims in specs:
        entries.append({'id':rid,'card':'cards/'+rid+'.md','card_sha256':sha(HERE/'cards'/f'{rid}.md'),
            'tags':tags,'japanese_aliases':aliases,'symptoms':symptoms,'target_manual_version':'5.2',
            'tested_runtime':'5.2.0 LTS','tested_engine':'not applicable: fresh-process persistence, no renders',
            'mechanism_probe_engine_scope':'17 isolated background Blender processes; five fixtures, baseline/source-change/source-unavailable probes; numeric data/images only.',
            'mandatory_conditions':conditions,'source_sha256':hashes,'claims':claims,
            'detail_notes':'CATALOG_PACKING_READING.md','pitfalls_and_checks':'CATALOG_PACKING_PITFALLS.md'})
    return {'schema_version':'1.0-draft','batch':'09B','status':'local_metadata_only_no_server',
        'coverage':'Two new records; total 17 of 48 cards normalized across seven registries.',
        'alias_status':'Project vocabulary, not model/retrieval-quality evaluated.','entries':entries}


if __name__=='__main__':
    data=build();checks=validate(data,expected_records=2)
    for name,value in [('catalog_recipe_metadata_v1.json',data),('evidence/catalog_metadata_validation_v1.json',checks)]:
        (HERE/name).write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(checks,indent=2))
