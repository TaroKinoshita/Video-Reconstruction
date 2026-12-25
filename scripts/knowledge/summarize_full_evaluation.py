"""Reconcile checkpoint results without treating partial checks as full task grades."""

import argparse
import hashlib
import json
from pathlib import Path

from vrecon.knowledge_mcp import read


def main(directory):
    inventory = read(directory / 'inventory.json')
    tasks = read(directory / 'tasks.json')
    batches = read(directory / 'batches.json')
    keys = read(directory / 'evaluator_key.json')
    revision = inventory['corpus_revision']
    first = directory / 'pilot/assisted_first_batch_score.json'
    files = [first, *sorted((directory / 'evidence_batches').glob('*/score.json'))]
    latest = {}
    initial = {}
    for path in files:
        record = read(path)
        assert record['corpus_revision'] == revision, path
        for row in record['results']:
            initial.setdefault(row['id'], row)
        latest.update({row['id']: row for row in record['results']})
    evidence_keys = {task['id'] for task in tasks if task['kind'] == 'evidence'}
    assert set(latest) <= set(keys)
    evidence_scored = evidence_keys.intersection(latest)
    paths = sorted((directory / 'evidence_batches').glob('*/key.json'))
    assigned = {item['id'] for path in paths for item in read(path)['checks']}
    controls = read(directory / 'pilot/application_controls.json')['controls']
    predictions_path = directory / 'pilot/application_predictions_score.json'
    final = directory / 'final_scene'
    names = ('starter.blend', 'reference_main.png', 'reference_oblique.png', 'reference_views.json', 'hinge_reference.json')
    artifacts = {name: hashlib.sha256((final / name).read_bytes()).hexdigest()
                 for name in names if (final / name).is_file()}
    result = {
        'corpus_revision': revision, 'full_tasks': len(tasks), 'batches': len(batches),
        'narrow_checkpoints_scored': len(latest),
        'narrow_checkpoints_passed': sum(row['status'] == 'pass' for row in latest.values()),
        'evidence': {
            'total': len(evidence_keys), 'scored': len(evidence_scored),
            'passed': sum(latest[key]['status'] == 'pass' for key in evidence_scored),
            'first_attempt_passed': sum(initial[key]['status'] == 'pass' for key in evidence_scored),
            'rechecked': sorted(key for key in evidence_scored if initial[key] is not latest[key]),
            'projected_scalar_passes': sum(latest[key]['status'] == 'pass'
                                           and latest[key].get('scope') == 'single projected value' for key in evidence_scored),
            'assigned_waiting_for_score': sorted(assigned - evidence_scored),
            'unassigned': sorted(evidence_keys - evidence_scored - assigned),
        },
        'added_application_controls': controls,
        'application_predictions': read(predictions_path) if predictions_path.exists() else None,
        'comparison_input_hashes': artifacts,
        'comparison_status': 'pending',
    }
    (directory / 'execution_summary.json').write_text(
        json.dumps(result, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    print(json.dumps({key: value for key, value in result['evidence'].items()
                      if not isinstance(value, list)}, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    main(parser.parse_args().directory)
