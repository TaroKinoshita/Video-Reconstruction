"""Publish the weighted ornament-contact comparison and reading notes."""

from checkpoint_materials import RESEARCH, ROOT, SOURCE, read, sha
from checkpoint_render_study import publish


OUTPUT = ROOT / 'runs/knowledge_pilot/feedback_38'
REPORT = 'FEEDBACK_38_READING.md'
CARD = 'cards/weighted_claw_surface_contact.md'
MANIFEST = 'evidence/feedback_38_renders_5_2_0.json'


def main():
    data = read(OUTPUT / 'observations.json')
    assert data['reopened'] and data['resolution'] == [640, 480]
    assert data['version'] == '5.2.0 LTS' and data['engine'] == 'CYCLES'
    comparison = {
        mode: dict(max_contact_clearance_m=max(c['max_contact_clearance_m'] for c in claws),
                   min_outer_relief_m=min(c['min_outer_relief_m'] for c in claws))
        for mode, claws in data['cases'].items()
    }
    initial, full, weighted = (comparison[mode] for mode in ('floating', 'full_wrap', 'weighted_contact'))
    assert initial['max_contact_clearance_m'] > 0.04
    assert full['min_outer_relief_m'] < 0.001
    assert abs(weighted['max_contact_clearance_m'] - data['offset_m']) < 0.00005
    assert abs(weighted['min_outer_relief_m'] - initial['min_outer_relief_m']) < 1e-6
    records = []
    for mode in comparison:
        image = OUTPUT / f'{mode}.png'
        records.append(dict(case=mode, image=image.relative_to(ROOT).as_posix(), sha256=sha(image),
                            render_invocations=1))
    data.update(records=records, blend_sha256=sha(OUTPUT / 'claw_contact.blend'),
        script_sha256=sha(ROOT / 'src/vrecon/scene/manual_claw_surface_contact.py'),
        comparison=comparison,
        visual_reading='Full wrap reduces the claws to surface strips and moves their roots. Weighted wrapping visually closes the contact gaps while keeping the main claw silhouette.')
    conditions = [
        'Start with shaped separate geometry and choose the correct curved target and intended side.',
        'Wrap a full-weight contact strip with feathered neighbors. Keep the outer face and root out of the fit.',
        'Compare evaluated inner gap and outer relief in world space, inspect the root and verify the shot silhouette.',
    ]
    sources = ['modeling/modifiers/deform/shrinkwrap.html', 'animation/constraints/relationship/shrinkwrap.html',
               'modeling/geometry_nodes/mesh/sample/sample_nearest_surface.html']
    recipe = dict(id='weighted_claw_surface_contact', card=CARD, card_sha256=sha(RESEARCH / CARD),
        tags=['ball and claw foot', 'carving relief', 'shrinkwrap vertex group', 'curved surface fit', 'contact strip'],
        search_phrases=['claws float off the ball', 'shrinkwrap flattens the carving', 'claw does not touch the ball'],
        japanese_aliases=[], symptoms=['Claws float off the ball', 'Full shrinkwrap flattens the visible carving'],
        target_manual_version='5.2', tested_runtime='5.2.0 LTS', tested_engine='CYCLES', tested_device='CPU',
        mechanism_probe_engine_scope='Fixed Cycles CPU renders of three fits with a convex target at 640 by 480.',
        mandatory_conditions=conditions, application_checks=conditions, detail_notes=REPORT, pitfalls_and_checks=REPORT,
        source_sha256={page: sha(SOURCE / page) for page in sources}, claims=[
            dict(id='weighted-contact-with-relief',
                statement='Weighted wrapping reduced measured inner clearance while preserving outer relief; a full wrap collapsed both outer and inner samples onto the offset surface.',
                documented=False, api_checked=True, numerically_checked=True, visually_checked=True,
                evidence_ref=MANIFEST + '#/comparison',
                supporting_evidence_refs=[MANIFEST + '#/records', MANIFEST + '#/cases'])])
    publish(38, data, recipe, reviewed_on='2026-12-08', expected_pages=9, expected_figures=10,
            summary='Eight priority pages, one supplementary page, ten figures and one weighted ornament fit technique.')


if __name__ == '__main__':
    main()
