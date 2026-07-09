"""OKF portability — export a bundle/product as a self-contained package and
import an OKF bundle back. 'If you can cat a file you can read OKF; if you can
unzip a folder you can ship it.'
"""
from __future__ import annotations

import io
import json
import zipfile

from .okf import (
    OKFConcept,
    build_graph,
    generate_root_index,
    is_reserved,
    parse_text,
    to_markdown,
)

_VIZ_TEMPLATE = """<!doctype html>
<html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>__TITLE__ · OKF graph</title>
<style>
 body{margin:0;font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif;background:#f6f7fb;color:#14171c}
 header{padding:12px 20px;border-bottom:1px solid rgba(20,23,28,.08);background:#fff}
 h1{font-size:15px;margin:0} .sub{color:#697079;font-size:12px;margin-top:2px}
 canvas{display:block}
 .legend{position:fixed;right:12px;top:70px;background:#fff;border:1px solid rgba(20,23,28,.1);border-radius:10px;padding:10px 12px;font-size:11px;box-shadow:0 6px 20px -12px rgba(20,23,28,.3)}
 .legend div{display:flex;gap:7px;align-items:center;margin:3px 0}
 .dot{width:10px;height:10px;border-radius:50%;display:inline-block}
 #tip{position:fixed;pointer-events:none;background:#14171c;color:#fff;padding:6px 9px;border-radius:7px;font-size:11px;display:none;max-width:280px;line-height:1.4;z-index:9}
</style></head><body>
<header><h1>__TITLE__</h1><div class="sub">Self-contained OKF knowledge graph · __N__ concepts · __E__ links · generated __GEN__</div></header>
<canvas id="c"></canvas><div class="legend" id="legend"></div><div id="tip"></div>
<script>
const G=__DATA__;
const COLORS={"Source Table":"#1d84d6","Source View":"#3ba7f0","Metric":"#2f6dff","Entity":"#1aa251","Glossary Term":"#7c5cdb","Business Rule":"#c77b08","Anti-Pattern":"#e23b3b","Document":"#0f766e","Playbook":"#9b7bf0","Decision Record":"#14171c","Stub":"#bdc2c9","Concept":"#697079"};
const canvas=document.getElementById("c"),ctx=canvas.getContext("2d"),tip=document.getElementById("tip");
let W,H;function resize(){W=canvas.width=window.innerWidth;H=canvas.height=window.innerHeight-52;}
resize();window.addEventListener("resize",()=>{resize();draw();});
const R=Math.min(W,H)*0.33,N=G.nodes.length;
const nodes=G.nodes.map((n,i)=>Object.assign({},n,{x:W/2+Math.cos(i/N*6.283)*R,y:H/2+Math.sin(i/N*6.283)*R,vx:0,vy:0}));
const idx={};nodes.forEach((n,i)=>idx[n.path]=i);
const edges=G.edges.map(e=>[idx[e.source],idx[e.target]]).filter(e=>e[0]!=null&&e[1]!=null);
for(let it=0;it<320;it++){
 for(let i=0;i<N;i++)for(let j=i+1;j<N;j++){let dx=nodes[i].x-nodes[j].x,dy=nodes[i].y-nodes[j].y,d2=dx*dx+dy*dy+.01,d=Math.sqrt(d2),f=2600/d2,fx=f*dx/d,fy=f*dy/d;nodes[i].vx+=fx;nodes[i].vy+=fy;nodes[j].vx-=fx;nodes[j].vy-=fy;}
 for(const e of edges){let a=e[0],b=e[1],dx=nodes[b].x-nodes[a].x,dy=nodes[b].y-nodes[a].y,d=Math.sqrt(dx*dx+dy*dy)||1,f=.02*(d-96),fx=f*dx/d,fy=f*dy/d;nodes[a].vx+=fx;nodes[a].vy+=fy;nodes[b].vx-=fx;nodes[b].vy-=fy;}
 for(const n of nodes){n.vx+=(W/2-n.x)*.016;n.vy+=(H/2-n.y)*.016;n.vx*=.82;n.vy*=.82;n.x+=n.vx;n.y+=n.vy;}
}
let hover=-1;
function draw(){ctx.clearRect(0,0,W,H);
 for(const e of edges){let a=e[0],b=e[1],on=hover>=0&&(a===hover||b===hover);ctx.strokeStyle=on?"rgba(47,109,255,.55)":"rgba(20,23,28,.1)";ctx.lineWidth=on?1.6:1;ctx.beginPath();ctx.moveTo(nodes[a].x,nodes[a].y);ctx.lineTo(nodes[b].x,nodes[b].y);ctx.stroke();}
 for(let i=0;i<N;i++){let n=nodes[i],c=COLORS[n.type]||"#697079",r=n.is_stub?5:(n.type&&n.type.indexOf("Source")===0?9:8);ctx.beginPath();ctx.arc(n.x,n.y,i===hover?r+3:r,0,6.2832);ctx.fillStyle=n.is_stub?"#fff":c;ctx.fill();ctx.lineWidth=i===hover?2.4:1.6;ctx.strokeStyle=i===hover?"#14171c":"#fff";ctx.stroke();ctx.fillStyle="#383f48";ctx.textAlign="center";ctx.font=(i===hover?"700 ":"500 ")+"10px system-ui";ctx.fillText((n.title||"").slice(0,22),n.x,n.y+r+12);}
}
draw();
canvas.addEventListener("mousemove",ev=>{let mx=ev.clientX,my=ev.clientY-52,best=-1,bd=250;for(let i=0;i<N;i++){let dx=nodes[i].x-mx,dy=nodes[i].y-my,d=dx*dx+dy*dy;if(d<bd){bd=d;best=i;}}if(best!==hover){hover=best;draw();}if(best>=0){let n=nodes[best];tip.style.display="block";tip.style.left=(ev.clientX+14)+"px";tip.style.top=(ev.clientY+14)+"px";tip.innerHTML="<b>"+n.title+"</b><br>"+n.type+(n.description?"<br>"+n.description:"");}else tip.style.display="none";});
document.getElementById("legend").innerHTML=[...new Set(nodes.map(n=>n.type))].map(t=>'<div><span class="dot" style="background:'+(COLORS[t]||"#697079")+'"></span>'+t+"</div>").join("");
</script></body></html>
"""


def generate_viz_html(concepts: list[OKFConcept], name: str, generated: str = "") -> str:
    graph = build_graph(concepts)
    return (
        _VIZ_TEMPLATE.replace("__TITLE__", name)
        .replace("__DATA__", json.dumps(graph))
        .replace("__N__", str(graph["stats"]["concepts"]))
        .replace("__E__", str(graph["stats"]["edges"]))
        .replace("__GEN__", generated or "on export")
    )


def bundle_zip_bytes(concepts: list[OKFConcept], name: str, generated: str = "") -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for c in concepts:
            if not is_reserved(c.path):
                z.writestr(c.path, to_markdown(c))
        z.writestr("index.md", generate_root_index(concepts, name))
        z.writestr("viz.html", generate_viz_html(concepts, name, generated))
    return buf.getvalue()


def import_zip(zip_bytes: bytes) -> list[OKFConcept]:
    """Parse every non-reserved .md in an OKF zip into concepts (lossless)."""
    concepts: list[OKFConcept] = []
    with zipfile.ZipFile(io.BytesIO(zip_bytes)) as z:
        for member in z.namelist():
            if not member.endswith(".md"):
                continue
            base = member.rsplit("/", 1)[-1]
            if base in ("index.md", "log.md"):
                continue
            text = z.read(member).decode("utf-8", errors="ignore")
            concepts.append(parse_text(member.lstrip("/"), text))
    return concepts
