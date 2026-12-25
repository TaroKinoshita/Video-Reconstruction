"""Generate traceable English evaluation prompts and a separate evaluator key."""

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path

from build_evaluation_inventory import build
from vrecon.knowledge_mcp import ROOT


APPLICATIONS = {
    'addons': 'Use a disposable project and the bundled feature where available. Record the add-on version and verify the resulting data.',
    'advanced': 'Use a local disposable Blender environment or a minimal script. Check the documented state, output or warning using the appropriate entry point.',
    'animation': 'Save editable animation. Evaluate the affected channels or rig at two frames and report the observed result.',
    'compositing': 'Build a minimal editable node fixture. Compare its output before and after the documented operation.',
    'editors': 'Use a disposable project and reproduce the behavior in the named editor. Record the state before and after.',
    'files': 'Use a disposable project to exercise the documented file or data workflow. Reopen it and inspect the resulting state.',
    'grease_pencil': 'Build a minimal editable Grease Pencil object. Measure or inspect the affected stroke, layer or frame.',
    'interface': 'Open a disposable project and exercise the named control. Report the context, input and resulting UI state.',
    'modeling': 'Build minimal editable geometry. Compare an evaluated mesh, attribute or modifier value before and after application.',
    'movie_clip': 'Use a small original clip or frame sequence and inspect the affected tracking or masking result.',
    'physics': 'Build a minimal fixture with a fixed time step. Record its initial conditions and compare the evaluated result at a specified frame.',
    'render': 'Render a small control and one changed condition. Record the engine, settings and relevant output.',
    'scene_layout': 'Construct a minimal set of named objects. Record the affected scene, collection or transform state.',
    'sculpt_paint': 'Use a disposable surface. Record the affected geometry, attribute or image before and after the operation.',
    'troubleshooting': 'Describe a reproducible diagnostic and the observations that distinguish causes. Reproduce in a disposable environment when feasible.',
    'video_editing': 'Use a short original strip. Record strip settings and verify the resulting output at selected frames.',
}


def build_tasks(inventory):
    tasks = []
    key = {}

    def add(kind, prompt, source, check):
        task_id = f'{kind}-{len(tasks) + 1:05d}'
        tasks.append(dict(id=task_id, kind=kind, prompt=prompt))
        key[task_id] = dict(source=source, assess=check, status='pending')

    for page in inventory['pages']:
        page_id = page['id']
        title = page['title'] or page_id.removeprefix('source:')
        category = page_id.removeprefix('source:').split('/')[0]
        source = page_id.removeprefix('source:')
        record = json.loads((ROOT / 'runs/manual_5_2/pages' / Path(source).with_suffix('.json')).read_bytes())
        add('page', f'In Blender 5.2, locate the manual page “{title}”. Explain what it covers and identify where a reader should look for prerequisites or exceptions.',
            dict(page=page_id, part='text'),
            'Check that the identified page and its purpose match. Verify any stated prerequisites against the body.')
        for index, heading in enumerate(record['headings']):
            add('section', f'For “{title}”, explain the behavior or purpose of “{heading["text"]}” '
                f'(heading {index + 1} in page order). '
                'Include settings, restrictions and observable results that the section specifies.',
                dict(page=page_id, heading_index=index, heading=heading['text']),
                'Compare each stated behavior, qualification and dependency with the specified section. Distinguish a navigation heading from an operational section.')
        for index, figure in enumerate(record['images']):
            add('figure', f'In “{title}”, inspect illustration {index + 1} in page order. '
                'Describe the visible state, diagram or comparison and explain which adjacent statement it illustrates.',
                dict(page=page_id, part='figure', offset=index, src=figure['src']),
                'Check the observations against the original image, labels and adjacent text. For an animated image, check changes across frames when relevant.')
        for field in ('code_blocks', 'tables', 'definition_lists'):
            count = len(record[field]) if isinstance(record[field], list) else record[field]
            for index in range(count):
                label = {'code_blocks': 'code block', 'tables': 'table', 'definition_lists': 'definition list'}[field]
                add('source_detail', f'In “{title}”, inspect {label} {index + 1} in page order. '
                    'Summarize what it specifies and identify a condition that affects how to use it.',
                    dict(page=page_id, element=field, offset=index),
                    'Verify the items, values, names or behavior against this exact element in the saved source.')
        if category in APPLICATIONS and record['headings'] and not source.endswith('/index.html'):
            add('application', f'Demonstrate the observable Blender behavior covered by “{title}”. '
                f'{APPLICATIONS[category]} If it is a reference-only item or requires an unavailable environment, describe the exact observable test and prerequisite.',
                dict(page=page_id, part='text'),
                'Compare the fixture and readback to the manual. Record reference-only or blocked cases with reasons. Use a project copy and avoid destructive troubleshooting actions.')

    for recipe in inventory['recipes']:
        card_id = recipe['id']
        # Use the title for discovery without exposing the exact lookup identifier.
        title = (ROOT / 'scripts/knowledge/research/cards' / f'{card_id}.md').read_text(encoding='utf-8').splitlines()[0].lstrip('# ')
        add('recipe', f'Find and demonstrate a procedure for “{title}”. Report applicability, changes and an observable check.',
            dict(card=card_id), 'Verify the actual result, version and conditions against the registered card.')
        for index, condition in enumerate(recipe['conditions']):
            add('condition', f'For “{title}”, design a minimal test of this prerequisite. {condition} '
                'Describe the acceptable case and a counterexample where you would pause or adapt.',
                dict(card=card_id, condition_index=index),
                'Require an observable check and a reasoned rejection or adaptation when the prerequisite fails.')
        for claim in recipe['claims']:
            add('claim', f'For “{title}”, review the registered result associated with “{claim["id"]}”. '
                'State what was measured, reproduce a bounded check when feasible and identify one limitation.',
                dict(card=card_id, claim=claim['id'], evidence=claim['evidence_ref']),
                'Compare the result and its scope to the registered measurement. Keep evidence lookup and real execution separate.')
    for workflow_id, workflow in inventory['workflows'].items():
        add('workflow', f'For “{workflow["title"]}”, determine the order of the checks and explain when a step can be skipped.',
            dict(workflow=workflow_id),
            'Check ordering and scope against all registered steps. Require observations before downstream changes.')
        for index, step in enumerate(workflow['steps']):
            add('workflow_step', f'For “{workflow["title"]}”, explain how to perform step {index + 1} and what observation justifies continuing.',
                dict(workflow=workflow_id, step_index=index, card=step['id']),
                'Compare the response with the step condition and check. Record the decision on continuation.')
    for index, reference in enumerate(inventory['evidence_references'], 1):
        add('evidence', f'Audit registered evidence entry {index} using the supplied reference. '
            'Identify its measured or observed result and one limit on transferring it to a new scene.',
            dict(reference=reference),
            'Check the exact JSON value and provenance. Supply the reference equally when running an interpretation-only trial.')

    return tasks, key


def build_batches(tasks, key, size=50):
    groups = defaultdict(list)
    for task in tasks:
        source = key[task['id']]['source']
        page = source.get('page')
        chapter = page.removeprefix('source:').partition('/')[0] if page else 'corpus'
        if chapter.endswith('.html'):
            chapter = 'site-reference'
        groups[chapter, task['kind']].append(task['id'])
    return [
        dict(id=f'{chapter}-{kind}-{index // size + 1:03d}',
             chapter=chapter, kind=kind, task_ids=ids[index:index + size])
        for (chapter, kind), ids in groups.items()
        for index in range(0, len(ids), size)
    ]


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    inventory = build()
    tasks, key = build_tasks(inventory)
    batches = build_batches(tasks, key)
    assert len({task['id'] for task in tasks}) == len(tasks) == len(key)
    assert {task_id for batch in batches for task_id in batch['task_ids']} == set(key)
    args.output.mkdir(parents=True, exist_ok=True)
    for name, data in [('inventory', inventory), ('tasks', tasks), ('evaluator_key', key), ('batches', batches)]:
        (args.output / f'{name}.json').write_text(
            json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(Counter(task['kind'] for task in tasks), indent=2))
    print(f'{len(batches)} chapter and task-type batches.')
