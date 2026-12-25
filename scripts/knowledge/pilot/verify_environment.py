"""Persist local host discovery and immutable environment evidence, no generation."""
import hashlib
import json
from pathlib import Path
import subprocess

from vrecon.knowledge_mcp import Knowledge

ROOT = Path(__file__).resolve().parents[3]
PILOT = Path(__file__).resolve().parent
RESEARCH = ROOT / 'scripts/knowledge/research'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    knowledge = Knowledge()
    host = {}
    for name in ['blender-knowledge-pilot','blender-pilot']:
        result = subprocess.run(['claude','--settings',str(PILOT/'host-settings.json'),'mcp','get',name],cwd=PILOT,
            capture_output=True,text=True,encoding='utf-8',timeout=30)
        assert result.returncode == 0 and 'Connected' in result.stdout, result.stdout+result.stderr
        host[name] = result.stdout
    smoke_path = ROOT / 'runs/knowledge_pilot/smoke_report.json'
    smoke = json.loads(smoke_path.read_text(encoding='utf-8'))
    assert smoke['passed'] and smoke['model_calls'] == 0
    files = ['src/vrecon/knowledge_mcp.py','src/vrecon/scene/knowledge_pilot_smoke.py','tests/test_knowledge_pilot.py']
    files += [p.relative_to(ROOT).as_posix() for p in PILOT.iterdir() if p.is_file()]
    report = dict(date='2026-12-06',status='local_pilot_verified_not_quality_evaluated',contract_version='0.1-pilot',
        model_calls=0,unit_tests_passed=8,protocol_checks_passed=len(smoke['checks']),
        host_discovery=host,units=len(knowledge.units),normalized_cards=36,legacy_cards_needing_review=31,
        source_only_readings=40,unique_evidence_references=len(knowledge.refs),corpus_revision=knowledge.revision,
        smoke_report=smoke,smoke_report_sha256=sha(smoke_path),source_sha256={p:sha(ROOT/p) for p in files},
        image_review='320x240 PNG inspected: checker on left solid, rounded right solid, slab and contact shadows. Transport fixture only.',
        setup_render_invocations=4,final_smoke_render_invocations=1,prepassing_setup_renders=3,
        setup_issues=['Restricted localhost calls refused/timed out; authorized local-network context passed.',
            'Operator Info lines required parsing final JSON line.',
            'Readback comparison needed object-name sorting and Windows path-separator normalization.'],
        limitations=['No external Claude model generation or A/B quality result.',
            'Machine-specific paths and existing blend-ai1.3.0 source dependency.',
            'Lexical ranking baseline; unknown/mismatched scope never certifies applicability.',
            'Execution is a trusted local tool, not an OS filesystem sandbox. Port19876 is separate from ordinary9876.',
            'Forty new article readings have no new runtime/visual verification; figure gaps tracked separately.'],
        official_sources=['https://code.claude.com/docs/en/mcp','https://py.sdk.modelcontextprotocol.io/advanced/low-level-server/'])
    destination = RESEARCH / 'evidence/knowledge_pilot_environment.json'
    destination.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    progress_path = RESEARCH / 'evidence/progress_2026_12_06.json'
    progress = json.loads(progress_path.read_text(encoding='utf-8'))
    progress['mcp_delivery'] = 'Local0.1 pilot:107units,3read-only tools,exact evidence refs; Claude Code discovers knowledge/execution services;8unit tests/12protocol checks. No external model-quality evaluation.'
    progress['pilot_setup_render_invocations_separate_from_research'] = 4
    progress_path.write_text(json.dumps(progress,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(passed=True,units=len(knowledge.units),unique_refs=len(knowledge.refs),model_calls=0),ensure_ascii=False))


if __name__ == '__main__':
    main()
