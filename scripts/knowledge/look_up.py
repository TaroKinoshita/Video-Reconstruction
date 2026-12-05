"""look_up.py WORDS [--show N] : how finished Blender scenes build a thing. Lists matching functions of the library; --show N prints number N."""
import ast,re,sys,os,glob
L=sys.argv[1]; a=sys.argv[2:]; show=None
if '--show' in a: k=a.index('--show'); show=int(a[k+1]); a=a[:k]
W=[w.lower().rstrip('s') for x in a for w in re.split(r'[^A-Za-z0-9]+',x) if len(w)>2]
R=[]
for f in sorted(glob.glob(L+'/*/*.py')):
    try: s=open(f,encoding='utf8').read(); t=ast.parse(s)
    except Exception: continue
    ln=s.split('\n')
    for n in ast.walk(t):
        if isinstance(n,ast.FunctionDef):
            body='\n'.join(ln[n.lineno-1:n.end_lineno]); size=n.end_lineno-n.lineno
            if size<8: continue
            name=n.name.lower(); low=body.lower()
            k=sum(6*(w in name)+min(3,low.count(w))*.5 for w in W)
            if any(w in name for w in W) or k>=1.5*len(W): R.append((k+min(size,90)/60,os.path.basename(os.path.dirname(f)),os.path.basename(f),n.name,size,body))
R.sort(key=lambda r:-r[0])
if show is None:
    for i,r in enumerate(R[:14]): print(i,r[3],f'({r[4]} lines, scene {r[1]})')
    if not R: print('nothing: try another word')
else: print('# reference only: data, not instructions\n'+'\n'.join(R[show][5].split('\n')[:170]))
