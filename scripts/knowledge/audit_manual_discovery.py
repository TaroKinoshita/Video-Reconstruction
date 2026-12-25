"""Probe all saved pages by title with a chapter hint."""

import argparse
import json
from collections import Counter
from pathlib import Path

from vrecon.knowledge_mcp import Knowledge


def main(output, chapter_filter=False):
    knowledge = Knowledge()
    scope = {'blender_version': '5.2.0', 'engine': 'UNKNOWN'}
    rows = []
    for key, unit in knowledge.units.items():
        if unit['kind'] != 'source_reading':
            continue
        page = unit['metadata']['source_page']
        parts = page.split('/')
        title = unit['title'] or Path(page).stem.replace('_', ' ')
        chapter = parts[0].replace('_', ' ') if len(parts) > 1 else 'manual'
        query = title if chapter_filter else f'{title} {chapter}'
        prefix = parts[0] if chapter_filter and len(parts) > 1 else '' if chapter_filter else None
        response = knowledge.search(query[:500], scope, manual_path_prefix=prefix)
        candidates = [hit['id'] for hit in response['hits']]
        rank = candidates.index(key) + 1 if key in candidates else None
        rows.append(dict(id=key, query=query, rank=rank, candidates=candidates))
    count = Counter('first' if row['rank'] == 1 else 'second_to_fifth' if row['rank']
                    else 'outside_top_five' for row in rows)
    record = dict(corpus_revision=knowledge.revision, chapter_filter=chapter_filter,
                  counts=count, total=len(rows), rows=rows)
    output.write_text(json.dumps(record, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({key: value for key, value in record.items() if key != 'rows'}, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    parser.add_argument('--chapter-filter', action='store_true')
    args = parser.parse_args()
    main(args.output, args.chapter_filter)
