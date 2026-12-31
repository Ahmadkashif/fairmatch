"""The report page: a seesaw that tips as the allowed rating gap grows."""
import json
import math
from html import escape

from .curve import PLAIN

CSS = """
:root{--ink:#10291f;--dim:#4f6a5e;--bg:#dff0e4;--card:#fff;--green:#157a4b;--ball:#f2600c;--line:#c3dccb}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.5 Verdana,"DejaVu Sans",Geneva,sans-serif}
main{max-width:900px;margin:0 auto;padding:36px 20px 60px}h1{font-size:clamp(25px,4.6vw,40px);line-height:1.18;margin:0 0 12px;letter-spacing:-.03em;max-width:19em}
h2{font-size:20px;margin:44px 0 8px;letter-spacing:-.01em}p{margin:0 0 12px;max-width:42em}.tag{color:var(--green);font-weight:700;margin:0 0 10px}
.card{background:var(--card);border-radius:6px;padding:20px;margin:14px 0}svg{display:block;width:100%;height:auto}
.pick{display:flex;flex-wrap:wrap;gap:6px 14px;align-items:center;margin-bottom:6px}.pick label{font-weight:700}.pick input{flex:1 1 200px;accent-color:var(--green);height:28px;min-width:0}.pick output{font-weight:700;min-width:5.5em}
.beam{transition:transform .35s ease}@media(prefers-reduced-motion:reduce){.beam{transition:none}}
.facts{display:grid;grid-template-columns:repeat(3,1fr);gap:14px;margin:10px 0 0}.facts dt{font-size:13.5px;color:var(--dim)}.facts dd{margin:0;font-size:27px;font-weight:700;letter-spacing:-.03em}.facts .hot{color:#b84300}
table{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums;font-size:15px}th{font-weight:400;color:var(--dim);font-size:13px;vertical-align:bottom}th,td{padding:7px 6px;text-align:right;border-bottom:1px solid var(--line)}th:first-child,td:first-child{text-align:left}tr:last-child td{border:0}
.key{font-size:14px;color:var(--dim)}.key b{color:var(--ink)}.key i{display:inline-block;width:20px;height:0;border-top:3px solid var(--green);vertical-align:middle;margin-right:5px}.key .e{border-top:3px dashed #7f948a}.key .d{width:11px;height:11px;border:0;border-radius:50%;background:var(--ball)}.key span{margin-right:16px;white-space:nowrap}
footer{margin-top:44px;font-size:13.5px;color:var(--dim)}
@media(max-width:560px){.chart text{font-size:21px}.chart .odd{display:none}.card{padding:15px 12px}.facts{gap:10px}.facts dd{font-size:21px}.facts dt{font-size:12.5px}table{font-size:14px}th,td{padding:7px 3px}th{font-size:12px}}
"""

JS = """
const D=%s,s=document.getElementById('gap'),$=i=>document.getElementById(i);
function go(){const d=D[s.value];$('at').textContent=d.name;$('one').textContent=d.one;$('wait').textContent=d.wait;$('left').textContent=d.left;$('fav').textContent=d.fav;$('dog').textContent=d.dog;$('beam').style.transform='rotate('+d.tilt+'deg)'}
s.addEventListener('input',go);go();
"""


def clock(seconds):
    return f"{int(seconds // 60)}:{int(seconds % 60):02d}"


def name(width):
    return "any gap" if width == math.inf else f"{width:g} points"


def chart(r):
    """Real points of the higher side in the held-back matches, with the fitted curve and plain Elo."""
    w, h, left, top, foot = 640, 340, 68, 14, 54
    far = 700
    x = lambda g: left + (w - left - 12) * g / far
    y = lambda p: top + (h - top - foot) * (1 - (p - 0.5) / 0.5)
    line = lambda c: " ".join(f"{x(g):.1f},{y(c.points(g, side=False)):.1f}" for g in range(0, far + 1, 20))
    out = [f'<svg viewBox="0 0 {w} {h}" role="img" aria-label="Points taken by the higher-rated side at each rating gap" font-size="14" fill="#4f6a5e" class="chart">']
    for p in (0.5, 0.6, 0.7, 0.8, 0.9, 1.0):
        out.append(f'<path d="M{left} {y(p):.1f}H{w - 12}" stroke="#d5e6da"/><text x="{left - 6}" y="{y(p) + 5:.1f}" text-anchor="end">{p:.0%}</text>')
    for g in range(0, far + 1, 100):
        out.append(f'<text x="{x(g):.1f}" y="{h - 30}" text-anchor="middle"{' class="odd"' if g % 200 else ""}>{g}</text>')
    out.append(f'<text x="{(left + w) / 2}" y="{h - 4}" text-anchor="middle">rating gap</text>')
    out.append(f'<polyline points="{line(PLAIN)}" fill="none" stroke="#7f948a" stroke-width="2.5" stroke-dasharray="7 6"/><polyline points="{line(r["curve"])}" fill="none" stroke="#157a4b" stroke-width="3.5"/>')
    for b in r["bands"]:
        if b["to"] != math.inf and b["matches"] >= 30:
            out.append(f'<circle cx="{x((b["from"] + b["to"]) / 2):.1f}" cy="{y(b["real"]):.1f}" r="6.5" fill="#f2600c"/>')
    return "".join(out) + "</svg>"


def seesaw():
    return """<svg viewBox="0 0 640 215" role="img" aria-label="A seesaw that tips toward the favourite">
<path d="M320 118l34 82h-68z" fill="#157a4b"/><path d="M60 201h520" stroke="#c3dccb" stroke-width="3"/>
<g id="beam" class="beam" style="transform-origin:320px 114px"><rect x="90" y="108" width="460" height="12" rx="6" fill="#10291f"/>
<circle cx="138" cy="70" r="38" fill="#f2600c"/><circle cx="502" cy="82" r="26" fill="#8fb8a0"/>
<text id="fav" x="138" y="78" text-anchor="middle" font-size="24" font-weight="700" fill="#10291f"></text><text id="dog" x="502" y="89" text-anchor="middle" font-size="20" font-weight="700" fill="#10291f"></text></g>
</svg>"""


def build(r, source):
    share = f"{r['one_sided']:.0%}"
    q = r["queue"]
    data = [{"name": name(d["width"]), "one": f"{d['one_sided']:.0%}", "wait": clock(d["wait"]), "left": f"{d['left']:.0%}", "fav": f"{d['favourite'] * 100:.0f}",
             "dog": f"{100 - round(d['favourite'] * 100)}", "tilt": -round((d["favourite"] - 0.5) * 60, 1)} for d in q]
    start = max(0, len(data) - 3)
    sim = ""
    if q:
        rows = "".join(f"<tr><td>{"any" if d["width"] == math.inf else format(d["width"], "g")}</td><td>{d['one_sided']:.0%}</td><td>{d['favourite']:.0%}</td><td>{clock(d['wait'])}</td><td>{d['left']:.0%}</td></tr>" for d in q)
        grows = f" The allowed gap grows by {r['grow']:g} points for each second of waiting." if r["grow"] else ""
        sim = f"""<h2>Widen the search and see what tips</h2>
<div class="card"><div class="pick"><label for="gap">Allowed rating gap</label><input id="gap" type="range" min="0" max="{len(data) - 1}" value="{start}"><output id="at" for="gap"></output></div>
{seesaw()}
<p class="key">Out of 100 points, the favourite (orange) and the other side take this many on average.</p>
<dl class="facts"><div><dt>One-sided matches</dt><dd class="hot" id="one"></dd></div><div><dt>Average wait</dt><dd id="wait"></dd></div><div><dt>Left with no match</dt><dd id="left"></dd></div></dl></div>
<p><b>The waits are simulated.</b> The log has no waiting times. Players arrive about when they did in the log, get the closest opponent within the gap, and leave if they wait {clock(r["patience"])} minutes.{grows}</p>
<div class="card"><table><tr><th>Allowed gap</th><th>One-sided</th><th>Favourite takes</th><th>Average wait</th><th>Left</th></tr>{rows}</table></div>"""
    script = f"<script>{JS % json.dumps(data)}</script>" if q else ""
    return f"""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>fairmatch</title><style>{CSS}</style><main>
<p class="tag">fairmatch</p>
<h1>A gap of {r["limit"]:.0f} rating points makes a match one-sided. The usual formula says {r["limit_elo"]:.0f}.</h1>
<p>One-sided means the favourite is expected to take {share} of the points or more. This comes from {r["matches"]:,} real matches. With this many, the gap could be from {r["limit_low"]:.0f} to {r["limit_high"]:.0f}. In the log, {r["now"]:.0%} of matches were one-sided.</p>
{sim}
<h2>Where the {r["limit"]:.0f} comes from</h2>
<div class="card">{chart(r)}<p class="key"><span><i class="d"></i>real results</span><span><i></i>fitted</span><span><i class="e"></i>standard Elo formula</span></p></div>
<p>Dots show the points the higher-rated side really took in the last {r["held_back"]:,} matches. A fit on the earlier matches was off by {r["miss"] * 100:.1f} points on average. Elo was off by {r["miss_elo"] * 100:.1f}.</p>
<footer>{escape(source)} A draw counts as half a point.</footer>
</main>{script}</html>
"""
