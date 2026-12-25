"""Build/validate static MCP contract fixtures; does not implement a server/search.

Run from the repository root with the existing Python environment.
Uses installed jsonschema; performs no network or model calls.
"""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
from jsonschema import Draft202012Validator, ValidationError

HERE = Path(__file__).resolve().parent


def obj(properties):
    return {'type':'object','properties':properties,'required':list(properties),
            'additionalProperties':False}


def array(item):
    return {'type':'array','items':item}


def text():
    return {'type':'string','minLength':1}


def enum(*values):
    return {'type':'string','enum':list(values)}


def build():
    scope = obj({'blender_version':{'type':['string','null']},'engine':enum('CYCLES','EEVEE','UNKNOWN')})
    claim = obj({'id':text(),'statement':text(),
        'documented':{'type':'boolean'},'api_checked':{'type':'boolean'},
        'numerically_checked':{'type':'boolean'},'visually_checked':{'type':'boolean'},
        'source_pages':array(text()),'evidence_refs':array(text()),'limits':array(text())})
    value = obj({'name':text(),'value':{'type':'number'},'unit':text(),
        'origin':enum('source_default','rna_default','test_fixture','measured','project_inference'),
        'reference':text()})
    recipe = obj({'id':text(),'title':text(),'revision_sha256':{'type':'string','pattern':'^[0-9a-f]{64}$'},
        'target_manual_version':text(),'tested_runtime':text(),'tested_engine':text(),'tested_device':text(),
        'prerequisites':array(text()),'steps':array(text()),'values':array(value),
        'api_names':array(text()),'claims':array(claim),
        'checks':array(obj({'question':text(),'if_no':text()})),'limits':array(text())})
    bundle = obj({'contract_version':{'const':'1.0-draft'},
        'status':enum('compatible_evidence','scope_mismatch','no_evidence'),
        'requested_scope':scope,'recipes':array(recipe),'next_action':text()})
    bundle['allOf'] = [{'if':{'properties':{'status':{'const':'compatible_evidence'}}},
        'then':{'properties':{'recipes':{'minItems':1}}},
        'else':{'properties':{'recipes':{'maxItems':0}}}}]
    search_output = obj({'contract_version':{'const':'1.0-draft'},
        'status':enum('candidates','scope_mismatch','no_evidence'),
        'hits':array(obj({'id':text(),'title':text(),'why_match':text(),'scope_note':text(),'evidence_summary':text()})),
        'next_cursor':{'type':['string','null']},'next_action':text()})
    evidence_output = obj({'evidence_id':text(),'section':text(),'text':text(),
        'revision_sha256':{'type':'string','pattern':'^[0-9a-f]{64}$'},'limits':array(text())})
    tools = [
        {'name':'blender_knowledge_search',
         'description':'Find Blender recipes by object, mechanism, API or visible failure. Returns compact candidates, not full reports. Supply actual runtime scope; UNKNOWN/null does not establish compatibility.',
         'inputSchema':obj({'query':text(),'scope':scope,'limit':{'type':'integer','minimum':1,'maximum':5},
                            'cursor':{'type':['string','null']}}),'outputSchema':search_output},
        {'name':'blender_knowledge_get',
         'description':'Fetch selected recipe units with mandatory prerequisites, numeric provenance, tested scope and checks. Use before generating or repairing Blender code. Incompatible scope returns no compatible recipe.',
         'inputSchema':obj({'ids':{'type':'array','items':text(),'minItems':1,'maxItems':3},
                            'scope':scope,'detail':enum('recipe','evidence')}),'outputSchema':bundle},
        {'name':'blender_knowledge_evidence',
         'description':'Read one allowlisted evidence ID/section to resolve a claim; does not read arbitrary paths or execute Blender code. Unknown IDs return actionable tool errors.',
         'inputSchema':obj({'evidence_id':text(),'section':text()}),'outputSchema':evidence_output}]
    for tool in tools:
        tool['annotations'] = {'readOnlyHint':True,'destructiveHint':False,'idempotentHint':True,'openWorldHint':False}
    contract = {'status':'draft_not_implemented','version':'1.0-draft',
        'protocol_policy':'Root-object results; negotiate host protocol; optional resource support has a tool fallback.',
        'tools':tools}
    source = 'render/shader_nodes/displacement/displacement.html'
    evidence = 'displacement_renders_5_2_0.json#/records/1'
    card = HERE/'cards/shader_displacement.md'
    example = {'contract_version':'1.0-draft','status':'compatible_evidence',
        'requested_scope':{'blender_version':'5.2.0','engine':'CYCLES'},'recipes':[{
            'id':'shader_displacement','title':'Scalar true relief with explicit method and space',
            'revision_sha256':sha256(card.read_bytes()).hexdigest(),
            'target_manual_version':'5.2','tested_runtime':'5.2.0 LTS','tested_engine':'CYCLES','tested_device':'CPU',
            'prerequisites':['Editable mesh with enough density for intended height frequency.',
                'Do not infer rendered shader displacement from a viewport evaluated mesh.',
                'Resolve mesh transform and OBJECT/WORLD displacement space separately.'],
            'steps':['Connect scalar height to Displacement and then Material Output Displacement.',
                "Set material.displacement_method='DISPLACEMENT'; explicitly set Midlevel, Scale and space.",
                'Render the intended outline; compare a known-plane linear position diagnostic if height is uncertain.'],
            'values':[{'name':'plane_local_z','value':.3,'unit':'Blender unit','origin':'test_fixture','reference':evidence},
                {'name':'height','value':1,'unit':'dimensionless scalar','origin':'test_fixture','reference':evidence},
                {'name':'midlevel','value':.5,'unit':'dimensionless scalar','origin':'test_fixture','reference':evidence},
                {'name':'scale','value':.2,'unit':'Blender unit for this unit-scale plane','origin':'test_fixture','reference':evidence},
                {'name':'surface_world_z','value':.4,'unit':'Blender unit','origin':'measured','reference':evidence}],
            'api_names':['Material.displacement_method','ShaderNodeDisplacement.space',
                'ShaderNodeDisplacement.inputs[Height/Midlevel/Scale]','SubsurfModifier.render_levels'],
            'claims':[{'id':'scalar-height-plane-01',
                'statement':'In the unit-scale upward plane control, Height 1, Midlevel .5, Scale .2 moves world Z .3 to .4 under true displacement.',
                'documented':True,'api_checked':True,'numerically_checked':True,'visually_checked':False,
                'source_pages':[source],'evidence_refs':[evidence],
                'limits':['Constant normal/height, center pixel, CPU Cycles only; not a varying-map quality test.']},
                {'id':'displacement-float-map-01',
                'statement':'The manual recommends 16/32-bit floating baked maps for true displacement.',
                'documented':True,'api_checked':False,'numerically_checked':False,'visually_checked':False,
                'source_pages':['render/materials/components/displacement.html'],'evidence_refs':[],
                'limits':['Image precision was not tested; our fixture is procedural/constant.']}],
            'checks':[{'question':'Does required relief change the outline at the intended output size?',
                'if_no':'Inspect material method, mesh density, map frequency and amplitude; do not increase strength blindly.'}],
            'limits':['No EEVEE, other runtime/device, instance, animated deformation or performance certification.',
                'All fixture values are diagnostic, not real material dimensions or production presets.']}],
        'next_action':'Apply only in matching scope, inspect current RNA if uncertain, render and answer the visual check.'}
    return contract,example


def validate(contract,example):
    for tool in contract['tools']:
        for key in ['inputSchema','outputSchema']:
            Draft202012Validator.check_schema(tool[key])
    schema = contract['tools'][1]['outputSchema']
    validator = Draft202012Validator(schema)
    validator.validate(example)
    # Meaningful boundary checks: missing prerequisite provenance cannot disappear;
    # scope mismatch must not carry a supposedly compatible executable recipe.
    invalid = []
    missing = deepcopy(example); del missing['recipes'][0]['prerequisites']; invalid.append(missing)
    mismatch = deepcopy(example); mismatch['status']='scope_mismatch'; invalid.append(mismatch)
    bad_origin = deepcopy(example); bad_origin['recipes'][0]['values'][0]['origin']='default'; invalid.append(bad_origin)
    for item in invalid:
        try:
            validator.validate(item)
        except ValidationError:
            pass
        else:
            raise AssertionError('Invalid evidence bundle accepted')
    manifest = json.loads((HERE/'evidence/displacement_renders_5_2_0.json').read_text(encoding='utf-8'))
    record = manifest['records'][1]
    assert record['case']=='height_true' and record['material_method']=='DISPLACEMENT'
    assert max(abs(x-.4) for x in record['observed_world_z_rgb'])<1e-4
    assert example['recipes'][0]['revision_sha256']==sha256((HERE/'cards/shader_displacement.md').read_bytes()).hexdigest()
    for claim in example['recipes'][0]['claims']:
        for ref in claim['evidence_refs']:
            filename,pointer = ref.split('#')
            data = json.loads((HERE/'evidence'/filename).read_text(encoding='utf-8'))
            for key in pointer.strip('/').split('/'):
                data = data[int(key)] if isinstance(data,list) else data[key]
    return {'schemas_checked':6,'positive_examples_validated':1,'invalid_examples_rejected':3,
        'evidence_pointer_and_numeric_value_checked':True,'card_revision_checked':True,
        'retrieval_accuracy_evaluated':False,'server_implemented':False,'model_calls':0}


if __name__ == '__main__':
    contract,example = build()
    checks = validate(contract,example)
    for path,data in [(HERE/'mcp_contract_v1.json',contract),
                      (HERE/'evidence/mcp_bundle_example_v1.json',example),
                      (HERE/'evidence/mcp_contract_validation_v1.json',checks)]:
        path.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(checks,indent=2))
