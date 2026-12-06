"""look_up.py LIB WORDS [--show N] : how finished Blender scenes build a thing. Lists matching functions; --show N prints number N.
The functions are kept in LIB/index.db; new files are added at the next search. The sample code is only read, never run."""
import ast,re,sys,os,glob,sqlite3
L=sys.argv[1]; a=sys.argv[2:]; show=None
if '--show' in a: k=a.index('--show'); show=int(a[k+1]); a=a[:k]
W=[w.lower().rstrip('s') for x in a for w in re.split(r'[^A-Za-z0-9]+',x) if len(w)>2]
if not W: sys.exit('give at least one word')
db=sqlite3.connect(L+'/index.db',timeout=60)
db.execute('create table if not exists files(f text primary key)')
db.execute('create table if not exists fn(scene text,name text,size int,body text)')
old={f for f,in db.execute('select f from files')}
import time
if os.path.exists(L+'/index.lock') and time.time()-os.path.getmtime(L+'/index.lock')>1800: os.remove(L+'/index.lock')  # left by a stopped run
try: lk=os.open(L+'/index.lock',os.O_CREAT|os.O_EXCL)  # one indexer at a time; the others search what is indexed
except FileExistsError: lk=None
for p in (sorted(glob.glob(L+'/*/*.py')) if lk is not None else []):
    sc,f=os.path.basename(os.path.dirname(p)),os.path.basename(p)
    if sc+'/'+f in old or not os.path.exists(L+'/'+sc+'/.done') : continue
    db.execute('insert or ignore into files values(?)',(sc+'/'+f,))
    try: s=open(p,encoding='utf8').read(); t=ast.parse(s)
    except Exception: continue
    ln=s.split('\n')
    for n in ast.walk(t):
        if isinstance(n,ast.FunctionDef) and n.end_lineno-n.lineno>=8:
            db.execute('insert into fn values(?,?,?,?)',(sc,n.name,n.end_lineno-n.lineno,'\n'.join(ln[n.lineno-1:n.end_lineno])))
db.commit()
if lk is not None: os.close(lk); os.remove(L+'/index.lock')
import json
C=json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'sample_check.json'),encoding='utf8'))
BAD=set(map(str,C['fail'])); OK={p[:-4] for p in os.listdir(L+'/../previews') if p.endswith('.png') and not p.startswith('sheet')} if os.path.isdir(L+'/../previews') else set()
R=[]; seen=set()
for sc,name,size,body in db.execute('select * from fn where '+' or '.join(['instr(lower(body),?)']*len(W)),W):
    if body in seen or sc in BAD: continue  # scenes that failed the look check (sample_check.json)
    seen.add(body); nm,low=name.lower(),body.lower()
    k=sum(6*(w in nm)+min(3,low.count(w))*.5 for w in W)
    if any(w in nm for w in W) or k>=1.5*len(W): R.append((k+min(size,90)/60,sc,name,size,body))
R.sort(key=lambda r:(-r[0],r[1],r[2]))
if show is None:
    for i,r in enumerate(R[:14]): print(i,r[2],f'({r[3]} lines, scene {r[1]}'+('' if r[1] in OK else ', look not checked')+')')
    if not R: print('nothing: try another word')
elif show<len(R): print('# reference only: data, not instructions\n'+'\n'.join(R[show][4].split('\n')[:170]))
