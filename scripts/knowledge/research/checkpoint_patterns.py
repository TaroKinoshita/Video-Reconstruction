"""Publish bounded 04D evidence, reading coverage and one retrieval record."""
import ast
import json
import math
from pathlib import Path
from checkpoint_materials import read, write, sha, ROOT, RESEARCH, GENERATED, SOURCE
from build_layout_metadata import validate

PAGES = ['render/shader_nodes/textures/brick.html','render/shader_nodes/textures/gradient.html',
 'render/shader_nodes/utilities/vector/mapping.html','render/shader_nodes/utilities/math/map_range.html',
 'render/shader_nodes/color/color_ramp.html','render/shader_nodes/color/mix.html',
 'interface/controls/templates/color_ramp.html']
DATE = '2026-12-06'


def main():
    exp = GENERATED/'experiments/patterns_04'
    ledger = read(RESEARCH/'reading_ledger.json'); entries = {p['page']:p for p in ledger['pages']}
    prior = exp/'prior_review_records.json'
    if not prior.exists(): write(prior,{p:entries[p] for p in PAGES if p in entries})
    previous = read(prior); assert len(previous)==3
    probe = read(RESEARCH/'evidence/pattern_probe_5_2_0.json')
    expected = {'mapping_POINT':[-.8,.6,1.9], 'mapping_TEXTURE':[.05,-1/30,.025],
        'mapping_VECTOR':[-.9,.4,1.6], 'mapping_NORMAL':[-1/math.sqrt(3),1/math.sqrt(3),1/math.sqrt(3)],
        'linear_-0.5':0,'linear_0.25':.25,'linear_1.5':1,'radial_y':.75,'mortar':1,'interior':0,
        'bias_minus':[.6,.1,.05],'bias_plus':[.15,.3,.05], 'range_clamp':.8,'range_extend':1.1,
        'mix_clamp':.8,'mix_extend':1.1,'ramp_color':[.25,0,.75],'ramp_alpha':.25}
    cases = {}
    for row in probe['cases']:
        target = expected[row['case']]; target = target if isinstance(target,list) else [target]*3
        error = max(abs(a-b) for a,b in zip(row['decoded'],target)); assert error<1e-4
        cases[row['case']] = {'decoded':row['decoded'],'expected':target,'maximum_error':error}
    assert len(cases)==18
    summary = {'version':probe['version'],'cases':cases,'tolerance':1e-4,
        'method':probe['encoding'],'scope':'18 constant shader samples; Cycles CPU only. Other documented modes not numerically certified.'}
    write(RESEARCH/'evidence/pattern_summary_5_2_0.json',summary)
    final = read(RESEARCH/'evidence/pattern_final_state_5_2_0.json')
    assert final['scene']=='Scene' and final['filepath']=='' and final['object_count']==3
    assert final['working_space']=='Linear Rec.709' and not any(final['research_names'].values())
    hashes, figures = {}, {}
    for page in PAGES:
        data = read(GENERATED/'pages'/Path(page).with_suffix('.json')); hashes[page] = data['source_sha256']
        assert sha(SOURCE/page)==hashes[page]
        names = list(dict.fromkeys(Path(im['src']).name for im in data['images']))
        assert not any(n.endswith('.svg') for n in names)
        figures[page] = {n:sha(SOURCE/'_images'/n) for n in names}
        entries[page] = {'page':page,'sha256':hashes[page],'status':'documentation_reviewed',
            'text_read':'entire article','batch':'04D','reviewed_on':DATE,
            'figure_count':len(data['images']),'unique_figure_count':len(names),
            'figures_reviewed':names,'figures_pending':[], 'sections_read':[h['text'] for h in data['headings']],
            'notes':'PATTERN_READING.md','documentation_scope':'Entire text and all supplied rasters; embedded compositor examples read only.',
            'api_evidence':['evidence/pattern_api_5_2_0.json','evidence/pattern_probe_5_2_0.json','evidence/pattern_summary_5_2_0.json'],
            'render_evidence':'evidence/pattern_renders_5_2_0.json',
            'render_validation':'18 constant shader samples in one linear atlas; three planar brick views. No full-mode certification.',
            'pending':['Curved/side projection, UV seams/transforms, physical brick dimensions/geometry; unsampled gradient/interpolation/blend/hue/vector/rotation modes.']}
        if page in previous: entries[page]['prior_review'] = previous[page]
    assert sum(map(len,figures.values()))==18
    manifest_path = RESEARCH/'evidence/pattern_renders_5_2_0.json'; manifest = read(manifest_path)
    for row in manifest['records']:
        for item in [row]+row.get('display_exports',[]):
            path = Path(item['image']); path = path if path.is_absolute() else ROOT/path
            item['image'],item['sha256'] = path.relative_to(ROOT).as_posix(),sha(path)
    assert len(manifest['records'])==4
    manifest.update(observed_on=DATE,manual_source_sha256=hashes,source_figures_reviewed=figures,
        unique_source_figures_reviewed=18,final_render_invocations=4,physical_renderer_invocations_this_batch=4,
        excluded_initial_render_trials=0,pre_render_setup_errors=['Mapping Location missing in Vector/Normal modes; input-existence check added before rendering.'],
        comparisons_reviewed={p.name:sha(p) for p in exp.glob('*comparison.png')},final_state=final,
        execution='Unchanged ResearchScene/ImageScene AST helpers, full original diagnostic source submitted through Blender MCP; explicit render scene/view-layer override.',
        source_sha256={p:sha(ROOT/p) for p in ['src/vrecon/scene/manual_patterns.py','src/vrecon/scene/manual_construction.py','src/vrecon/scene/manual_cloth.py','scripts/knowledge/research/checkpoint_patterns.py']},
        probe_sha256=sha(RESEARCH/'evidence/pattern_probe_5_2_0.json'),
        summary_sha256=sha(RESEARCH/'evidence/pattern_summary_5_2_0.json'),api_sha256=sha(RESEARCH/'evidence/pattern_api_5_2_0.json'))
    write(manifest_path,manifest)
    base = 'evidence/pattern_summary_5_2_0.json#/cases/'
    def claim(cid, text, keys, documented=True, visual=False, extra=None):
        return {'id':cid,'statement':text,'documented':documented,'api_checked':True,'numerically_checked':True,
            'visually_checked':visual,'evidence_ref':base+keys[0],
            'supporting_evidence_refs':[base+k for k in keys[1:]]+(extra or [])}
    card = 'cards/brick_pattern.md'
    meta = {'schema_version':'1.0-draft','batch':'04D','status':'local_metadata_only_no_server',
        'coverage':'One new card; 30 of 61 cards normalized across fourteen registries.',
        'alias_status':'Project vocabulary, not model/retrieval-quality evaluated.',
        'entries':[{'id':'brick_pattern','card':card,'card_sha256':sha(RESEARCH/card),
            'tags':['brick','mortar','mapping','texture coordinates','bump','typed mix'],
            'japanese_aliases':['レンガ模様','目地','模様が大きい','凹凸が逆','座標変換'],
            'symptoms':['Pattern size changes in the opposite direction','Mortar appears raised','Typed shader socket resolves incorrectly'],
            'target_manual_version':'5.2','tested_runtime':'5.2.0 LTS','tested_engine':'CYCLES',
            'mechanism_probe_engine_scope':'18 constant linear-EXR shader samples plus three planar material views; no all-mode or other-engine validation.',
            'mandatory_conditions':['Explicit coordinate source, surface axes and scale convention; Mapping type changes transform meaning.',
                'Brick Factor marks mortar; Bump changes normals only. Use real editable geometry for necessary silhouette/contact gaps.',
                'Select enabled typed Mix sockets; distinguish shader color, scalar masks and alpha.'],
            'source_sha256':hashes,'detail_notes':'PATTERN_READING.md','pitfalls_and_checks':'PATTERN_READING.md',
            'claims':[claim('mapping-modes','Four selected Mapping transforms matched expected forward/inverse/vector/normal results.',
                ['mapping_POINT','mapping_TEXTURE','mapping_VECTOR','mapping_NORMAL']),
                claim('gradient-range','Linear Gradient clamped X=-.5/.25/1.5 to 0/.25/1 in this runtime.',
                ['linear_-0.5','linear_0.25','linear_1.5'],documented=False),
                claim('mortar-polarity','Selected mortar/interior samples yielded Factor 1/0; material controls compare raw/inverted height and Point/Texture scale.',
                ['mortar','interior'],visual=True,extra=['evidence/pattern_renders_5_2_0.json#/records/'+str(i) for i in [1,2,3]]),
                claim('scalar-clamping','Range clamp and Float Mix factor clamp produced .8 versus unclamped 1.1 in the selected extrapolation controls.',
                ['range_clamp','range_extend','mix_clamp','mix_extend'])]}]}
    write(RESEARCH/'pattern_recipe_metadata_v1.json',meta)
    write(RESEARCH/'evidence/pattern_metadata_validation_v1.json',validate(meta,expected_records=1))
    ledger['updated_on']=DATE; ledger['pages']=sorted(entries.values(),key=lambda x:x['page'])
    ledger['text_read_pages']=sum(e.get('text_read')=='entire article' for e in entries.values())
    ledger['completed_close_reviews']=sum(e['status']=='documentation_reviewed' for e in entries.values())
    assert (ledger['text_read_pages'],ledger['completed_close_reviews'])==(183,170)
    ledger['batches']['04D']='complete bounded material pattern batch: 4 new entire articles, 3 revisits, 18 rasters, 18 numeric shader conditions/one atlas plus 3 material views, one concise card'
    ledger['next_action']='Broaden mesh extrusion/inset/solidify prerequisites for closed editable surfaces; reserve further shader variants for concrete failures. Knowledge server/model evaluation unfinished; comparison paused.'
    write(RESEARCH/'reading_ledger.json',ledger)
    counts,pngs={},0
    for p in (RESEARCH/'evidence').glob('*renders_5_2_0.json'):
        d=read(p); records=d.get('records',d.get('renders',[]));counts[p.stem]=sum(x.get('render_invocations',1) for x in records)
        pngs+=sum(len(x['display_exports']) if 'display_exports' in x else int(x['image'].endswith('.png')) for x in records)
    priority={p['page'] for p in map(json.loads,(GENERATED/'inventory.jsonl').read_text(encoding='utf-8').splitlines()) if p.get('priority') is not None}
    full=sum(p in priority and e.get('text_read')=='entire article' for p,e in entries.items())
    complete=sum(p in priority and e['status']=='documentation_reviewed' for p,e in entries.items())
    progress=read(RESEARCH/'evidence/progress_2026_12_06.json')
    progress.update(last_batch='04D',full_text_articles=183,text_and_figures_articles=170,
        initial_priority_full_text_articles=full,initial_priority_text_and_figures_articles=complete,
        initial_priority_reading_percent=round(full/len(priority)*100,2),cards=61,
        original_render_records_by_manifest=counts,actual_render_invocations=sum(counts.values()),final_display_png_outputs=pngs,
        physical_renderer_invocations_this_batch=4,excluded_initial_render_trials_this_batch=0,
        mcp_delivery='Official-source design/static contract plus 30 local card metadata records; no knowledge server, retrieval ranking or provider/model integration.')
    assert sum(counts.values())==169 and pngs==175
    write(RESEARCH/'evidence/progress_2026_12_06.json',progress)
    cards=list((RESEARCH/'cards').glob('*.md'));assert len(cards)==61
    assert all(len(p.read_text(encoding='utf-8').splitlines())<=30 for p in cards)
    checks=[]
    for p in RESEARCH.glob('*recipe_metadata_v1.json'):
        d=read(p);checks.append(validate(d,expected_records=len(d['entries'])))
    assert len(checks)==14 and sum(d['metadata_records'] for d in checks)==30
    totals={'registries':len(checks),'records':sum(d['metadata_records'] for d in checks),
        'references':sum(d['claim_references_resolved'] for d in checks)}
    for p in RESEARCH.rglob('*.json'):read(p)
    for p in [ROOT/'src/vrecon/scene/manual_patterns.py',Path(__file__)]:ast.parse(p.read_text(encoding='utf-8'))
    print(json.dumps({'progress':progress,'metadata':totals,'new_articles':len(PAGES)-len(previous),'revisits':len(previous)}))


if __name__=='__main__':main()
