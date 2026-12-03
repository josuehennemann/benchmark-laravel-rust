"""Gera os gráficos do README (images/*.svg) a partir de results/summary.json.

Uso: python3 scripts/charts.py results/summary.json images
Os desenhos são os mesmos do artigo; cada SVG ganha fundo, título e legenda próprios.
"""
import json, sys, html, pathlib

data = {(r["app"], r["profile"]): r for r in json.load(open(sys.argv[1]))}
data = {(r["app"], r["profile"]): r for r in json.load(open(sys.argv[1]))}
APPS = [("rust", "Laravel Rust", "#e76624"), ("octane", "Laravel PHP · Octane", "#338ced"), ("fpm", "Laravel PHP · FPM", "#00a888")]
INK2, INK3, GRID = "#B0B5C4", "#8E94A6", "#232632"
FONT = 'font-family="Inter, -apple-system, Segoe UI, Helvetica, Arial, sans-serif"'


def fmt(v, dec=1):
    s = f"{v:,.{dec}f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return s


def hbar(title_id, title, rows, unit, maxv, dec=1, note=None):
    """rows: [(label, value, color, tooltip)]"""
    W, left, right, bh, gap, top = 640, 170, 70, 22, 14, 8
    H = top + len(rows) * (bh + gap) + 26
    plot = W - left - right
    out = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-labelledby="{title_id}" class="ht-chart-svg" {FONT}>',
           f'<title id="{title_id}">{html.escape(title)}</title>']
    for i in range(5):
        x = left + plot * i / 4
        out.append(f'<line x1="{x:.1f}" y1="{top - 4}" x2="{x:.1f}" y2="{H - 22}" stroke="{GRID}" stroke-width="1"/>')
        out.append(f'<text x="{x:.1f}" y="{H - 6}" fill="{INK3}" font-size="11" text-anchor="middle">{fmt(maxv * i / 4, 0)}</text>')
    for i, (label, v, color, tip) in enumerate(rows):
        y = top + i * (bh + gap)
        w = max(plot * v / maxv, 3)
        out.append(f'<g class="ht-mark"><title>{html.escape(tip)}</title>'
                   f'<rect x="{left}" y="{y}" width="{plot}" height="{bh}" fill="transparent"/>'
                   f'<path d="M{left},{y} h{w - 4:.1f} q4,0 4,4 v{bh - 8} q0,4 -4,4 h-{w - 4:.1f} z" fill="{color}"/></g>')
        out.append(f'<text x="{left - 10}" y="{y + bh / 2 + 4}" fill="{INK2}" font-size="13" text-anchor="end">{html.escape(label)}</text>')
        out.append(f'<text x="{left + w + 8:.1f}" y="{y + bh / 2 + 4}" fill="#F5F6FA" font-size="13" font-weight="600">{fmt(v, dec)} {unit}</text>')
    out.append("</svg>")
    return "\n".join(out)


def ramp_lines():
    W, H, left, right, top, bottom = 640, 380, 56, 16, 12, 40
    plot_w, plot_h = W - left - right, H - top - bottom
    maxy = 2000
    xs = list(range(10))  # minutos completos
    X = lambda m: left + plot_w * (m + 0.5) / 10
    Y = lambda v: top + plot_h * (1 - v / maxy)
    out = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-labelledby="c-rampa" class="ht-chart-svg" {FONT}>',
           '<title id="c-rampa">Requisições bem-sucedidas por segundo em cada minuto da rampa de 1 a 2.000 RPS</title>']
    for v in range(0, maxy + 1, 500):
        out.append(f'<line x1="{left}" y1="{Y(v):.1f}" x2="{W - right}" y2="{Y(v):.1f}" stroke="{GRID}"/>')
        out.append(f'<text x="{left - 8}" y="{Y(v) + 4:.1f}" fill="{INK3}" font-size="11" text-anchor="end">{fmt(v, 0)}</text>')
    for m in xs:
        out.append(f'<text x="{X(m):.1f}" y="{H - 20}" fill="{INK3}" font-size="11" text-anchor="middle">{m + 1}</text>')
    out.append(f'<text x="{left + plot_w / 2}" y="{H - 4}" fill="{INK3}" font-size="11" text-anchor="middle">minuto da rampa</text>')
    # carga oferecida (média do minuto): 1 + 2000 * (m+0.5)/10
    offered = [(m, 1 + 1999 * (m + 0.5) / 10) for m in xs]
    pts = " ".join(f"{X(m):.1f},{Y(v):.1f}" for m, v in offered)
    out.append(f'<polyline points="{pts}" fill="none" stroke="{INK3}" stroke-width="1.5" stroke-dasharray="4 4"/>')
    out.append(f'<line x1="{left + 10}" y1="{Y(1900):.1f}" x2="{left + 34}" y2="{Y(1900):.1f}" stroke="{INK3}" stroke-width="1.5" stroke-dasharray="4 4"/>')
    out.append(f'<text x="{left + 40}" y="{Y(1900) + 4:.1f}" fill="{INK3}" font-size="11">carga oferecida pelo k6</text>')
    for app, label, color in APPS:
        r = data[(app, "ramp")]
        series = [(p["min"], p["ok_rps"]) for p in r["per_minute"] if p["min"] < 10]
        pts = " ".join(f"{X(m):.1f},{Y(v):.1f}" for m, v in series)
        out.append(f'<polyline points="{pts}" fill="none" stroke="{color}" stroke-width="2" stroke-linejoin="round"/>')
        for m, v in series:
            p = r["per_minute"][m]
            tip = f"{label} · minuto {m + 1}: {fmt(v)} req/s com sucesso, CPU média {fmt(p['cpu_avg'])}%, {p['fail']} falhas"
            out.append(f'<circle cx="{X(m):.1f}" cy="{Y(v):.1f}" r="4" fill="{color}" stroke="#0E1016" stroke-width="2"><title>{html.escape(tip)}</title></circle>')
        pos = {"rust": (X(9) - 10, Y(1870) - 4, "end"), "octane": (X(6), Y(150) - 10, "middle"), "fpm": (X(6), Y(0) - 6, "middle")}[app]
        out.append(f'<text x="{pos[0]:.1f}" y="{pos[1]:.1f}" fill="{INK2}" font-size="12" text-anchor="{pos[2]}">{html.escape(label)}</text>')
    out.append("</svg>")
    return "\n".join(out)


def legend():
    items = "".join(f'<li><span style="background:{c}"></span>{html.escape(l)}</li>' for _, l, c in APPS)
    return f'<ul class="ht-legend">{items}</ul>'



BG = "#0E1016"


def card(name, title, subtitle, inner, inner_w, inner_h, note):
    """Envolve um gráfico com fundo, título, legenda e nota, num SVG independente."""
    pad, W = 24, inner_w + 48
    legend_y = 70
    chart_y = legend_y + 22
    H = chart_y + inner_h + 46
    inner = inner.replace("<svg ", f'<svg x="{pad}" y="{chart_y}" width="{inner_w}" height="{inner_h}" ', 1)
    leg, x = [], pad
    for _, label, color in APPS:
        leg.append(f'<rect x="{x}" y="{legend_y - 10}" width="12" height="12" rx="3" fill="{color}"/>'
                   f'<text x="{x + 18}" y="{legend_y}" fill="{INK2}" font-size="13">{html.escape(label)}</text>')
        x += 18 + 8 * len(label) + 28
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" {FONT}>'
           f'<rect width="{W}" height="{H}" rx="10" fill="{BG}"/>'
           f'<text x="{pad}" y="34" fill="#F5F6FA" font-size="17" font-weight="600">{html.escape(title)}</text>'
           f'<text x="{pad}" y="54" fill="{INK3}" font-size="12">{html.escape(subtitle)}</text>'
           + "".join(leg) + inner +
           f'<text x="{pad}" y="{H - 16}" fill="{INK3}" font-size="11">{html.escape(note)}</text></svg>\n')
    (out_dir / name).write_text(svg)


def size(svg):
    vb = svg.split('viewBox="0 0 ', 1)[1].split('"', 1)[0].split()
    return int(float(vb[0])), int(float(vb[1]))


out_dir = pathlib.Path(sys.argv[2])
out_dir.mkdir(parents=True, exist_ok=True)
NOTE = "1 vCPU e 4 GiB por container · Docker local, Apple M5 · k6, script do benchmark oficial do Laravel"
s = {a: data[(a, "steady")] for a, _, _ in APPS}
charts = {
    "cpu-50rps.svg": ("CPU a 50 req/s", "CPU média do container em 5 minutos, em % de 1 vCPU (menor é melhor)",
        hbar("c-cpu", "CPU média a 50 requisições por segundo, em % de 1 vCPU",
             [(l, s[a]["cpu_avg"], c, f"{l}: CPU média {fmt(s[a]['cpu_avg'])}%, mediana {fmt(s[a]['cpu_median'])}%, p95 {fmt(s[a]['cpu_p95'])}%") for a, l, c in APPS], "%", 40)),
    "memoria-50rps.svg": ("Memória a 50 req/s", "Maior consumo de memória do container em 5 minutos, em MiB (menor é melhor)",
        hbar("c-mem", "Memória máxima a 50 requisições por segundo, em MiB",
             [(l, s[a]["mem_max_mib"], c, f"{l}: memória máxima {fmt(s[a]['mem_max_mib'])} MiB, em repouso {fmt(s[a]['idle']['mem_mib'])} MiB") for a, l, c in APPS], "MiB", 160)),
    "vazao-maxima.svg": ("Vazão máxima sem erro", "Maior vazão sustentada por 10 s sem nenhuma falha HTTP (Rust: rampa até 8.000 req/s)",
        hbar("c-teto", "Maior vazão sustentada por 10 segundos sem nenhuma falha HTTP, em requisições por segundo",
             [(l, v, c, f"{l}: {fmt(v)} req/s na melhor janela de 10 s sem falhas") for (a, l, c), v in
              zip(APPS, [data[("rust", "max")]["best_window_rps"], data[("octane", "ramp")]["best_window_rps"], data[("fpm", "ramp")]["best_window_rps"]])],
             "req/s", 3000, dec=0)),
    "rampa-2000rps.svg": ("Rampa de 1 a 2.000 req/s em 10 minutos", "Requisições bem-sucedidas por segundo, média de cada minuto",
        ramp_lines()),
}
for name, (title, subtitle, svg) in charts.items():
    w, h = size(svg)
    card(name, title, subtitle, svg, w, h, NOTE)
    print(out_dir / name)
