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
        f'<circle cx="100" cy="100" r="{radius}" fill="none" stroke="rgba(255,255,255,0.06)" stroke-width="{width}"/>'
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
"""

EXTRA_SCRIPT = """
<script>
(function () {
  var reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
  var scene = document.getElementById('scene');
  var stack = scene && scene.querySelector('.stack');
  if (scene && stack && !reduce) {
    scene.addEventListener('pointermove', function (e) {
      var r = scene.getBoundingClientRect();
      var x = (e.clientX - r.left) / r.width - 0.5;
      var y = (e.clientY - r.top) / r.height - 0.5;
      stack.style.setProperty('--rz', (-28 + x * 26) + 'deg');
      stack.style.setProperty('--rx', (64 - y * 14) + 'deg');
    });
    scene.addEventListener('pointerleave', function () {
      stack.style.removeProperty('--rz'); stack.style.removeProperty('--rx');
    });
  }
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
