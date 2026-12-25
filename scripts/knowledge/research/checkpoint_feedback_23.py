"""Measure transfer and drift in the bound reference grid."""

from math import dist

from checkpoint_materials import RESEARCH, ROOT, SOURCE, read, sha
from checkpoint_render_study import publish


OUTPUT = ROOT/'runs/knowledge_pilot/feedback_23'
MANIFEST = 'evidence/feedback_23_geometry_5_2_0.json'
REPORT = 'FEEDBACK_23_READING.md'


def evidence():
    data = read(OUTPUT/'observations.json')
    assert data['reopened'] and data['version'] == '5.2.0 LTS'
    assert data['stack'] == ['HOOK','LAPLACIANDEFORM'] and data['iterations'] == 5
    rest, direct, bound = (data[key] for key in ('rest','direct','bound'))
    assert len(rest) == 63 and len(direct) == len(bound) == len(rest)
    assert max(dist(a,b) for a,b in zip(rest,data['base'],strict=True)) < 1e-6
    center = len(rest)//2
    row_indices = range(center-4,center+5)
    measures = dict(center_vertex=center,hook_only_center_z=direct[center][2]-rest[center][2],
        solver_center_z=bound[center][2]-rest[center][2],
        fixed_rail_max_error=max(dist(rest[i],bound[i]) for i in data['left']),
        moved_rail_max_error=max(dist(direct[i],bound[i]) for i in data['right']),
        middle_row_hook_only=[direct[i][2]-rest[i][2] for i in row_indices],
        middle_row_bound=[bound[i][2]-rest[i][2] for i in row_indices])
    assert abs(measures['hook_only_center_z']) < 1e-6
    assert .098 < measures['solver_center_z'] < .101
    assert .001 < measures['fixed_rail_max_error'] < .003 and .001 < measures['moved_rail_max_error'] < .003
    assert measures['middle_row_bound'] == sorted(measures['middle_row_bound'])
    return dict(data,measurement_summary=measures,blend_sha256=sha(OUTPUT/'laplacian_anchor_transfer.blend'),
                inputs_sha256={p:sha(ROOT/p) for p in ('src/vrecon/scene/manual_laplacian_anchor_transfer.py',
                    'src/vrecon/scene/manual_hook_vertex_parent.py')})


def recipe():
    card = 'cards/laplacian_deform_anchor_transfer.md'
    checks = [
        'Confirm a populated anchor group and the intended rest pose before binding after the Hook.',
        'Compare evaluated positions with and without the solver at the same controller pose.',
        'Measure fixed and moved anchor errors against the intended tolerance and confirm the binding after reopening.',
    ]
    sources = ('modeling/modifiers/deform/laplacian_deform.html','modeling/modifiers/deform/hooks.html')
    return dict(id='laplacian_deform_anchor_transfer',card=card,card_sha256=sha(RESEARCH/card),
        tags=['laplacian deform anchor drift','propagate hook boundary motion','bound deform anchor rail'],
        search_phrases=['laplacian deform anchor drift'],japanese_aliases=[],
        symptoms=['A Hook moves the border without moving the middle of a mesh','Fixed Laplacian anchors shift after binding'],
        target_manual_version='5.2',tested_runtime='5.2.0 LTS',tested_engine='NOT_APPLICABLE',tested_device='CPU',
        mechanism_probe_engine_scope='9 by 7 quad grid, Hook and bound Laplacian Deform, one moved pose and five iterations.',
        mandatory_conditions=checks,application_checks=checks,detail_notes=REPORT,pitfalls_and_checks=REPORT,
        source_sha256={p:sha(SOURCE/p) for p in sources},claims=[
            dict(id='interior-motion-and-anchor-error',statement='The bound solver transferred the rail move into the interior and allowed small positional errors on both anchor rails.',
                documented=False,api_checked=True,numerically_checked=True,visually_checked=False,
                evidence_ref=MANIFEST+'#/measurement_summary',supporting_evidence_refs=[MANIFEST+'#/direct',MANIFEST+'#/bound'])])


if __name__ == '__main__':
    publish(23,evidence(),recipe(),reviewed_on='2026-12-07',expected_pages=10,expected_figures=0,rendered=False,
            summary='Ten Object editing pages and one measured Laplacian Deform anchor recipe.')
