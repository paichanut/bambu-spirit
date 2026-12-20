"""3MF and OBJ models in the Prepare 3D view of Pai Handy's index.html (before: STL only)
(applied 2026-12-20; kept as the record of what changed). Every replacement must match exactly once.
  python -I mesh_patch.py <index.html>"""
import io, sys

p = sys.argv[1]
s = io.open(p, encoding='utf-8', newline='').read()
nl = '\r\n' if '\r\n' in s else '\n'
R = [('''  if(low.endsWith('.stl')&&f.size<=40*1024*1024){try{const sz=setMesh(parseSTL(await f.arrayBuffer()));''',
      '''  const kind=low.endsWith('.stl')?'stl':low.endsWith('.3mf')&&!sliced?'3mf':low.endsWith('.obj')?'obj':'';
  if(kind&&f.size<=60*1024*1024){try{if(kind!='stl'){$('vmsg').textContent='Reading the model';await new Promise(r=>setTimeout(r,30))}
    const b=await f.arrayBuffer(),sz=pf==f?setMesh(kind=='stl'?parseSTL(b):kind=='3mf'?await parse3MF(b):parseOBJ(b)):null;'''),
     ('''/* the model is shown in the middle of the plate, standing on it, the way the slicer will place it */''',
      '''/* a 3MF is a zip: read the .model files (the browser unpacks them), then follow build items and components with their transforms */
async function unzip(buf,want){const dv=new DataView(buf),u=new Uint8Array(buf),td=new TextDecoder(),out={};let e=buf.byteLength-22;
  while(e>=0&&dv.getUint32(e,true)!=0x06054b50)e--;if(e<0)throw 0;let n=dv.getUint16(e+10,true),o=dv.getUint32(e+16,true);
  for(let i=0;i<n&&dv.getUint32(o,true)==0x02014b50;i++){const m=dv.getUint16(o+10,true),cs=dv.getUint32(o+20,true),us=dv.getUint32(o+24,true),nl=dv.getUint16(o+28,true),
      lo=dv.getUint32(o+42,true),name=td.decode(u.subarray(o+46,o+46+nl));o+=46+nl+dv.getUint16(o+30,true)+dv.getUint16(o+32,true);
    if(!want(name)||us>400*1024*1024)continue;const ds=lo+30+dv.getUint16(lo+26,true)+dv.getUint16(lo+28,true),raw=u.subarray(ds,ds+cs);
    out['/'+name.replace(/^\\/+/,'')]=m==0?td.decode(raw):await new Response(new Blob([raw]).stream().pipeThrough(new DecompressionStream('deflate-raw'))).text()}
  return out}
async function parse3MF(buf){const files=await unzip(buf,n=>/\\.model$/i.test(n)),objs={},tris=[];let root=null;
  const T=t=>{const a=(t||'').trim().split(/\\s+/).map(Number);return a.length==12&&a.every(isFinite)?a:[1,0,0,0,1,0,0,0,1,0,0,0]};
  const mul=(a,b)=>{const r=[];for(let i=0;i<4;i++){const A=i<3?[a[i*3],a[i*3+1],a[i*3+2],0]:[a[9],a[10],a[11],1];for(let j=0;j<3;j++)r.push(A[0]*b[j]+A[1]*b[3+j]+A[2]*b[6+j]+A[3]*b[9+j])}return r};
  for(const p in files){const d=new DOMParser().parseFromString(files[p],'application/xml');if(/3dmodel\\.model$/i.test(p))root=[p,d];
    for(const o of d.getElementsByTagName('object'))objs[p+'#'+o.getAttribute('id')]={
      vs:[...o.getElementsByTagName('vertex')].map(v=>[+v.getAttribute('x'),+v.getAttribute('y'),+v.getAttribute('z')]),
      ts:[...o.getElementsByTagName('triangle')].map(t=>[+t.getAttribute('v1'),+t.getAttribute('v2'),+t.getAttribute('v3')]),
      cs:[...o.getElementsByTagName('component')].map(c=>[c.getAttribute('p:path')||p,c.getAttribute('objectid'),T(c.getAttribute('transform'))])}}
  const put=(p,id,M,d)=>{const o=objs[p+'#'+id];if(!o||d>8)return;
    for(const t of o.ts){if(tris.length>9e6)return;const a=o.vs[t[0]],b=o.vs[t[1]],c=o.vs[t[2]];if(!a||!b||!c)continue;
      for(const v of [a,b,c])tris.push(v[0]*M[0]+v[1]*M[3]+v[2]*M[6]+M[9],v[0]*M[1]+v[1]*M[4]+v[2]*M[7]+M[10],v[0]*M[2]+v[1]*M[5]+v[2]*M[8]+M[11])}
    for(const c of o.cs)put(c[0],c[1],mul(c[2],M),d+1)};
  const items=root?[...root[1].getElementsByTagName('item')].filter(i=>i.getAttribute('printable')!='0'):[];
  if(items.length)for(const i of items)put(i.getAttribute('p:path')||root[0],i.getAttribute('objectid'),T(i.getAttribute('transform')),0);
  else for(const k in objs){const j=k.lastIndexOf('#');put(k.slice(0,j),k.slice(j+1),T(''),0)}
  return new Float32Array(tris)}
function parseOBJ(buf){const vs=[],t=[];for(const l of new TextDecoder().decode(buf).split('\\n')){
    if(l[0]=='v'&&l[1]==' '){const a=l.trim().split(/\\s+/);vs.push([+a[1],+a[2],+a[3]])}
    else if(l[0]=='f'&&l[1]==' '){const a=l.trim().split(/\\s+/).slice(1).map(x=>{const i=parseInt(x);return vs[i<0?vs.length+i:i-1]});
      for(let i=1;i+1<a.length&&t.length<9e6;i++)if(a[0]&&a[i]&&a[i+1])t.push(...a[0],...a[i],...a[i+1])}}
  return new Float32Array(t)}
/* the model is shown in the middle of the plate, standing on it, the way the slicer will place it */''')]
R = [(a.replace('\n', nl), b.replace('\n', nl)) for a, b in R]
for old, new in R:
    n = s.count(old)
    if n != 1:
        sys.exit('NOT APPLIED: %d matches for: %s' % (n, old[:70].replace(nl, ' ')))
for old, new in R:
    s = s.replace(old, new)
io.open(p, 'w', encoding='utf-8', newline='').write(s)
print('applied', len(R), 'changes;', len(s), 'chars')
