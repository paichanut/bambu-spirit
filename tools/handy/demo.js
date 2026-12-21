/* Pai Handy demo (/demo): the real page, but every call to the PC is answered here, in the browser, with made-up data.
   No printer, no sign-in, nothing is sent anywhere. Loaded before the page's own script. */
(()=>{
const T0=Date.now(),real=window.fetch.bind(window),J=(o,code=200)=>new Response(JSON.stringify(o),{status:code,headers:{'Content-Type':'application/json'}});
const NO={ok:false,msg:'Demo: nothing is sent to a printer and nothing is saved.'};
/* pictures: drawn here (the page may only load pictures from itself or blob:) */
const BL={},svg=(w,h,body)=>{const b=new Blob(['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 '+w+' '+h+'">'+body+'</svg>'],{type:'image/svg+xml'}),u=URL.createObjectURL(b);BL[u]=b;return u};
const bed=(col,label)=>'<rect width="640" height="480" fill="#2b2f33"/><polygon points="90,380 550,380 470,170 170,170" fill="#4a4f55" stroke="#6b7178" stroke-width="3"/>'+
  '<g stroke="#5b6168" stroke-width="1">'+[0,1,2,3,4,5].map(i=>'<line x1="'+(170+i*60)+'" y1="170" x2="'+(90+i*92)+'" y2="380"/>').join('')+'</g>'+
  '<ellipse cx="320" cy="300" rx="70" ry="22" fill="#000" opacity=".25"/><path d="M262 296 q4 -64 58 -64 q54 0 58 64 q-58 20 -116 0z" fill="#'+col+'"/><ellipse cx="320" cy="296" rx="58" ry="14" fill="#'+col+'" opacity=".75"/>'+
  '<rect x="250" y="60" width="140" height="46" rx="6" fill="#1b1d20" stroke="#6b7178"/><rect x="306" y="106" width="28" height="30" fill="#8a9098"/>'+
  '<text x="20" y="36" fill="#cfd4d8" font-family="sans-serif" font-size="20">'+label+'</text>';
const pics={},pic=(k,f)=>pics[k]||(pics[k]=f());
const cam=()=>pic('cam',()=>svg(640,480,bed('2f7de1','Demo camera (drawn, not a real picture)')));
const tile=(k,col,txt)=>pic(k,()=>svg(400,300,'<rect width="400" height="300" fill="#e9ecee"/><circle cx="200" cy="130" r="70" fill="#'+col+'"/><rect x="130" y="180" width="140" height="26" rx="6" fill="#'+col+'" opacity=".7"/><text x="200" y="262" text-anchor="middle" fill="#48525a" font-family="sans-serif" font-size="20">'+txt+'</text>'));
const COL=['2f7de1','e5484d','f5b82e','3fb96b','8e5bd0','f2f2f2','222326','f08a3c'];
function img(u){const p=u.split('?')[0];
  if(p=='/api/photo'||p=='/api/frame'||p.startsWith('/api/chat/pic/'))return cam();
  if(p.startsWith('/api/history/file/')||p.startsWith('/api/history/thumb/')){const n=+p.split('-')[1]||0;return pic('h'+n,()=>svg(640,480,bed(COL[n%8],'Demo photo of print #'+(42-n))))}
  if(p.endsWith('/thumb'))return tile('thumb','3fb96b','Sliced plate (demo)');
  if(p.startsWith('/api/recent/')||p.startsWith('/api/demo/cover/')){const n=+p.split('/').pop()||0;return tile('c'+n,COL[n%8],'Demo model '+(n+1))}
  return tile('x','9aa3ab','Demo picture')}
const d=Object.getOwnPropertyDescriptor(HTMLImageElement.prototype,'src');
Object.defineProperty(HTMLImageElement.prototype,'src',{get(){return d.get.call(this)},set(v){d.set.call(this,typeof v=='string'&&v.startsWith('/api/')?img(v):v)}});
const sa=Element.prototype.setAttribute;Element.prototype.setAttribute=function(k,v){return sa.call(this,k,this.tagName=='IMG'&&k=='src'&&typeof v=='string'&&v.startsWith('/api/')?img(v):v)};

/* the made-up printer */
const AMS=[['A1','PLA','2F7DE1'],['A2','PLA','F2F2F2'],['A3','PETG','E5484D'],['A4','PLA','222326']];
const S={light:true,speed:'Standard',dry:0,auto:{on:true,limit:38,target:30},layers:true,sw:{recovery:true,refill:true}};
function status(){const sec=(Date.now()-T0)/1000,pct=Math.min(99,37+Math.floor(sec/25)),left=Math.max(1,Math.round((100-pct)*1.6)),eta=new Date(Date.now()+left*60000);
  return {state:'RUNNING',job:'Demo_Benchy_PLA',percent:pct,layer:Math.round(pct*2.4)+'/240',remaining_min:left,eta:String(eta.getHours()).padStart(2,'0')+':'+String(eta.getMinutes()).padStart(2,'0'),
    speed:S.speed,nozzle:'220/220',bed:'55/55',ams:AMS.map(([slot,type,color],i)=>({slot,index:i,type,color,remain:-1,name:'',active:i==0})),hms:[],print_error:null,online:true,age:1,light:S.light,
    humidity:22,dry_left:S.dry,control:true,live:{fans:{part:100,aux:30},duct:0,ducts:[0,1],chamber:31,door_open:false,nozzle_size:'0.4',usb:true,wifi:'-52dBm',loaded:'A1',skipped:[]},
    set:{switches:S.sw,detectors:{spaghetti:{on:true,level:'medium'},pileup:{on:true,level:'medium'},clump:{on:true,level:'medium'}},plate_check:true,record:true,timelapse:true,ams_insert:true,ams_powerup:false,ams_remain:true,door:1,heat_guard:true,purify:1},
    objects:[['1','Benchy'],['2','Name tag']],auto_dry:{on:S.auto.on,limit:S.auto.limit,target:S.auto.target,limits:Array.from({length:31},(_,i)=>i+20),targets:Array.from({length:36},(_,i)=>i+10),filament:'PLA',temp:45,hours:12},layer_report:S.layers,photo_at:Math.floor(T0/1000)}}
const day=n=>new Date(Date.now()-n*86400000).toISOString().slice(0,10);
const JOB={id:'de0de0de0de0',name:'3DBenchy.stl',state:'ready',error:null,plate:1,sliced_here:true,options:{material:'PLA',quality:'standard'},log:'',uploaded:day(0)+' 09:12',
  sliced_with:{layer_height_mm:0.2,process_profile:'0.20mm Standard @BBL P2S',filament_profiles:['Generic PLA @BBL P2S'],changed:{sparse_infill_density:'20%'},warnings:[]},
  plan:{minutes:47,grams:12.4,nozzle:'0.4',build_plate:'Textured PEI Plate',filaments:[{filament:1,type:'PLA',color_in_file:'3FB96B',slots_with_this_material:['A1','A2','A4'],slots_with_this_colour:[]}],
    filaments_in_file:1,ams_now:null,problems:['The printer is busy (RUNNING)'],to_start:''}};
const SP=[['PLA-001-BL','Blue','#2F7DE1','PLA','A1','in use',1000,640],['PLA-002-WH','White','#F2F2F2','PLA','A2','in use',1000,815],['PET-001-RD','Red','#E5484D','PETG','A3','in use',1000,930],
  ['PLA-003-BK','Black','#222326','PLA','A4','in use',1000,455],['PLA-004-YL','Yellow','#F5B82E','PLA Matte','shelf','shelf',1000,1000],['PET-002-CL','Clear','#E6ECEF','PETG','shelf','shelf',1000,410],
  ['TPU-001-BK','Black','#1A1A1A','TPU 95A','shelf','shelf',500,380],['PLA-005-GD','Silk Gold','#C9A227','PLA Silk','shelf','empty',1000,0]];
const INV=()=>({updated:day(0),rule:'MAT-NNN-CC (demo data)',next:[['PLA','PLA',5],['PET','PETG',2],['TPU','TPU',1]].map(([prefix,material,n])=>({prefix,material,number:String(n+1).padStart(3,'0'),last:prefix+'-'+String(n).padStart(3,'0')})),
  spools:SP.map(([code,colour,hex,material,where,st,start,left])=>({code,hex,brand:'Demo Filament Co.',material,colour,where,status:st,price:399,per_g:+(399/start).toFixed(3),bought:'',received:'',start_g:start,left_g:left,
    notes:'Made-up spool for the demo.',shop:'Demo shop',buy_url:'',label:false,settings:{status:'tested',preset:'Generic '+material.split(' ')[0]+' @BBL P2S',nozzle_first_c:'220',nozzle_c:'220',bed_textured_pei_c:'55',bed_cool_supertack_c:'',fan_pct:'100',max_flow_mm3s:'12',flow_ratio:'0.98',label:'190-230',notes:''}}))});
const NAMES=['Benchy boat','Cable clip x12','Headphone hook','Plant pot, 12 cm','Desk name plate','Spool tag set','Phone stand','Drawer divider'];
const HIS=()=>NAMES.map((t,i)=>({n:42-i,date:day(i),title:t,status:i==3?'FAILED at layer 7':'finished',grams:+(8+i*11.3).toFixed(2),hours:+(0.6+i*0.7).toFixed(2),spools:['Blue PLA','White PLA','Red PETG','Black PLA'][i%4],
  kwh:+((0.6+i*0.7)*0.15).toFixed(2),power_thb:+((0.6+i*0.7)*0.15*4.2).toFixed(2),card:'',photo:i%3==2?'':'demo-'+i,folder:'',models:[]}));
const REC=()=>NAMES.slice(0,6).map((t,i)=>({name:t,at:day(i)+' 1'+i+':30',hours:+(0.6+i*0.7).toFixed(2),grams:+(8+i*11.3).toFixed(1),pic:String(i),colors:[[COL[i%8].toUpperCase()],[COL[(i+3)%8].toUpperCase()]].slice(0,1+i%2)}));
const MOD=q=>({ok:true,total:16,page:0,items:['Articulated dragon','Stackable bins','Headphone stand','Cable organiser','Self-watering pot','Phone dock','Fidget cube','Wall hook set','Lamp shade','Pen holder','Soap dish','Keychain tag','Spool holder','Drawer box','Card case','Bag clip']
  .filter(t=>!q||t.toLowerCase().includes(q.toLowerCase())).map((t,i)=>({id:1000+i,title:t+' (demo)',cover:'/api/demo/cover/'+i,by:'Demo maker '+(i%5+1),likes:120+i*37,downloads:400+i*91,prints:90+i*23,url:'https://makerworld.com/'}))});
const CH={busy:false,note:'',live:'',material:'PLA',log:[]};
function chat(t){CH.log.push({who:'you',text:t||'(attachment)',at:Date.now()/1000|0});CH.busy=true;CH.note='Printer Spirit is thinking';
  const s=status(),ans=/camera|photo|picture|กล้อง|รูป|ภาพ/i.test(t)?'Here is the bed right now: one part in the middle, nothing loose. (Demo: the picture is drawn, not from a camera.)':
    /ams|filament|เส้น/i.test(t)?'AMS now: A1 PLA blue (in the nozzle), A2 PLA white, A3 PETG red, A4 PLA black. Humidity 22 %.':
    'Demo_Benchy_PLA is at '+s.percent+' %, layer '+s.layer+', about '+s.remaining_min+' min left (done about '+s.eta+'). Nozzle 220 °C, bed 55 °C, no warnings. This is the demo: the answer is made up in your browser.';
  setTimeout(()=>{const m={who:'hermes',text:ans,at:Date.now()/1000|0,bad:false};if(/camera|photo|picture|กล้อง|รูป|ภาพ/i.test(t))m.card={photo:'demo',title:'Camera (demo)'};CH.log.push(m);CH.busy=false;CH.note=''},1800)}

window.fetch=async(u,o={})=>{const url=String(u&&u.url||u);if(!url.startsWith('/api/'))return real(u,o);
  const [p,qs]=url.split('?'),m=(o.method||'GET').toUpperCase(),q=new URLSearchParams(qs||'');let b={};try{b=typeof o.body=='string'?JSON.parse(o.body):{}}catch(e){}
  if(m=='GET'){
    if(p=='/api/status')return J(status());
    if(p=='/api/frame'||p=='/api/photo')return new Response(BL[cam()]);
    if(p=='/api/jobs')return J([{id:JOB.id,name:JOB.name,state:JOB.state}]);
    if(p=='/api/jobs/'+JOB.id)return J(Object.assign({},JOB,{plan:Object.assign({},JOB.plan,{ams_now:status().ams})}));
    if(p=='/api/process')return real('/demo-process.json');
    if(p=='/api/inventory')return J(INV());
    if(p=='/api/history')return J(HIS());
    if(p=='/api/recent')return J(REC());
    if(p=='/api/models')return J(MOD(q.get('q')||''));
    if(p=='/api/chat')return J(CH);
    if(p=='/api/setup')return J({ip:'192.168.1.50',serial:'1234',has_code:true,spirit:true,hermes_found:true,connected:true});
    return J({msg:'Not in the demo'},404)}
  if(p=='/api/jobs')return J({id:JOB.id});
  if(p=='/api/chat'){if(CH.busy)return J({ok:false,msg:'Still answering'},409);chat(String(b.text||''));return J({ok:true,msg:'Asked'})}
  if(p=='/api/chat/pic')return J({ok:true,pic:'demo'});
  if(p=='/api/do'){const a=b.act,g=String(b.arg||'');
    if(a=='light')S.light=g?g=='on':!S.light;else if(a=='speed'&&g)S.speed={silent:'Silent',standard:'Standard',sport:'Sport',ludicrous:'Ludicrous'}[g.toLowerCase()]||S.speed;
    else if(a=='dry')S.dry=g=='on'?720:0;else if(a=='autodry')S.auto.on=g=='on';else if(a=='layerreport')S.layers=g=='on';else if(a=='drylimit')S.auto.limit=+g||38;else if(a=='drytarget')S.auto.target=+g||30;
    return J({msg:'Demo: shown here only, no printer got a command.'})}
  if(p=='/api/login'||p=='/api/logout')return J({msg:'ok'});
  if(p.endsWith('/start')&&b.dry_run)return J({ok:true,dry_run:true,msg:'all checks pass (demo)'});
  return J(NO,409)};
/* Prepare starts with the 3DBenchy (by Creative Tools, 3dbenchy.com), the copy that ships with Bambu Studio */
addEventListener('DOMContentLoaded',()=>setTimeout(async()=>{try{const r=await real('/demo-benchy.stl');if(r.ok)prepLoad(new File([await r.arrayBuffer()],'3DBenchy.stl'))}catch(e){}},300));
addEventListener('DOMContentLoaded',()=>{const t=document.createElement('div');t.textContent='Demo: made-up data, no printer is connected';
  t.style.cssText='position:fixed;left:50%;top:0;transform:translateX(-50%);z-index:9;background:#f5b82e;color:#2a1d00;font:600 12px/1.6 system-ui,sans-serif;padding:0 12px;border-radius:0 0 8px 8px;pointer-events:none;white-space:nowrap';
  document.body.appendChild(t);document.title='Pai Handy demo'});
if(navigator.serviceWorker)try{Object.defineProperty(navigator.serviceWorker,'register',{value:()=>Promise.reject(new Error('demo'))})}catch(e){}
})();
