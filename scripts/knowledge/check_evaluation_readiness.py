"""Verify that every task has a resolvable source and track evaluation readiness."""

import argparse
import json
from collections import Counter
from pathlib import Path

from vrecon.knowledge_mcp import Knowledge, RESEARCH, read


def verify_locator(knowledge, locator, pages, workflow_steps):
    if page := locator.get('page'):
        record = pages[page]
        if 'heading_index' in locator:
            assert record['headings'][locator['heading_index']]['text'] == locator['heading'], locator
        if locator.get('part') == 'figure':
            assert record['images'][locator['offset']]['src'] == locator['src'], locator
        if field := locator.get('element'):
            value = record[field]
            count = len(value) if isinstance(value, list) else value
            assert 0 <= locator['offset'] < count, locator
    if card := locator.get('card'):
        unit = knowledge.units[card]
        if 'condition_index' in locator:
            assert unit['mandatory_conditions'][locator['condition_index']], locator
        if claim := locator.get('claim'):
            assert any(row['id'] == claim and row['evidence_ref'] == locator['evidence']
                       for row in unit['metadata']['claims']), locator
    if workflow := locator.get('workflow'):
        steps = workflow_steps[workflow]
        if 'step_index' in locator:
            assert steps[locator['step_index']]['id'] == locator['card'], locator
    if ref := locator.get('reference'):
        assert ref in knowledge.refs, locator


def main(directory):
    tasks = {row['id']: row for row in read(directory / 'tasks.json')}
    key = read(directory / 'evaluator_key.json')
    inv = read(directory / 'inventory.json')
    batches = read(directory / 'batches.json')
    audit = read(directory / 'delivery_audit.json')
    knowledge = Knowledge()
    assert knowledge.revision == inv['corpus_revision'] == audit['corpus_revision']
    membership = {task: batch['id'] for batch in batches for task in batch['task_ids']}
    assert set(membership) == set(tasks) == set(key)
    assert sum(len(batch['task_ids']) for batch in batches) == len(tasks)
    pages = {}
    for row in inv['pages']:
        page = row['id'].removeprefix('source:')
        pages[row['id']], _ = knowledge.manual.load(page, row['sha256'])
    steps = {workflow['id']: workflow['steps'] for workflow in knowledge.workflows.values()}
    ledger = {row['page']: row for row in read(
        RESEARCH / 'reading_ledger.json')['pages']}
    for ref in sorted(knowledge.refs):
        knowledge.call('blender_knowledge_evidence', {'reference': ref})
    statuses = Counter()
    with (directory / 'readiness.jsonl').open('w', encoding='utf-8') as output:
        for task_id, task in tasks.items():
            spec = key[task_id]
            assert task['prompt'] and spec['assess'] and spec['status'] == 'pending'
            verify_locator(knowledge, spec['source'], pages, steps)
            needs_fixture = task['kind'] == 'application'
            record = ledger[spec['source']['page'].removeprefix('source:')] if needs_fixture else {}
            candidates = [ref for ref in record.get('api_evidence', [])
                          if (RESEARCH / ref.partition('#')[0]).is_file()]
            status = 'needs_fixed_fixture' if needs_fixture else 'source_link_verified'
            statuses[status] += 1
            row = dict(id=task_id, batch=membership[task_id], kind=task['kind'],
                       preparation=status, execution='pending')
            if needs_fixture:
                row['fixture_candidates'] = candidates
                if candidates:
                    statuses['application_with_prior_evidence'] += 1
            output.write(json.dumps(row, ensure_ascii=False) + '\n')
    result = dict(corpus_revision=knowledge.revision, counts=statuses, tasks=len(tasks),
                  batches=len(batches), evidence_references=len(knowledge.refs))
    (directory / 'readiness_summary.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    main(parser.parse_args().directory)
