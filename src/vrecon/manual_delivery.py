"""Read bounded text slices and page-linked figures from the saved English manual."""

import base64
import hashlib
import json
import mimetypes
import os
import re
from pathlib import Path
from urllib.parse import unquote, urlsplit


CHUNK_SIZE = 7000
INDEX_SIZE = 32


def heading_ranges(text, headings):
    """Return exact heading slices in the extraction, skipping fenced examples."""
    starts = []
    cursor = 0
    in_code = False
    fence = chr(96) * 3
    for line in text.splitlines(keepends=True):
        if line.strip() == fence:
            in_code = not in_code
        elif not in_code and (match := re.match(r'^(#{1,6}) ', line)):
            starts.append((cursor, len(match[1])))
        cursor += len(line)
    if [level for _, level in starts] != [item['level'] for item in headings]:
        raise ValueError('Section boundaries are ambiguous in this extraction. Read the article text.')
    offsets = [start for start, _ in starts] + [len(text)]
    return list(zip(offsets[:-1], offsets[1:]))


class ManualDelivery:
    def __init__(self, extracted, archive=None):
        self.extracted = extracted
        self.archive = Path(archive or os.environ.get(
            'VRECON_MANUAL_ARCHIVE', Path.home() / 'Downloads/blender_manual_v520_en.html'))

    def load(self, page, expected_hash):
        relative = Path(page)
        record = json.loads((self.extracted / 'pages' / relative.with_suffix('.json')).read_bytes())
        if record['source_sha256'] != expected_hash:
            raise ValueError('Manual extraction and review ledger hashes differ.')
        return record, self.extracted / relative.with_suffix('.txt')

    def figures(self, record):
        return [
            dict(index=index, src=image['src'], alt=image.get('alt', ''))
            for index, image in enumerate(record['images'])
        ]

    def get(self, page, expected_hash, part='index', offset=0, heading=None):
        record, path = self.load(page, expected_hash)
        out = dict(page=page, title=record['title'], part=part, source_sha256=expected_hash,
                   attribution='Blender Documentation Team, Blender 5.2 Manual',
                   source_url=f'https://docs.blender.org/manual/en/5.2/{page}',
                   license_url='https://docs.blender.org/manual/en/5.2/copyright.html')
        if part in ('text', 'section'):
            # Keep the extracted text byte-for-byte, including whitespace and markup.
            raw = path.read_bytes()
            text = raw.decode('utf-8')
            if part == 'section':
                if heading is None or not 0 <= heading < len(record['headings']):
                    raise ValueError('Supply the zero-based heading number from the page index.')
                start, stop = heading_ranges(text, record['headings'])[heading]
                text = text[start:stop]
                out.update(heading_index=heading, heading=record['headings'][heading], article_offset=start)
            end = min(offset + CHUNK_SIZE, len(text))
            if offset > len(text):
                raise ValueError('Text offset is past the end of the page.')
            return dict(out, text=text[offset:end], offset=offset, text_characters=len(text),
                        text_sha256=hashlib.sha256(raw).hexdigest(),
                        next_offset=end if end < len(text) else None)
        figures = self.figures(record)
        if part == 'figure':
            figure, _ = self.figure(page, figures, offset)
            return dict(out, figure=figure)
        if offset > max(len(figures), len(record['headings'])):
            raise ValueError('Index offset is past the end of the page.')
        end = offset + INDEX_SIZE
        return dict(out, headings=record['headings'][offset:end], figures=figures[offset:end],
                    heading_count=len(record['headings']), figure_count=len(figures),
                    next_offset=end if end < max(len(figures), len(record['headings'])) else None)

    def figure(self, page, figures, index):
        if not 0 <= index < len(figures):
            raise ValueError('Use a figure index returned by the page index.')
        entry = figures[index]
        ref = urlsplit(entry['src'])
        base = self.archive.resolve()
        rel = unquote(ref.path)
        path = (base / rel.lstrip('/') if rel.startswith('/') else base / Path(page).parent / rel).resolve()
        if ref.scheme or ref.netloc:
            raise ValueError('Figure is an external reference outside the saved archive.')
        if not path.is_relative_to(base):
            raise ValueError('Figure path is outside the saved archive.')
        if not path.is_file():
            return dict(entry, status='missing_from_archive'), None
        mime_type = mimetypes.guess_type(path.name)[0]
        if mime_type not in {'image/png', 'image/jpeg', 'image/webp', 'image/gif', 'image/svg+xml'}:
            raise ValueError('Unsupported image type in the saved archive.')
        data = path.read_bytes()
        return dict(entry, status='available', mime_type=mime_type, bytes=len(data),
                    sha256=hashlib.sha256(data).hexdigest()), data

    def figure_content(self, page, expected_hash, index):
        from mcp.types import BlobResourceContents, EmbeddedResource, ImageContent

        record, _ = self.load(page, expected_hash)
        figure, data = self.figure(page, self.figures(record), index)
        if data is None:
            return []
        encoded = base64.b64encode(data).decode('ascii')
        mime_type = figure['mime_type']
        if mime_type == 'image/svg+xml':
            original = EmbeddedResource(type='resource', resource=BlobResourceContents(
                uri=f"blender-manual://{page}#figure-{index}", mimeType=mime_type, blob=encoded))
            preview = self.extracted / 'svg_previews' / (figure['sha256'] + '.png')
            if preview.is_file():
                png = base64.b64encode(preview.read_bytes()).decode('ascii')
                return [original, ImageContent(type='image', mimeType='image/png', data=png)]
            return [original]
        return [ImageContent(type='image', mimeType=mime_type, data=encoded)]
