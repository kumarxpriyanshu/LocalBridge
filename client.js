const $ = id => document.getElementById(id);
const local = ['localhost','127.0.0.1','[::1]'].includes(location.hostname);
const chunk = 1048576;
const sources = new Map(), busy = new Set();
let key = '', last = '', qr, snapshot, epoch = 0;
function report(e) { $('error').textContent = e.message; }
async function api(path, method='GET', body, headers={}) {
  const r = await fetch('/api/'+path, {method,body,headers:{'X-Bridge':key,...headers}});
  if(!r.ok) {
    const d = await r.json().catch(()=>({}));
    const detail = Array.isArray(d.detail) ? d.detail[0]?.msg : d.detail;
    throw Error(detail || 'Request failed ('+r.status+')');
  }
  return r.json();
}
function node(tag,text) {
  const el=document.createElement(tag);
  el.textContent=text;
  return el;
}
function button(text,fn,alt=false) {
  const b=node('button',text);
  if(alt) b.className='alt';
  b.onclick=async()=>{
    b.disabled=true;
    $('error').textContent='';
    try { await fn(); last=''; }
    catch(e) { report(e); }
    finally { b.disabled=false; }
  };
  return b;
}
async function generate() {
  qr=await api('code','POST');
}
async function disconnect() {
  await api('disconnect','POST');
  location.reload();
}
function pairing(s) {
  const p=$('pair');
  p.replaceChildren();
  $('send').hidden=$('activity').hidden=!s.approved;
  $('title').textContent=s.approved?'Ready to share':local?'Connect a device':'Pair with laptop';
  $('note').textContent=s.approved?'Keep both tabs open during transfer.':'Use the same Wi-Fi or phone hotspot.';
  if(s.peer) {
    qr=null;
    p.append(node('b',local?'Guest · '+s.peer:'Laptop host'),node('p',s.approved?'Connected':local?'Approve only the device you just paired.':'Waiting for laptop approval.'));
    if(!s.approved && local) p.append(button('Approve device',()=>api('approve','POST',null,{'X-Pair':s.pair_id})));
    p.append(button(s.approved?'Disconnect':'Reject / leave',disconnect,true));
  } else if(local) {
    if(qr && s.hasCode) {
      const img=document.createElement('img');
      img.src='data:image/png;base64,'+qr.image;
      img.alt='Pairing QR code';
      const link=node('a','Copy pairing link');
      link.href=qr.url;
      link.onclick=e=>{e.preventDefault();prompt('Copy this private link',qr.url);};
      p.append(node('h2','Scan with your phone'),node('p','Single use · Expires in two minutes'),img,link,document.createElement('br'));
    }
    p.append(button('New QR code',generate));
  }
}
async function hash(file) {
  const digest=sha256.create();
  for(let i=0;i<file.size;i+=chunk) digest.update(await file.slice(i,i+chunk).arrayBuffer());
  return digest.hex();
}
$('offer').onclick=async()=>{
  const selected=Array.from($('pick').files);
  if(!selected.length) return report(Error('Choose a file first.'));
  $('offer').disabled=true;
  $('error').textContent='';
  const start=epoch, pair=snapshot.pair_id;
  try {
    for(const f of selected) {
      if(f.size>2**31) throw Error('Maximum size is 2 GiB per file.');
      $('feedback').textContent='Checking '+f.name;
      const body=JSON.stringify({name:f.name,size:f.size,sha256:await hash(f)});
      if(start!==epoch) throw Error('Session changed. Select the files again.');
      const {id}=await api('offers','POST',body,{'Content-Type':'application/json','X-Pair':pair});
      sources.set(id,f);
    }
    $('pick').value='';
    $('feedback').textContent='Offers sent. Waiting for acceptance.';
  } catch(e) {report(e);}
  finally { $('offer').disabled=false; }
};
async function pump(f) {
  const file=sources.get(f.id);
  busy.add(f.id);
  try {
    let offset=f.offset;
    while(true) {
      const r=await api('offers/'+f.id+'?offset='+offset,'PUT',file.slice(offset,offset+chunk));
      if(r.status==='ready') break;
      offset=r.offset;
    }
  } catch(e) {report(e);sources.delete(f.id);}
  finally {busy.delete(f.id);last='';}
}
function row(f) {
  const el=node('article','');
  const label={failed:'Storage error. Send again.',corrupt:'Checksum mismatch. Send again.',ready:'Saved on laptop',pending:f.outgoing?'Awaiting acceptance':'Incoming offer',sending:'Transferring'};
  el.append(node('strong',(f.outgoing?'↑ ':'↓ ')+f.name),node('p',f.size.toLocaleString()+' bytes · '+(label[f.status]||f.status)));
  const action=a=>()=>api('offers/'+f.id+'/'+a,'POST');
  if(f.status==='pending' && !f.outgoing) {
    el.append(button('Accept',action('accept')),button('Decline',action('decline'),true));
  }
  if(f.status==='sending') {
    const bar=document.createElement('progress');
    bar.max=f.size||1;
    bar.value=f.offset;
    el.append(bar);
    if(f.outgoing && !sources.has(f.id)) {
      const input=document.createElement('input');
      input.type='file';
      input.onchange=async()=>{
        try {
          const file=input.files[0];
          if(!file || await hash(file)!==f.sha256) throw Error('Choose the original file to resume.');
          sources.set(f.id,file);
          last='';
        } catch(e) {report(e);}
      };
      el.append(node('p','Reselect original file to resume'),input);
    }
  }
  if(f.status==='sending'||(f.status==='pending'&&f.outgoing)) el.append(button('Cancel',action('cancel'),true));
  if(f.status==='ready') {
    el.append(button('Download',async()=>{
      await api('download/'+f.id,'POST');
      location.assign('/download/'+f.id);
    }));
    const details=node('details','');
    details.append(node('summary','SHA-256'),node('small',f.sha256));
    el.append(details);
  }
  return el;
}
async function poll() {
  try {
    const s=await api('state');
    if(snapshot?.peer && snapshot.pair_id!==s.pair_id) {
      epoch++;
      sources.clear();
      $('feedback').textContent='';
      $('pick').value='';
    }
    if(!snapshot || s.pair_id!==snapshot.pair_id || s.approved!==snapshot.approved || s.hasCode!==snapshot.hasCode || !last) pairing(s);
    snapshot=s;
    const next=JSON.stringify(s);
    if(last!==next) {
      $('rows').replaceChildren(...s.files.map(row).reverse());
      if(!s.files.length) $('rows').textContent='No transfers yet.';
      last=next;
    }
    for(const f of s.files) {
      if(f.status==='sending' && sources.has(f.id) && !busy.has(f.id)) pump(f);
      if(!['pending','sending'].includes(f.status)) sources.delete(f.id);
    }
    if(s.files.some(f=>f.outgoing && f.status!=='pending')) $('feedback').textContent='';
  } catch(e) {
    report(e);
    if(e.message.includes('Scan a fresh')) {
      sessionStorage.removeItem('lb_guest');
      sources.clear();
      $('rows').replaceChildren();
      $('pick').value='';
      $('send').hidden=$('activity').hidden=true;
      $('pair').textContent='Session ended. Scan a new QR code.';
      $('title').textContent='Disconnected';
      return;
    }
  }
  setTimeout(poll,900);
}
async function start() {
  const pin=new URLSearchParams(location.hash.slice(1)).get('join');
  history.replaceState({},'',location.pathname);
  if(location.protocol==='https:') $('privacy').textContent='HTTPS connection. Completed files stay on the laptop.';
  if(pin) {
    key=(await api('join','POST',null,{'X-Join':pin})).key;
    sessionStorage.setItem('lb_guest',key);
  } else if(local) {
    key=(await api('host')).key;
    if(!(await api('state')).peer) await generate().catch(report);
  } else key=sessionStorage.getItem('lb_guest')||'';
  await poll();
}
start().catch(e=>{report(e);$('title').textContent='Pairing unavailable';});
