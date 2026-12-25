"""Export an assisted calibration pack over the real local MCP transport."""

import argparse
import asyncio
import base64
import json
import sys
from pathlib import Path

from mcp import Client
from mcp.client.stdio import StdioServerParameters
from vrecon.knowledge_mcp import ROOT


async def prepare(output):
    mirror = 'source:modeling/modifiers/generate/mirror.html'
    animation = 'source:animation/keyframes/introduction.html'
    reference = 'evidence/transfer_checks_2026_12_14.json#/uv'
    args = ['-X', 'utf8', '-m', 'vrecon.knowledge_mcp']
    async with Client(StdioServerParameters(command=sys.executable, args=args, cwd=ROOT)) as client:
        sections = []
        requests = [(mirror, 'text', 0), (animation, 'text', 0),
                    (mirror, 'figure', 0), (animation, 'figure', 1)]
        for source, part, index in requests:
            response = await client.call_tool('blender_manual_read', dict(id=source, part=part, offset=index))
            assert not response.is_error, response
            info = response.structured_content
            if part == 'text':
                sections.append(f'### {source}\n{info["text"]}')
            else:
                # The two fixed calibration figures are PNGs.
                content = response.content[1]
                assert content.type == 'image' and content.mime_type == 'image/png'
                filename = ('mirror' if source == mirror else 'interpolation') + '.png'
                (output / filename).write_bytes(base64.b64decode(content.data))
        response = await client.call_tool('blender_knowledge_evidence', dict(reference=reference))
        assert not response.is_error, response
        sections.append(f'### {reference}\n{json.dumps(response.structured_content["value"], indent=2)}')
    prompt = (output / 'assisted_prompt.md').read_text(encoding='utf-8')
    intro = (
        'Use the source text and evidence supplied below and the two attached images. '
        'The first attachment is the Mirror options; the second is the interpolation comparison. '
        'The coordinator retrieved these resources through MCP. Do not call tools. '
        'Answer the four questions as a JSON object with keys "1", "2", "3", "4".\n\n'
        'For 1, use fields bisect_default_side, flip_side, evaluated_face_count and sorted_x_coordinates. '
        'For 2, use interpolation_types and frame_6 with Linear and Constant. '
        'For 3, use visible_ui_controls and image_description. '
        'For 4, use peak_ratios with stretched and corrected_aspect, and checker_limit.\n\n')
    questions = prompt.split('\n\n', 1)[1]
    (output / 'assisted_pack.md').write_text(intro + questions + '\n\n' + '\n\n'.join(sections), encoding='utf-8')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    asyncio.run(prepare(parser.parse_args().output))
