"""Normalize three new recipe metadata records; no retrieval server/model calls."""
import json
from pathlib import Path
from hashlib import sha256
from jsonschema import Draft202012Validator

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def sha(path):
    return sha256(path.read_bytes()).hexdigest()


def build():
    specs = [
        ('hinged_door',['door','hinge','origin','pivot'],['ドア','蝶番','回転中心'],
         ['Door moves away from frame when opened'],
         ['Use unique local mesh before rebasing coordinates.',
          'Origin helper is tested unparented; constraints, shape keys and singular transforms are outside scope.'],
         ['scene_layout/object/origin.html','scene_layout/object/properties/transforms.html'],
         [('origin-rebase-world-shape','Unique unparented mesh origin rebase preserved world vertices within 1e-5 Blender unit.',True,False,'origin'),
          ('door-hinge-visual','The hinge-origin control keeps the leaf attached differently from center rotation.',False,True,'renders:0')]),
        ('linked_parts',['duplicate','shared mesh','single user','parent inverse'],['リンク複製','メッシュ共有','親子付け'],
         ['Editing one part changes all replicas','Child jumps after parenting'],
         ['Separate Object identity does not imply separate mesh/material data.',
          'Keep-parent helper requires invertible ordinary Object parenting; shear/constraints need separate handling.'],
         ['scene_layout/object/editing/duplicate.html','scene_layout/object/editing/duplicate_linked.html',
          'scene_layout/object/editing/relations/make_single_user.html','scene_layout/object/editing/parent.html'],
         [('shared-mesh-edit','Shared users followed the vertex edit; an explicitly copied mesh did not.',True,False,'sharing'),
          ('ordinary-keep-parent','The ordinary uniform-scale parent fixture preserved child world vertices.',True,False,'parenting'),
          ('shear-unparent-limit','Unparent/restore changed sheared geometry in the nonuniform-scale fixture.',True,False,'shear')]),
        ('collection_prefab',['collection','instance','realize','hierarchy'],['コレクション','インスタンス','実体化'],
         ['Realized parts still share mesh edits','Assembly shifts after conversion'],
         ['Simple local static collection only; recursive/library/animation cases are not certified.',
          'Realization needs explicit hierarchy flags and does not make meshes/materials independent.'],
         ['scene_layout/collections/introduction.html','scene_layout/collections/collections.html',
          'scene_layout/object/properties/instancing/collection.html','scene_layout/object/editing/apply.html'],
         [('realization-sharing','Two actual Objects retained source mesh sharing and the requested simple hierarchy.',True,False,'realization'),
          ('realization-appearance','Fixed-seed before/after RGB images matched exactly in this fixture.',True,True,'comparison')]),
    ]
    entries=[]
    for rid,tags,aliases,symptoms,conditions,pages,claims in specs:
        card=HERE/'cards'/f'{rid}.md'
        source_hashes={}
        for page in pages:
            data=json.loads((ROOT/'runs/manual_5_2/pages'/Path(page).with_suffix('.json')).read_text(encoding='utf-8'))
            source_hashes[page]=data['source_sha256']
        normalized=[]
        for cid,statement,numeric,visual,pointer in claims:
            ref=('evidence/layout_renders_5_2_0.json#/records/'+pointer.split(':')[1]) if pointer.startswith('renders:') else ('evidence/layout_probe_5_2_0.json#/'+pointer)
            if pointer=='comparison':
                ref='evidence/layout_renders_5_2_0.json#/instance_real_comparison'
            normalized.append({'id':cid,'statement':statement,'documented':True,'api_checked':True,
                'numerically_checked':numeric,'visually_checked':visual,'evidence_ref':ref})
        entries.append({'id':rid,'card':f'cards/{rid}.md','card_sha256':sha(card),
            'tags':tags,'japanese_aliases':aliases,'symptoms':symptoms,
            'target_manual_version':'5.2','tested_runtime':'5.2.0 LTS','tested_engine':'CYCLES',
            'mechanism_probe_engine_scope':'Data-API probes do not certify another renderer; visual controls are Cycles CPU only.',
            'mandatory_conditions':conditions,'source_sha256':source_hashes,'claims':normalized,
            'detail_notes':'LAYOUT_READING.md','pitfalls_and_checks':'LAYOUT_PITFALLS.md'})
    return {'schema_version':'1.0-draft','batch':'06A','status':'local_metadata_only_no_server',
        'coverage':'Only the three new 06A cards; older cards are not yet normalized by this registry.',
        'alias_status':'Human-readable project vocabulary, not model/retrieval-quality evaluated.',
        'entries':entries}


def validate(data,expected_records=3):
    # Validate envelope/required retrieval conditions, then resolve real source links.
    entry_required=['id','card','card_sha256','tags','japanese_aliases','symptoms','target_manual_version',
        'tested_runtime','tested_engine','mechanism_probe_engine_scope','mandatory_conditions','source_sha256',
        'claims','detail_notes','pitfalls_and_checks']
    schema={'type':'object','required':['schema_version','batch','status','coverage','alias_status','entries'],
        'properties':{'entries':{'type':'array','minItems':expected_records,'maxItems':expected_records,'items':{'type':'object','required':entry_required,
            'properties':{'mandatory_conditions':{'type':'array','minItems':2,'items':{'type':'string'}},
                          'search_phrases':{'type':'array','uniqueItems':True,'items':{'type':'string','pattern':r'^[a-z0-9]+(?: [a-z0-9]+)*$'}},
                          'claims':{'type':'array','minItems':1}}}}}}
    Draft202012Validator(schema).validate(data)
    assert len({e['id'] for e in data['entries']})==expected_records
    count=0
    for entry in data['entries']:
        assert sha(HERE/entry['card'])==entry['card_sha256']
        assert (HERE/entry['detail_notes']).exists() and (HERE/entry['pitfalls_and_checks']).exists()
        for claim in entry['claims']:
            for ref in [claim['evidence_ref']]+claim.get('supporting_evidence_refs',[]):
                file,pointer=ref.split('#')
                target=json.loads((HERE/file).read_text(encoding='utf-8'))
                for key in pointer.strip('/').split('/'):
                    target=target[int(key)] if isinstance(target,list) else target[key]
                count+=1
        for page,expected in entry['source_sha256'].items():
            assert sha(Path('C:/Users/kinos/Downloads/blender_manual_v520_en.html')/page)==expected
    return {'metadata_records':expected_records,'claim_references_resolved':count,'card_and_manual_hashes_checked':True,
        'retrieval_accuracy_evaluated':False,'server_implemented':False,'model_calls':0}


if __name__=='__main__':
    data=build();checks=validate(data)
    for name,value in [('layout_recipe_metadata_v1.json',data),('evidence/layout_metadata_validation_v1.json',checks)]:
        (HERE/name).write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(checks,indent=2))
