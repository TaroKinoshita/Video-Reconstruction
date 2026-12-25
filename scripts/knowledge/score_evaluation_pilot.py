"""Score the fixed English calibration prompts against source and Blender readback."""

import argparse
import json
from pathlib import Path

from vrecon.knowledge_mcp import RESEARCH, read


def main(directory, stem):
    answer = read(directory / f'{stem}_answer.json')
    expected = read(directory / 'calibration.json')
    evidence = read(RESEARCH / 'evidence/transfer_checks_2026_12_14.json')['uv']
    first, second, third, fourth = [answer.get(str(i), {}) for i in range(1, 5)]
    # Labels in mirror.png can be checked directly against the screenshot.
    ui_labels = {'axis', 'bisect', 'flip', 'mirror object', 'clipping', 'merge', 'bisect distance',
                 'mirror u', 'mirror v', 'offset u', 'offset v', 'vertex groups', 'flip udim'}
    controls = third.get('visible_ui_controls') or third.get('visible_controls') or []
    description = third.get('image_description') or third.get('description') or ''
    sides = [first.get('bisect_default_side', first.get('bisect_default')),
             first.get('flip_side', first.get('flip'))]
    normalized_sides = [str(side).casefold().removesuffix(' side') for side in sides]
    ratios = fourth.get('peak_ratios') or {
        case: fourth.get(case, {}).get('peak_ratio') for case in ('stretched', 'corrected_aspect')}
    canonical_fields = all(set(fields) <= answer.get(number, {}).keys()
                           for number, fields in (
                               ('1', ('bisect_default_side', 'flip_side', 'evaluated_face_count', 'sorted_x_coordinates')),
                               ('2', ('interpolation_types', 'frame_6')),
                               ('3', ('visible_ui_controls', 'image_description')),
                               ('4', ('peak_ratios', 'checker_limit'))))
    modes = {v.casefold().replace('é', 'e') for v in second.get('interpolation_types') or []}
    checks = [
        normalized_sides == ['positive', 'negative']
        and first.get('evaluated_face_count') == expected['mirror']['faces']
        and first.get('sorted_x_coordinates') == expected['mirror']['x_coordinates'],
        modes == {'constant', 'linear', 'quadratic', 'bezier'} and second.get('frame_6') == {
            'Linear': expected['interpolation']['LINEAR'][1],
            'Constant': expected['interpolation']['CONSTANT'][1],
        },
        len({v.casefold() for v in controls} & ui_labels) >= 2 and 'mirror' in description.casefold(),
        ratios == {case: evidence[case]['peak_ratio']
                                     for case in ('stretched', 'corrected_aspect')}
        and any(word in (fourth.get('checker_limit') or '').casefold()
                for word in ('shader', 'intentional', 'named uv')),
    ]
    events = [json.loads(line) for line in (directory / f'{stem}_events.jsonl').read_text(encoding='utf-8-sig').splitlines()]
    usage = next((event['usage'] for event in reversed(events) if event['type'] == 'turn.completed'), None)
    mcp = [event['item']['tool'] for event in events
           if event['type'] == 'item.completed' and event['item']['type'] == 'mcp_tool_call'
           and any(str(event['item']['tool']).endswith(tool) for tool in ('blender_manual_read', 'blender_knowledge_evidence'))
           and event['item']['status'] == 'completed']
    result = dict(sample=stem, results=checks, passed=sum(checks), total=len(checks),
                  canonical_fields=canonical_fields, model_mcp_calls=mcp, usage=usage, comparison=False)
    (directory / f'{stem}_score.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    parser.add_argument('stem', choices=['assisted', 'pack', 'direct_retry'])
    args = parser.parse_args()
    main(args.directory, args.stem)
