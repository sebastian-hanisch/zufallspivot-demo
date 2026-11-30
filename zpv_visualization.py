"""Plotly-Abbildungen. Alle Achsen sind gesperrt (fixedrange), damit Touch-Geräte beim Scrollen nicht am Diagramm hängen bleiben."""

import math

import plotly.graph_objects as go

import zpv_constants as C
import zpv_pivot as P
from zpv_format import num, share_text


def lock_axes(fig):
    fig.update_xaxes(fixedrange=True)
    fig.update_yaxes(fixedrange=True)
    return fig


def _base(fig, height=340, top=10):
    fig.update_layout(height=height, margin=dict(l=10, r=10, t=top, b=10), plot_bgcolor="rgba(0,0,0,0)",
                      legend=dict(orientation="h", x=0, y=-0.28, xanchor="left"))
    return lock_axes(fig)


def _circle(n: int) -> list[tuple[float, float]]:
    """Knoten im Kreis; Knoten 0 oben, im Uhrzeigersinn. Die störenden Paare (2i, 2i+1) sind so Nachbarn."""
    return [(math.sin(2 * math.pi * (i + 0.5) / n), math.cos(2 * math.pi * (i + 0.5) / n)) for i in range(n)]


def build_network(minus_pairs: list, n: int, steps: tuple, shown: int):
    """Nur die „−“-Paare sind gezeichnet; die Farbe zeigt die Gruppen der ersten `shown` Schritte, der Ring deren Pivots."""
    pos = _circle(n)
    group_of = {}
    for index, (_, group, _) in enumerate(steps[:shown]):
        for v in P.bits(group):
            group_of[v] = index
    pivots = {u for u, _, _ in steps[:shown]}
    fig = go.Figure()
    xs, ys = [], []
    for u, v in minus_pairs:
        xs += [pos[u][0], pos[v][0], None]
        ys += [pos[u][1], pos[v][1], None]
    fig.add_trace(go.Scatter(x=xs, y=ys, mode="lines", line=dict(color=C.COLOR_BAD, width=3), hoverinfo="skip", name="„passt nicht“"))
    colors = [C.GROUP_COLORS[group_of[v] % len(C.GROUP_COLORS)] if v in group_of else "#BBBBBB" for v in range(n)]
    hover = [f"Person {v + 1}" + (f", Gruppe {group_of[v] + 1}" if v in group_of else ", noch offen") + (", Pivot" if v in pivots else "")
             for v in range(n)]
    fig.add_trace(go.Scatter(x=[p[0] for p in pos], y=[p[1] for p in pos], mode="markers", hovertext=hover, hoverinfo="text",
                             marker=dict(size=[20 if v in pivots else 15 for v in range(n)], color=colors,
                                         line=dict(color="#111111", width=[4 if v in pivots else 0 for v in range(n)])), showlegend=False))
    for v, (x, y) in enumerate(pos):
        fig.add_annotation(x=x * 1.15, y=y * 1.15, text=str(v + 1), showarrow=False, font=dict(size=11))
    fig.update_xaxes(visible=False, autorange=True)
    fig.update_yaxes(visible=False, scaleanchor="x", scaleratio=1, autorange=True)
    # unsichtbare Eckpunkte sorgen für Rand, ohne einen festen Bereich vorzugeben
    fig.add_trace(go.Scatter(x=[-1.25, 1.25], y=[-1.25, 1.25], mode="markers", marker=dict(opacity=0), hoverinfo="skip", showlegend=False))
    return _base(fig, 340)


def build_distribution(dist: dict, opt: int, mean: float, extra: tuple | None = None, median: int | None = None, height: int = 320):
    """Exakte Verteilung der Kosten eines Laufs als Balken; senkrechte Linien für Optimum, Mittel und eine weitere Größe.

    `extra` = (Name, Wert, Farbe)."""
    values = sorted(dist)
    lo = min([opt] + values)
    hi = max([mean] + values)
    pad = max(1.0, 0.04 * (hi - lo))
    width = max(0.8, 0.012 * (hi - lo))
    fig = go.Figure(go.Bar(x=values, y=[100 * dist[v] for v in values], width=width, marker_color=C.COLOR_MAIN, name="Anteil der Läufe",
                           hovertemplate="%{x} Widersprüche: %{y:.2f} %<extra></extra>"))
    top = max(100 * p for p in dist.values()) * 1.08
    lines = [(f"Optimum {opt}", opt, "#111111", "dot"), (f"Mittel {num(mean, 1, True)}", mean, C.COLOR_E, "solid")]
    if median is not None:
        lines.append((f"Median-Lauf {median}", median, C.COLOR_MEDIAN, "dashdot"))
    if extra is not None:
        lines.append((f"{extra[0]} {num(extra[1], 1, True)}", extra[1], extra[2], "dash"))
    for name, x, color, dash in lines:
        fig.add_trace(go.Scatter(x=[x, x], y=[0, top], mode="lines", line=dict(color=color, width=2.5, dash=dash), name=name,
                                 hoverinfo="name"))
    fig.update_xaxes(title_text="Kosten eines Laufs (Widersprüche)", range=[lo - pad, hi + pad])
    fig.update_yaxes(title_text="Anteil der Läufe (%)", range=[0, top])
    return _base(fig, height)


def build_best_curve(curve: list, k: int):
    """Bester von k unabhängigen Läufen (im Mittel) als Vielfaches des Optimums, k auf logarithmischer Achse."""
    ks = list(range(1, len(curve) + 1))
    fig = go.Figure(go.Scatter(x=ks, y=curve, mode="lines", line=dict(color=C.COLOR_LINE, width=3), name="bester von k, im Mittel",
                               hovertemplate="k = %{x}: %{y:.3f}-fach<extra></extra>"))
    fig.add_trace(go.Scatter(x=[k], y=[curve[k - 1]], mode="markers", marker=dict(size=13, color=C.COLOR_E), name=f"Ihr k = {k}",
                             hovertemplate="k = %{x}: %{y:.3f}-fach<extra></extra>"))
    fig.update_xaxes(title_text="Zahl der Läufe k", type="log", tickvals=list(C.K_OPTIONS), range=[-0.05, 2.05])
    fig.update_yaxes(title_text="Vielfaches des Optimums", range=[0.9, max(curve[0], 1.2) * 1.1])
    return _base(fig, 300)


def build_rules(rows: dict, opt: int):
    """Mittlere Kosten je Zeile als waagrechte Balken; der Strich zeigt billigsten und teuersten Weg über die Gleichstände."""
    keys = list(C.TABLE_ROWS)
    labels = [C.ROW_LABELS[k] for k in keys]
    values = [rows[k][0] for k in keys]
    colors = [C.COLOR_GREY if k in ("one", "singles") else C.COLOR_E if k == "ls" else C.COLOR_LINE if k in ("random", "best100")
              else C.COLOR_MAIN for k in keys]
    plus = [rows[k][2] - rows[k][0] if k in C.RULE_KEYS else 0 for k in keys]
    minus = [rows[k][0] - rows[k][1] if k in C.RULE_KEYS else 0 for k in keys]
    fig = go.Figure(go.Bar(x=values, y=labels, orientation="h", marker_color=colors,
                           error_x=dict(type="data", symmetric=False, array=plus, arrayminus=minus, color="#111111", thickness=1.5),
                           text=[num(v, 1, True) for v in values], textposition="inside", insidetextanchor="start",
                           hovertemplate="%{y}: %{x:.2f}<extra></extra>", showlegend=False))
    fig.add_vline(x=opt, line=dict(color="#111111", width=2, dash="dot"))
    fig.add_annotation(x=opt, y=1.0, yref="paper", text=f"Optimum {opt}", showarrow=False, yshift=10, bgcolor="rgba(255,255,255,0.88)",
                       font=dict(color="#111111"))
    fig.update_yaxes(autorange="reversed", automargin=True)
    fig.update_xaxes(title_text="Widersprüche (Strich: Spanne über die Gleichstände)",
                     range=[0, 1.06 * max(max(values), max(rows[k][2] for k in C.RULE_KEYS), opt)])
    return _base(fig, 400, top=24)


def build_cloud(summary: dict, selected: int):
    """Je eingefrorener Instanz ein Punkt: Erwartungswert gegen besten von 100, beides als Vielfaches des Optimums."""
    points = summary["points"]
    fig = go.Figure()
    for flag, name, color, symbol in ((True, "mit Glückspivot", C.COLOR_MAIN, "diamond"), (False, "ohne Glückspivot", C.COLOR_LINE, "circle")):
        idx = [i for i, p in enumerate(points) if p[2] == flag]
        fig.add_trace(go.Scatter(x=[round(points[i][0], 4) for i in idx], y=[round(points[i][1], 4) for i in idx], mode="markers", name=name,
                                 marker=dict(color=color, size=7, symbol=symbol, opacity=0.65),
                                 text=[f"Zufalls-Seed {i}" for i in idx], hovertemplate="%{text}: E %{x:.2f}, bester von 100 %{y:.2f}<extra></extra>"))
    x, y, _ = points[selected]
    fig.add_trace(go.Scatter(x=[x], y=[y], mode="markers", name=f"Zufalls-Seed {selected}",
                             marker=dict(size=17, color="rgba(0,0,0,0)", line=dict(color=C.COLOR_E, width=3.5)),
                             hovertemplate="gewählt: E %{x:.2f}, bester von 100 %{y:.2f}<extra></extra>"))
    top = max(2.85, max(p[1] for p in points) + 0.15)
    fig.add_hline(y=1.0, line=dict(color="#111111", width=1.5, dash="dot"))
    fig.update_xaxes(title_text="Erwartungswert eines Laufs (mal Optimum)", range=[min(0.95, min(p[0] for p in points) - 0.05),
                                                                                  max(2.85, max(p[0] for p in points) + 0.1)])
    fig.update_yaxes(title_text="bester von 100, im Mittel (mal Optimum)", range=[0.9, top])
    return _base(fig, 360)


__all__ = ["build_network", "build_distribution", "build_best_curve", "build_rules", "build_cloud", "lock_axes", "share_text"]
