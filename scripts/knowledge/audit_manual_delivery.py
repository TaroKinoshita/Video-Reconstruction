"""Verify text transfer and every page-linked figure in the saved manual."""

import asyncio
import base64
import hashlib
import json
import sys
from collections import Counter

from vrecon.manual_delivery import heading_ranges
from vrecon.knowledge_mcp import Knowledge, ROOT


async def check_stdio(samples):
    from mcp import Client
    from mcp.client.stdio import StdioServerParameters

    args = ['-X', 'utf8', '-m', 'vrecon.knowledge_mcp']
    async with Client(StdioServerParameters(command=sys.executable, args=args, cwd=ROOT)) as client:
        for label, (page_id, index, checksum, mime) in samples.items():
            result = await client.call_tool('blender_manual_read', dict(id=page_id, part='figure', offset=index))
            assert not result.is_error, result
            item = result.content[1]
            assert item.type == ('resource' if mime == 'image/svg+xml' else 'image'), mime
            payload = item.resource.blob if item.type == 'resource' else item.data
            assert hashlib.sha256(base64.b64decode(payload)).hexdigest() == checksum, page_id
            if mime == 'image/svg+xml':
                assert result.content[2].mime_type == 'image/png'
        offset, parts = 0, []
        while offset is not None:
            result = await client.call_tool('blender_manual_read', dict(
                id='source:glossary/index.html', part='text', offset=offset))
            assert not result.is_error, result
            parts.append(result.structured_content['text'])
            offset = result.structured_content['next_offset']
        assert ''.join(parts).encode('utf-8') == (ROOT / 'runs/manual_5_2/glossary/index.txt').read_bytes()
        result = await client.call_tool('blender_manual_read', dict(
            id='source:animation/keyframes/introduction.html', part='section', heading=2))
        assert not result.is_error, result
        section = result.structured_content
        assert section['heading']['text'] == 'Interpolation' and 'Graph Editor' in section['text']
    return sorted(samples)


def main():
    knowledge = Knowledge()
    counts = Counter()
    samples = {}
    largest = 0
    for key, unit in knowledge.units.items():
        if unit['kind'] != 'source_reading':
            continue
        meta = unit['metadata']
        record, path = knowledge.manual.load(meta['source_page'], meta['source_sha256'])
        offset, parts = 0, []
        while offset is not None:
            response = knowledge.call('blender_manual_read', dict(id=key, part='text', offset=offset))
            parts.append(response['text'])
            offset = response['next_offset']
        body = ''.join(parts)
        assert body.encode('utf-8') == path.read_bytes(), key
        ranges = heading_ranges(body, record['headings'])
        if ranges:
            assert ''.join(body[start:stop] for start, stop in ranges) == body[ranges[0][0]:], key
        counts['addressable_sections'] += len(ranges)
        counts['pages'] += 1
        counts['text_chunks'] += len(parts)
        offset, headings, figures = 0, [], []
        while offset is not None:
            response = knowledge.call('blender_manual_read', dict(id=key, part='index', offset=offset))
            headings.extend(response['headings'])
            figures.extend(response['figures'])
            offset = response['next_offset']
        assert headings == record['headings'] and figures == knowledge.manual.figures(record), key
        for figure in figures:
            entry, data = knowledge.manual.figure(record['page'], figures, figure['index'])
            assert entry['status'] == 'available' and data, (key, entry)
            sample = (key, figure['index'], entry['sha256'], entry['mime_type'])
            samples.setdefault(entry['mime_type'], sample)
            if entry['bytes'] > largest:
                largest = entry['bytes']
                samples['largest_image'] = sample
            if entry['mime_type'] == 'image/svg+xml':
                preview = knowledge.manual.extracted / 'svg_previews' / (entry['sha256'] + '.png')
                assert preview.read_bytes().startswith(b'\x89PNG\r\n\x1a\n'), preview
            counts[entry['mime_type']] += 1
    assert counts['pages'] == 2361
    report = dict(corpus_revision=knowledge.revision, counts=counts, stdio_media=asyncio.run(check_stdio(samples)))
    output = ROOT / 'runs/knowledge_pilot/full_knowledge_evaluation/delivery_audit.json'
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
