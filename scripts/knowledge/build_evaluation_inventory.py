"""List every saved manual page, recipe, claim, and workflow for evaluation."""

import argparse
import json
from pathlib import Path

from vrecon.knowledge_mcp import Knowledge, RESEARCH, ROOT, read


def build():
    knowledge = Knowledge()
    ledger = {row['page']: row for row in read(RESEARCH / 'reading_ledger.json')['pages']}
    path = ROOT / 'runs/manual_5_2/inventory.jsonl'
    source = [json.loads(line) for line in path.read_text(encoding='utf-8').splitlines()]
    pages = []
    for row in source:
        page = row['page']
        record = ledger[page]
        unit = knowledge.units['source:' + page]
        assert row['sha256'] == record['sha256'] == unit['metadata']['source_sha256'], page
        pages.append({
            'id': unit['id'],
            'title': unit['title'],
            'sha256': row['sha256'],
            'delivery': unit['metadata']['reading_format'],
            'saved_text': f'runs/manual_5_2/{Path(page).with_suffix(".txt").as_posix()}',
            'study_note': record['notes'],
            'headings': unit['metadata']['headings'],
            'figures': record['figures_reviewed'],
        })
    assert len({page['id'] for page in pages}) == len(pages) == len(ledger)
    recipes = [
        {'id': key, 'sha256': unit['revision_sha256'], 'status': unit['metadata_status'],
         'conditions': unit['mandatory_conditions'],
         'claims': (unit['metadata'] or {}).get('claims', [])}
        for key, unit in knowledge.units.items() if unit['kind'] == 'recipe_card'
    ]
    workflows = {workflow['id']: workflow for workflow in knowledge.workflows.values()}
    return {
        'corpus_revision': knowledge.revision,
        'pages': pages,
        'recipes': recipes,
        'workflows': workflows,
        'evidence_references': sorted(knowledge.refs),
    }


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    inventory = build()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(inventory, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print({key: len(inventory[key]) for key in ('pages', 'recipes', 'workflows', 'evidence_references')})
