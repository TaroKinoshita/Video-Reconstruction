"""Prepare and score bounded assisted evidence lookups with exact MCP receipts."""

import argparse
import json
import math
from pathlib import Path

from vrecon.knowledge_mcp import Knowledge, read


def write(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def leaves(value, path=()):
    if isinstance(value, dict):
        for key, child in value.items():
            yield from leaves(child, (*path, key))
    elif isinstance(value, list):
        for index, child in enumerate(value):
            yield from leaves(child, (*path, index))
    elif type(value) in (float, int, bool) or isinstance(value, str) and 0 < len(value) <= 600:
        yield path, value


def prepare(directory, batch, limit):
    knowledge = Knowledge()
    assert knowledge.revision == read(directory / 'inventory.json')['corpus_revision']
    key = read(directory / 'evaluator_key.json')
    used = {row['id'] for row in read(directory / 'pilot/assisted_first_batch_score.json')['results']}
    for existing in (directory / 'evidence_batches').glob('*/key.json'):
        used.update(row['id'] for row in read(existing)['checks'])
    if batch.exists():
        raise FileExistsError(batch)
    checks = []
    for task, spec in key.items():
        if not task.startswith('evidence-') or task in used:
            continue
        ref = spec['source']['reference']
        response = knowledge.call('blender_knowledge_evidence', {'reference': ref})
        value = response['value']
        candidates = sorted(leaves(value), key=lambda row: (
            0 if type(row[1]) is float and row[1] not in (0, 1) else
            1 if type(row[1]) is int and row[1] > 1 else 2, len(row[0])))
        if not candidates:
            continue
        path, target = candidates[0]
        prefix = []
        block = value
        while len(json.dumps(block, ensure_ascii=False).encode()) > 2600 and len(prefix) < len(path):
            token = path[len(prefix)]
            prefix.append(token)
            block = block[token]
        if len(prefix) == len(path) and prefix:
            # Keep large-array scalar projections out of the substantive reading score.
            scope = 'single projected value'
        else:
            scope = 'scalar evidence lookup'
        checks.append(dict(id=task, reference=ref, path=path[len(prefix):], request_path=prefix,
                           scope=scope, expected=target,
                           revision_sha256=response['revision_sha256']))
        if len(checks) >= limit:
            break
    if not checks:
        print('No unassigned scalar evidence items remain.')
        return False
    batch.mkdir(parents=True, exist_ok=False)
    batch_prompt = [
        'Use only the connected Blender knowledge MCP. Call blender_knowledge_evidence for each exact reference.',
        'Return a flat JSON object keyed by task ID. Each value is the exact scalar at the listed path inside the response value.',
        'A path of [] means the value itself. Use null when the reference cannot be read. Avoid additional text.',
        '',
    ]
    for item in checks:
        batch_prompt.append(f'- {item["id"]}  {item["reference"]}  '
                            f'request path {json.dumps(item["request_path"], ensure_ascii=False)}; '
                            f'value path {json.dumps(item["path"], ensure_ascii=False)}')
    (batch / 'prompt.md').write_text('\n'.join(batch_prompt) + '\n', encoding='utf-8')
    write(batch / 'key.json', dict(corpus_revision=knowledge.revision, checks=checks))
    write(batch / 'schema.json', dict(type='object', additionalProperties=False,
          required=[item['id'] for item in checks],
          properties={item['id']: {'type': [
              {int: 'integer', float: 'number', bool: 'boolean', str: 'string'}[type(item['expected'])],
              'null']} for item in checks}))
    print(f'{len(checks)} evidence checks prepared.')
    return True


def same(actual, expected):
    if type(expected) in (float, int):
        return type(actual) in (float, int) and math.isclose(actual, expected, rel_tol=1e-10, abs_tol=1e-10)
    if isinstance(expected, str) and isinstance(actual, str):
        return actual.replace('\r\n', '\n').strip() == expected.replace('\r\n', '\n').strip()
    return type(actual) is type(expected) and actual == expected


def score(batch):
    key = read(batch / 'key.json')
    answer = read(batch / 'answer.json')
    events = [json.loads(line) for line in (batch / 'events.jsonl').read_text(encoding='utf-8-sig').splitlines()]
    receipts = {}
    for event in events:
        item = event.get('item', {})
        if (event['type'] == 'item.completed' and item.get('type') == 'mcp_tool_call'
                and item.get('tool') == 'blender_knowledge_evidence' and item.get('status') == 'completed'
                and not item.get('error')):
            result = (item.get('result') or {}).get('structured_content') or {}
            ref = item['arguments']['reference']
            request_path = item['arguments'].get('path', [])
            if result.get('reference') == ref and result.get('path', []) == request_path:
                receipts[ref, tuple(request_path)] = result.get('revision_sha256')
    checks = []
    for spec in key['checks']:
        actual = answer.get(spec['id'])
        parent = tuple(spec.get('request_path', []))
        value_path = parent + tuple(spec['path'])
        parent_read = receipts.get((spec['reference'], parent)) == spec['revision_sha256']
        value_read = receipts.get((spec['reference'], value_path)) == spec['revision_sha256']
        retrieved = parent_read or value_read
        scope = 'single projected value' if value_read and not parent_read else spec.get(
            'scope', 'scalar evidence lookup')
        checks.append(dict(id=spec['id'], reference=spec['reference'], source_receipt=retrieved, scope=scope,
                           actual=actual, expected=spec['expected'],
                           status='pass' if retrieved and same(actual, spec['expected']) else 'fail'))
    summary = dict(corpus_revision=key['corpus_revision'], assisted_only=True, scope='scalar evidence lookup',
                   passed=sum(row['status'] == 'pass' for row in checks), total=len(checks),
                   usage=next(e['usage'] for e in reversed(events) if e['type'] == 'turn.completed'),
                   results=checks)
    write(batch / 'score.json', summary)
    print(json.dumps({key: value for key, value in summary.items() if key != 'results'}, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['prepare', 'score'])
    parser.add_argument('directory', type=Path)
    parser.add_argument('name')
    parser.add_argument('--limit', type=int, default=20, choices=range(1, 31), metavar='1..30')
    args = parser.parse_args()
    if not args.name or not args.name.isascii() or not args.name.replace('-', '').isalnum():
        parser.error('Use ASCII letters, digits or hyphens for the batch name.')
    target = args.directory / 'evidence_batches' / args.name
    if args.action == 'prepare':
        if not prepare(args.directory, target, args.limit):
            raise SystemExit(3)
    else:
        score(target)
