"""Use local Chromium through Playwright to prepare PNG previews for original SVG resources."""

import hashlib
import os
from pathlib import Path

from playwright.sync_api import sync_playwright


ROOT = Path(__file__).resolve().parents[2]
ARCHIVE = Path(os.environ.get(
    'VRECON_MANUAL_ARCHIVE', Path.home() / 'Downloads/blender_manual_v520_en.html'))
OUTPUT = ROOT / 'runs/manual_5_2/svg_previews'


def main():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    count = 0
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel='chrome', headless=True)
        context = browser.new_context(java_script_enabled=False, viewport={'width': 1600, 'height': 1200})
        context.route('**/*', lambda route: route.abort())
        page = context.new_page()
        for path in sorted((ARCHIVE / '_images').glob('*.svg')):
            data = path.read_bytes()
            name = hashlib.sha256(data).hexdigest() + '.png'
            svg = data.decode('utf-8-sig')
            page.set_content('<style>body{margin:0} svg{max-width:1600px;max-height:1200px}</style>' + svg)
            page.locator('svg').first.screenshot(path=OUTPUT / name, omit_background=True)
            count += 1
        browser.close()
    print(f'{count} SVG previews generated.')


if __name__ == '__main__':
    main()
