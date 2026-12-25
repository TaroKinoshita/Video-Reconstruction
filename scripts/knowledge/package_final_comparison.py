"""Assemble identical candidate-visible inputs for the eventual paired scene trial."""

import argparse
import hashlib
import json
import shutil
from pathlib import Path

from vrecon.knowledge_mcp import ROOT


FILES = ('starter.blend', 'starter.json', 'reference_main.png', 'reference_oblique.png', 'reference_views.json')


def main(source, output):
    brief = (ROOT / 'docs/BLENDER_FINAL_SCENE_BRIEF.md').read_text(encoding='utf-8')
    start = brief.index('## What both submissions must deliver')
    end = brief.index('## Match the conditions')
    body = brief[start:end]
    paragraph, _, _ = body.rpartition('\n\nThe shared blockout')
    if not paragraph:
        raise ValueError('Candidate brief section is missing.')
    brief_path = source / 'builder_brief.md'
    brief_path.write_text('# Lighthouse maintenance room\n\n' + paragraph + '\n\n'
                          'Open starter.blend. Use reference_main.png and reference_oblique.png as the visual targets. '
                          'Use starter.json and reference_views.json for the scale and camera settings.\n',
                          encoding='utf-8')
    output.mkdir(parents=True, exist_ok=True)
    hashes = {}
    for name in (*FILES, brief_path.name):
        source_file = source / name
        destination = output / name
        shutil.copyfile(source_file, destination)
        digest = hashlib.sha256(source_file.read_bytes()).hexdigest()
        assert hashlib.sha256(destination.read_bytes()).hexdigest() == digest, destination
        hashes[name] = digest
    (output / 'inputs_sha256.json').write_text(json.dumps(hashes, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(hashes, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    main(args.source, args.output)
