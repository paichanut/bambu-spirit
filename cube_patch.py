"""View cube (Top / Front / Right ..., X Y Z axes, reset-view button) on the Prepare plate of Pai Handy's index.html,
in place of the row of view buttons (applied 2026-12-20; kept as the record of what changed).
Every replacement must match exactly once.
  python -I cube_patch.py <index.html>"""
import io, sys

p = sys.argv[1]
s = io.open(p, encoding='utf-8', newline='').read()
nl = '\r\n' if '\r\n' in s else '\n'
R = [('''#va{position:absolute;left:8px;top:8px;display:flex;gap:6px}#va button{width:auto;min-height:36px;padding:4px 11px;font-size:13px;background:#3a3f42;color:#fff;border-color:#555b5e}
@media(max-width:999px){#va button{min-height:44px;padding:4px 12px;font-size:14px}}''',
      '''#vc{position:absolute;left:6px;bottom:6px;width:104px;height:104px;cursor:pointer;touch-action:manipulation}
#vfit{position:absolute;left:114px;bottom:12px;width:44px;height:44px;min-height:0;padding:0;border-radius:50%;background:#f4f5f5;border:0;display:grid;place-items:center}
#vfit svg{width:24px;height:24px;stroke:#333;fill:none;stroke-width:1.7;stroke-linecap:round;stroke-linejoin:round}'''),
     ('''<div id="va" role="group" aria-label="View angle"><button data-v="iso">3D</button><button data-v="top">Top</button><button data-v="front">Front</button><button data-v="side">Side</button></div>''',
      '''<canvas id="vc" role="img" aria-label="View cube: tap a side to look from there"></canvas><button id="vfit" aria-label="Reset the view" title="Reset the view"><svg viewBox="0 0 24 24"><path d="M3 8V5a2 2 0 0 1 2-2h3M16 3h3a2 2 0 0 1 2 2v3M21 16v3a2 2 0 0 1-2 2h-3M8 21H5a2 2 0 0 1-2-2v-3"/><path d="M12 7l4.5 2.5v5L12 17l-4.5-2.5v-5zM7.5 9.5L12 12l4.5-2.5M12 12v5"/></svg></button>'''),
     ('''  $('va').onclick=e=>{const b=e.target.closest('button');if(!b)return;[V.yaw,V.pitch]={iso:[-.65,.6],top:[0,1.5],front:[0,.05],side:[-1.5708,.05]}[b.dataset.v];drawView()};''',
      '''  $('vc').onclick=e=>{const r=$('vc').getBoundingClientRect(),x=e.clientX-r.left,y=e.clientY-r.top;
    for(const f of cubeHit)if(inPoly(x,y,f.q)){[V.yaw,V.pitch]=f.to;drawView();return}};
  $('vfit').onclick=()=>{V.yaw=-.65;V.pitch=.6;V.dist=640;drawView()};'''),
     ('''function drawView(){if(!V.gl)glInit();if(!V.ok)return;''',
      '''/* the view cube: the same turn and tilt as the plate, drawn flat; a tap on a side looks from that side */
const CUBE=[['Top',[0,0,1],[[-1,-1,1],[1,-1,1],[1,1,1],[-1,1,1]],[0,1.5]],['Bottom',[0,0,-1],[[-1,1,-1],[1,1,-1],[1,-1,-1],[-1,-1,-1]],null],
  ['Front',[0,-1,0],[[-1,-1,-1],[1,-1,-1],[1,-1,1],[-1,-1,1]],[0,.05]],['Back',[0,1,0],[[1,1,-1],[-1,1,-1],[-1,1,1],[1,1,1]],[3.1416,.05]],
  ['Right',[1,0,0],[[1,-1,-1],[1,1,-1],[1,1,1],[1,-1,1]],[1.5708,.05]],['Left',[-1,0,0],[[-1,1,-1],[-1,-1,-1],[-1,-1,1],[-1,1,1]],[-1.5708,.05]]];
let cubeHit=[];
function inPoly(x,y,q){let s=0;for(let i=0;i<q.length;i++){const a=q[i],b=q[(i+1)%q.length],c=(b[0]-a[0])*(y-a[1])-(b[1]-a[1])*(x-a[0]);if(c){if(s&&Math.sign(c)!=s)return false;s=Math.sign(c)}}return true}
function drawCube(){const c=$('vc'),W=c.clientWidth;if(!W)return;const k=devicePixelRatio||1;if(c.width!=W*k){c.width=c.height=W*k}
  const g=c.getContext('2d');g.setTransform(k,0,0,k,0,0);g.clearRect(0,0,W,W);
  const cy=Math.cos(V.yaw),sy=Math.sin(V.yaw),cp=Math.cos(V.pitch),sp=Math.sin(V.pitch),S=W*.25,
    r=[cy,sy,0],u=[-sp*sy,sp*cy,cp],b=[cp*sy,-cp*cy,sp],dot=(a,v)=>a[0]*v[0]+a[1]*v[1]+a[2]*v[2],
    P=v=>[W*.52+dot(v,r)*S,W*.48-dot(v,u)*S];
  const o=[-1.25,-1.25,-1.25];g.lineWidth=2;for(const [d,col,n] of [[[1,0,0],'#d9534f','X'],[[0,1,0],'#5cb85c','Y'],[[0,0,1],'#6b7cff','Z']]){
    const a=P(o),e=P([o[0]+d[0]*2.9,o[1]+d[1]*2.9,o[2]+d[2]*2.9]);g.strokeStyle=g.fillStyle=col;g.beginPath();g.moveTo(a[0],a[1]);g.lineTo(e[0],e[1]);g.stroke();
    g.font='11px system-ui,sans-serif';g.textAlign='center';g.textBaseline='middle';g.fillText(n,e[0]+(e[0]-a[0])*.09,e[1]+(e[1]-a[1])*.09)}
  cubeHit=[];for(const [name,n,q,to] of CUBE){const f=dot(n,b);if(f<=.02)continue;const pts=q.map(P);
    g.beginPath();pts.forEach((p,i)=>i?g.lineTo(p[0],p[1]):g.moveTo(p[0],p[1]));g.closePath();const l=Math.round(150+70*f);
    g.fillStyle='rgb('+l+','+l+','+l+')';g.fill();g.strokeStyle='#8a8f92';g.lineWidth=1;g.stroke();
    if(f>.3){const m=P(n);g.fillStyle='#222';g.font=Math.round(W*.115)+'px system-ui,sans-serif';g.fillText(name,m[0],m[1])}
    if(to)cubeHit.push({q:pts,to,f})}
  cubeHit.sort((a,z)=>z.f-a.f)}
function drawView(){drawCube();if(!V.gl)glInit();if(!V.ok)return;''')]
R = [(a.replace('\n', nl), b.replace('\n', nl)) for a, b in R]
for old, new in R:
    n = s.count(old)
    if n != 1:
        sys.exit('NOT APPLIED: %d matches for: %s' % (n, old[:70].replace(nl, ' ')))
for old, new in R:
    s = s.replace(old, new)
io.open(p, 'w', encoding='utf-8', newline='').write(s)
print('applied', len(R), 'changes;', len(s), 'chars')
