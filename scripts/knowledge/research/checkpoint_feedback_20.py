"""Validate evaluated strip area and bevel setback before publishing."""

from math import isclose

from checkpoint_materials import RESEARCH, ROOT, SOURCE, read, sha
from checkpoint_render_study import publish


OUTPUT = ROOT/'runs/knowledge_pilot/feedback_20'
MANIFEST = 'evidence/feedback_20_geometry_5_2_0.json'
REPORT = 'FEEDBACK_20_READING.md'
VISUAL_MANIFEST = 'evidence/feedback_21_renders_5_2_0.json'
EXPECTED = dict(plain_clamped=(.020,.280,0),narrow_clamped=(.006,0,1),narrow_unclamped=(.006,0,1),
                narrow_smaller=(.004,.002,0),wider_strip=(.020,.020,0))


def evidence():
    data = read(OUTPUT/'observations.json')
    assert data['reopened'] and data['version'] == '5.2.0 LTS'
    assert data['cases'].keys() == EXPECTED.keys()
    summary = {}
    for name,row in data['cases'].items():
        measured = row['evaluated']
        setback, area, zero = EXPECTED[name]
        assert isclose(measured['top_setback'],setback,abs_tol=1e-6)
        assert isclose(measured['strip_area'],area,abs_tol=1e-6)
        assert measured['zero_area_faces'] == zero and measured['bevel_faces'] == 3
        summary[name] = dict(requested_width_m=row['requested_width'],strip_width_m=row['strip_width'],
            clamp=row['clamp'],measured_setback_m=measured['top_setback'],strip_area_m2=measured['strip_area'],zero_area_faces=zero)
    return dict(data,measurement_summary=summary,blend_sha256=sha(OUTPUT/'panel_bevel_cases.blend'),
                script_sha256=sha(ROOT/'src/vrecon/scene/manual_bevel_narrow_panel.py'))


def recipe(include_visual=None):
    card = 'cards/bevel_preserve_narrow_panel_strip.md'
    checks = [
        'Confirm effective width mode, edge weights and the shortest adjacent face span.',
        'Measure the evaluated setback and adjacent face area before applying the modifier.',
        'If the narrow strip collapses, reduce the width or move the support edge and check the evaluated result again.',
    ]
    entry = dict(id='bevel_preserve_narrow_panel_strip',card=card,card_sha256=sha(RESEARCH/card),
        tags=['bevel preserve narrow strip','weighted bevel near support edge','clamp overlap zero area face'],
        search_phrases=['bevel preserve narrow strip'],japanese_aliases=[],
        symptoms=['A bevel collapses the adjacent narrow face','Bevel is smaller than the requested width'],
        target_manual_version='5.2',tested_runtime='5.2.0 LTS',tested_engine='NOT_APPLICABLE',tested_device='CPU',
        mechanism_probe_engine_scope='Evaluated mesh evidence for one weighted edge, Offset width and three segments.',
        mandatory_conditions=checks,application_checks=checks,detail_notes=REPORT,pitfalls_and_checks=REPORT,
        source_sha256={p:sha(SOURCE/p) for p in ('modeling/meshes/editing/vertex/bevel_vertices.html',
                                                 'modeling/modifiers/generate/bevel.html')},claims=[
            dict(id='bevel-reaches-adjacent-strip',statement='The narrow strip collapsed in both Clamp Overlap states at the same requested offset. Reducing the request or widening the strip preserved its area.',
                documented=False,api_checked=True,numerically_checked=True,visually_checked=False,
                evidence_ref=MANIFEST+'#/measurement_summary',supporting_evidence_refs=[MANIFEST+'#/cases'])])
    if include_visual is None:
        include_visual = (RESEARCH/VISUAL_MANIFEST).exists()
    if include_visual:
        entry['claims'].append(dict(id='inlay-visibility-close-up',
            statement='In the fixed Cycles close-up the zero-area strip left no dark inlay band, while the cases with surviving strip area showed one.',
            scope='Blender 5.2.0 LTS, Cycles CPU, 8 samples, one ortho close-up and contrasting inlay material.',
            documented=False,api_checked=True,numerically_checked=True,visually_checked=True,
            evidence_ref=VISUAL_MANIFEST+'#/dark_inlay_band',
            supporting_evidence_refs=[VISUAL_MANIFEST+f'#/records/{i}' for i in range(3)]))
    return entry


if __name__ == '__main__':
    publish(20,evidence(),recipe(),reviewed_on='2026-12-07',expected_pages=7,expected_figures=12,rendered=False,
            summary='Seven mesh transform pages, twelve figures and five evaluated panel bevel cases in one recipe.')
