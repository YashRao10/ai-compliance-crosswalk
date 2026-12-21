"""Presentation-only visuals for the dashboard: a 3D stack of coverage rings
and an isometric control map. Reads the same findings the rest of the page
reads and adds no assessment logic. The CSS and script live here as plain
strings (not format templates), so braces need no escaping."""

import html
import math

STATUS_HEX = {"Met": "#0ca30c", "Partial": "#fab219", "Gap": "#d03b3b"}
STATUS_ORDER = ("Met", "Partial", "Gap")
EU_ART_SHORT = {
    "EU-ART9": "Risk management",
    "EU-ART10": "Data governance",
    "EU-ART11": "Technical documentation",
    "EU-ART12": "Record-keeping",
    "EU-ART13": "Transparency",
    "EU-ART14": "Human oversight",
    "EU-ART15": "Accuracy and security",
}


def _short_label(control: dict) -> str:
    if control["id"] in EU_ART_SHORT:
        return EU_ART_SHORT[control["id"]]
    return control["id"].split("-", 1)[1].title()


def _ring_svg(summary: dict, subject: str) -> str:
    """One donut, drawn as three stroke segments on a single circle."""
    radius, width = 74, 30
    circ = 2 * math.pi * radius
    total = max(summary["total"], 1)
    gap = 3.0
    offset = 0.0
    arcs = []
    for key in STATUS_ORDER:
        count = summary[key]
        if not count:
            continue
        seg = circ * count / total
        draw = max(seg - gap, 1)
        arcs.append(
            f'<circle class="ring-arc" cx="100" cy="100" r="{radius}" fill="none" '
            f'stroke="{STATUS_HEX[key]}" stroke-width="{width}" '
            f'stroke-dasharray="{draw:.2f} {circ - draw:.2f}" stroke-dashoffset="{-offset:.2f}" '
            f'transform="rotate(-90 100 100)"><title>{html.escape(subject)}: {key} {count} of {total}</title></circle>'
        )
        offset += seg
    return (
        '<svg viewBox="0 0 200 200" aria-hidden="true">'
        f'<circle cx="100" cy="100" r="{radius}" fill="none" style="stroke:var(--ring-track)" stroke-width="{width}"/>'
        + "".join(arcs)
        + "</svg>"
    )


def render_hero_scene(summaries: dict, subjects: list) -> str:
    layers = []
    rows = []
    for i, subject in enumerate(subjects):
        s = summaries[subject]
        layers.append(
            f'<div class="ring-layer" data-subject="{html.escape(subject)}" style="--z:{i * 64}px">'
            f'{_ring_svg(s, subject)}</div>'
        )
        chips = "".join(
            f'<span class="chip" style="--c:{STATUS_HEX[k]}"><i></i>{s[k]}<em>{k.lower()}</em></span>'
            for k in STATUS_ORDER
            if s[k]
        )
        rows.append(
            f'<div class="ring-row" data-subject="{html.escape(subject)}">'
            f'<div class="ring-row-name">{html.escape(subject)}</div>'
            f'<div class="ring-row-chips">{chips}</div></div>'
        )
    return (
        '<div class="scene" id="scene">'
        '<div class="orbs" aria-hidden="true"><i style=\"left:8%;top:22%;animation-delay:0s\"></i><i style=\"left:86%;top:14%;animation-delay:1.2s\"></i><i style=\"left:18%;top:70%;animation-delay:2.4s\"></i><i style=\"left:92%;top:58%;animation-delay:0.6s\"></i><i style=\"left:50%;top:6%;animation-delay:3.1s\"></i><i style=\"left:70%;top:82%;animation-delay:1.8s\"></i><i style=\"left:30%;top:40%;animation-delay:4.2s\"></i></div><div class="scene-hint">drag to rotate</div>'
        f'<div class="stack">{"".join(layers)}<div class="stack-shadow"></div></div>'
        f'<div class="ring-legend">{"".join(rows)}</div>'
        "</div>"
    )


def render_control_map(controls: list, lookups: dict, subjects: list) -> str:
    """One 3D slab stack per control, one slab per subject, coloured by verdict."""
    groups = [("eu-ai-act", "EU AI Act, Articles 9 to 15"), ("nist-ai-rmf", "NIST AI RMF, four functions")]
    out = []
    for framework, heading in groups:
        tiles = []
        for control in [c for c in controls if c["framework"] == framework]:
            slabs = []
            for i, subject in enumerate(subjects):
                finding = lookups[subject].get(control["id"])
                if finding is None:
                    continue
                cov = finding["coverage"]
                flag = " (flagged for human review)" if finding.get("needs_human_review") else ""
                slabs.append(
                    f'<a class="slab" href="#{subject}-{control["id"]}" '
                    f'style="--z:{i * 13}px;--c:{STATUS_HEX[cov]}" '
                    f'title="{html.escape(subject)}: {cov}{flag}" '
                    f'aria-label="{html.escape(subject)}, {html.escape(control["id"])}: {cov}{flag}"></a>'
                )
            states = [lookups[s][control["id"]]["coverage"] for s in subjects if control["id"] in lookups[s]]
            tiles.append(
                '<div class="tile">'
                f'<div class="tower">{"".join(slabs)}</div>'
                f'<div class="tile-id">{html.escape(control["id"].split("-", 1)[1])}</div>'
                f'<div class="tile-name">{html.escape(_short_label(control))}</div>'
                f'<div class="tile-dots">{"".join(f"<i style=background:{STATUS_HEX[c]}></i>" for c in states)}</div>'
                "</div>"
            )
        out.append(f'<div class="map-group"><div class="map-heading">{heading}</div><div class="map-grid">{"".join(tiles)}</div></div>')
    key = "".join(
        f'<span class="legend-item"><span class="legend-swatch" style="background:{hex_}"></span>{name}</span>'
        for name, hex_ in STATUS_HEX.items()
    )
    note = ('<p class="map-note">Each tower is one control. The three slabs, bottom to top, are '
            + ", ".join(html.escape(s) for s in subjects)
            + ". Click a slab to jump to its full rationale.</p>")
    return f'<div class="legend">{key}</div>{note}{"".join(out)}'


SUBJECT_HUES = ["#2dd4bf", "#60a5fa", "#f472b6"]
RADAR_VALUE = {"Met": 1.0, "Partial": 0.55, "Gap": 0.15}


def render_radar(controls: list, lookups: dict, subjects: list) -> str:
    cx = cy = 170
    rmax = 112
    n = len(controls)
    def pt(i, frac):
        ang = -math.pi / 2 + 2 * math.pi * i / n
        return cx + rmax * frac * math.cos(ang), cy + rmax * frac * math.sin(ang)
    rings = []
    for frac, name in ((1.0, "Met"), (0.55, "Partial"), (0.15, "Gap")):
        pts = " ".join(f"{pt(i, frac)[0]:.1f},{pt(i, frac)[1]:.1f}" for i in range(n))
        rings.append(f'<polygon class="radar-ring" points="{pts}"><title>{name} level</title></polygon>')
    spokes, labels = [], []
    for i, c in enumerate(controls):
        x, y = pt(i, 1.0)
        spokes.append(f'<line class="radar-spoke" x1="{cx}" y1="{cy}" x2="{x:.1f}" y2="{y:.1f}"/>')
        lx, ly = pt(i, 1.2)
        anchor = "middle" if abs(lx - cx) < 12 else ("start" if lx > cx else "end")
        short = c["id"].split("-", 1)[1]
        labels.append(f'<text class="radar-label" x="{lx:.1f}" y="{ly + 3:.1f}" text-anchor="{anchor}">{html.escape(short)}</text>')
    polys, dots = [], []
    for si, subject in enumerate(subjects):
        hue = SUBJECT_HUES[si % len(SUBJECT_HUES)]
        pts, ds = [], []
        for i, c in enumerate(controls):
            f = lookups[subject].get(c["id"])
            cov = f["coverage"] if f else "Gap"
            x, y = pt(i, RADAR_VALUE[cov])
            pts.append(f"{x:.1f},{y:.1f}")
            ds.append(
                f'<circle class="radar-dot" cx="{x:.1f}" cy="{y:.1f}" r="3.6" style="fill:{STATUS_HEX[cov]}">'
                f'<title>{html.escape(subject)}, {html.escape(c["id"])}: {cov}</title></circle>'
            )
        polys.append(
            f'<g class="radar-series" data-subject="{html.escape(subject)}" style="--h:{hue};--d:{si * 0.18:.2f}s">'
            f'<polygon class="radar-poly" points="{" ".join(pts)}"/>{"".join(ds)}</g>'
        )
    legend = "".join(
        f'<button type="button" class="radar-key" data-subject="{html.escape(sub)}" style="--h:{SUBJECT_HUES[i % 3]}" aria-pressed="true">'
        f'<i></i>{html.escape(sub)}</button>'
        for i, sub in enumerate(subjects)
    )
    svg = (
        f'<svg viewBox="0 0 340 340" class="radar-svg" role="img" aria-label="Coverage radar, one polygon per agent">'
        f'{"".join(rings)}{"".join(spokes)}{"".join(polys)}{"".join(labels)}</svg>'
    )
    scale = ('<div class="radar-scale"><span style="--c:#0ca30c">outer ring: met</span>'
             '<span style="--c:#fab219">middle: partial</span><span style="--c:#d03b3b">inner: gap</span></div>')
    return (
        f'<div class="radar-wrap"><div class="radar-3d">{svg}</div>'
        f'<div class="radar-side"><div class="radar-keys">{legend}</div>{scale}'
        f'<p class="map-note">A bigger shape means more coverage. Click an agent to hide or show its shape. '
        f'Each dot is one verdict, colored by status.</p></div></div>'
    )


def render_remediation_board(entries_status: dict, controls_by_id: dict, order: list) -> str:
    lanes = [("open", "Open", "#d03b3b"), ("in_progress", "In progress", "#fab219"), ("resolved", "Resolved", "#0ca30c")]
    cols = []
    for key, label, hex_ in lanes:
        cards = []
        for (subject, cid), latest in sorted(entries_status.items(), key=lambda kv: (order.index(kv[0][0]) if kv[0][0] in order else 99, kv[0][1])):
            if latest["status"] != key:
                continue
            note = latest["note"]
            note = note if len(note) <= 150 else note[:147].rsplit(" ", 1)[0] + "..."
            title = controls_by_id[cid]["title"].split(" \u2014 ")[-1]
            cards.append(
                f'<div class="lane-card" style="--c:{hex_}"><div class="lane-card-top">'
                f'<span class="lane-id">{html.escape(cid)}</span><span class="lane-date">{html.escape(latest["date"])}</span></div>'
                f'<div class="lane-title">{html.escape(title)}</div>'
                f'<div class="lane-sub">{html.escape(subject)}</div>'
                f'<div class="lane-note">{html.escape(note)}</div></div>'
            )
        body = "".join(cards) or '<div class="lane-empty">Nothing here yet</div>'
        cols.append(
            f'<div class="lane" style="--c:{hex_}"><div class="lane-head"><span class="lane-dot"></span>{label}'
            f'<em>{len(cards)}</em></div>{body}</div>'
        )
    return f'<div class="board">{"".join(cols)}</div>'


EXTRA_CSS = """
  /* ---------- 3D hero ---------- */
  .hero{display:grid;grid-template-columns:minmax(0,1.05fr) minmax(0,1fr);gap:36px;align-items:center;margin-bottom:34px}
  .hero h1{font-size:34px;letter-spacing:-0.01em}
  .points{display:flex;flex-direction:column;gap:12px;margin:6px 0 16px}
  .point{display:flex;gap:12px;align-items:flex-start;background:var(--panel);border:1px solid var(--rule);border-radius:10px;padding:12px 14px;box-shadow:0 8px 22px -14px rgba(0,0,0,.6)}
  .point-ico{flex:0 0 30px;height:30px;border-radius:8px;display:flex;align-items:center;justify-content:center;font-family:var(--mono);font-weight:700;font-size:13px;background:linear-gradient(135deg,var(--accent),#0b7a6d);color:var(--accent-ink)}
  .point strong{display:block;font-size:14px;color:var(--ink)}
  .point span.pt{font-size:12.5px;color:var(--ink-2)}
  details.method{font-size:13px;color:var(--ink-2)}
  details.method summary{cursor:pointer;font-family:var(--mono);font-size:11.5px;color:var(--accent);padding:4px 0}
  details.method .lede{margin:8px 0 0;font-size:13.5px}

  .scene{position:relative;perspective:1100px;min-height:400px;display:flex;flex-direction:column;align-items:center;justify-content:center}
  .stack{position:relative;width:230px;height:230px;margin:46px auto 0;transform-style:preserve-3d;
    transform:rotateX(var(--rx,64deg)) rotateZ(var(--rz,-28deg));transition:transform .25s ease-out}
  .ring-layer{position:absolute;inset:0;transform:translateZ(var(--z));transition:transform .3s ease,filter .3s ease;filter:drop-shadow(0 10px 8px rgba(0,0,0,.35))}
  .ring-layer svg{width:100%;height:100%;display:block}
  .ring-layer.lift{transform:translateZ(calc(var(--z) + 22px));filter:drop-shadow(0 18px 14px rgba(0,0,0,.45)) brightness(1.15)}
  .ring-arc{animation:ring-in .9s ease both}
  @keyframes ring-in{from{opacity:0}to{opacity:1}}
  .stack-shadow{position:absolute;inset:-6%;transform:translateZ(-30px);border-radius:50%;background:radial-gradient(closest-side,rgba(45,212,191,.22),transparent 70%);filter:blur(10px)}
  .ring-legend{display:flex;flex-direction:column;gap:8px;margin-top:10px;width:100%;max-width:360px}
  .ring-row{display:flex;align-items:center;justify-content:space-between;gap:10px;padding:8px 12px;border:1px solid var(--rule);border-radius:8px;background:var(--panel);cursor:default;transition:border-color .2s,transform .2s}
  .ring-row:hover,.ring-row.lift{border-color:var(--accent);transform:translateX(4px)}
  .ring-row-name{font-family:var(--mono);font-size:12px;color:var(--ink)}
  .ring-row-chips{display:flex;gap:8px}
  .chip{display:inline-flex;align-items:center;gap:5px;font-family:var(--mono);font-size:11.5px;color:var(--ink)}
  .chip i{width:9px;height:9px;border-radius:3px;background:var(--c);display:inline-block}
  .chip em{font-style:normal;color:var(--ink-faint);font-size:10px}

  /* ---------- KPI tiles ---------- */
  .stat-tile{box-shadow:0 10px 24px -16px rgba(0,0,0,.7);transition:transform .2s,border-color .2s}
  .stat-tile:hover{transform:translateY(-3px);border-color:var(--accent)}
  .stat-value{font-variant-numeric:tabular-nums}

  /* ---------- isometric control map ---------- */
  .map-group{margin-bottom:22px}
  .map-heading{font-family:var(--mono);font-size:11px;letter-spacing:.07em;text-transform:uppercase;color:var(--ink-faint);margin:0 0 10px}
  .map-note{font-size:12.5px;color:var(--ink-faint);margin:0 0 14px;font-family:var(--mono)}
  .map-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(122px,1fr));gap:12px}
  .tile{background:var(--panel);border:1px solid var(--rule);border-radius:12px;padding:14px 10px 12px;text-align:center;
    perspective:420px;transition:transform .25s,border-color .25s,box-shadow .25s}
  .tile:hover{transform:translateY(-4px);border-color:var(--accent);box-shadow:0 16px 28px -18px rgba(45,212,191,.5)}
  .tower{position:relative;width:54px;height:54px;margin:14px auto 30px;transform-style:preserve-3d;transform:rotateX(60deg) rotateZ(-38deg)}
  .slab{position:absolute;inset:0;display:block;border-radius:6px;transform:translateZ(var(--z));
    background:linear-gradient(135deg,var(--c),color-mix(in srgb,var(--c) 62%,#000));
    box-shadow:0 0 0 1px rgba(255,255,255,.18) inset,0 8px 10px rgba(0,0,0,.35);transition:transform .25s}
  .tile:hover .slab{transform:translateZ(calc(var(--z) * 2.2))}
  .slab:focus-visible{outline:2px solid #fff;outline-offset:2px}
  .tile-id{font-family:var(--mono);font-size:11px;color:var(--accent);letter-spacing:.04em}
  .tile-name{font-size:12px;color:var(--ink);margin-top:2px;min-height:30px;line-height:1.25}
  .tile-dots{display:flex;gap:4px;justify-content:center;margin-top:6px}
  .tile-dots i{width:7px;height:7px;border-radius:50%;display:inline-block}

  /* ---------- reveal on scroll ---------- */
  .js .reveal{opacity:0;transform:translateY(16px);transition:opacity .6s ease,transform .6s ease}
  .js .reveal.in{opacity:1;transform:none}

  @media (max-width:820px){
    .hero{grid-template-columns:1fr}
    .kpi-row{flex-wrap:wrap}
    .stat-tile{flex:1 1 40%}
    .scene{min-height:320px}
  }
  @media (prefers-reduced-motion:reduce){
    .stack,.ring-layer,.slab,.tile,.stat-tile,.ring-row{transition:none}
    .ring-arc{animation:none}
    .js .reveal{opacity:1;transform:none;transition:none}
  }
  @media print{
    .js .reveal{opacity:1;transform:none}
    .stack{transform:none}.ring-layer{position:static;transform:none;width:120px;height:120px;display:inline-block}
    .stack{height:auto;width:auto}.stack-shadow{display:none}
  }

  :root{--ring-track:rgba(255,255,255,.07)}
  :root[data-theme="light"]{--ring-track:rgba(11,11,11,.10)}
  .scene{cursor:grab;touch-action:pan-y}
  .scene.dragging{cursor:grabbing}
  .scene-hint{position:absolute;top:2px;right:6px;font-family:var(--mono);font-size:10.5px;color:var(--ink-faint);letter-spacing:.04em}
  .orbs{position:absolute;inset:0;pointer-events:none;overflow:hidden}
  .orbs i{position:absolute;width:6px;height:6px;border-radius:50%;background:var(--accent);opacity:.55;filter:blur(.5px);
    box-shadow:0 0 12px var(--accent);animation:orb 9s ease-in-out infinite}
  @keyframes orb{0%,100%{transform:translate3d(0,0,0) scale(1);opacity:.25}50%{transform:translate3d(14px,-26px,0) scale(1.6);opacity:.7}}

  /* extruded bars */
  .subject-bar{height:26px;overflow:visible;background:transparent;transform:perspective(700px) rotateX(24deg);transform-origin:50% 100%}
  .bar-seg{box-shadow:0 7px 0 rgba(0,0,0,.38),0 14px 16px -4px rgba(0,0,0,.45);border-radius:5px;margin-right:3px;border-right:none;
    background-image:linear-gradient(180deg,rgba(255,255,255,.28),rgba(255,255,255,0) 55%)}
  .bar-seg:last-child{margin-right:0}

  /* radar */
  .radar-wrap{display:grid;grid-template-columns:minmax(0,1.1fr) minmax(0,1fr);gap:28px;align-items:center}
  .radar-3d{perspective:900px;margin:-70px 0 -50px}
  .radar-svg{width:100%;max-width:470px;display:block;margin:0 auto;transform:rotateX(30deg);transform-origin:50% 55%;
    filter:drop-shadow(0 22px 14px rgba(0,0,0,.35));overflow:visible}
  .radar-ring{fill:none;stroke:var(--rule);stroke-width:1}
  .radar-spoke{stroke:var(--rule);stroke-width:1}
  .radar-label{font-family:var(--mono);font-size:8.5px;fill:var(--ink-2)}
  .radar-series{transition:opacity .25s;transform-origin:170px 170px;animation:radar-in .9s cubic-bezier(.2,.8,.2,1) var(--d) both}
  @keyframes radar-in{from{opacity:0;transform:scale(.15)}to{opacity:1;transform:scale(1)}}
  .radar-poly{fill:var(--h);fill-opacity:.17;stroke:var(--h);stroke-width:2;stroke-linejoin:round}
  .radar-series.off{opacity:0;pointer-events:none}
  .radar-dot{stroke:#fff;stroke-width:1}
  .radar-keys{display:flex;flex-direction:column;gap:8px;margin-bottom:12px}
  .radar-key{display:flex;align-items:center;gap:10px;font-family:var(--mono);font-size:12px;color:var(--ink);background:var(--panel);border:1px solid var(--rule);border-radius:8px;padding:9px 12px;cursor:pointer;text-align:left;transition:border-color .2s,opacity .2s}
  .radar-key i{width:26px;height:6px;border-radius:3px;background:var(--h);display:inline-block}
  .radar-key:hover{border-color:var(--h)}
  .radar-key[aria-pressed="false"]{opacity:.45}
  .radar-scale{display:flex;gap:14px;flex-wrap:wrap;font-family:var(--mono);font-size:10.5px;color:var(--ink-faint);margin-bottom:6px}
  .radar-scale span::before{content:"";display:inline-block;width:8px;height:8px;border-radius:2px;background:var(--c);margin-right:5px}

  /* remediation board */
  .board{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:14px;perspective:1100px;margin-bottom:16px}
  .lane{background:var(--panel);border:1px solid var(--rule);border-top:3px solid var(--c);border-radius:10px;padding:12px;min-height:150px;
    transform:rotateX(6deg);transform-origin:50% 100%;box-shadow:0 18px 24px -18px rgba(0,0,0,.7)}
  .lane-head{display:flex;align-items:center;gap:8px;font-family:var(--mono);font-size:11.5px;letter-spacing:.06em;text-transform:uppercase;color:var(--ink);margin-bottom:10px}
  .lane-head em{margin-left:auto;font-style:normal;background:var(--panel-2);border-radius:10px;padding:1px 9px;color:var(--ink-2)}
  .lane-dot{width:9px;height:9px;border-radius:50%;background:var(--c);box-shadow:0 0 10px var(--c)}
  .lane-card{background:var(--panel-2);border:1px solid var(--rule);border-left:3px solid var(--c);border-radius:8px;padding:10px 11px;margin-bottom:8px;transition:transform .2s,box-shadow .2s}
  .lane-card:hover{transform:translateY(-3px) translateZ(8px);box-shadow:0 12px 18px -10px rgba(0,0,0,.6)}
  .lane-card-top{display:flex;justify-content:space-between;font-family:var(--mono);font-size:10.5px;color:var(--ink-faint)}
  .lane-id{color:var(--c);font-weight:700}
  .lane-title{font-size:13px;color:var(--ink);margin-top:3px}
  .lane-sub{font-family:var(--mono);font-size:10.5px;color:var(--ink-faint);margin-top:1px}
  .lane,.lane-card{min-width:0}
  .lane-note,.lane-title{overflow-wrap:anywhere}
  .lane-note{font-size:12px;color:var(--ink-2);margin-top:6px;line-height:1.45}
  .lane-empty{font-family:var(--mono);font-size:11px;color:var(--ink-faint);padding:18px 6px;text-align:center;border:1px dashed var(--rule);border-radius:8px}
  details.full-log{margin-top:8px}
  details.full-log>summary{cursor:pointer;font-family:var(--mono);font-size:11.5px;color:var(--accent);padding:6px 0}

  :root[data-theme="light"] .point,:root[data-theme="light"] .lane{box-shadow:0 8px 18px -14px rgba(0,0,0,.25)}
  :root[data-theme="light"] .bar-seg{box-shadow:0 7px 0 rgba(0,0,0,.2),0 12px 14px -6px rgba(0,0,0,.25)}
  @media (max-width:820px){.radar-wrap,.board{grid-template-columns:1fr}}
  @media (prefers-reduced-motion:reduce){.orbs i,.radar-series{animation:none}.lane-card{transition:none}}
  @media print{.orbs,.scene-hint{display:none}.subject-bar,.lane{transform:none}.radar-svg{transform:none}}
"""

EXTRA_SCRIPT = """
<script>
(function () {
  var reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
  var scene = document.getElementById('scene');
  var stack = scene && scene.querySelector('.stack');
  if (scene && stack && !reduce) {
    var rz = -28, rx = 64, drag = null;
    var apply = function () { stack.style.setProperty('--rz', rz + 'deg'); stack.style.setProperty('--rx', rx + 'deg'); };
    scene.addEventListener('pointerdown', function (e) {
      if (e.target.closest('.ring-row')) return;
      drag = { x: e.clientX, y: e.clientY, rz: rz, rx: rx };
      scene.classList.add('dragging'); scene.setPointerCapture(e.pointerId);
    });
    scene.addEventListener('pointermove', function (e) {
      if (drag) {
        rz = drag.rz + (e.clientX - drag.x) * 0.5;
        rx = Math.max(35, Math.min(80, drag.rx - (e.clientY - drag.y) * 0.25));
      } else {
        var r = scene.getBoundingClientRect();
        var x = (e.clientX - r.left) / r.width - 0.5, y = (e.clientY - r.top) / r.height - 0.5;
        stack.style.setProperty('--rz', (rz + x * 14) + 'deg');
        stack.style.setProperty('--rx', (rx - y * 8) + 'deg');
        return;
      }
      apply();
    });
    var end = function () { drag = null; scene.classList.remove('dragging'); apply(); };
    scene.addEventListener('pointerup', end);
    scene.addEventListener('pointercancel', end);
    scene.addEventListener('pointerleave', function () { if (!drag) apply(); });
  }
  document.querySelectorAll('.radar-key').forEach(function (btn) {
    btn.addEventListener('click', function () {
      var on = btn.getAttribute('aria-pressed') !== 'true';
      btn.setAttribute('aria-pressed', on ? 'true' : 'false');
      var g = document.querySelector('.radar-series[data-subject="' + btn.dataset.subject + '"]');
      if (g) g.classList.toggle('off', !on);
    });
  });
  document.querySelectorAll('.ring-row').forEach(function (row) {
    var layer = document.querySelector('.ring-layer[data-subject="' + row.dataset.subject + '"]');
    row.addEventListener('mouseenter', function () { if (layer) layer.classList.add('lift'); row.classList.add('lift'); });
    row.addEventListener('mouseleave', function () { if (layer) layer.classList.remove('lift'); row.classList.remove('lift'); });
  });
  document.querySelectorAll('.stat-value').forEach(function (el) {
    var target = parseInt(el.textContent, 10);
    if (isNaN(target) || reduce || target < 2) return;
    var start = performance.now(), dur = 900;
    el.textContent = '0';
    (function tick(now) {
      var t = Math.min((now - start) / dur, 1);
      el.textContent = Math.round(target * (1 - Math.pow(1 - t, 3)));
      if (t < 1) requestAnimationFrame(tick); else el.textContent = target;
    })(start);
  });
  var items = document.querySelectorAll('.reveal');
  if ('IntersectionObserver' in window && !reduce) {
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) { if (en.isIntersecting) { en.target.classList.add('in'); io.unobserve(en.target); } });
    }, { threshold: 0.08 });
    items.forEach(function (el) { io.observe(el); });
  } else {
    items.forEach(function (el) { el.classList.add('in'); });
  }
})();
</script>
"""
