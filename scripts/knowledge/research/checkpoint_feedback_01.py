"""Publish the bounded feedback batch only after full reading and visual review."""
import json
from pathlib import Path
from checkpoint_materials import read, write, sha, ROOT, RESEARCH, GENERATED, SOURCE
from build_layout_metadata import validate


def main():
    output=ROOT/'runs/knowledge_pilot/feedback_01'
    measured=read(output/'measurements.json');reopened=read(output/'readback.json')
    assert measured['version'].startswith('5.2.0')
    assert measured['plant']['leaf_count']==measured['plant']['independent_meshes']==24
    assert reopened['leaf_plant.blend']['leaf_count']==reopened['leaf_plant.blend']['independent_meshes']==24
    for row in measured['plant']['leaf_metrics']+reopened['leaf_plant.blend']['leaf_metrics']:
        assert row['zero_area_faces']==row['evaluated_boundary_edges']==row['evaluated_nonmanifold_edges']==0
    for name in ['legacy_rings','straight_veneer']:
        for actual,expected in zip(measured['cases'][name]['dimensions'],[.6,.035,.9]):assert abs(actual-expected)<1e-6
        assert reopened['wood_pair.blend']['dimensions'][name]==measured['cases'][name]['dimensions']
    assert measured['cases']['flat_leaf']['z_range']==0 and measured['cases']['folded_leaf']['z_range']>.2
    summary={k:v for k,v in measured.items() if k!='records'}
    summary['readback']=reopened
    summary['visual_scope']='All three final PNGs inspected: wavy versus straight wood, and folded/drooping generic leaves front/rear. No species/material realism or model A/B gain certified.'
    summary['source_sha256']=sha(ROOT/'src/vrecon/scene/manual_feedback_01.py')
    write(RESEARCH/'evidence/feedback_01_summary_5_2_0.json',summary)
    records=measured['records']
    for row in records:
        path=Path(row['image']);row['image']=path.relative_to(ROOT).as_posix();row['sha256']=sha(path)
    write(RESEARCH/'evidence/feedback_01_renders_5_2_0.json',dict(records=records,physical_renderer_invocations_this_batch=6,
        final_render_invocations=3,preliminary_render_invocations=3,initial_outputs='runs/knowledge_pilot/feedback_01/initial',
        source_sha256=summary['source_sha256'],limits=summary['visual_scope']))
    readings=read(RESEARCH/'feedback_01_readings.json');ledger=read(RESEARCH/'reading_ledger.json')
    entries={p['page']:p for p in ledger['pages']};source_hashes={}
    figures={}
    for reading in readings:
        page=reading['page'];assert page not in entries or entries[page]['batch']=='F01'
        d=read(GENERATED/'pages'/Path(page).with_suffix('.json'));assert sha(SOURCE/page)==d['source_sha256']
        names=list(dict.fromkeys(Path(im['src']).name for im in d['images']))
        source_hashes[page]=d['source_sha256'];figures.update({n:sha(SOURCE/'_images'/n) for n in names})
        entries[page]=dict(page=page,sha256=d['source_sha256'],status='documentation_reviewed',text_read='entire article',batch='F01',
            reviewed_on='2026-12-06',figure_count=len(d['images']),unique_figure_count=len(names),figures_reviewed=names,figures_pending=[],
            sections_read=[h['text'] for h in d['headings']],notes='FEEDBACK_01_READING.md',
            documentation_scope='Entire text, tables, warnings/captions and all supplied static figures inspected.',
            api_evidence=['evidence/feedback_01_summary_5_2_0.json'],
            render_validation='Independent inferred leaf/wood controls, not execution of every documented node/operator.',
            pending=['Modal Bend/Shear, GN node/asset inputs and all NURBS variants remain source-only.'])
    assert len(figures)==16
    write(RESEARCH/'evidence/feedback_01_reading.json',dict(pages=source_hashes,figures=figures,
        contact_sheets={p.name:sha(p) for p in output.glob('source_*.png')},new_full_text_articles=6))
    ledger['pages']=sorted(entries.values(),key=lambda x:x['page']);ledger['text_read_pages']=sum(p.get('text_read')=='entire article' for p in entries.values())
    ledger['completed_close_reviews']=sum(p['status']=='documentation_reviewed' for p in entries.values())
    ledger['batches']['F01']='6 new priority articles/16figures; straight veneer and editable broadleaf controls;3final/6physical renders;2cards;retrieval0.2 improvements.'
    ledger['next_action']='Continue remaining priority reading AND weak-area card development: patterns, aged surfaces, mood lighting, exterior depth. Evaluate actual application and cost beyond D02.'
    write(RESEARCH/'reading_ledger.json',ledger)
    def sources(pages):
        return {p:read(GENERATED/'pages'/Path(p).with_suffix('.json'))['source_sha256'] for p in pages}
    specs=[dict(id='straight_veneer',tags=['wood','veneer','cabinet','furniture','straight grain','material'],
        aliases=['直線的な木目','突板','家具の木目'],symptoms=['Wood grain looks wavy or painted','Furniture veneer looks like distorted rings'],
        pages=['render/shader_nodes/textures/noise.html','render/shader_nodes/textures/wave.html','render/shader_nodes/utilities/vector/mapping.html'],
        conditions=['Choose intended wood cut and per-part grain axes; check unit object scale and actual coordinate binding.',
            'Numbers are specimen-specific project choices, not species/finish defaults; inspect final output size and end/side faces.'],
        checks=['Record actual panel dimensions, mesh local grain axis, Object scale and Mapping vector binding before choosing frequencies.',
            'Measure visible stripe spacing at final resolution; compare quiet straight-grain goal with result, including side/top. Do not repair by blindly adding distortion.',
            'Inspect Base Color/Metallic/Roughness and bump separately; fixture has no bump or end-grain solution.'],
        claims=[('pattern-control','Matched-panel comparison showed wavy bands in adapted legacy rings and straighter streaks in elongated Noise; no calibrated realism claim.','cases/straight_veneer',True)]),
        dict(id='broadleaf_houseplant',tags=['plant','houseplant','leaf','foliage','fold','droop','editable'],
        aliases=['観葉植物','葉が平たい','葉の垂れ'],symptoms=['Leaves look like flat ovals','Plant canopy is sparse and generic'],
        pages=list(source_hashes)+['modeling/modifiers/generate/solidify.html'],
        conditions=['Use an intended leaf outline/growth reference and real plant/output scale; generic equations do not define a botanical species.',
            'Preserve required Object/mesh editability; test thickness, silhouette, petiole attachment and self-intersection separately. A closed mesh is insufficient.'],
        checks=['Record leaf length/width, midrib-to-edge height and tip droop in mesh coordinates; inspect side/rear silhouette before material polish.',
            'Query evaluated boundary/nonmanifold and zero-area counts after Solidify; check self-intersections and petiole/stem attachment separately.',
            'Count Object identities and unique mesh datablocks when independent edits are required; inspect canopy gaps, species habit and output-size leaf coverage.'],
        claims=[('fold-versus-flat','Flat/folded controls had localZ ranges0/about0.216m with57vertices/48faces and zero degenerate source faces.','cases/folded_leaf',True),
            ('closed-independent-leaves','24separate leaves/24unique meshes reopened; each evaluated leaf had zero boundary/nonmanifold edges in this fixture.','plant',True)])]
    metadata=[]
    for spec in specs:
        card='cards/'+spec['id']+'.md'
        metadata.append(dict(id=spec['id'],card=card,card_sha256=sha(RESEARCH/card),tags=spec['tags'],japanese_aliases=spec['aliases'],symptoms=spec['symptoms'],
            target_manual_version='5.2',tested_runtime='5.2.0 LTS',tested_engine='CYCLES',tested_device='CPU',
            mechanism_probe_engine_scope='Original narrow controls; broad real-scene/material/botanical applicability unvalidated.',
            mandatory_conditions=spec['conditions'],application_checks=spec['checks'],source_sha256=sources(spec['pages']),
            detail_notes='FEEDBACK_01_READING.md',pitfalls_and_checks='FEEDBACK_01_READING.md',
            claims=[dict(id=cid,statement=statement,documented=False,api_checked=True,numerically_checked=True,visually_checked=visual,
                evidence_ref='evidence/feedback_01_summary_5_2_0.json#/'+pointer,
                supporting_evidence_refs=['evidence/feedback_01_summary_5_2_0.json#/readback']) for cid,statement,pointer,visual in spec['claims']]))
    registry=dict(schema_version='1.0-draft',batch='F01',status='local_metadata_served_by_pilot_0.2',coverage='Two inferred recipe cards with bounded controls.',alias_status='Human vocabulary; not externally evaluated.',entries=metadata)
    write(RESEARCH/'feedback_01_recipe_metadata_v1.json',registry)
    write(RESEARCH/'evidence/feedback_01_metadata_validation_v1.json',validate(registry,expected_records=2))
    priority={p['page'] for p in map(json.loads,(GENERATED/'inventory.jsonl').read_text(encoding='utf-8').splitlines()) if p.get('priority') is not None}
    full=sum(p in priority and e.get('text_read')=='entire article' for p,e in entries.items())
    complete=sum(p in priority and e['status']=='documentation_reviewed' for p,e in entries.items())
    assert full==253 and complete==211 and ledger['text_read_pages']==266 and ledger['completed_close_reviews']==223
    progress=read(RESEARCH/'evidence/progress_2026_12_06.json')
    progress.update(last_batch='F01',full_text_articles=266,text_and_figures_articles=223,initial_priority_full_text_articles=full,
        initial_priority_text_and_figures_articles=complete,initial_priority_reading_percent=round(full/987*100,2),cards=69,
        actual_render_invocations=192,final_display_png_outputs=198,physical_renderer_invocations_this_batch=6,
        excluded_initial_render_trials_this_batch=3,mcp_delivery='Local0.2 pilot:115units,38normalized cards;complete top-candidate option,application gates,compact get,lazy evidence. Reported Claude development results are shell/core, not MCP; no new model runs in F01.')
    progress['original_render_records_by_manifest']['feedback_01_renders_5_2_0']=3
    write(RESEARCH/'evidence/progress_2026_12_06.json',progress)
    assert len(list((RESEARCH/'cards').glob('*.md')))==69
    assert all(len(p.read_text(encoding='utf-8').splitlines())<=30 for p in (RESEARCH/'cards').glob('*.md'))
    print(json.dumps(dict(priority_full_text=full,percent=round(full/987*100,2),cards=69,normalized_cards=38)))


if __name__=='__main__':main()
