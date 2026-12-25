"""Publish the seven read articles and the four inspected lighting renders."""
import json
from pathlib import Path

import cv2
import numpy as np

from build_layout_metadata import validate
from checkpoint_materials import GENERATED, RESEARCH, ROOT, SOURCE, read, sha, write


def main():
    initial = ROOT / 'runs/knowledge_pilot/feedback_04'
    output = initial / 'final'
    path = 'evidence/feedback_04_renders_5_2_0.json'
    data = read(output / 'observations.json')
    assert data['reopened'] and len(data['records']) == 4
    rgb = {}
    for row in data['records']:
        image = Path(row['image'])
        row.update(image=image.relative_to(ROOT).as_posix(), sha256=sha(image))
        pixels = cv2.imdecode(np.fromfile(image, dtype=np.uint8), 1)
        assert pixels.shape == (480,640,3)
        rgb[row['case']] = pixels.astype(np.float64)
    regions = dict(left_patch=[158,430,178,443], lit_floor=[300,423,325,439],
                   nearby_floor=[110,408,145,425], shadow_wall=[45,170,80,225])
    means = {case: {name: float(pixels[y0:y1,x0:x1].mean())
                   for name,(x0,y0,x1,y1) in regions.items()} for case,pixels in rgb.items()}
    contrasts = {case: row['lit_floor']-row['nearby_floor'] for case,row in means.items()}
    assert means['redirected_key']['left_patch'] > means['window_key']['left_patch'] + 100
    assert contrasts['window_key'] > contrasts['strong_fill'] + 15
    assert means['strong_fill']['shadow_wall'] > means['window_key']['shadow_wall'] + 60
    data['lighting_comparison'] = dict(regions_xyxy=regions, display_rgb_means=means,
                                      lit_minus_nearby_floor=contrasts)
    data['haze_comparison'] = dict(mean_absolute_rgb_difference=float(np.abs(rgb['window_key']-rgb['bounded_haze']).mean()),
                                   clear_case=data['records'][0], haze_case=data['records'][3])
    data['preliminary_pass'] = dict(reason='Original tall exterior wall intercepted window sunlight. Final pass uses an unobstructed aperture and common reduced render budget.',
        images={p.relative_to(ROOT).as_posix():sha(p) for p in sorted(initial.glob('*.png'))})
    assert len(data['preliminary_pass']['images']) == 4
    data['source_sha256'] = {p:sha(ROOT/p) for p in (
        'src/vrecon/scene/manual_room_light.py','src/vrecon/scene/manual_feedback_01.py')}
    data['blend_sha256'] = sha(output/'room_light.blend')
    write(RESEARCH/path,data)

    ledger_path = RESEARCH/'reading_ledger.json'
    ledger = read(ledger_path)
    entries = {p['page']:p for p in ledger['pages']}
    readings = read(RESEARCH/'feedback_04_readings.json')
    assert len({r['page'] for r in readings}) == 7
    priority = {p['page'] for p in map(json.loads,(GENERATED/'inventory.jsonl').read_text(encoding='utf-8').splitlines()) if p['priority'] is not None}
    for r in readings:
        page = r['page']
        assert page in priority and (page not in entries or entries[page]['batch'] == 'F04')
        source = read(GENERATED/'pages'/Path(page).with_suffix('.json'))
        assert sha(SOURCE/page) == source['source_sha256']
        figures = sorted({Path(im['src']).name for im in source['images']})
        tested = page.endswith('/volume_scatter.html')
        entries[page] = dict(page=page,sha256=source['source_sha256'],batch='F04',
            status='text_reviewed_figures_pending' if figures else 'documentation_reviewed',text_read='entire article',
            reviewed_on='2026-12-07',figure_count=len(source['images']),unique_figure_count=len(figures),
            figures_reviewed=[],figures_pending=figures,sections_read=[h['text'] for h in source['headings']],
            notes='FEEDBACK_04_READING.md',documentation_scope='Full text and captions read. Figure inspection pending.',
            api_evidence=[path] if tested else [],render_validation='One bounded scatter fixture.' if tested else 'Source review.',
            pending=['Figure inspection and broader runtime behavior.'])
    specs = [
        ('window_sun_patch',['window light','sun patch','interior lighting','fill','practical lamp','late afternoon'],
         ['窓の光','日差し','夕方の室内','補助光'],['Flat room lighting','Sun patch misses target'],
         ['Confirm aperture, floor target and exterior line of sight before setting Sun direction.',
          'Hold the view transform and practical lamp constant. Compare lit and unlit floor boxes before increasing fill.'],
         ['render/lights/light_object.html','render/shader_nodes/color/blackbody.html'],
         'Lighting direction moved the patch toward the left sample. Higher fill lowered the lit-to-nearby difference in the measured display pixels.',
         'lighting_comparison'),
        ('bounded_window_haze',['haze','volume scatter','fog','light shaft','render cost'],
         ['霞','光芒','室内の霧'],['A room haze layer adds little visible effect'],
         ['Fix camera, lighting, exposure and samples for the clear versus haze comparison.',
          'Check volume bounds, visible beam and shadow readability, then measure elapsed render time.'],
         ['render/shader_nodes/shader/volume_scatter.html','render/cycles/render_settings/volumes.html'],
         'At density 0.035 haze changed the matched image subtly and the single CPU comparison took longer.',
         'haze_comparison'),
    ]
    cards = []
    for key,tags,aliases,symptoms,conditions,sources,statement,pointer in specs:
        card = f'cards/{key}.md'
        cards.append(dict(id=key,card=card,card_sha256=sha(RESEARCH/card),tags=tags,japanese_aliases=aliases,symptoms=symptoms,
            target_manual_version='5.2',tested_runtime='5.2.0 LTS',tested_engine='CYCLES',tested_device='CPU',
            mechanism_probe_engine_scope='One static room at 640 × 480 and 16 samples.',
            mandatory_conditions=conditions,application_checks=conditions,
            source_sha256={p:sha(SOURCE/p) for p in sources},detail_notes='FEEDBACK_04_READING.md',
            pitfalls_and_checks='FEEDBACK_04_READING.md',claims=[dict(id=pointer,statement=statement,
                documented=False,api_checked=True,numerically_checked=True,visually_checked=True,evidence_ref=f'{path}#/{pointer}')]))
    registry = dict(schema_version='1.0-draft',batch='F04',status='served_by_pilot_0.2',
                    coverage='Window key and haze comparison.',alias_status='Project vocabulary.',entries=cards)
    validation = validate(registry,expected_records=2)
    write(RESEARCH/'feedback_04_recipe_metadata_v1.json',registry)
    write(RESEARCH/'evidence/feedback_04_metadata_validation_v1.json',validation)
    ledger['pages'] = sorted(entries.values(),key=lambda row:row['page'])
    ledger['text_read_pages'] = sum(r['text_read']=='entire article' for r in entries.values())
    ledger['completed_close_reviews'] = sum(r['status']=='documentation_reviewed' for r in entries.values())
    ledger['batches']['F04'] = 'Seven articles read, figures pending. Two cards, four final renders and four preliminary renders.'
    ledger['next_action'] = 'Develop a window exterior with depth and controlled occlusion alongside priority reading.'
    full = sum(p in priority and r['text_read']=='entire article' for p,r in entries.items())
    complete = sum(p in priority and r['status']=='documentation_reviewed' for p,r in entries.items())
    progress_path = RESEARCH/'evidence/progress_2026_12_07.json'
    progress = read(progress_path)
    counts = progress['original_render_records_by_manifest']
    counts['feedback_04_renders_5_2_0'] = 4
    all_cards = list((RESEARCH/'cards').glob('*.md'))
    assert all(len(p.read_text(encoding='utf-8').splitlines())<=30 for p in all_cards)
    progress.update(last_batch='F04',full_text_articles=ledger['text_read_pages'],
        text_and_figures_articles=ledger['completed_close_reviews'],initial_priority_full_text_articles=full,
        initial_priority_text_and_figures_articles=complete,initial_priority_reading_percent=round(100*full/len(priority),2),
        cards=len(all_cards),actual_render_invocations=sum(counts.values()),final_display_png_outputs=208,
        physical_renderer_invocations_this_batch=8,excluded_initial_render_trials_this_batch=4,
        mcp_delivery='Pilot 0.2 serves the two lighting cards and seven source notes.')
    write(ledger_path,ledger)
    write(progress_path,progress)
    print(json.dumps(dict(priority=full,percent=progress['initial_priority_reading_percent'],cards=len(all_cards))))


if __name__ == '__main__':
    main()
