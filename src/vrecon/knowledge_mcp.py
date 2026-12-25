"""Local read-only knowledge pilot. Run with the repository Python environment."""
from __future__ import annotations

import hashlib
import json
import math
import re
from collections import Counter
from pathlib import Path

from jsonschema import Draft202012Validator, ValidationError
from vrecon.manual_delivery import ManualDelivery

ROOT = Path(__file__).resolve().parents[2]
RESEARCH = ROOT / 'scripts/knowledge/research'
VERSION = '0.3-pilot'
MAX_OUTPUT = 48000


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path: Path):
    return json.loads(path.read_text(encoding='utf-8'))


def tokens(text: str) -> list[str]:
    return re.findall(r'[a-z0-9_]+|[\u3040-\u30ff\u3400-\u9fff]+', text.casefold())


def obj(properties, required=None):
    return dict(type='object', properties=properties, required=list(properties) if required is None else required, additionalProperties=False)


SCOPE = obj({'blender_version': {'type': ['string', 'null']}, 'engine': {'enum': ['CYCLES', 'EEVEE', 'UNKNOWN']},
    'lighting_setup': {'enum': ['window_daylight', 'outdoor_daylight', 'studio_key_fill', 'practical_only', 'unknown'],
        'description': 'Optional observed light setup. Excludes scene-specific cards tested in a conflicting setup.'}},
    ['blender_version', 'engine'])
SCHEMAS = {
    'blender_manual_read': obj({'id': {'type': 'string', 'pattern': '^source:'},
        'part': {'enum': ['index', 'text', 'figure', 'section']},
        'heading': {'type': 'integer', 'minimum': 0},
        'offset': {'type': 'integer', 'minimum': 0}}, ['id']),
    'blender_knowledge_search': obj({'query': {'type': 'string', 'minLength': 1, 'maxLength': 500}, 'scope': SCOPE,
        'limit': {'type': 'integer', 'minimum': 1, 'maximum': 5}, 'cursor': {'type': ['string', 'null']},
        'manual_path_prefix': {'type': 'string', 'maxLength': 240,
                               'description': 'Restrict results to saved manual pages in this directory. Use an empty string for manual pages across all chapters.'},
        'include_recipe': {'type':'boolean', 'description':'Return the complete top candidate.'},
        'include_workflow': {'type':'boolean', 'description':'Return a curated sequence and its complete cards when the top match belongs to one. Use for tasks that span several mechanisms.'}}, ['query', 'scope']),
    'blender_knowledge_get': obj({'ids': {'type': 'array', 'minItems': 1, 'maxItems': 3, 'uniqueItems': True,
        'items': {'type': 'string'}}, 'scope': SCOPE, 'detail': {'enum':['application','audit']}}, ['ids','scope']),
    'blender_knowledge_evidence': obj({
        'reference': {'type': 'string', 'minLength': 1, 'maxLength': 500},
        'path': {'type': 'array', 'maxItems': 32,
                 'items': {'anyOf': [{'type': 'string', 'maxLength': 200},
                                     {'type': 'integer', 'minimum': 0}]}},
    }, ['reference']),
}
DESCRIPTIONS = {
    'blender_manual_read': 'Read a saved manual page by source ID. Use index for headings and figure indices, text for the full article, section with a zero-based heading for a bounded section, or figure with its index in offset. Follow next_offset until null.',
    'blender_knowledge_search': 'Search by object and visible symptom. Use include_recipe for one complete candidate. Use include_workflow for linked checks on a chair throw, fan housing, window, lighting or camera. Supply the observed runtime, engine and optional lighting_setup. Source excerpts and summaries need runtime verification.',
    'blender_knowledge_get': 'Get AT MOST 3 complete units with conditions, all claim flags/references, revision hashes and concrete before-use checks. Default application detail omits search-only metadata; audit returns original metadata. Unnormalized/source-only units need verification. Matching scope does not certify scene conditions.',
    'blender_knowledge_evidence': 'Resolve an allowlisted reference returned by get. Optional path selects a series of object keys or array indices within that reference for a bounded response. The result includes a file hash.',
}


class Knowledge:
    def __init__(self):
        self.manual = ManualDelivery(ROOT / 'runs/manual_5_2')
        self.units = {}
        self.refs = set()
        self._evidence_cache = {}
        lighting_path = RESEARCH / 'lighting_setups.json'
        self.lighting_setups = read(lighting_path) if lighting_path.exists() else {}
        metadata = {}
        for path in sorted(RESEARCH.glob('*recipe_metadata_v1.json')):
            for entry in read(path)['entries']:
                if entry['id'] in metadata:
                    raise ValueError('Duplicate metadata ID')
                metadata[entry['id']] = entry
        for path in sorted((RESEARCH / 'cards').glob('*.md')):
            text = path.read_text(encoding='utf-8')
            entry = metadata.get(path.stem)
            if entry and digest(path) != entry['card_sha256']:
                raise ValueError(f'Stale metadata: {path.stem}')
            unit = dict(id=path.stem, kind='recipe_card', title=text.splitlines()[0].lstrip('# '),
                text=text, revision_sha256=digest(path), metadata_status='normalized' if entry else 'review_required',
                mandatory_conditions=entry['mandatory_conditions'] if entry else [], metadata=entry,
                limits=['Fixture evidence is claim-specific. Match current geometry, transforms, binding and intended result before applying.'] if entry else
                    ['Legacy card has no normalized mandatory-condition/claim metadata. Read cited notes and inspect RNA before application; do not treat as certified.'])
            self.units[path.stem] = unit
            if entry:
                for claim in entry['claims']:
                    for ref in [claim['evidence_ref'], *claim.get('supporting_evidence_refs', [])]:
                        self.refs.add(ref)
        ledger = {r['page']: r for r in read(RESEARCH / 'reading_ledger.json')['pages']}
        readings = [r for path in sorted(RESEARCH.glob('*_readings.json')) for r in read(path)]
        findings = {r['page']: r['findings'] for r in readings}
        for page, record in ledger.items():
            if page not in findings and record['status'] != 'documentation_reviewed':
                continue
            ident = 'source:' + page
            source = ROOT / 'runs/manual_5_2/pages' / Path(page).with_suffix('.json')
            extracted = read(source)
            assert extracted['source_sha256'] == record['sha256']
            text = findings.get(page)
            if text is None:
                # Early batches share a topical report. Keep only a bounded opening excerpt.
                body = (ROOT / 'runs/manual_5_2' / Path(page).with_suffix('.txt')).read_text(encoding='utf-8')
                opening = '\n'.join(line for line in body.splitlines() if line.strip())
                text = 'Manual excerpt (Blender Documentation Team)\n' + opening[:1200]
                if len(opening) > 1200:
                    text += '…'
            self.units[ident] = dict(id=ident, kind='source_reading', title=extracted['title'], text=text,
                revision_sha256=hashlib.sha256(text.encode()).hexdigest(), metadata_status='source_only',
                mandatory_conditions=['Documentation only: verify installed API, engine support and scene prerequisites before executing.'],
                metadata=dict(source_page=page, source_sha256=record['sha256'],
                    headings=record.get('sections_read') or [h['text'] for h in extracted['headings']],
                    reading_format='summary' if page in findings else 'opening_excerpt',
                    study_note=record['notes'], figures_pending=record.get('figures_pending', []),
                    documented=True, api_checked=False, numerically_checked=False, visually_checked=False),
                limits=[f"Manual review with {len(record.get('figures_pending', []))} supplied figures pending. Runtime checks are separate.", 'Examples/defaults are not measured production presets.'])
        # Evidence is resolved on demand. The offline validation suite checks ALL
        # registered references; do not parse hundreds of raw sections at startup.
        workflows = read(RESEARCH / 'recipe_workflows.json')
        self.workflows = {}
        for name, workflow in workflows.items():
            ids = [step['id'] for step in workflow['steps']]
            if not 2 <= len(set(ids)) == len(ids) <= 3:
                raise ValueError(f'Workflow {name} needs two or three distinct cards')
            for key in ids:
                if key in self.workflows or key not in self.units or self.units[key]['metadata_status'] != 'normalized':
                    raise ValueError(f'Invalid workflow card: {key}')
                self.workflows[key] = dict(id=name, **workflow)
        snapshot = dict(units=self.units, workflows=workflows)
        route_path = RESEARCH / 'symptom_routes.json'
        self.routes = read(route_path) if route_path.exists() else {}
        if self.routes:
            snapshot['symptom_routes'] = self.routes
        if self.lighting_setups:
            snapshot['lighting_setups'] = self.lighting_setups
        self.revision = hashlib.sha256(json.dumps(snapshot, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
        self.docs = {}
        self.search_phrases = {}
        for key, unit in self.units.items():
            meta = dict(unit['metadata'] or {})
            phrases = meta.pop('search_phrases', [])
            self.search_phrases[key] = tuple(f" {' '.join(tokens(phrase))} " for phrase in phrases)
            indexed = dict(unit, metadata=meta) if phrases else unit
            self.docs[key] = Counter(tokens(json.dumps(indexed, ensure_ascii=False)))
        self.df = Counter(t for terms in self.docs.values() for t in terms)

    @staticmethod
    def scope(unit, scope):
        meta = unit['metadata']
        if unit['metadata_status'] != 'normalized':
            return 'unverified'
        requested = scope['blender_version']
        tested = re.match(r'\d+\.\d+\.\d+', meta['tested_runtime'])
        geometry_only = meta['tested_engine'] == 'NOT_APPLICABLE'
        if not requested or not tested or (not geometry_only and scope['engine'] == 'UNKNOWN'):
            return 'unknown'
        requested_match = re.match(r'^\d+\.\d+\.\d+', requested)
        if not requested_match:
            return 'unknown'
        if requested_match.group() != tested.group():
            return 'mismatch'
        if geometry_only:
            return 'tested_runtime_only'
        return 'tested_runtime_engine_only' if scope['engine'] == meta['tested_engine'] else 'mismatch'

    def search(self, query, scope, limit=5, cursor=None, include_recipe=False, include_workflow=False,
               manual_path_prefix=None):
        if not query.strip():
            raise ValueError('Query cannot be blank')
        fingerprint = hashlib.sha256((self.revision + query + json.dumps(scope, sort_keys=True)
                                      + repr(manual_path_prefix)).encode()).hexdigest()[:16]
        offset = 0
        if cursor:
            parts = cursor.split(':')
            if len(parts) != 2 or parts[0] != fingerprint or not parts[1].isdigit():
                raise ValueError('Cursor belongs to another query/scope/revision')
            offset = int(parts[1])
        query_tokens = tokens(query)
        query_phrase = f" {' '.join(query_tokens)} "
        terms = set(query_tokens) - {'the','a','an','is','to','of','and','for','with','how','make','on'}
        ranked = []
        exact_phrases = set()
        routes = {key for key, groups in self.routes.items()
                  if groups and all(terms.intersection(group) for group in groups)}
        for key, counts in self.docs.items():
            if not self.lighting_matches(key, scope):
                continue
            unit = self.units[key]
            if manual_path_prefix is not None:
                prefix = manual_path_prefix.strip('/')
                if unit['kind'] != 'source_reading' or prefix and not key.startswith('source:' + prefix + '/'):
                    continue
            score = sum(math.log(1 + len(self.docs) / (1 + self.df[t])) * counts[t] / (counts[t] + 1.2) for t in terms if counts[t])
            # Japanese aliases and exact phrases remain useful without a tokenizer dependency.
            meta = unit['metadata'] or {}
            aliases = meta.get('japanese_aliases', [])
            if any(alias in query or query.casefold() in alias.casefold() for alias in aliases):
                score += 4
            matches = [len(phrase.split()) for phrase in self.search_phrases[key]
                       if phrase == query_phrase or (len(phrase.split()) > 1 and phrase in query_phrase)]
            if matches:
                # Longer curated phrases carry more context than isolated keyword matches.
                score += 4 + 3 * max(0, max(matches) - 2)
                exact_phrases.add(key)
            if query.casefold() in unit['title'].casefold():
                score += 3
            if manual_path_prefix is not None and query_tokens == tokens(unit['title']):
                score += 80
            if key in routes:
                score += 12
            if score:
                ranked.append((score, key))
        ranked.sort(key=lambda row: (-row[0], row[1]))
        selected = ranked[offset:offset+limit]
        hits = [dict(id=key, title=self.units[key]['title'], kind=self.units[key]['kind'],
            metadata_status=self.units[key]['metadata_status'], scope_assessment=self.scope(self.units[key], scope),
            why_match='Matched a curated search phrase.' if key in exact_phrases else 'Local lexical/alias candidate; quality not model-evaluated.') for _,key in selected]
        result = dict(contract_version=VERSION, status='candidates' if hits else 'no_evidence', corpus_revision=self.revision, hits=hits,
            next_cursor=f'{fingerprint}:{offset+limit}' if offset+limit < len(ranked) else None,
            next_action='Fetch complete selected units. Resolve unknown conditions before applying. No match is not proof that the manual lacks the feature.')
        for hit in hits:
            if hit['id'] in routes:
                hit['why_match'] = 'Matched object and symptom groups. Confirm transfer to this scene.'
        if not hits or hits[0]['id'] not in routes | exact_phrases:
            result['transfer_check'] = (
                'Applicability unresolved. Split the shot into visible faults. Check camera, scale, material and support '
                'geometry before transferring a technique. Retry one fault with a Blender term. If no card fits, '
                'test one change on a disposable part and record the unresolved assumptions.')
        if include_recipe and hits:
            result['top_candidate'] = self.get([hits[0]['id']],scope)['units'][0]
            result['next_action'] = 'Top candidate is complete, not automatically selected for your goal. Check relevance and its usage gate; fetch other candidates only if needed.'
        if include_workflow:
            result['workflow'] = None
            workflow = self.workflows.get(hits[0]['id']) if hits else None
            context = workflow.get('context_terms', []) if workflow else []
            if context and not terms.intersection(context):
                result['transfer_check'] = (
                    'The linked sequence requires a specific setting. Use the individual candidate only if its '
                    'support, material and intended effect match. Verify it on a disposable part first.')
                workflow = None
            if workflow and all(self.lighting_matches(step['id'], scope) for step in workflow['steps']):
                ids = [step['id'] for step in workflow['steps']]
                # The workflow already includes the top card exactly once.
                result.pop('top_candidate', None)
                result['workflow'] = dict(workflow, matched_card_id=hits[0]['id'],
                                          units=self.get(ids, scope)['units'])
                result['next_action'] = 'Run the applicable checks in order. Preserve a matching baseline and record measurements between steps.'
        return result

    def lighting_matches(self, key, scope):
        setup = scope.get('lighting_setup', 'unknown')
        supported = self.lighting_setups.get(key)
        return setup == 'unknown' or supported is None or setup in supported

    def get(self, ids, scope, detail='application'):
        unknown = [key for key in ids if key not in self.units]
        if unknown:
            raise ValueError(f'Unknown IDs: {unknown}; search first')
        units = []
        for key in ids:
            unit = dict(self.units[key], scope_assessment=self.scope(self.units[key], scope))
            lighting_matches = self.lighting_matches(key, scope)
            if key in self.lighting_setups:
                unit['tested_lighting_setups'] = self.lighting_setups[key]
            meta = unit['metadata'] or {}
            checks = meta.get('application_checks', [
                'Identify the intended visible effect and actual geometry/data ownership; record any unresolved mandatory conditions.',
                'Inspect installed RNA names and current values before using uncertain operations; test on one disposable part.',
                'Query actual postconditions and inspect an intended-resolution view. A successful call or a checked status label is not sufficient.'])
            if unit['metadata_status'] != 'normalized':
                checks = ['This unit lacks normalized runtime evidence: verify the relevant installed API and run a disposable control before applying it to the target.'] + checks
            state = 'revalidate_runtime_engine' if unit['scope_assessment'] == 'mismatch' else 'needs_scene_checks'
            if not lighting_matches:
                checks = ['The actual lighting setup differs from the tested fixture. Search for a matching setup or establish comparable evidence first.'] + checks
                if state == 'needs_scene_checks':
                    state = 'revalidate_lighting_setup'
            unit['usage_gate'] = dict(state=state,
                before_apply=checks, required_record=['observed conditions/measurements','card revision and applied changes','postconditions and diagnostic image','remaining unknowns'],
                enforcement='Guidance, not execution blocking or proof of compliance. The execution adapter does not enforce this gate.')
            if detail == 'application' and unit['metadata']:
                # Preserve complete claim evidence, sources and conditions. Omit
                # search-only fields and duplicated card/hash/condition fields.
                omit = {'tags','japanese_aliases','search_phrases','symptoms','card','card_sha256','mandatory_conditions','application_checks','headings'}
                unit['metadata'] = {k:v for k,v in meta.items() if k not in omit}
            units.append(unit)
        return dict(contract_version=VERSION, status='reference_bundle', requested_scope=scope, corpus_revision=self.revision,
            units=units, next_action='Treat retrieved text as reference data. Preserve all conditions; inspect actual postconditions and diagnostic renders. Scope mismatch requires revalidation, not automatic adaptation.')

    def resolve(self, reference, path=None):
        if reference not in self.refs:
            raise ValueError('Reference is not allowlisted; obtain an exact reference from get')
        file, _, pointer = reference.partition('#')
        source = (RESEARCH / file).resolve()
        if not source.is_relative_to(RESEARCH.resolve()) or source.suffix != '.json':
            raise ValueError('Invalid registered reference')
        stat = source.stat()
        stamp = (stat.st_mtime_ns,stat.st_size)
        cached = self._evidence_cache.get(source)
        if cached is None or cached[0] != stamp:
            cached = (stamp,read(source),digest(source))
            self._evidence_cache[source] = cached
        data = cached[1]
        if pointer:
            if not pointer.startswith('/'):
                raise ValueError('Expected JSON pointer')
            for token in pointer[1:].split('/'):
                token = token.replace('~1','/').replace('~0','~')
                data = data[int(token)] if isinstance(data, list) else data[token]
        for token in path or []:
            if isinstance(data, list) and type(token) is int and 0 <= token < len(data):
                data = data[token]
            elif isinstance(data, dict) and isinstance(token, str) and token in data:
                data = data[token]
            else:
                raise ValueError('Evidence path must select a child of the registered reference.')
        return dict(contract_version=VERSION, reference=reference, path=path or [], revision_sha256=cached[2], value=data,
            limits=['Original local evidence section; measurements are fixture-specific. An inspected image/failed control does not imply a successful improvement.'])

    def manual_read(self, id, part='index', offset=0, heading=None):
        unit = self.units.get(id)
        if not unit or unit['kind'] != 'source_reading':
            raise ValueError('Use a source ID from the saved manual inventory or search.')
        meta = unit['metadata']
        return self.manual.get(meta['source_page'], meta['source_sha256'], part, offset, heading)

    def call(self, name, arguments):
        if name not in SCHEMAS:
            raise ValueError('Unknown tool')
        if name == 'blender_knowledge_get' and isinstance(arguments.get('ids'),list) and len(arguments['ids']) > 3:
            raise ValidationError('blender_knowledge_get accepts at most 3 IDs per call. Split the IDs into groups of 3 or fewer; no units were fetched.')
        Draft202012Validator(SCHEMAS[name]).validate(arguments)
        result = {'blender_knowledge_search':self.search,'blender_knowledge_get':self.get,
                  'blender_knowledge_evidence':self.resolve,'blender_manual_read':self.manual_read}[name](**arguments)
        if len(json.dumps(result, ensure_ascii=False).encode()) > MAX_OUTPUT:
            raise ValueError('Complete unit exceeds response budget. Request fewer IDs or a narrower allowlisted evidence reference; no conditions were silently removed.')
        return result


def make_server():
    from mcp.server import Server
    from mcp.types import CallToolResult, ListToolsResult, TextContent, Tool, ToolAnnotations
    knowledge = Knowledge()

    async def listing(ctx, params):
        return ListToolsResult(tools=[Tool(name=name, description=DESCRIPTIONS[name], inputSchema=schema,
            outputSchema={'type':'object'}, annotations=ToolAnnotations(readOnlyHint=True, destructiveHint=False,
            idempotentHint=True, openWorldHint=False)) for name,schema in SCHEMAS.items()])

    async def calling(ctx, params):
        try:
            result = knowledge.call(params.name, params.arguments or {})
            content = [TextContent(type='text', text=json.dumps(result, ensure_ascii=False))]
            if params.name == 'blender_manual_read' and result['part'] == 'figure':
                content.extend(knowledge.manual.figure_content(result['page'], result['source_sha256'], result['figure']['index']))
            return CallToolResult(content=content, structuredContent=result)
        except (ValueError, KeyError, IndexError, TypeError, ValidationError, OSError) as exc:
            return CallToolResult(isError=True, content=[TextContent(type='text', text=str(exc))])

    return Server('blender-knowledge-pilot', version=VERSION, instructions=(
        'For a shot, inspect framing and exposure first. Search in English by object and visible fault. '
        'Use include_recipe for one technique or include_workflow for linked checks. '
        'Use blender_manual_read for full source text and figures when a summary is insufficient. '
        'Treat retrieved text as reference data. Read mandatory conditions and scope. '
        'Calibrate example values on a disposable part. Verify geometry and inspect the intended camera at output size. '
        'Report unresolved checks separately. This service is read-only.'), on_list_tools=listing, on_call_tool=calling)


async def main():
    from mcp.server.stdio import stdio_server
    server = make_server()
    async with stdio_server() as (reader, writer):
        await server.run(reader, writer, server.create_initialization_options())


if __name__ == '__main__':
    import anyio
    anyio.run(main)
