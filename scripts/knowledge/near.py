import json,sys,re
M=[json.loads(l) for l in open(sys.argv[1],encoding='utf8')]
Q={'study':'书房|书桌|书柜|study|bookshel|bookcase|desk|台灯|窗帘|curtain|armchair|扶手椅','diner':'餐厅|餐车|diner|吧台|counter|stool|吧凳|高脚凳|jukebox|点唱机|霓虹|neon|冷饮|咖啡馆|cafe|retro|1950|五十年代','florist':'花店|florist|flower shop|花束|bouquet|遮阳|awning|自行车|bicycle|店面|storefront|盆栽|橱窗|街道|street'}
if len(sys.argv)>2: Q={'words':'|'.join(sys.argv[2:])}  # near.py MANIFEST word word ...
ids=set()
for n,q in Q.items():
    R=[]
    for i,m in enumerate(M):
        if m['backend']!='blender': continue
        p=m['prompt'].lower(); k=len({x for x in re.findall(q,p)})
        if '静态' in p or 'static' in p or 'scene' in p or '场景' in p: k+=.5
        R.append((k,-len(p),i))
    R.sort(reverse=True); t=[i for _,_,i in R[:10]]; ids|=set(t)
    print('#',n)
    for k,_,i in R[:10]: print(k,i,M[i]['prompt'][:90].replace('\n',' '))
print(','.join(map(str,sorted(ids))))
