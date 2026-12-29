"""Local, credited GLB asset catalog with validated embedded resources."""
from pathlib import Path
import argparse,json,re,struct,shutil
import storyboard as sb,bridge
def inspect_glb(path):
    with path.open('rb') as f:
        data=f.read(20)
        if len(data)!=20:raise ValueError("Incomplete asset")
        ident,ver,n,count,tag=struct.unpack('<4sIII4s',data)
        if (ident,ver,n,tag)!=(b'glTF',2,path.stat().st_size,b'JSON') or not 0<count<=min(n-20,64<<20):raise ValueError("Invalid GLB")
        doc=json.loads(f.read(count))
    if not doc.get('meshes'):raise ValueError('GLB needs meshes')
    for item in doc.get('images',[])+doc.get('buffers',[]):
        if 'uri' in item and not item['uri'].startswith('data:'):raise ValueError("Embed all textures and buffers")
    return {k:len(doc.get(k,[])) for k in ('meshes','materials','images','skins','animations')}

def add(folder,key,src,height,source,rights,aliases=(),bones=None):
    folder=Path(folder);catalog=sb.load_registry(folder)
    if not re.fullmatch('[a-z][a-z0-9_]{0,31}',key) or key in sb.models(catalog) or key=='custom':raise ValueError("Duplicate or invalid key")
    if src.suffix.lower()!='.glb' or not .005<=height<=50 or not rights.strip() or not source.strip():raise ValueError('GLB, height, source and usage rights required')
    seen=set()
    for k,x in sb.models(catalog).items():seen.add(k);seen.update(x[0].lower().split('|'))
    for alias in [key,*aliases]:
        if not alias.strip() or alias.lower() in seen:raise ValueError("Overlapping alias "+alias)
        seen.add(alias.lower())
    meta=inspect_glb(src)
    if bones and (not meta["skins"] or not isinstance(bones,dict) or not all(re.fullmatch(r'(arm|thigh|shin|foot)\.[LR]',k) and isinstance(v,str) and v for k,v in bones.items())):raise ValueError('Need skinned GLB and semantic bones')
    folder.mkdir(parents=True,exist_ok=True)
    dest=folder/(key+'.glb')
    with dest.open('xb') as f,src.open('rb') as inp:shutil.copyfileobj(inp,f)
    catalog[key]=dict(file=dest.name,source=source,rights=rights,sha256=bridge.sha(dest),height=height,aliases=list(aliases),bones=bones or {},counts=meta)
    bridge.atomic(folder/'catalog.json',catalog)
    return catalog[key]

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('folder',type=Path)
    sub=p.add_subparsers(dest='op',required=True);sub.add_parser("verify")
    a=sub.add_parser("add");a.add_argument("key");a.add_argument("glb",type=Path)
    for key in ('source','rights','height'):a.add_argument('--'+key,type=float if key=='height' else str,required=True)
    a.add_argument('--alias',action='append',default=[]);a.add_argument('--bones',type=Path)
    args=p.parse_args()
    if args.op=='add':add(args.folder,args.key,args.glb,args.height,args.source,args.rights,args.alias,bridge.read(args.bones) if args.bones else None)
    catalog=sb.load_registry(args.folder)
    if not catalog:raise ValueError("Empty catalog")
    for k,v in catalog.items():print(k,inspect_glb(args.folder/v["file"]),v['rights'])
