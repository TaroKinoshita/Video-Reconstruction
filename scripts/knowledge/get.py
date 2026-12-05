"""get.py DIR kind(pv|ws) ids : one curl, one connection, pauses, resumes; stops when refused again and again"""
import json,sys,os,subprocess,time
d,kind,ids=sys.argv[1],sys.argv[2],[int(x) for x in sys.argv[3].split(',')]
M=[json.loads(l) for l in open(d+'/manifest.jsonl',encoding='utf8')]
os.makedirs(f'{d}/{kind}',exist_ok=True)
ext,key=('png','preview_url') if kind=='pv' else ('zip','workspace_url')
for n in range(5):
    miss=[i for i in ids if not os.path.exists(f'{d}/{kind}/{i}.{ext}')]
    if not miss: break
    cfg=''.join(f'url="{M[i][key]}"\noutput="{d}/{kind}/{i}.{ext}.part"\n' for i in miss)
    subprocess.run(['curl','-sSL','--rate','40/m','--connect-timeout','20','-K','-'],input=cfg.encode(),stderr=subprocess.DEVNULL)
    for i in miss:
        p=f'{d}/{kind}/{i}.{ext}.part'
        if os.path.exists(p):
            h=open(p,'rb').read(4);ok=h[:2]==b'PK' and os.path.getsize(p)==int(M[i]['workspace_bytes']) if kind=='ws' else h[1:4]==b'PNG' or h[:2]==b'\xff\xd8' or h[:4]==b'RIFF'
            os.replace(p,p[:-5]) if ok else os.remove(p)
    time.sleep(12)
print('have',sum(os.path.exists(f'{d}/{kind}/{i}.{ext}') for i in ids),'of',len(ids))
