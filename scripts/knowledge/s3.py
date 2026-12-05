import json,sys,re,collections
M=[json.loads(l) for l in open(sys.argv[1],encoding='utf8')]
print(M[0].keys()); print({k:str(v)[:150] for k,v in M[0].items() if k!='prompt'}); print(collections.Counter(m['backend'] for m in M))
W={'secretary desk|writing desk|bureau|写字台|书桌|斗柜|写字柜|五斗':2,'carv|雕花|雕刻|moulding|molding|线脚':2,'armchair|扶手椅|餐椅|温莎|wingback|沙发':1,'curtain|drape|窗帘|帷幔':2,'potted|盆栽|绿植|fern|palm|棕榈|叶片':1,'victorian|georgian|chippendale|rococo|巴洛克|洛可可|维多利亚|复古|古董|antique|欧式|新古典|mahogany|红木|胡桃木':2,'sconce|chandelier|吊灯|壁灯':1,'living room|parlor|parlour|salon|客厅|会客|drawing room|书房|library|study':1,'suit|西装|dress|连衣裙|旗袍|garment|礼服':1}
R=[]
for i,m in enumerate(M):
    if m['backend']!='blender':continue
    p=m['prompt'].lower();h=[k.split('|')[0] for k in W if re.search(k,p)]
    R.append((sum(W[k] for k in W if re.search(k,p)),i,h))
R.sort(reverse=True)
for s,i,h in R[:45]: print(s,i,round((M[i].get('workspace_bytes') or M[i].get('size') or 0)/1e6),','.join(h),'|',M[i]['prompt'][:130].replace('\n',' '))
