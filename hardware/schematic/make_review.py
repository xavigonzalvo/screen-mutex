"""Build the S1 review page (out/schematic-review.html) from out/parts.csv, out/nets.csv, out/check.txt,
review/questions.json and review/findings.json."""
import csv
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
parts = list(csv.DictReader(open(HERE / "out/parts.csv")))
nets = list(csv.DictReader(open(HERE / "out/nets.csv")))
check = (HERE / "out/check.txt").read_text().splitlines()
rev = HERE / "review"
questions = json.loads((rev / "questions.json").read_text()) if (rev / "questions.json").exists() else []
findings = json.loads((rev / "findings.json").read_text()) if (rev / "findings.json").exists() else []
meta = json.loads((rev / "meta.json").read_text()) if (rev / "meta.json").exists() else {"round": 1}

data = dict(parts=parts, nets=nets, check=check, questions=questions, findings=findings, meta=meta)
BLOCKS = [("power", "Power in, 3.3 V buck, J1 service USB"), ("portA", "Mac A port"), ("portB", "Mac B port (identical)"),
          ("pd", "PD controller + config flash"), ("video", "DP mux, AUX, HPD, DP out"), ("usb2", "USB 2.0 switch, hub, USB-A"),
          ("mcu", "RP2040, UI, debug")]

html = r"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>KVM schematic rev A</title>
<link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@400;500;600&family=IBM+Plex+Mono:wght@400;500&display=swap" rel="stylesheet">
<style>
/* VOICE: engineering review sheet, calm and exact.
   IDEA: a schematic sheet set: block diagram on top, then one sheet per block with its parts and nets.
   PICTURE: the signal-chain block diagram of the board, drawn as schematic blocks with net bundles.
   COLOUR and TYPE: paper white, ink black, the same bus hues as the floorplan; IBM Plex Sans + Mono.
   LAYOUT: title, block diagram, questions, verifier findings, block sheets, net search, checks. */
:root{color-scheme:light dark;--bg:light-dark(#f6f6f2,#121412);--ink:light-dark(#1c1d1a,#e8e8e2);--mut:light-dark(#5d605a,#a3a69e);
--line:light-dark(#d9dad3,#2c2f2b);--card:light-dark(#fff,#1a1d1a);--blk:light-dark(#f0f4ef,#1d2620);--blkb:light-dark(#9fb5a4,#3e5a47)}
:root[data-theme=light]{color-scheme:light}:root[data-theme=dark]{color-scheme:dark}
*{box-sizing:border-box;min-width:0}
body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 "IBM Plex Sans",system-ui,sans-serif;overflow-x:clip}
.band{padding:clamp(18px,3vw,40px) max(4vw,16px);max-width:1320px;margin:auto}
h1{font-size:clamp(28px,3.4vw,42px);line-height:1.08;margin:0 0 8px;font-weight:600;text-wrap:balance}
h2{font-size:22px;margin:0 0 12px;font-weight:600}h3{font-size:17px;margin:0 0 6px}
p.lead{margin:0;color:var(--mut);max-width:74ch}
.card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:14px}
svg#bd{width:100%;height:auto;display:block}
.mono{font-family:"IBM Plex Mono",monospace}
.pill{display:inline-block;padding:2px 10px;border-radius:99px;font-size:13px;font-weight:500;background:light-dark(#e3f1e8,#1d3a2a);color:light-dark(#11553a,#8fdcb0)}
.pill.open{background:light-dark(#fdecd2,#3b2a12);color:light-dark(#7a4a06,#f2c27a)}
.pill.blocker,.pill.major{background:light-dark(#fbdcd6,#40201a);color:light-dark(#8a2412,#f5a493)}
.q{display:grid;grid-template-columns:3.6em minmax(0,1fr);gap:10px;padding:12px 0;border-top:1px solid var(--line)}
.q b{display:block}.q .id{font-weight:600;color:var(--mut)}
table{width:100%;border-collapse:collapse;font-size:14px}th,td{text-align:left;padding:6px 8px;border-bottom:1px solid var(--line);vertical-align:top}
th{color:var(--mut);font-weight:500}
.scroll{overflow-x:auto}
details{border-top:1px solid var(--line);padding:6px 0}details summary{cursor:pointer;min-height:44px;display:flex;align-items:center;gap:10px;font-weight:500}
input[type=search]{font:16px "IBM Plex Sans";padding:10px 12px;border:1px solid var(--line);border-radius:8px;width:min(100%,420px);background:var(--card);color:var(--ink)}
input:focus-visible,summary:focus-visible{outline:2px solid #378add;outline-offset:2px}
.blk rect{fill:var(--blk);stroke:var(--blkb)}.blk text{fill:var(--ink);font-family:"IBM Plex Sans",system-ui,sans-serif}
.wire{fill:none;stroke-linecap:round;stroke-linejoin:round}
@media(max-width:600px){table{font-size:13px}.stack thead{display:none}.stack tr{display:grid;padding-block:8px}.stack td{display:flow-root;border:0;padding:3px 0;padding-inline-start:7em;text-align:start}.stack td::before{content:attr(data-l);float:inline-start;width:6.5em;margin-inline-start:-7em;white-space:normal;color:var(--mut)}.stack td:empty{display:none}}
</style><script>new MutationObserver(()=>{for(const c of document.querySelectorAll('.stack td:not([data-l])')){let i=0,p=c;while(p=p.previousElementSibling)i+=p.colSpan;c.dataset.l=c.closest('table').rows[0].cells[i]?.textContent||''}}).observe(document,{childList:true,subtree:true})</script></head><body>
<div class="band">
<h1 id="ttl">Schematic rev A</h1>
<p class="lead" id="lead"></p>
<div class="card" style="margin-top:16px"><svg id="bd" viewBox="0 0 1200 560" role="img" aria-label="Block diagram of the KVM schematic">
<g class="blk">
<rect x="20" y="40" width="120" height="70" rx="6"/><text x="80" y="70" text-anchor="middle" font-weight="600">J2 USB-C</text><text x="80" y="92" text-anchor="middle" font-size="13">Mac A</text>
<rect x="20" y="300" width="120" height="70" rx="6"/><text x="80" y="330" text-anchor="middle" font-weight="600">J3 USB-C</text><text x="80" y="352" text-anchor="middle" font-size="13">Mac B</text>
<rect x="190" y="30" width="150" height="90" rx="6"/><text x="265" y="62" text-anchor="middle" font-weight="600">U4 TPD8S300</text><text x="265" y="82" text-anchor="middle" font-size="13">D3/D4 lane ESD</text><text x="265" y="100" text-anchor="middle" font-size="13">CC/SBU OVP</text>
<rect x="190" y="290" width="150" height="90" rx="6"/><text x="265" y="322" text-anchor="middle" font-weight="600">U5 TPD8S300</text><text x="265" y="342" text-anchor="middle" font-size="13">D5/D6 lane ESD</text><text x="265" y="360" text-anchor="middle" font-size="13">CC/SBU OVP</text>
<rect x="390" y="30" width="160" height="90" rx="6"/><text x="470" y="62" text-anchor="middle" font-weight="600">U6 TMUXHS4446</text><text x="470" y="82" text-anchor="middle" font-size="13">sink table, GPIO mode</text><text x="470" y="100" text-anchor="middle" font-size="13">CONF from PD GPIOs</text>
<rect x="390" y="290" width="160" height="90" rx="6"/><text x="470" y="322" text-anchor="middle" font-weight="600">U7 TMUXHS4446</text><text x="470" y="342" text-anchor="middle" font-size="13">sink table, GPIO mode</text><text x="470" y="360" text-anchor="middle" font-size="13">CONF from PD GPIOs</text>
<rect x="390" y="160" width="160" height="90" rx="6"/><text x="470" y="192" text-anchor="middle" font-weight="600">U1 TPS65988DH</text><text x="470" y="212" text-anchor="middle" font-size="13">port 1 = A, port 2 = B</text><text x="470" y="230" text-anchor="middle" font-size="13">U2 config flash</text>
<rect x="640" y="140" width="170" height="130" rx="6"/><text x="725" y="180" text-anchor="middle" font-weight="600">U8 HD3SS215I</text><text x="725" y="202" text-anchor="middle" font-size="13">A / B -> C</text><text x="725" y="222" text-anchor="middle" font-size="13">lanes + AUX + HPD</text><text x="725" y="242" text-anchor="middle" font-size="13">SEL / OE from MCU</text>
<rect x="900" y="160" width="140" height="90" rx="6"/><text x="970" y="194" text-anchor="middle" font-weight="600">J4 DP out</text><text x="970" y="214" text-anchor="middle" font-size="13">AUX caps + bias</text><text x="970" y="232" text-anchor="middle" font-size="13">DP_PWR via U9 switch</text>
<rect x="640" y="400" width="150" height="70" rx="6"/><text x="715" y="430" text-anchor="middle" font-weight="600">U10 TS3USB221A</text><text x="715" y="452" text-anchor="middle" font-size="13">USB 2.0 2:1</text>
<rect x="840" y="400" width="140" height="70" rx="6"/><text x="910" y="430" text-anchor="middle" font-weight="600">U11 USB2512B</text><text x="910" y="452" text-anchor="middle" font-size="13">2-port hub</text>
<rect x="1030" y="370" width="150" height="130" rx="6"/><text x="1105" y="410" text-anchor="middle" font-weight="600">J5 / J6 USB-A</text><text x="1105" y="432" text-anchor="middle" font-size="13">U12/U13 SY6280</text><text x="1105" y="452" text-anchor="middle" font-size="13">keyboard, mouse</text>
<rect x="190" y="440" width="170" height="90" rx="6"/><text x="275" y="472" text-anchor="middle" font-weight="600">U14 RP2040</text><text x="275" y="492" text-anchor="middle" font-size="13">buttons, LEDs, selects</text><text x="275" y="510" text-anchor="middle" font-size="13">I2C to PD, HPD sense</text>
<rect x="20" y="440" width="130" height="90" rx="6"/><text x="85" y="472" text-anchor="middle" font-weight="600">J1 + U17</text><text x="85" y="492" text-anchor="middle" font-size="13">5 V in, 3.3 V buck</text><text x="85" y="510" text-anchor="middle" font-size="13">service USB</text>
</g>
<g class="wire" stroke-width="7">
<path d="M140 75H190M340 60H390M140 335H190M340 320H390" stroke="#d85a30"/>
<path d="M550 60H600V175H640M550 320H600V235H640M810 205H900" stroke="#d85a30"/>
</g>
<g class="wire" stroke-width="3">
<path d="M340 95H370V200H390M340 355H370V220H390" stroke="#1d9e75"/>
<path d="M550 95H590V190H640M550 345H590V250H640" stroke="#7f77dd"/>
<path d="M810 240H860V230H900" stroke="#7f77dd"/>
<path d="M265 120V140H600V435H640M265 380V400H600" stroke="#378add"/>
<path d="M790 435H840M980 435H1030M150 485H190" stroke="#378add"/>
<path d="M360 470H380V250H390M360 500H620V260H640M360 515H630V455H640" stroke="#888780"/>
</g>
</svg>
<p class="lead" style="margin-top:8px">Orange: DP lanes. Purple: SBU / AUX. Green: CC. Blue: USB 2.0. Grey: control from the MCU.</p></div>
</div>
<div class="band"><h2 id="qh">Questions for you</h2><div id="qs"></div></div>
<div class="band"><h2 id="fh">Independent verifier</h2><p class="lead" id="fl"></p><div class="scroll"><table class="stack" id="ft"><thead><tr><th>#</th><th>Severity</th><th>Finding</th><th>Resolution</th></tr></thead><tbody></tbody></table></div></div>
<div class="band"><h2>Block sheets</h2><p class="lead">Each block lists its parts and the nets that leave it. Comment on any row.</p><div id="blocks"></div></div>
<div class="band"><h2>Find a net</h2><input type="search" id="q" placeholder="e.g. MACA_ML0 or HPD" aria-label="Filter nets"><div class="scroll" style="margin-top:10px"><table id="nt" class="stack"><thead><tr><th>Net</th><th>Nodes</th></tr></thead><tbody></tbody></table></div></div>
<div class="band"><h2>Checks</h2><p class="lead" id="ckl"></p><details><summary>Show the check output</summary><pre class="mono" id="ck" style="white-space:pre-wrap;font-size:13px"></pre></details>
<p class="lead" style="margin-top:12px">Source: <span class="mono">hardware/schematic/</span> in github.com/xavigonzalvo/screen-mutex.</p></div>
<script id="data" type="application/json">__DATA__</script>
<script>
{
const D=JSON.parse(document.getElementById('data').textContent);
const BLOCKS=__BLOCKS__;
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const nparts=D.parts.length,nnets=D.nets.length,head=D.check[0]||'';
document.getElementById('ttl').textContent=`Schematic rev A, round ${D.meta.round}: ${nparts} parts, ${nnets} nets`;
document.getElementById('lead').textContent=`Written as code (SKiDL), one module per block; every pin connected or explicitly not connected. ${head.replace(/^check_schematic: /,'Checks: ')}. Comment on any question, finding, part or net row; I read the threads and iterate.`;
const qs=D.questions;document.getElementById('qh').textContent=`Questions: ${qs.filter(q=>q[2]==='open').length} open`;
document.getElementById('qs').innerHTML=qs.map(([id,t,st,x])=>`<div class="q" id="${esc(id)}"><span class="id">${esc(id.toUpperCase())}</span><div><b>${esc(t)} <span class="pill ${st==='open'?'open':''}">${esc(st)}</span></b>${esc(x)}</div></div>`).join('');
const F=D.findings;document.getElementById('fl').textContent=F.length?`${F.length} findings from a separate reviewer that did not write the schematic.`:'Verifier round running; findings appear here.';
document.querySelector('#ft tbody').innerHTML=F.map(f=>`<tr id="f-${esc(f.id)}"><td class="mono">${esc(f.id)}</td><td><span class="pill ${esc(f.sev)}">${esc(f.sev)}</span></td><td>${esc(f.finding)}</td><td>${esc(f.resolution)}</td></tr>`).join('');
const byB={};D.parts.forEach(p=>(byB[p.block]=byB[p.block]||[]).push(p));
const netsByRef={};D.nets.forEach(n=>n.nodes.split(' ').forEach(nd=>{const r=nd.split('.')[0];(netsByRef[r]=netsByRef[r]||new Set()).add(n.net)}));
document.getElementById('blocks').innerHTML=BLOCKS.map(([b,t])=>{const ps=(byB[b]||[]);const key=ps.filter(p=>!/^[RC]\d/.test(p.ref)&&!/^TP/.test(p.ref));const pas=ps.length-key.length;
 const out=new Set();key.forEach(p=>(netsByRef[p.ref]||[]).forEach(n=>out.add(n)));
 return `<details id="blk-${esc(b)}"><summary>${esc(t)} <span class="pill">${key.length} parts + ${pas} passives</span></summary>
 <div class="scroll"><table class="stack"><thead><tr><th>Ref</th><th>Value</th><th>LCSC</th><th>Role</th></tr></thead><tbody>${key.map(p=>`<tr id="p-${esc(p.ref)}"><td class="mono">${esc(p.ref)}</td><td>${esc(p.value)}${p.dnp?' (DNP)':''}</td><td class="mono">${esc(p.lcsc)}</td><td>${esc(p.role)}</td></tr>`).join('')}</tbody></table></div>
 <p class="lead" style="margin:8px 0 4px">Nets touching these parts</p><p class="mono" style="font-size:13px;margin:0">${[...out].sort().map(esc).join(' · ')}</p>
 <details><summary>Passives (${pas})</summary><div class="scroll"><table class="stack"><thead><tr><th>Ref</th><th>Value</th><th>Role</th><th>Near</th></tr></thead><tbody>${ps.filter(p=>!key.includes(p)).map(p=>`<tr id="p-${esc(p.ref)}"><td class="mono">${esc(p.ref)}</td><td>${esc(p.value)}${p.dnp?' (DNP)':''}</td><td>${esc(p.role)}</td><td>${esc(p.place_near)}</td></tr>`).join('')}</tbody></table></div></details></details>`}).join('');
const nt=document.querySelector('#nt tbody');
const draw=f=>{const s=f.trim().toLowerCase();nt.innerHTML=D.nets.filter(n=>!s||n.net.toLowerCase().includes(s)||n.nodes.toLowerCase().includes(s)).slice(0,200).map(n=>`<tr id="n-${esc(n.net)}"><td class="mono">${esc(n.net)}</td><td class="mono" style="font-size:13px">${esc(n.nodes)}</td></tr>`).join('')};
draw('');document.getElementById('q').addEventListener('input',e=>draw(e.target.value));
document.getElementById('ckl').textContent=head;document.getElementById('ck').textContent=D.check.join('\n');
}
</script></body></html>"""
out = html.replace("__DATA__", json.dumps(data).replace("</", "<\\/")).replace("__BLOCKS__", json.dumps(BLOCKS))
(HERE / "out/schematic-review.html").write_text(out)
print("wrote out/schematic-review.html", len(out))
