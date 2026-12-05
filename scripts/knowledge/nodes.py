"""what a .blend is made of: objects, lights, view, materials as short node lists (values and links)"""
import bpy,sys
sc=bpy.context.scene
print('SCENE',sc.render.engine,sc.view_settings.view_transform,sc.view_settings.look,round(sc.view_settings.exposure,2),len(sc.objects))
if 'EEVEE' in sc.render.engine: print({k:getattr(sc.eevee,k) for k in ('use_raytracing','use_fast_gi','use_shadows','taa_render_samples') if hasattr(sc.eevee,k)})
for o in sc.objects:
    if o.type=='LIGHT': l=o.data;print(' L',l.type,round(l.energy,1),[round(x,2) for x in l.color],round(getattr(l,'size',getattr(l,'shadow_soft_size',0)),2))
def v(x):
    try: return [round(a,3) for a in x]
    except TypeError: return round(x,3) if isinstance(x,float) else x
def dump(nt,pre,seen,deep=0):
    for n in nt.nodes:
        if n.type in('REROUTE','FRAME'):continue
        s=[]
        for i in n.inputs:
            if i.is_linked: f=i.links[0];s.append(f'{i.name}<-{f.from_node.name}.{f.from_socket.name}')
            elif hasattr(i,'default_value') and i.enabled and n.type!='GROUP_OUTPUT':
                x=v(i.default_value)
                if n.type!='BSDF_PRINCIPLED' or x not in (0,0.0,[0.0,0.0,0.0],''): s.append(f'{i.name}={x}')
        e=''
        for k in('operation','blend_type','noise_dimensions','distance','feature'):
            if hasattr(n,k): e+=' '+str(getattr(n,k))
        if n.type=='TEX_IMAGE' and n.image:e+=' img '+n.image.name+str(tuple(n.image.size))
        if n.type=='VALTORGB':e+=' '+str([(round(q.position,2),[round(c,2) for c in q.color[:3]]) for q in n.color_ramp.elements])
        print(pre,n.name,e,'|',', '.join(s)[:420])
        if n.type=='GROUP' and n.node_tree and n.node_tree.name not in seen and deep<2:
            seen.add(n.node_tree.name);dump(n.node_tree,pre+'  >',seen,deep+1)
a=sys.argv[sys.argv.index('--')+1:];want=a[0].split(',') if a and a[0] else [];most=int(a[1]) if len(a)>1 else 12
use={}
for o in sc.objects:
    for s in o.material_slots:
        if s.material: use[s.material]=use.get(s.material,0)+1
print('MATS',[m.name for m in use][:60])
print('MODS',sorted({(m.type,getattr(getattr(m,'node_group',None),'name','')) for o in sc.objects for m in o.modifiers}))
k=0
for m in sorted(use,key=lambda m:-use[m]):
    if want and not any(w in m.name for w in want) or not m.node_tree or k>=most: continue
    k+=1;print('MAT',m.name);dump(m.node_tree,'  ',set())
