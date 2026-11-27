"""Render out/data.json (from floorplan.py) into a self-contained review page: out/floorplan.html."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
data = json.loads((HERE / "out/data.json").read_text())

QUESTIONS = [
    ("q1", "HD3SS215 stock", "decided r1",
     "Use the industrial HD3SS215IRTQR (JLC C2674393, Extended), same 8x8 footprint. LCSC showed almost no stock of the commercial RTQR."),
    ("q2", "TPS65988 between the Mac ports, rotated -90", "decided r1",
     "Kept. Its I2C and both USB 2.0 pairs cross the Mac A DP lanes; the lanes run on an inner stripline layer there and the low-speed nets cross on top."),
    ("q3", "Mac A lanes run ~45 mm, Mac B ~15 mm", "open",
     "HD3SS215 sits next to Mac B and the DP connector. Each Mac's path is independent, so only intra-pair and lane-to-lane matching within a path matter. OK?"),
    ("q4", "Connector parts", "decided r1",
     "24-pin USB-C (Mac A/B) and the DP receptacle: top-mount SMT with through-hole shell legs. Next: pick the exact LCSC parts and lock the case CONFIRM values."),
    ("q5", "MCU front-left", "open",
     "RP2040 + flash + crystal near the buttons/LEDs; its USB runs ~30 mm up the west edge to J1 (12 Mbps, fine). OK?"),
    ("q6", "5 V to the USB-A switches", "open",
     "5 V enters at J1 (rear-left) and must reach SY6280 x2 at the front-right: proposal a 5 V pour on an inner layer, ~1 A. OK?"),
    ("q7", "6-layer stackup use (proposal)", "open",
     "L1 parts + short high-speed, L2 GND, L3 signal (DP A long run, crossings), L4 3V3 / 5 V pours, L5 GND, L6 low-speed + test pads. To be fixed with JLC06161H-3313 impedances. OK?"),
    ("q8", "Case vents vs warm parts", "decided r1",
     "Lid vents moved to x 30-74, y 30-56 in the case model, so TPS65988 and HD3SS215 sit under them (new check). Case fit checks still 68/68."),
]

payload = json.dumps(dict(data, questions=QUESTIONS))
ck = data["checks"]

html = r"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>KVM floorplan rev A</title>
<link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@400;500;600&family=IBM+Plex+Mono:wght@400;500&display=swap" rel="stylesheet">
<style>
/* VOICE: engineering review sheet, calm and exact.
   IDEA: a PCB fab/assembly drawing: soldermask board, silkscreen labels, copper-coloured buses.
   PICTURE: the board itself, large, with parts at real size and the main buses drawn as bundles.
   COLOUR and TYPE: deep soldermask green board on paper white; one hue per bus family; IBM Plex Sans + Mono.
   LAYOUT: title, board with legend beside it (stacks on phones), questions, parts table, buses table, checks. */
:root{color-scheme:light dark;--bg:light-dark(#f6f6f2,#121412);--ink:light-dark(#1c1d1a,#e8e8e2);--mut:light-dark(#5d605a,#a3a69e);
--line:light-dark(#d9dad3,#2c2f2b);--card:light-dark(#ffffff,#1a1d1a);--mask:#0f3b2b;--mask2:#14503a;--silk:#f2f2ea;--body:#1b1e1d;--hl:#ffd23f}
:root[data-theme=light]{color-scheme:light}:root[data-theme=dark]{color-scheme:dark}
*{box-sizing:border-box;min-width:0}
body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 "IBM Plex Sans",system-ui,sans-serif;overflow-x:clip}
.band{padding:clamp(20px,3vw,44px) max(4vw,16px);max-width:1320px;margin:auto}
h1{font-size:clamp(28px,3.4vw,42px);line-height:1.08;margin:0 0 8px;font-weight:600;text-wrap:balance}
h2{font-size:22px;margin:0 0 12px;font-weight:600}
p.lead{margin:0;color:var(--mut);max-width:72ch}
.grid{display:grid;grid-template-columns:minmax(0,1fr) 300px;gap:20px;align-items:start;margin-top:18px}
@media(max-width:900px){.grid{grid-template-columns:minmax(0,1fr)}}
.boardwrap{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:10px}
svg#b{width:100%;height:auto;display:block}
.side{display:grid;gap:14px}
.card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:14px}
.leg label{display:flex;gap:10px;align-items:center;min-height:36px;cursor:pointer}
.leg input{width:18px;height:18px}
.sw{width:22px;height:6px;border-radius:3px;flex:none}
#info h3{margin:0 0 4px;font-size:17px}#info .k{color:var(--mut);font-size:13px}
#info dl{margin:6px 0 0;display:grid;grid-template-columns:auto 1fr;gap:2px 10px;font-size:14px}#info dt{color:var(--mut)}
.mono{font-family:"IBM Plex Mono",monospace}
.pill{display:inline-block;padding:2px 10px;border-radius:99px;font-size:13px;font-weight:500;background:light-dark(#e3f1e8,#1d3a2a);color:light-dark(#11553a,#8fdcb0)}
.q{display:grid;grid-template-columns:3.2em minmax(0,1fr);gap:10px;padding:12px 0;border-top:1px solid var(--line)}
.q b{display:block}.pill.open{background:light-dark(#fdecd2,#3b2a12);color:light-dark(#7a4a06,#f2c27a)}.q .id{font-weight:600;color:var(--mut)}
table{width:100%;border-collapse:collapse;font-size:14px}th,td{text-align:left;padding:7px 8px;border-bottom:1px solid var(--line);vertical-align:top}
th{color:var(--mut);font-weight:500}td.n{text-align:right;white-space:nowrap}
tr.sel{background:light-dark(#fff6cf,#3a3416)}
.scroll{overflow-x:auto}
details summary{cursor:pointer;min-height:36px;display:flex;align-items:center}
.part rect.bd{fill:var(--body);stroke:#c9c9bf;stroke-width:.8}
.part.edge rect.bd{fill:#9a9c97}
.part text{fill:var(--silk);font-family:"IBM Plex Mono",monospace;pointer-events:none}
.part.edge text{fill:#111}
.part{cursor:pointer}.part:hover rect.bd,.part.on rect.bd{stroke:var(--hl);stroke-width:2.4}
.bus{fill:none;stroke-linecap:round;stroke-linejoin:round;opacity:.82;transition:opacity .15s}
.dim .bus{opacity:.12}.dim .bus.on{opacity:1}
@media(prefers-reduced-motion:reduce){.bus{transition:none}}
@media(max-width:600px){table{font-size:13px}.stack thead{display:none}.stack tr{display:grid;padding-block:10px}.stack td{display:flow-root;border:0;padding:3px 0;padding-inline-start:8em;text-align:start}.stack td::before{content:attr(data-l);float:inline-start;width:7.5em;margin-inline-start:-8em;white-space:normal;color:var(--mut)}.stack td:empty{display:none}}
</style><script>new MutationObserver(()=>{for(const c of document.querySelectorAll('.stack td:not([data-l])')){let i=0,p=c;while(p=p.previousElementSibling)i+=p.colSpan;c.dataset.l=c.closest('table').rows[0].cells[i]?.textContent||''}}).observe(document,{childList:true,subtree:true})</script></head><body>
<div class="band">
<h1>Floorplan rev A, round 2: 38 key parts and 26 main buses</h1>
<p class="lead">Board 100 × 70 mm seen from the top, rear edge (cables) up, front edge (buttons) down. Parts are at their real package sizes; buses are bundles, not routed tracks. Click a part to see its role and the buses it touches. Comment on any part label, question or table row with claude.ai comments; I read them and iterate. <span class="pill">CHECKS</span></p>
<div class="grid">
 <div class="boardwrap"><svg id="b" role="img" aria-label="Top view of the KVM board floorplan"></svg></div>
 <div class="side">
  <div class="card" id="info"><h3>Select a part</h3><div class="k">Tap any part on the board.</div></div>
  <div class="card leg"><h2>Buses</h2><div id="leg"></div></div>
 </div>
</div>
</div>
<div class="band"><h2>Questions: 4 decided, 4 open</h2><div id="qs"></div></div>
<div class="band"><h2>Parts</h2><div class="scroll"><table class="stack" id="pt"><thead><tr><th>Ref</th><th>Part</th><th>Package</th><th>LCSC</th><th>X</th><th>Y</th><th>Rot</th><th>Role</th></tr></thead><tbody></tbody></table></div></div>
<div class="band"><h2>Buses</h2><div class="scroll"><table class="stack" id="bt"><thead><tr><th>Bus</th><th>Family</th><th>Description</th><th>Layer note</th></tr></thead><tbody></tbody></table></div></div>
<div class="band"><h2>Checks</h2><p class="lead" id="ckl"></p><details><summary>Show every check</summary><div class="scroll"><table id="ct"><tbody></tbody></table></div></details>
<p class="lead" style="margin-top:14px">Source: <span class="mono">hardware/floorplan/floorplan.py</span> in github.com/xavigonzalvo/screen-mutex. Edge parts and holes are checked against the case model.</p></div>
<script id="data" type="application/json">__DATA__</script>
<script>
{
const D=JSON.parse(document.getElementById('data').textContent);
const esc=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const S=10,M=14,W=D.board[0],H=D.board[1];
const X=x=>(x+M)*S,Y=y=>(H-y+M)*S;
const svg=document.getElementById('b');
svg.setAttribute('viewBox',`0 0 ${(W+2*M)*S} ${(H+2*M)*S}`);
const bb=p=>{const r=((p.rot%180)+180)%180;const w=r===0?p.w:p.d,d=r===0?p.d:p.w;return[p.x-w/2,p.y-d/2,p.x+w/2,p.y+d/2]};
const near=(pt,p)=>{const[a,b,c,d]=bb(p);return pt[0]>=a-1&&pt[0]<=c+1&&pt[1]>=b-1&&pt[1]<=d+1};
D.buses.forEach((b,i)=>{b.i=i;b.refs=D.parts.filter(p=>b.pts.some(pt=>near(pt,p))).map(p=>p.ref)});
let g=`<defs><pattern id="hat" width="8" height="8" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><line x1="0" y1="0" x2="0" y2="8" stroke="#ffffff" stroke-opacity=".18" stroke-width="3"/></pattern></defs>`;
g+=`<text x="${X(W/2)}" y="${Y(H)-60}" text-anchor="middle" font-size="22" fill="currentColor" font-weight="600">REAR edge: USB-C power, Mac A, Mac B, DisplayPort</text>`;
g+=`<text x="${X(W/2)}" y="${Y(0)+82}" text-anchor="middle" font-size="22" fill="currentColor" font-weight="600">FRONT edge: LEDs, buttons A/B, USB-A keyboard + mouse</text>`;
g+=`<rect x="${X(0)}" y="${Y(H)}" width="${W*S}" height="${H*S}" rx="20" fill="var(--mask)"/>`;
const v=D.vents;g+=`<rect x="${X(v[0])}" y="${Y(v[3])}" width="${(v[2]-v[0])*S}" height="${(v[3]-v[1])*S}" fill="url(#hat)" stroke="#ffffff" stroke-opacity=".35" stroke-dasharray="8 6"/>`;
g+=`<text x="${X(v[0])+8}" y="${Y(v[1])-8}" font-size="15" fill="#cfe8da">lid vents (case)</text>`;
D.holes.forEach(([x,y])=>{g+=`<circle cx="${X(x)}" cy="${Y(y)}" r="${D.keepout/2*S}" fill="var(--mask2)" stroke="#e8c76a" stroke-dasharray="6 5"/><circle cx="${X(x)}" cy="${Y(y)}" r="16" fill="#d8b75a"/>`});
for(let x=0;x<=W;x+=10)g+=`<text x="${X(x)}" y="${Y(0)+30}" text-anchor="middle" font-size="15" fill="currentColor" opacity=".55">${x}</text>`;
for(let y=0;y<=H;y+=10)g+=`<text x="${X(0)-14}" y="${Y(y)+5}" text-anchor="end" font-size="15" fill="currentColor" opacity=".55">${y}</text>`;
g+=`<g id="buses">`+D.buses.map(b=>`<polyline class="bus" data-i="${b.i}" data-g="${b.group}" points="${b.pts.map(p=>X(p[0])+','+Y(p[1])).join(' ')}" stroke="${D.colors[b.group]}" stroke-width="${Math.min(4+b.lines*2.2,22)}"/>`).join('')+`</g>`;
g+=D.parts.map(p=>{const[a,b,c,d]=bb(p);const w=(c-a)*S,h=(d-b)*S,big=w>70&&h>36;const fs=Math.max(11,Math.min(18,w/6));
 let t=`<text x="${X(p.x)}" y="${Y(p.y)+(big?-2:5)}" text-anchor="middle" font-size="${fs}" font-weight="600">${esc(p.ref)}</text>`;
 if(big)t+=`<text x="${X(p.x)}" y="${Y(p.y)+fs+2}" text-anchor="middle" font-size="${Math.max(10,fs*.72)}">${esc(p.name.length>16?p.name.slice(0,15)+'…':p.name)}</text>`;
 return `<g class="part ${p.edge?'edge':''}" data-r="${esc(p.ref)}" tabindex="0"><rect class="bd" x="${X(a)}" y="${Y(d)}" width="${w}" height="${h}" rx="3"/>${t}</g>`}).join('');
svg.innerHTML=g;
const info=document.getElementById('info');
const sel=r=>{const p=D.parts.find(q=>q.ref===r);if(!p)return;
 document.querySelectorAll('.part').forEach(e=>e.classList.toggle('on',e.dataset.r===r));
 const bs=D.buses.filter(b=>b.refs.includes(r));svg.classList.add('dim');
 document.querySelectorAll('.bus').forEach(e=>e.classList.toggle('on',bs.some(b=>String(b.i)===e.dataset.i)));
 document.querySelectorAll('#pt tbody tr').forEach(tr=>tr.classList.toggle('sel',tr.dataset.r===r));
 const sides=Object.entries(p.sides||{}).map(([k,v])=>`<dt>${esc(k)} edge</dt><dd>${esc(v)}</dd>`).join('');
 info.innerHTML=`<h3>${esc(p.ref)} · ${esc(p.name)}</h3><div class="k">${esc(p.role)}</div><dl><dt>Package</dt><dd>${esc(p.pkg)}</dd><dt>LCSC</dt><dd class="mono">${esc(p.lcsc)}</dd><dt>Centre</dt><dd class="mono">${p.x.toFixed(2)}, ${p.y.toFixed(2)} mm</dd><dt>Rotation</dt><dd>${p.rot}°</dd><dt>Height</dt><dd>${p.h} mm</dd>${sides}${p.note?`<dt>Note</dt><dd>${esc(p.note)}</dd>`:''}<dt>Buses</dt><dd>${bs.map(b=>esc(b.name)).join('<br>')||'none'}</dd></dl>`};
svg.addEventListener('click',e=>{const t=e.target.closest('.part');if(t)sel(t.dataset.r);else{svg.classList.remove('dim');document.querySelectorAll('.part').forEach(x=>x.classList.remove('on'))}});
svg.addEventListener('keydown',e=>{const t=e.target.closest('.part');if(t&&(e.key==='Enter'||e.key===' ')){e.preventDefault();sel(t.dataset.r)}});
document.getElementById('leg').innerHTML=Object.entries(D.groups).map(([k,n])=>`<label><input type="checkbox" checked data-g="${k}"><span class="sw" style="background:${D.colors[k]}"></span>${esc(n)}</label>`).join('');
document.getElementById('leg').addEventListener('change',e=>{const k=e.target.dataset.g;document.querySelectorAll(`.bus[data-g="${k}"]`).forEach(b=>b.style.display=e.target.checked?'':'none')});
document.getElementById('qs').innerHTML=D.questions.map(([id,t,st,x])=>`<div class="q" id="${id}"><span class="id">${id.toUpperCase()}</span><div><b>${esc(t)} <span class="pill ${st==='open'?'open':''}">${esc(st)}</span></b>${esc(x)}</div></div>`).join('');
const pt=document.querySelector('#pt tbody');
pt.innerHTML=D.parts.map(p=>`<tr data-r="${esc(p.ref)}" id="part-${esc(p.ref)}"><td class="mono">${esc(p.ref)}</td><td>${esc(p.name)}</td><td>${esc(p.pkg)}</td><td class="mono">${esc(p.lcsc)}</td><td class="n">${p.x.toFixed(1)}</td><td class="n">${p.y.toFixed(1)}</td><td class="n">${p.rot}</td><td>${esc(p.role)}</td></tr>`).join('');
pt.addEventListener('click',e=>{const tr=e.target.closest('tr');if(tr)sel(tr.dataset.r)});
document.querySelector('#bt tbody').innerHTML=D.buses.map(b=>`<tr id="bus-${b.i}"><td>${esc(b.name)}</td><td><span class="sw" style="display:inline-block;background:${D.colors[b.group]}"></span> ${esc(D.groups[b.group])}</td><td>${esc(b.desc)}</td><td>${esc(b.hint||'')}</td></tr>`).join('');
document.getElementById('ckl').textContent=`${D.checks.passed} passed, ${D.checks.failed} failed: every part on the board or at its edge, 1 mm courtyard gaps, mounting-hole keep-outs, height limits (5.7 mm edge parts, 5.0 mm others) and edge parts identical to the case model.`;
document.querySelector('#ct tbody').innerHTML=D.checks.lines.map(r=>`<tr><td class="mono">${esc(r[0])}</td><td>${esc(r[1])}</td><td class="mono">${esc(r[2])}</td></tr>`).join('');
document.querySelector('.lead .pill').textContent=`${D.checks.passed}/${D.checks.passed+D.checks.failed} checks pass`;
}
</script>
</body></html>"""
(HERE / "out/floorplan.html").write_text(html.replace("__DATA__", payload.replace("</", "<\\/")))
print("wrote out/floorplan.html", len(html) + len(payload), "bytes")
