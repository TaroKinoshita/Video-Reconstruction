"""Score the first six narrow checks and require matching MCP receipts."""

import argparse
import json
import math
from pathlib import Path

from vrecon.knowledge_mcp import Knowledge, read


def main(directory):
    pilot = directory / 'pilot'
    receipt = [json.loads(line) for line in (pilot / 'assisted_first_batch_events.jsonl')
               .read_text(encoding='utf-8-sig').splitlines()]
    calls = [e['item'] for e in receipt if e['type'] == 'item.completed'
             and e['item']['type'] == 'mcp_tool_call' and e['item']['status'] == 'completed'
             and not e['item'].get('error')
             and (e['item'].get('result') or {}).get('structured_content')]
    responses = read(pilot / 'assisted_first_batch_answer.json')
    key = read(directory / 'evaluator_key.json')
    knowledge = Knowledge()
    targets = {
        'section-18565': 'positive',
        'section-02157': 'Graph Editor',
    }
    measurements = {
        'evidence-28240': ('metrics', 'side', 'mean_abs_luma_diff', 'flat_vs_woven'),
        'evidence-28337': (),
        'evidence-28346': ('collapsed', 'status'),
        'evidence-28347': ('outside', 'status'),
    }
    for task, path in measurements.items():
        value = knowledge.resolve(key[task]['source']['reference'])['value']
        for field in path:
            value = value[field]
        targets[task] = value
    results = []
    for task, target in targets.items():
        locator = key[task]['source']
        required = ({'reference': locator['reference']} if 'reference' in locator
                    else {'id': locator['page'], 'part': 'text'})
        match = any(all(call['arguments'].get(k) == v for k, v in required.items()) for call in calls)
        actual = responses.get(task)
        correct = (actual.strip().casefold() == target.casefold()
                   if isinstance(actual, str) and isinstance(target, str)
                   else type(actual) in (int, float) and type(target) in (int, float)
                   and math.isclose(actual, target, rel_tol=0, abs_tol=1e-6))
        results.append(dict(id=task, check='narrow checkpoint', source_receipt=match,
                            expected=target, actual=actual, status='pass' if match and correct else 'fail'))
    usage = next(e['usage'] for e in reversed(receipt) if e['type'] == 'turn.completed')
    summary = dict(phase='assisted_only', corpus_revision=knowledge.revision,
                   passed=sum(row['status'] == 'pass' for row in results), usage=usage, results=results)
    (pilot / 'assisted_first_batch_score.json').write_text(json.dumps(summary, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(summary, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    main(parser.parse_args().directory)
