"""Bounded local fixture experiment; child Blender processes only, no live file saves."""
import json
import subprocess
import sys
from pathlib import Path
import ast
import hashlib

ROOT=Path(__file__).resolve().parents[3]
WORKER=Path(__file__).with_name('library_persistence_worker.py')
EXP=ROOT/'runs/manual_5_2/experiments/catalog_09'
CASES=('link','append_external','append_packed_image','packed_library','override')
CATALOG='c5199236-cda5-4eb6-a09e-5d4a0f4e090b'


def run(binary,mode,tag,blend=None):
    destination=EXP/(tag+'.json')
    cmd=[binary,'--background','--factory-startup','--disable-autoexec']
    if blend:cmd.append(str(blend))
    cmd+=['--python-exit-code','1','--python',str(WORKER),'--',mode,str(EXP),str(destination)]
    result=subprocess.run(cmd,capture_output=True,timeout=60)
    (EXP/(tag+'.log')).write_bytes(result.stdout+result.stderr)
    if result.returncode:
        raise RuntimeError(f'{tag}: return {result.returncode}; see {EXP/(tag+".log")}')
    return json.loads(destination.read_text(encoding='utf-8'))


def main(binary):
    ast.parse(WORKER.read_text(encoding='utf-8'))
    EXP.resolve().relative_to(ROOT.resolve());EXP.mkdir(exist_ok=True,parents=True)
    cdf=EXP/'blender_assets.cats.txt'
    cdf.write_text('# Original research catalog, not a registered user library\nVERSION 1\n'+
                   CATALOG+':Props/Diagnostics:Diagnostics\n',encoding='utf-8')
    result={'build':run(binary,'build','build'),'baseline':{},'after_source_change':{},'missing_source':{}}
    result['catalog_before']=cdf.read_text(encoding='utf-8')
    for case in CASES:result['baseline'][case]=run(binary,'inspect','baseline_'+case,EXP/(case+'.blend'))
    result['source_update']=run(binary,'update','source_update',EXP/'source.blend')
    cdf.write_text('# Renamed catalog; same identity\nVERSION 1\n'+
                   CATALOG+':Archive/DiagnosticsRenamed:DiagnosticsRenamed\n',encoding='utf-8')
    result['catalog_after']=cdf.read_text(encoding='utf-8')
    for case in CASES:result['after_source_change'][case]=run(binary,'inspect','changed_'+case,EXP/(case+'.blend'))
    # Exact original fixture paths only; all restored even if a child fails.
    hidden=[]
    try:
        for name in ('source.blend','texture.png'):
            path=EXP/name;destination=path.with_name(name+'.temporarily_hidden')
            assert path.resolve().parent==EXP.resolve() and not destination.exists()
            path.rename(destination);hidden.append((path,destination))
        for case in CASES:result['missing_source'][case]=run(binary,'inspect','missing_'+case,EXP/(case+'.blend'))
    finally:
        for path,destination in reversed(hidden):destination.rename(path)
    result['original_sources_restored']=all((EXP/n).exists() for n in ('source.blend','texture.png'))
    result['child_processes']=17
    result['fixture_sha256']={p.name:hashlib.sha256(p.read_bytes()).hexdigest()
                             for p in EXP.iterdir() if p.suffix in ('.blend','.png','.txt')}
    out=ROOT/'scripts/knowledge/research/evidence/catalog_persistence_5_2_0.json'
    out.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'evidence':str(out),'child_processes':17,'sources_restored':result['original_sources_restored']}))


if __name__=='__main__':main(sys.argv[1])
