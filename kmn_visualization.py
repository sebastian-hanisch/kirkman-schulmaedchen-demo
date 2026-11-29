"""Plotly-Abbildungen. Alle Achsen sind gesperrt (fixedrange), damit Touch-Geräte beim Scrollen nicht am Diagramm hängen bleiben.
Dieselbe Person steht in jeder Abbildung eines Plans an derselben Stelle und heißt überall gleich."""

from __future__ import annotations

import math

import plotly.graph_objects as go

import kmn_constants as C
import kmn_orbits as O

RADII = (1.0, 0.66, 0.34)


def lock_axes(fig):
    fig.update_xaxes(fixedrange=True)
    fig.update_yaxes(fixedrange=True)
    return fig


def circle_layout(v: int) -> tuple[list[tuple[float, float]], list[str]]:
    """Alle Personen auf einem Kreis, Namen 0 bis v-1."""
    return [(math.sin(2 * math.pi * p / v), math.cos(2 * math.pi * p / v)) for p in range(v)], [str(p) for p in range(v)]


def grid_layout() -> tuple[list[tuple[float, float]], list[str]]:
    """Neun Personen im 3×3-Gitter, Namen 0 bis 8 (Zeile für Zeile)."""
    return [(float(p % 3), float(-(p // 3))) for p in range(9)], [str(p) for p in range(9)]


def rotation_layout(m: int, copies: int, v: int) -> tuple[list[tuple[float, float]], list[str]]:
    """`copies` Kreise zu je m Punkten, ineinander; ein Fixpunkt sitzt in der Mitte. Drehen heißt: jeden Kreis um eine Stelle weiter."""
    positions = []
    for p in range(v):
        if p >= copies * m:
            positions.append((0.0, 0.0))
            continue
        k, x = divmod(p, m)
        angle = 2 * math.pi * x / m + k * math.pi / m / copies
        positions.append((RADII[k] * math.sin(angle), RADII[k] * math.cos(angle)))
    return positions, [O.point_name(p, m, copies) for p in range(v)]


def _rgba(color: str, alpha: float) -> str:
    r, g, b = (int(color[i:i + 2], 16) for i in (1, 3, 5))
    return f"rgba({r},{g},{b},{alpha})"


def round_figure(rnd, positions, names, title: str | None = None, height: int = 420):
    """Eine Runde: jede Gruppe als gefärbtes Dreieck (bzw. Streckenzug) zwischen ihren drei Personen."""
    fig = go.Figure()
    for index, group in enumerate(rnd):
        color = C.COLOR_GROUPS[index % len(C.COLOR_GROUPS)]
        xs = [positions[p][0] for p in group] + [positions[group[0]][0]]
        ys = [positions[p][1] for p in group] + [positions[group[0]][1]]
        label = "Gruppe: " + ", ".join(names[p] for p in group)
        fig.add_trace(go.Scatter(x=xs, y=ys, mode="lines", fill="toself", fillcolor=_rgba(color, 0.35), line=dict(color=color, width=3),
                                 name=label, hoverinfo="name", showlegend=False))
    size = 22 if len(names) <= 27 else 16
    fig.add_trace(go.Scatter(x=[x for x, _ in positions], y=[y for _, y in positions], mode="markers", hovertext=names, hoverinfo="text",
                             marker=dict(size=size, color="#ffffff", line=dict(color=C.COLOR_POINT, width=1)), showlegend=False))
    fig.update_layout(annotations=[dict(x=x, y=y, text=names[p], showarrow=False, font=dict(size=10 if len(names) <= 27 else 8, color="#111111"))
                                   for p, (x, y) in enumerate(positions)],
                      height=height, margin=dict(l=5, r=5, t=30 if title else 5, b=5), plot_bgcolor="rgba(0,0,0,0)",
                      title=dict(text=title, font=dict(size=14), x=0.5, xanchor="center") if title else None)
    fig.update_xaxes(visible=False)
    fig.update_yaxes(visible=False, scaleanchor="x")
    return lock_axes(fig)


def meetings_figure(table, names, title: str | None = None, height: int = 420):
    """Wer wen getroffen hat: 0 (grau), 1 (grün), öfter (rot)."""
    v = len(table)
    colors = ("#eeeeee", "#7fbf7b", "#e34a33")
    scale = []
    for i, color in enumerate(colors):
        scale += [[i / 3, color], [(i + 1) / 3, color]]
    z = [[None if a == b else min(table[a][b], 2) + 0.5 for b in range(v)] for a in range(v)]
    hover = [[f"{names[a]} und {names[b]}: {table[a][b]}-mal" for b in range(v)] for a in range(v)]
    fig = go.Figure(go.Heatmap(z=z, zmin=0, zmax=3, colorscale=scale, showscale=False, x=names, y=names, hovertext=hover, hoverinfo="text",
                               xgap=1, ygap=1))
    fig.update_layout(height=height, margin=dict(l=5, r=5, t=30 if title else 5, b=5), plot_bgcolor="rgba(0,0,0,0)",
                      title=dict(text=title, font=dict(size=14), x=0.5, xanchor="center") if title else None)
    show = v <= 21
    fig.update_xaxes(type="category", showticklabels=show, tickfont=dict(size=9), constrain="domain")
    fig.update_yaxes(type="category", showticklabels=show, tickfont=dict(size=9), autorange="reversed", scaleanchor="x", constrain="domain")
    return lock_axes(fig)


def attempts_figure(attempts):
    """Knoten je Anlauf; der letzte Anlauf ist der, in dem der Plan gefunden wurde (oder das Budget endete)."""
    labels = [str(i + 1) for i in range(len(attempts))]
    fig = go.Figure(go.Bar(x=labels, y=list(attempts), marker_color="#4c78a8", hovertemplate="Anlauf %{x}: %{y} Knoten<extra></extra>"))
    fig.update_layout(height=240, margin=dict(l=10, r=10, t=10, b=10), plot_bgcolor="rgba(0,0,0,0)")
    fig.update_xaxes(title_text="Anlauf", type="category")
    fig.update_yaxes(title_text="Knoten", rangemode="tozero")
    return lock_axes(fig)


def pools_figure(samples, n_pools: int, positives, flagged, title: str | None = None):
    """Pool-Matrix: Zeilen = Pools, Spalten = Proben. Orange: positive Proben; violett: von COMP fälschlich positiv gemeldet; graue Zeilen: negative
    Pools."""
    positive_pools = {p for i in positives for p in samples[i]}
    b = len(samples)
    z, hover = [], []
    for p in range(n_pools):
        row, texts = [], []
        for i, s in enumerate(samples):
            if p in s:
                kind = 3 if i in positives else 4 if i in flagged else 2
            else:
                kind = 1 if p not in positive_pools else 0
            row.append(kind + 0.5)
            texts.append(f"Pool {p}, Probe {i}: " + ("enthalten" if p in s else "nicht enthalten")
                         + ("" if p in positive_pools else ", Pool negativ"))
        z.append(row)
        hover.append(texts)
    colors = ("#ffffff", "#d9d9d9", "#4c78a8", C.COLOR_POSITIVE, C.COLOR_FALSE)
    scale = []
    for i, color in enumerate(colors):
        scale += [[i / 5, color], [(i + 1) / 5, color]]
    fig = go.Figure(go.Heatmap(z=z, zmin=0, zmax=5, colorscale=scale, showscale=False, hovertext=hover, hoverinfo="text", xgap=1, ygap=1,
                               x=[str(i) for i in range(b)], y=[str(p) for p in range(n_pools)]))
    fig.update_layout(height=max(280, min(640, 12 * n_pools + 80)), margin=dict(l=10, r=10, t=30 if title else 10, b=10),
                      plot_bgcolor="rgba(0,0,0,0)", title=dict(text=title, font=dict(size=14), x=0.5, xanchor="center") if title else None)
    fig.update_xaxes(type="category", title_text="Probe", showticklabels=b <= 49)
    fig.update_yaxes(type="category", title_text="Pool", autorange="reversed", showticklabels=n_pools <= 21)
    return lock_axes(fig)
