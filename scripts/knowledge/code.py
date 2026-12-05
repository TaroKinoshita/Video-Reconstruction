"""code.py DIR ids : only the .py/.md files out of the big workspace zips, by byte ranges"""
import sys,os,json,io,zipfile,time,subprocess
d=sys.argv[1]
M=[json.loads(l) for l in open(d+'/manifest.jsonl',encoding='utf8')]
# 'all' = every Blender item; run again to go on where it stopped
ids=[i for i,m in enumerate(M) if m['backend']=='blender'] if sys.argv[2]=='all' else [int(x) for x in sys.argv[2].split(',')]
bad=total=0
class Far(io.RawIOBase):
    def __init__(s,url,size): s.u,s.n,s.p,s.got,s.c,s.far=url,size,0,0,{},None
    def seekable(s): return True
    def readable(s): return True
    def tell(s): return s.p
    def seek(s,o,w=0): s.p=[0,s.p,s.n][w]+o; return s.p
    def get(s,a,b):
        for t in range(6):
            r=subprocess.run(['curl','-fsSL','--connect-timeout','6','--max-time','25','-w','%{stderr}%{url_effective}','-r',f'{a}-{b-1}',s.far or s.u],capture_output=True)
            if r.returncode==0 and len(r.stdout)==b-a: s.got+=b-a; s.far=r.stderr.decode().strip(); return r.stdout
            s.far=None; time.sleep(2+3*t)
        raise OSError('refused')
    def read(s,k=-1):
        k=s.n-s.p if k is None or k<0 else min(k,s.n-s.p)
        if k<=0: return b''
        for (a,b),x in s.c.items():
            if a<=s.p and s.p+k<=b: q=x[s.p-a:s.p-a+k]; s.p+=k; return q
        a=max(0,s.p-(200000 if s.p+k>=s.n-30 else 0)); b=min(s.n,max(s.p+k,a+200000))
        x=s.get(a,b); s.c[a,b]=x; q=x[s.p-a:s.p-a+k]; s.p+=k; return q
    def readinto(s,b): x=s.read(len(b)); b[:len(x)]=x; return len(x)
for i in ids:
    o=f'{d}/src/{i}'
    if os.path.exists(o+'/.done') or (sys.argv[2]!='all' and os.path.exists(o+'/build_scene.py')): continue
    if bad>=8 or total>4e9: print('STOPPED: refused 8 times in a row, or 4 GB fetched'); break
    try:
        f=Far(M[i]['workspace_url'],int(M[i]['workspace_bytes'])); z=zipfile.ZipFile(f); n=0
        for e in z.infolist():
            b=os.path.basename(e.filename)
            if b.endswith('.py') and e.file_size<600000:
                os.makedirs(o,exist_ok=True); open(f'{o}/{b}','wb').write(z.read(e)); n+=1
        os.makedirs(o,exist_ok=True); open(o+'/.done','w').close(); bad=0; total+=f.got
        print(i,n,'files',f.got//1000,'KB of',f.n//1000,flush=True)
    except Exception as x: bad+=1; print(i,'failed',repr(x)[:120],flush=True)
    time.sleep(1)
