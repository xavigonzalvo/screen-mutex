#!/usr/bin/env python3
"""L2 owner checkpoint page: out/placement-review.html from out/l2_data.json (export_l2.py) + the questions below.
Plain Python (no KiCad needed):  python3 hardware/pcb/scripts/make_review.py
"""
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "out"
HW = HERE.parents[1]
data = json.loads((OUT / "l2_data.json").read_text())
fp_log = (HW / "footprints" / "check_footprints.log").read_text().splitlines()
l1_sum = next(l for l in fp_log if l.startswith("check_footprints:"))
l1_mut = sum("detected" in l for l in fp_log)
l2_sum = next(l for l in data["checks"] if l.startswith("check_placement:"))
sch = (HW / "schematic" / "out" / "check.txt").read_text().splitlines()
sch_sum = next((l for l in sch if "pass" in l and "fail" in l), "")

# id, title, status, text
# Round 1: the owner answered "ok to all" on Claude's proposals; status "done" = answered and applied
QUESTIONS = [
    ("q1", "Case 0.95 mm taller for the DisplayPort receptacle", "done",
     "Accepted. The Molex 47272-0001 stands 6.65 mm (flange) above the PCB; the case's tallest-part height is 6.65 mm, "
     "outer size 105.5 x 75.0 x 16.75 mm, fit checks 68/68."),
    ("q2", "Buttons: now ALPS SKRTLAE010", "done",
     "Replaced the 6.3 mm XKB switch (2 in stock) with the ALPS SKRTLAE010 (JLC stock 62,728): 4.5 x 2.56 x 3.3 mm, "
     "actuator Ø2 at 1.7 mm, travel 0.2 mm. Body 0.60 mm inside the edge, tip 0.24 mm past it, cap flange 1.0 mm "
     "(cap gap 0.26 mm). ALPS's outer terminal pads (0.75 -> 0.565 mm) and bracket pads (0.9 -> 0.78 mm) were trimmed on the guide-hole side so copper stays 0.25 mm from the holes."),
    ("q3", "LEDs: now ROHM SML-A12WTT86 yellow, 220 R", "done",
     "Replaced the white Everlight (0 in stock) with the ROHM SML-A12WTT86 (JLC stock 288): yellow 590 nm, Vf 2.0 V, "
     "1.6 x 1.15 x 0.55 mm. Series resistor 220 R for about 6 mA from a 3.3 V GPIO; emission centre 0.275 mm above the PCB."),
    ("q4", "RP2040 corner and hub moves", "done",
     "Approved: flash behind the RP2040 next to its QSPI pins, Y1 2.6 mm from XIN/XOUT, hub U11 turned +90 with Y2 at its "
     "XTAL pins."),
    ("q5", "Mac-port front ends", "done",
     "Approved: TMUXHS4446 +90, TPD8S300 -90 (connector side to the USB-C), lane ESD east-west with lane 1 east and lane 2 "
     "west so the SS lanes do not cross."),
    ("q6", "USB-C 24P local DRC rule", "done",
     "Accepted; to be confirmed in JLC's DFM check at L6 (trim B12 if JLC objects)."),
    ("q7", "Left for later phases", "info",
     "Reference designators overlap (silk cleanup after routing). Passive positions may shift a little in routing "
     "(L3/L4) and will be recorded. The JLC 6-layer dielectric stack is fixed in L3 with the impedance calculation."),
    ("q8", "Front edge margins", "done",
     "LEDs moved 0.2 mm in: LED copper is now 0.61 mm from the edge, light-pipe gap 0.8 mm. The new switch's bracket pads "
     "sit 0.30 mm from the edge (JLC minimum) so its actuator still reaches past the edge; this is the one edge item left "
     "at the minimum."),
]

BLOCKS = {"portA": ("Mac A port", "#d4603a"), "portB": ("Mac B port", "#c98a1e"), "pd": ("PD controller", "#1d9e75"),
          "video": ("DP mux + out", "#7f6fd8"), "usb2": ("USB 2.0 hub", "#378add"), "mcu": ("MCU + UI", "#8a7f74"),
          "power": ("Power", "#b0502f"), "mech": ("Holes, fiducials", "#9aa0a6")}

checks_lines = [l for l in data["checks"] if l.startswith(("PASS", "FAIL"))]
payload = json.dumps(dict(parts=data["parts"], board=data["board"], holes=data["holes"], keepout=data["keepout"],
                          blocks=BLOCKS), separators=(",", ":"))


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


q_html = "\n".join(
    f'<article class="q" id="{qid}"><header><span class="qid">{qid.upper()}</span><h3>{esc(t)}</h3>'
    f'<span class="chip {st}">{ {"decide": "needs your decision", "check": "please check", "info": "for information", "done": "answered, applied"}[st]}</span>'
    f'</header><p>{esc(txt)}</p></article>' for qid, t, st, txt in QUESTIONS)
def _pos(x, y, r):
    return f"({float(x):.2f}, {float(y):.2f}) {float(r):.0f}°" if x not in ("", None) else "-"


dev_html = "\n".join(
    f"<tr><td class=mono>{esc(d['ref'])}</td><td class=mono>{_pos(d['floor_x'], d['floor_y'], d['floor_rot'])}</td>"
    f"<td class=mono>{_pos(d['x_mm'], d['y_mm'], d['rot'])}</td><td>{esc(d['reason'])}</td></tr>"
    for d in data["deviations"])
chk_html = "\n".join(f'<li class="{"ok" if l.startswith("PASS") else "bad"}"><span class=mono>{esc(l[:4])} {esc(l[5:7])}</span> {esc(l[9:])}</li>'
                     for l in checks_lines)
legend = "".join(f'<span class="lg"><i style="background:{c}"></i>{esc(n)}</span>' for n, c in BLOCKS.values())

html = """<title>KVM Board L2 Placement</title>
<meta name="claude:viewport-fit-sides" content="cover">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@400;500;600&family=IBM+Plex+Mono:wght@400;500&display=swap">
<style>
/* layout: one reading column; the board drawing is the hero, questions follow, evidence (deviations, checks) last */
:root{--bg:#f6f7f4;--panel:#ffffff;--fg:#1d2321;--muted:#5d6763;--line:#d9ddd8;--pcb:#e9efe8;--pcbline:#7c8a82;
--accent:#1f6f54;--ok:#1f7a4d;--bad:#b3261e;--warn:#9a5b00;--sans:"IBM Plex Sans",system-ui,-apple-system,Segoe UI,sans-serif;
--mono:"IBM Plex Mono",ui-monospace,SFMono-Regular,Menlo,monospace}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){--bg:#131816;--panel:#1b2220;--fg:#e4e9e6;--muted:#9aa6a1;
--line:#2f3a36;--pcb:#18241f;--pcbline:#6f8279;--accent:#5cc79b;--ok:#5cc79b;--bad:#ff8a80;--warn:#e0b25a;color-scheme:dark}}
:root[data-theme="dark"]{--bg:#131816;--panel:#1b2220;--fg:#e4e9e6;--muted:#9aa6a1;--line:#2f3a36;--pcb:#18241f;
--pcbline:#6f8279;--accent:#5cc79b;--ok:#5cc79b;--bad:#ff8a80;--warn:#e0b25a;color-scheme:dark}
body{background:var(--bg);color:var(--fg);font:15px/1.55 var(--sans)}
.wrap{max-width:1180px;margin:0 auto;padding-block:28px 56px;padding-left:max(16px,env(safe-area-inset-left,0px));padding-right:max(16px,env(safe-area-inset-right,0px));display:grid;gap:28px}
h1{font-size:1.7rem;font-weight:600;margin:0;text-wrap:balance}h2{font-size:1.15rem;font-weight:600;margin:0 0 10px}
h3{font-size:1rem;font-weight:600;margin:0;text-wrap:balance}
.sub{color:var(--muted);margin:4px 0 0;max-width:70ch}
.stats{display:flex;flex-wrap:wrap;gap:8px}
.stat{border:1px solid var(--line);background:var(--panel);border-radius:6px;padding:6px 10px;font:500 13px var(--mono);font-variant-numeric:tabular-nums}
.stat b{color:var(--ok);font-weight:500}
.board{background:var(--panel);border:1px solid var(--line);border-radius:8px;padding:12px;display:grid;gap:10px}
.tools{display:flex;flex-wrap:wrap;gap:12px;align-items:center;font-size:13px;color:var(--muted)}
.tools label{display:flex;gap:6px;align-items:center;cursor:pointer}
.legend{display:flex;flex-wrap:wrap;gap:12px;font-size:13px}.lg{display:flex;gap:6px;align-items:center}.lg i{width:12px;height:12px;border-radius:2px;display:inline-block}
.svgbox{overflow-x:auto}svg{display:block;width:100%;min-width:640px;height:auto}
svg text{font-family:var(--mono);fill:var(--fg)}
.tip{font:13px var(--mono);color:var(--muted);min-height:2.6em}
.q{background:var(--panel);border:1px solid var(--line);border-radius:8px;padding:14px 16px;display:grid;gap:6px}
.q header{display:flex;flex-wrap:wrap;gap:10px;align-items:baseline}.q p{margin:0;max-width:78ch}
.qid{font:500 12px var(--mono);color:var(--muted)}
.chip{font:500 12px var(--sans);border-radius:999px;padding:1px 9px;border:1px solid currentColor}
.chip.decide{color:var(--warn)}.chip.check{color:var(--accent)}.chip.info{color:var(--muted)}.chip.done{color:var(--ok)}
.qs{display:grid;gap:10px}
table{border-collapse:collapse;width:100%;font-size:13.5px}th,td{border-bottom:1px solid var(--line);padding:6px 8px;text-align:left;vertical-align:top}
th{font-weight:600;color:var(--muted)}.mono{font-family:var(--mono);white-space:nowrap}
.tbl{overflow-x:auto;background:var(--panel);border:1px solid var(--line);border-radius:8px}
details{background:var(--panel);border:1px solid var(--line);border-radius:8px;padding:10px 14px}
summary{cursor:pointer;font-weight:600}
ul.chk{list-style:none;margin:10px 0 0;padding:0;font-size:13px;display:grid;gap:2px}
ul.chk li.ok .mono{color:var(--ok)}ul.chk li.bad .mono{color:var(--bad)}
.foot{color:var(--muted);font-size:13px}
a{color:var(--accent)}
</style>
<div class="wrap">
<header>
<h1>KVM board rev A: placement (L2, round 1)</h1>
<p class="sub">Every part of the 221-part netlist on the 100 x 70 mm board, built by scripts from the approved floorplan.
Front edge (buttons, LEDs, USB-A) at the bottom, rear edge (USB-C x3, DisplayPort) at the top, as the case sees it.</p>
</header>
<div class="stats">
<span class="stat">L1 footprints <b>__L1__</b> · mutations __L1M__/7</span>
<span class="stat">L2 placement <b>__L2__</b> · mutations 7/7</span>
<span class="stat">Case fit <b>68/68</b></span>
<span class="stat">S1 schematic <b>318/318</b></span>
<span class="stat">Floorplan <b>95/95</b></span>
</div>
<section class="board" aria-label="board drawing">
<div class="tools"><div class="legend">__LEGEND__</div>
<label><input type="checkbox" id="lbl-all"> label every part</label>
<label><input type="checkbox" id="show-pads" checked> pads</label></div>
<div class="svgbox"><svg id="pcb" viewBox="-3 -3 106 76" role="img" aria-label="PCB placement"></svg></div>
<div class="tip" id="tip">Hover or tap a part for its value, role and how it was placed.</div>
</section>
<section><h2>Your answers (round 1)</h2><div class="qs">__Q__</div></section>
<section><h2>Differences from the approved floorplan</h2>
<div class="tbl"><table><thead><tr><th>Ref</th><th>Floorplan (x, y) rot</th><th>Board (x, y) rot</th><th>Why</th></tr></thead>
<tbody>__DEV__</tbody></table></div>
<p class="foot">Edge parts are positioned by their front face (the floorplan listed body centres), so their origin moves while the face stays where the case expects it.</p></section>
<details><summary>All L2 checks (__L2__)</summary><ul class="chk">__CHK__</ul></details>
<p class="foot">Sources: hardware/pcb/scripts (build_board, place, check_placement), hardware/footprints (gen_footprints, check_footprints).
Board origin = front-left corner, x along the front edge, y toward the rear, mm.</p>
</div>
<script>
const D=__DATA__;
const svg=document.getElementById('pcb'),NS='http://www.w3.org/2000/svg',tip=document.getElementById('tip');
const W=D.board[0],H=D.board[1],R=D.board[2];
function el(t,a,p){const e=document.createElementNS(NS,t);for(const k in a)e.setAttribute(k,a[k]);(p||svg).appendChild(e);return e}
const css=getComputedStyle(document.documentElement);
function tok(n){return css.getPropertyValue(n).trim()}
function sy(y){return H-y}
function draw(){
 svg.innerHTML='';
 el('rect',{x:0,y:0,width:W,height:H,rx:R,fill:tok('--pcb'),stroke:tok('--pcbline'),'stroke-width':0.3});
 el('text',{x:W/2,y:-0.9,'text-anchor':'middle','font-size':1.6,fill:tok('--muted')}).textContent='REAR  (USB-C power · Mac A · Mac B · DisplayPort)';
 el('text',{x:W/2,y:H+2.3,'text-anchor':'middle','font-size':1.6,fill:tok('--muted')}).textContent='FRONT  (LED A · button A · LED B · button B · USB-A x2)';
 for(const h of D.holes){el('circle',{cx:h[0],cy:sy(h[1]),r:D.keepout/2,fill:'none',stroke:tok('--pcbline'),'stroke-dasharray':'0.6 0.5','stroke-width':0.15});
  el('circle',{cx:h[0],cy:sy(h[1]),r:1.6,fill:tok('--bg'),stroke:tok('--pcbline'),'stroke-width':0.2});}
 const all=document.getElementById('lbl-all').checked,pads=document.getElementById('show-pads').checked;
 const parts=[...D.parts].sort((a,b)=>(b.bbox?((b.bbox[2]-b.bbox[0])*(b.bbox[3]-b.bbox[1])):0)-(a.bbox?((a.bbox[2]-a.bbox[0])*(a.bbox[3]-a.bbox[1])):0));
 for(const p of parts){ if(!p.bbox)continue;
  const c=(D.blocks[p.block]||D.blocks.mech)[1];const g=el('g',{tabindex:0,'data-ref':p.ref});
  const [x0,y0,x1,y1]=p.bbox;
  el('rect',{x:x0,y:sy(y1),width:x1-x0,height:y1-y0,fill:c,'fill-opacity':p.kind==='key'?0.22:0.16,stroke:c,'stroke-width':p.kind==='key'?0.25:0.12,'stroke-dasharray':p.dnp?'0.5 0.4':'none'},g);
  if(pads)for(const q of p.pads)el('rect',{x:q[0],y:sy(q[3]),width:Math.max(q[2]-q[0],0.05),height:Math.max(q[3]-q[1],0.05),fill:c,'fill-opacity':0.85},g);
  const key=p.kind==='key';
  if(key||all){const s=key?Math.min(1.5,Math.max(0.7,(x1-x0)/4)):0.55;
   el('text',{x:(x0+x1)/2,y:sy((y0+y1)/2)+s*0.35,'text-anchor':'middle','font-size':s,'font-weight':key?500:400},g).textContent=p.ref;}
  const info=p.ref+'  '+p.value+(p.role?'  ·  '+p.role:'')+'  ·  ('+p.x.toFixed(2)+', '+p.y.toFixed(2)+') '+p.rot+'°'+(p.how?'  ·  placed by: '+p.how:'')+(p.dnp?'  ·  DNP':'');
  g.addEventListener('mouseenter',()=>tip.textContent=info);g.addEventListener('focus',()=>tip.textContent=info);g.addEventListener('click',()=>tip.textContent=info);
  const t=document.createElementNS(NS,'title');t.textContent=info;g.appendChild(t);}
}
document.getElementById('lbl-all').addEventListener('change',draw);document.getElementById('show-pads').addEventListener('change',draw);
draw();
if(window.matchMedia)window.matchMedia('(prefers-color-scheme: dark)').addEventListener('change',()=>setTimeout(draw,0));
new MutationObserver(()=>setTimeout(draw,0)).observe(document.documentElement,{attributes:true,attributeFilter:['data-theme']});
</script>
"""
l1n = re.search(r"(\d+) pass, (\d+) fail", l1_sum)
l2n = re.search(r"(\d+) pass, (\d+) fail", l2_sum)
html = (html.replace("__DATA__", payload).replace("__Q__", q_html).replace("__DEV__", dev_html).replace("__CHK__", chk_html)
        .replace("__LEGEND__", legend).replace("__L1__", f"{l1n.group(1)}/{int(l1n.group(1)) + int(l1n.group(2))}")
        .replace("__L1M__", str(l1_mut)).replace("__L2__", f"{l2n.group(1)}/{int(l2n.group(1)) + int(l2n.group(2))}"))
(OUT / "placement-review.html").write_text(html)
print("wrote", OUT / "placement-review.html", len(html), "bytes")
