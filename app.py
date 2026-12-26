"""Gleicher Erwartungswert, anderes Verhalten - interaktive Konzept-Demo zum zufälligen Pivot beim Korrelationsclustering
Sebastian Hanisch - Operations Research und Machine Learning

Lauffähig mit: streamlit run app.py
"""

# ruff: noqa: E402  (die Hilfsimporte stehen absichtlich hinter dem ersten Aufruf von modul_frisch)
import modul_frisch

modul_frisch.aktualisieren(__file__)      # vor den Hilfsimporten: nach einem Update neu laden, bevor einzelne Namen importiert werden

import pandas as pd
import streamlit as st

import zpv_constants as C
import zpv_data as D
import zpv_evaluation as E
import zpv_pdf_export as PDF
import zpv_pivot as P
import zpv_rules as R
from zpv_format import num, share_text, thousands
from zpv_layout import dunkles_design, kopf_css
from zpv_presets import (
    bounds,
    init_session_state_defaults,
    load_permalink_settings,
    randomize_seed,
    sidebar_presets,
    sync_query_params,
)
from zpv_scenario import from_minus, pair_family_minus
from zpv_visualization import build_best_curve, build_cloud, build_distribution, build_network, build_rules

modul_frisch.aktualisieren(__file__)      # zweiter Aufruf: Stand der eben erst geladenen Hilfsmodule merken

st.set_page_config(page_title="Gleicher Erwartungswert, anderes Verhalten – Sebastian Hanisch", layout="wide")


@st.cache_data(show_spinner=False, max_entries=64)
def _main(m, k, seed):
    return E.analyse_main(m, k, seed)


@st.cache_data(show_spinner=False, max_entries=128)
def _order(family, seed, m):
    return E.analyse_order(family, seed, m)


@st.cache_data(show_spinner=False, max_entries=128)
def _disturbed(kind, eps, seed):
    return E.analyse_disturbed(kind, eps, seed)


@st.cache_data(show_spinner=False)
def _single(case):
    return E.analyse_single(case)


@st.cache_data(show_spinner=False, max_entries=64)
def _planted(groups, flips, seed):
    return E.analyse_planted(groups, flips, seed)


@st.cache_data(show_spinner=False)
def _cells(n):
    return E.cell_table(n)


@st.cache_data(show_spinner=False)
def _cloud(kind, eps):
    return E.cloud_summary(kind, eps)


@st.cache_data(show_spinner=False)
def _planted_table(groups):
    return E.planted_table(groups)


@st.cache_data(show_spinner=False)
def _degree_counterexamples():
    """Die zwei Familien, auf denen je eine Gradregel weit über dem Dreifachen liegt (n = 20)."""
    n = C.N_PAIR
    one_pair = D.pair_instance(1)
    star = from_minus(n, [(u, v) for u in range(1, n) for v in range(u + 1, n)])
    up = P.distribution(one_pair, R.degree_rule(one_pair, True))[0]
    down = P.distribution(star, R.degree_rule(star, False))[0]
    return (min(up), max(up), 1), (min(down), max(down), n - 2)


def show(verdict):
    kind, text = verdict
    getattr(st, kind)(text)


def fmt_eps(value):
    return f"{num(100 * value, 1, True)} %"


# Fester Kopf: nur der Titel bleibt beim Scrollen oben (Stylesheet in zpv_layout.py).
st.html(kopf_css(dunkles_design()))
with st.container(key="kopf"):
    st.title("🧩 Gleicher Erwartungswert, anderes Verhalten")
st.markdown(
    """
**Zufälliger Pivot beim Korrelationsclustering.** Für jedes Paar von Personen liegt ein Urteil vor, „passt“ oder „passt nicht“; gesucht ist eine Einteilung in beliebig viele Gruppen mit möglichst wenigen **Widersprüchen**. Der **Zufalls-Pivot** verspricht **im Erwartungswert** höchstens das Dreifache des Optimums. Was sagt das über **Ihren** Lauf? Alle Eingaben hier sind ausgedacht.

Zwei Fragen stellt diese Reihe: **Wie kommt man an das heran, was der Zufall zusagt, und wie weit reicht die Zusage? Und was legt die Zusage nicht fest?** In „Aus dem Erwartungswert wird ein Verfahren“ hielt jede Reihenfolge die Zusage. Beim Zufalls-Pivot ist die Reihenfolge der Zufall, zugesagt ist ein Mittelwert; einfache feste Regeln wie die zwei nach Grad haben keine Konstante.

Weiter unten: die Experimente **🔬 2 bis 4**, **🚧 Wo die Annahmen enden** und der Expander **📐 Mathematische Formulierung**.
"""
)

# erklaerseite:einfach:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/zufalls-pivot-erklaert.json, nicht von Hand ändern)
with st.expander("💬 In einfachen Worten"):
    st.markdown(
        """
Personen sollen so in Gruppen eingeteilt werden, dass möglichst wenige Urteile „passt“ und „passt nicht“ verletzt werden. Der **Zufalls-Pivot** wählt zufällig eine Person und nimmt alle noch freien dazu, die zu ihr passen. Bei einem Urteil je Paar sind im **Erwartungswert** höchstens dreimal so viele Widersprüche zugesagt wie nötig.

Für einen **einzelnen Lauf** ist damit keine solche Grenze zugesagt. Auf einer gebauten Eingabe ist das Mittel dasselbe Vielfache des Nötigen, einmal bei meist optimalen und selten sehr teuren Läufen, einmal bei lauter gleich teuren. Mit anderen Mitteln ist diese Eingabe leicht. Alle Eingaben sind ausgedacht.

[Ausführlich und verständlich erklärt, mit Fachteil](https://sebastianhanisch.net/zufalls-pivot-erklaert.html)
        """
    )
# erklaerseite:einfach:end

with st.expander("So funktioniert der Pivot", expanded=True):
    st.markdown(
        """
1. **Eine offene Person gleichverteilt auswählen** (der Pivot).
2. **Gruppe bilden:** der Pivot und alle noch offenen Personen, die zu ihm **passen**. Wie die zueinander stehen, wird nicht angesehen.
3. **Gruppe entfernen** und mit den übrigen wiederholen, bis niemand mehr offen ist.
4. **Widersprüche zählen:** Paare, die passen, aber getrennt sind, und Paare, die nicht passen, aber zusammen sind. Gesucht sind möglichst wenige; das kleinste mögliche heißt **Optimum**.
        """
    )

st.caption("🔗 Die Adresszeile spiegelt die Einstellungen der Seitenleiste – einfach kopieren, um ein Szenario zu teilen.")

load_permalink_settings()
init_session_state_defaults()

with st.sidebar:
    sidebar_presets()  # Schnellstart oben, das aktive Preset ist hervorgehoben
    st.header("⚙️ Einstellungen")
    st.markdown("**Hauptansicht (Experiment 1)**")
    m = st.slider("Störende Paare m'", *bounds("m_slider"), key="m_slider",
                  help="So viele Paare ohne gemeinsame Person passen nicht zusammen; alle anderen Paare passen. 20 Personen.")
    k = st.select_slider("Bester von k Läufen", options=C.K_OPTIONS, key="k_slider",
                         help="Von k unabhängigen Läufen zählt der billigste; gezeigt wird sein Mittelwert.")
    seed = st.number_input("Zufalls-Seed (ein Lauf)", *bounds("seed_input"), key="seed_input", step=1,
                           help="Bestimmt die Pivotfolge des einen gezeigten Laufs. Die Verteilung hängt nicht daran.")
    st.button("🎲 Neuen Lauf ziehen", width="stretch", on_click=randomize_seed)

sync_query_params({"m_slider": int(m), "k_slider": int(k), "seed_input": int(seed)})

# --- Hauptansicht = Experiment 1 ------------------------------------------------------------------------------------------------------------

main = _main(int(m), int(k), int(seed))
st.markdown("## 🎯 Ein Erwartungswert, zehn Verhalten")
st.markdown(
    f"**Gebaute Eingabe:** {C.N_PAIR} Personen, {main.m} Paare ohne gemeinsame Person passen nicht, alle anderen Paare passen. "
    "**Gleich ist der Erwartungswert als Vielfaches des Optimums**, bei allen zehn Werten von m'; in Widersprüchen reicht er von 2,7 bis 27."
)
c1, c2, c3, c4 = st.columns(4)
c1.metric("Optimum (Widersprüche)", f"{main.opt}", help="„Alle in eine Gruppe“ verletzt genau die störenden Paare; weniger geht nicht.")
c2.metric("Ein Lauf im Erwartungswert", f"{num(main.mean / main.opt, 2)}-fach", help=f"{num(main.mean, 2, True)} Widersprüche.")
c3.metric(f"Bester von {main.k}, im Mittel", f"{num(main.best_k / main.opt, 3)}-fach", help=f"{num(main.best_k, 3)} Widersprüche.")
c4.metric("Anteil optimaler Läufe", share_text(main.share_opt))
st.caption(
    f"**Die gebaute Familie ist leicht:** „alle in eine Gruppe“ ist hier optimal ({main.opt} Widersprüche), „alle einzeln“ kostet "
    f"{P.singles_cost(main.inst)}. Teuer wird ein Pivot-Lauf, wenn sein erster Pivot an einem störenden Paar beteiligt ist: Die Gruppe ist "
    f"genau dessen offene „passt“-Nachbarschaft, also bleibt sein Partner draußen. Bis m' = {C.N_PAIR // 2 - 1} vermeidet das eine passende "
    f"Pivotwahl, bei m' = {C.N_PAIR // 2} keine."
)

n_steps = len(main.run.steps)
run_id = (main.m, main.seed)
if st.session_state.get("schritt_lauf") != run_id:
    st.session_state["schritt_lauf"], st.session_state["schritt"] = run_id, n_steps


def set_step(value):
    st.session_state["schritt"] = value


left, right = st.columns([1, 1.35])
with left:
    shown = min(st.session_state["schritt"], n_steps)
    b1, b2, b3 = st.columns(3)
    b1.button("Von vorn", width="stretch", on_click=set_step, args=(0,), disabled=shown == 0)
    b2.button("Nächster Pivot", width="stretch", on_click=set_step, args=(shown + 1,), disabled=shown >= n_steps)
    b3.button("Zu Ende", width="stretch", on_click=set_step, args=(n_steps,), disabled=shown >= n_steps)
    repair = st.toggle("danach nachbessern (Lokalsuche)", key="repair_toggle",
                       help="Einzelne Personen verschieben und Gruppen verschmelzen, solange das Widersprüche spart.")
    if repair and shown >= n_steps:
        improved = [(-1, g, 0) for g in main.run.improved_groups]
        st.plotly_chart(build_network(pair_family_minus(main.m), C.N_PAIR, improved, len(improved)), width="stretch",
                        key=f"net_repaired_{main.m}_{main.seed}")
    else:
        st.plotly_chart(build_network(pair_family_minus(main.m), C.N_PAIR, main.run.steps, shown), width="stretch",
                        key=f"net_{main.m}_{main.seed}_{shown}")
    st.caption("Gezeichnet sind nur die „passt nicht“-Paare; **alle anderen Paare passen.** Farbe = Gruppe, schwarzer Ring = Pivot, grau = offen.")
    open_errors = sum(e for _, _, e in main.run.steps[:shown])
    if shown < n_steps:
        st.markdown(f"Schritt {shown} von {n_steps}: bisher {open_errors} Widersprüche festgelegt.")
    elif repair:
        st.markdown(f"Dieser Lauf: **{main.run.cost} → {main.run.improved_cost}** Widersprüche durch Nachbessern.")
    else:
        st.markdown(f"Fertig nach {n_steps} Pivot{'s' if n_steps != 1 else ''}: **{main.run.cost}** Widersprüche.")
with right:
    st.markdown("**Kosten eines Laufs, exakt (jede mögliche Pivotfolge mit ihrer Wahrscheinlichkeit)**")
    st.plotly_chart(build_distribution(main.dist, main.opt, main.mean, (f"bester von {main.k}", main.best_k, C.COLOR_LINE)),
                    width="stretch", key="dist_chart")
    st.markdown("**Bester von k, im Mittel**")
    st.plotly_chart(build_best_curve(E.best_curve(main.dist, main.opt), main.k), width="stretch", key="curve_chart")

# --- Kernfrage -----------------------------------------------------------------------------------------------------------------------------

st.markdown("## ❓ Kernfrage: Was sagt „im Erwartungswert höchstens das Dreifache“ über Ihren Lauf?")
main_verdict = E.verdict_main(main.m, main.k, main.opt, main.dist, main.share_opt, main.best_k, main.runs_needed)
run_verdict = E.verdict_run(main.seed, main.run.cost, main.opt, main.run.merged_cost, len(main.dist) == 1)
show(main_verdict)
show(run_verdict)
st.markdown(
    f"Zugesagt ist E[Kosten] ≤ 3 · Optimum, gemittelt über die Wahl der Pivots bei fester Eingabe; **je Lauf ist nichts mit 3 zugesagt.** "
    f"Auf dieser Familie ist der Erwartungswert für jedes m' von 1 bis {C.N_PAIR // 2} das (3 − 6/{C.N_PAIR})-Fache = "
    f"**{num(3 - 6 / C.N_PAIR, 2)}-Fache** des Optimums. Dahinter stehen höchstens zwei Werte."
)

st.markdown("---")

# --- Experiment 2: andere Reihenfolge -------------------------------------------------------------------------------------------------------

st.subheader("🔬 Experiment 2: Hilft eine andere Reihenfolge?")
st.markdown(
    "Die Pivot-Regeln bilden die Gruppe wie der Zufalls-Pivot und wählen nur den Pivot anders; zum Vergleich stehen darunter das "
    "Nachbessern, „eine Gruppe“ und „alle einzeln“. Zwei Regeln, **„Feste Regel mit LP-Schranke“** und "
    "**„Bedingte Erwartung“**, kommen ohne Zufall aus und halten das Dreifache in jedem Lauf; die erste ersetzt den "
    "teuren Erwartungswert durch eine LP-Schranke. Die bedingte Erwartung ist das Verfahren der Seite „Aus dem Erwartungswert wird ein Verfahren“ dieser Reihe. Wählen mehrere Personen gleich gut, ist das **Mittel über alle Gleichstände** gezeigt "
    "und der billigste und teuerste Weg als Strich."
)
st.markdown(
    "Ein **schlechtes Dreieck** sind drei Personen mit zweimal „passt“ und einmal „passt nicht“; jede Einteilung verletzt darin mindestens "
    "ein Paar. **LP** steht für lineares Programm: Es verteilt Gewichte (die **LP-Ladung**) auf die Paare, sodass jedes schlechte "
    "Dreieck zusammen mindestens 1 bekommt, und sucht die kleinste Summe. Diese ist höchstens so groß wie das Optimum."
)
e2a, e2b = st.columns([2, 1])
family = e2a.selectbox("Familie", C.FAMILIES, format_func=lambda f: C.FAMILY_LABELS[f], key="e2_family")
e2_seed = e2b.slider("Zufalls-Seed der Instanz", 0, C.CATALOG_SIZE - 1, C.DEFAULT_SEED, key="e2_seed", disabled=family == "pair",
                     help="Bei der Paarfamilie gibt es nur eine Instanz je m' (Regler m' in der Seitenleiste).")
order = _order(family, int(e2_seed) if family != "pair" else 0, int(m))
st.plotly_chart(build_rules(order.rows, order.opt), width="stretch", key="rules_chart")
show(E.verdict_order(order.rows, order.random_range, family))
show(E.verdict_lp_greedy(order.rows, order.lp_range))
show(E.verdict_lp_repeat(order.rows, order.lp_range))
show(E.verdict_repair(order.rows, order.ls, family))
trivial = E.verdict_trivial(order.rows, order.opt)
if trivial:
    show(trivial)
(up_lo, up_hi, up_opt), (down_lo, down_hi, down_opt) = _degree_counterexamples()
st.markdown(
    f"**Keine Konstante für die Gradregeln:** Bei einem einzigen störenden Paar unter {C.N_PAIR} kostet „Grad aufsteigend“ immer {up_lo} bei "
    f"Optimum {up_opt}. Passt eine Person zu allen und die übrigen {C.N_PAIR - 1} paarweise nicht, kostet „Grad absteigend“ immer {down_lo} bei "
    f"Optimum {down_opt}. Mit wachsender Personenzahl wachsen beide Verhältnisse ohne Grenze."
)
st.markdown(
    "Auf der Seite „Aus dem Erwartungswert wird ein Verfahren“ geht es um den größten Schnitt eines Netzes („Max-Cut“); dort ist der "
    "bedingte Erwartungswert eine einfache Summe. Hier ist er eine Rekursion über alle möglichen Reste: bei dieser Größe "
    f"rechenbar (auf dieser Instanz {thousands(order.states)} Restmengen), im ungünstigsten Fall exponentiell viele."
)
st.markdown(
    """
| Zeile | sieht an | Zusage | rechnet |
|---|---|---|---|
| Zufalls-Pivot | nichts, wählt gleichverteilt | im Erwartungswert ≤ 3 · Optimum | je Schritt die Urteile des Pivots |
| Grad aufsteigend / absteigend | wie viele zu einer Person passen (in der ganzen Eingabe) | keine Konstante | einmal alle Grade |
| Gier je Dreieck | neue Widersprüche je zerstörtem schlechtem Dreieck | keine bekannt (nicht gesucht) | je Schritt alle offenen Dreiecke |
| Feste Regel mit LP-Schranke | neue Widersprüche je LP-Ladung dieser Paare | jeder Lauf ≤ 3 · LP ≤ 3 · Optimum | einmal ein LP, dann je Schritt Summen |
| Bedingte Erwartung | neue Widersprüche plus Erwartungswert des Rests | jeder Lauf ≤ Erwartungswert des Zufalls-Pivot | Rekursion über Restmengen |
| Pivot + einmal Nachbessern | verschiebt und verschmilzt, solange es spart | im Erwartungswert ≤ 3 · Optimum (vom Pivot geerbt); darüber hinaus keine behauptet | 20 Läufe mit anschließender Lokalsuche |
"""
)
if family == "pair":
    st.caption("Bei der Paarfamilie ist die LP-Ladung von Hand gesetzt: 1 auf jedem störenden Paar.")
else:
    summary = E.renumbering_summary()
    st.caption(
        "Optimum und LP-Ladung sind eingefroren (die LP-Lösung hängt am Löser). Die Zeile der LP-Regel hängt an der gewählten Lösung: Bei je "
        f"8 Umnummerierungen mit neu gelöstem LP änderte sie sich in {summary['geaendert']} von {summary['instanzen']} Katalog-Instanzen; "
        f"die größte dabei gesehene Spanne war {num(summary['groesste'], 3)} · Optimum. Mehr Umnummerierungen können mehr und größere "
        "Änderungen zeigen."
    )

st.markdown("**Über 30 Instanzen je Spalte (Mittel des Verhältnisses zum Bezug; erste Zahl n = 16, zweite n = 40)**")
cells16, cells40 = _cells(C.N_CATALOG), _cells(C.N_BIG)
st.dataframe(
    pd.DataFrame(
        {C.CELL_LABELS[f]: [f"{num(cells16[f][row], 2)} / {num(cells40[f][row], 2)}" for row in C.TABLE_ROWS] for f in cells16},
        index=pd.Index([C.ROW_LABELS[row] for row in C.TABLE_ROWS], name="Zeile"),
    ),
    width="stretch", height=38 + 35 * len(C.TABLE_ROWS),
)
st.caption(
    "Bezug: bei n = 16 das Optimum; bei n = 40 mit Zufallsurteilen die beste gefundene Einteilung (die wahren Verhältnisse sind dann "
    "mindestens so groß), gepflanzt das Optimum. Gepflanzt: 4 Gruppen mit 8 (n = 16) bzw. 20 (n = 40) falschen Urteilen. "
    "Gemessene Zellen, keine Aussage über andere Eingaben."
)

st.markdown("---")

# --- Experiment 3: Störung ----------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Experiment 3: Wie fest ist die Falle?")
st.markdown(
    "Ausgangspunkt ist die Familie mit zehn störenden Paaren, auf der jeder Lauf das 2,7-Fache kostet. Jetzt kippt jedes betroffene Urteil "
    "unabhängig mit einer kleinen Rate."
)
e3a, e3b, e3c = st.columns([1.4, 1, 1.2])
kind = e3a.selectbox("Was kann kippen?", C.KINDS, format_func=lambda x: C.KIND_LABELS[x], key="e3_kind")
eps = e3b.select_slider("Rate je Paar", options=C.EPS_OPTIONS, value=C.DEFAULT_EPS, format_func=fmt_eps, key="e3_eps")
e3_seed = e3c.slider("Zufalls-Seed der Störung", 0, C.CLOUD_SIZE - 1, E.default_disturbed_seed(), key="e3_seed")
dist3 = _disturbed(kind, eps, int(e3_seed))
d1, d2, d3, d4 = st.columns(4)
d1.metric("Gekippte Urteile", f"{dist3.flips}")
d2.metric("Personen ohne „passt nicht“", f"{dist3.free}", help="Als Pivot vereinen sie alle offenen Personen in einer Gruppe.")
d3.metric("Ein Lauf im Erwartungswert", f"{num(dist3.mean / dist3.opt, 2)}-fach")
d4.metric("Bester von 100, im Mittel", f"{num(dist3.best100 / dist3.opt, 3)}-fach")
show(E.verdict_disturbed(dist3.flips, dist3.opt, dist3.mean, dist3.best100, dist3.share_opt, dist3.free, dist3.one))
cloud = _cloud(kind, eps)
g1, g2 = st.columns(2)
with g1:
    st.markdown("**Diese Instanz: exakte Verteilung**")
    st.plotly_chart(build_distribution(dist3.dist, dist3.opt, dist3.mean, ("bester von 100", dist3.best100, C.COLOR_LINE), height=360),
                    width="stretch", key="dist3_chart")
with g2:
    st.markdown(f"**Alle {cloud['n']} Instanzen dieser Einstellung (Zufalls-Seeds 0 bis {cloud['n'] - 1})**")
    st.plotly_chart(build_cloud(cloud, int(e3_seed)), width="stretch", key="cloud_chart")
st.caption(
    f"Über diese {cloud['n']} Instanzen (Mittel ± Standardfehler, Vielfaches des Optimums): Erwartungswert {num(cloud['mean'], 3)} ± "
    f"{num(cloud['mean_se'], 3)}, bester von 100 {num(cloud['b100'], 3)} ± {num(cloud['b100_se'], 3)}. Mit Glückspivot (eine Person ohne "
    f"„passt nicht“ und „alle in eine Gruppe“ optimal): {cloud['lucky']}"
    + (f", dort bester von 100 im Mittel {num(cloud['b100_lucky'], 3)}" if cloud["lucky"] else "")
    + (f"; ohne (ungekippte mitgezählt): {cloud['n'] - cloud['lucky']}, dort {num(cloud['b100_other'], 3)}"
       if cloud["lucky"] < cloud["n"] else "")
    + f". Kein Urteil gekippt: {cloud['unchanged']}. „Alle in eine Gruppe“ war in {cloud['one_optimal']} von {cloud['n']} Instanzen optimal "
    "(eine Zählung, kein Satz). Gepunktete Linie: das Optimum."
)

st.markdown("**Genau ein gekipptes Urteil:** Bis auf Umbenennen gibt es nur zwei Fälle. In beiden ist „alle in eine Gruppe“ optimal.")
h1, h2 = st.columns(2)
for column, case, title in ((h1, "A", "Fall A: ein „passt nicht“ wird „passt“ (10 der 190 Paare)"),
                            (h2, "B", "Fall B: ein „passt“ wird „passt nicht“ (180 der 190 Paare)")):
    one = _single(case)
    with column:
        st.markdown(f"**{title}**")
        st.plotly_chart(build_distribution(one.dist, one.opt, one.mean, ("bester von 100", one.best100, C.COLOR_LINE), height=280),
                        width="stretch", key=f"single_{case}")
        st.markdown(
            f"Optimum {one.opt}. Erwartungswert {num(one.mean / one.opt, 3)}-fach, bester von 100 im Mittel {num(one.best100 / one.opt, 4)}-fach, "
            f"Anteil optimaler Läufe {share_text(one.share_opt)}."
        )
st.caption("In Fall A gibt es zwei Personen ohne „passt nicht“ (Glückspivots). In Fall B gibt es keine, und kein einziger Pivot-Lauf ist optimal.")

st.markdown("---")

# --- Experiment 4: gepflanzte Gruppen ------------------------------------------------------------------------------------------------------

st.subheader("🔬 Experiment 4: Gepflanzte Gruppen (das Gegenstück ohne gebaute Falle)")
st.markdown(
    f"{C.N_PLANTED} Personen in gleich großen, ausgedachten Gruppen: innerhalb „passt“, dazwischen „passt nicht“. Danach werden genau f "
    "zufällig gewählte Urteile gedreht."
)
e4a, e4b, e4c = st.columns([1, 1.4, 1.2])
groups = e4a.radio("Gruppen", C.GROUP_OPTIONS, index=C.GROUP_OPTIONS.index(C.DEFAULT_GROUPS), horizontal=True, key="e4_groups")
flips = e4b.select_slider("Falsche Urteile f", options=C.FLIP_OPTIONS, value=C.DEFAULT_FLIPS, key="e4_flips")
e4_seed = e4c.slider("Zufalls-Seed der Instanz", 0, C.CATALOG_SIZE - 1, C.DEFAULT_SEED, key="e4_seed")
with st.spinner("Verteilung und Nachbessern werden gerechnet …"):
    pl = _planted(int(groups), int(flips), int(e4_seed))
f1, f2, f3, f4, f5 = st.columns(5)
f1.metric("Optimum", f"{pl.opt}")
f2.metric("Median-Lauf", f"{num(pl.median / pl.opt, 2)}-fach", help=f"{pl.median} Widersprüche: Die Hälfte der Läufe ist höchstens so teuer.")
f3.metric("Erwartungswert", f"{num(pl.mean / pl.opt, 2)}-fach", help=f"{num(pl.mean, 2, True)} Widersprüche.")
f4.metric("Bester von 10, im Mittel", f"{num(pl.best10 / pl.opt, 2)}-fach")
f5.metric("Bester von 100, im Mittel", f"{num(pl.best100 / pl.opt, 2)}-fach")
st.plotly_chart(build_distribution(pl.dist, pl.opt, pl.mean, median=pl.median, height=340), width="stretch", key="dist4_chart")
show(E.verdict_planted(pl.opt, pl.proven, pl.mean, pl.median, pl.share_opt, pl.best100))
show(E.verdict_planted_repair(pl.opt, pl.proven, pl.ls))
st.markdown(
    "**Der Pivot-Start ist dafür hier nicht nötig:** Dieselbe Lokalsuche aus „alle einzeln“, aus „eine Gruppe“ oder aus zufälligen "
    "8 Gruppen traf über alle 420 Instanzen mit je 20 Starts ebenfalls in allen 8 400 Starts das Optimum."
)
st.caption(
    f"Anteil optimaler Läufe {share_text(pl.share_opt)}. Ohne Pivot: „alle in eine Gruppe“ {pl.one}, „alle einzeln“ {pl.singles} "
    f"Widersprüche. {thousands(pl.states)} Restmengen gerechnet. Das Optimum ist eingefroren"
    + (" und zweifach geprüft." if pl.proven else ", aber nicht zweifach geprüft.")
)
st.markdown(f"**Über 30 Instanzen je f bei {groups} Gruppen (Mittel, Vielfaches des Optimums)**")
table = _planted_table(int(groups))
st.dataframe(
    pd.DataFrame({
        "f": [str(r["flips"]) for r in table],
        "Erwartungswert": [num(r["mean"], 2) for r in table],
        "Median-Lauf": [num(r["median"], 2) for r in table],
        "optimale Läufe": [share_text(r["share_opt"]) for r in table],
        "bester von 10": [num(r["best10"], 2) for r in table],
        "bester von 100": [num(r["best100"], 2) for r in table],
        "Median optimal, Mittel ≥ 2": [f"{r['split']} von 30" for r in table],
        "Pivot + Nachbessern optimal": [share_text(r["repair_hits"]) for r in table],
        "eine Gruppe": [num(r["one"], 1) for r in table],
        "alle einzeln": [num(r["singles"], 1) for r in table],
    }),
    width="stretch", hide_index=True, height=38 + 35 * len(table),
)

st.markdown("---")

# --- Grenzen -------------------------------------------------------------------------------------------------------------------------------

st.subheader("🚧 Wo die Annahmen enden")
effort = E.effort_summary()
st.markdown(
    f"""
* **Die Falle ist gebaut.** Auf der ungestörten Familie genügen „alle in eine Gruppe“ oder ein einziges Verschmelzen nach dem Lauf, und eine LP-Schranke belegt das Optimum. Als Verfahren ist auf den gemessenen Zufallsurteilen die Lokalsuche besser: Mit höchstens gleich vielen gelesenen Paar-Urteilen war eine Lokalsuche mit {effort['neustarts_min']} bis {effort['neustarts_max']} Neustarts in {effort['besser_gezogen']} von {effort['instanzen']} Instanzen (n = 40; 30, 50 und 70 % „passt“) billiger als der beste von 100 gezogenen Pivot-Läufen, gleich in {effort['gleich_gezogen']}, teurer in {effort['schlechter_gezogen']}; gegen den Mittelwert des besten von 100 war sie in {effort['besser_mittel']} billiger. Das gilt für diese Zählweise und diese Instanzen.
* **Die 3 lässt sich mit dieser Gruppenbildung nicht unterbieten.** Nach Fischer u. a. (Satz 3) hat kein Verfahren, das einen Pivot wählt und als Gruppe genau die offene „passt“-Nachbarschaft nimmt, für irgendein festes ε > 0 den Faktor 3 − ε, egal in welcher Reihenfolge. Das ist eine Aussage über den schlechtesten Fall. Verfahren, die Gruppen anders bilden, fallen nicht darunter. Ailon, Charikar und Newman runden etwa ein LP und erreichen im Erwartungswert 5/2 (Theorem 6.6 in Ailons Dissertation; hier nicht gezeigt).
* **Andere Urteile, andere Zusage.** Für gewichtete Urteile, bei denen sich die Gewichte für „passt“ und „passt nicht“ je Paar zu 1 ergänzen, hat der Pivot auf den Mehrheitsurteilen nach denselben Autoren im Erwartungswert den Faktor 5 (Theorem 6.2 ebd.). **Fehlende Urteile** sind nicht abgedeckt: Gibt es nur „passt“ zwischen zwei Seiten zu je s Personen und innerhalb der Seiten kein Urteil, verletzt „alle in eine Gruppe“ nichts, der Pivot (der „kein Urteil“ wie „nicht zusammen“ behandelt) aber immer s · (s − 1) Urteile. Das ist kein Faktor.
* **Nicht gezeigt:** der praktische Vorzug des Pivots auf sehr großen Eingaben (Tempo, Einfachheit). Alle Messungen hier haben höchstens 40 Personen.

Nachbarn: ein verwandtes Modell mit Beziehungsgewichten und festen Tischgrößen zeigt die Demo [Tischordnung](https://sebastianhanisch-tischordnung-demo.streamlit.app/), Gruppen ohne vorgegebene Zahl über Modularität die Demo [Leiden](https://sebastianhanisch-leiden-demo.streamlit.app/). KwikSort aus derselben Arbeit von Ailon, Charikar und Newman ist das Gegenstück für Rangfolgen; möglichst wenige Beziehungen zu streichen, behandelt die Demo [Kreise auflösen](https://sebastianhanisch-kreise-aufloesen-demo.streamlit.app/).
"""
)

st.markdown("---")

with st.expander("📐 Mathematische Formulierung"):
    # erklaerseite:lesehilfe:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/zufalls-pivot-erklaert.json, nicht von Hand ändern)
    st.markdown(
        r"""
**Lesehilfe.** Gegeben ist für jedes Paar von Personen ein Urteil „passt“ oder „passt nicht“. Gesucht ist eine Einteilung in beliebig viele Gruppen mit möglichst wenigen Widersprüchen. Zugesagt ist eine Grenze für den Mittelwert über die zufällige Pivotwahl bei fester Eingabe.

| Symbol | Bedeutung |
|---|---|
| $V$, $n$ | die Personen und ihre Zahl |
| $N^+(u)$, $N^-(u)$ | Personen, die zu $u$ passen bzw. nicht passen |
| $R$ | die noch freien Personen |
| OPT | kleinste mögliche Zahl von Widersprüchen |
| $c(u,R)$ | Widersprüche, die der Schritt mit Pivot $u$ festlegt |
| $E(R)$ | erwartete Kosten des Zufalls-Pivot auf $R$ |
| $x_e$, $T$ | Gewicht auf dem Paar $e$ und die Menge der Dreiergruppen mit zweimal „passt“ und einmal „passt nicht“ |
| $m'$, $k$ | Zahl der nicht passenden Paare der gebauten Eingabe und Zahl der Läufe |

[Schritt für Schritt erklärt, mit Herleitung und Literatur](https://sebastianhanisch.net/zufalls-pivot-erklaert.html#fachleute)
        """
    )
    # erklaerseite:lesehilfe:end
    st.markdown(
        r"""
**Eingabe.** Eine Menge $V$ mit $n$ Elementen; jedes Paar ist „+“ (passt) oder „−“ (passt nicht), jedes mit Gewicht 1. Gesucht ist eine Einteilung von $V$ mit möglichst wenigen Widersprüchen: „+“-Paare in verschiedenen Gruppen plus „−“-Paare in derselben Gruppe. $\mathrm{OPT}$ ist die kleinste Zahl.

**Pivot** (KwikCluster). Solange $R \neq \emptyset$: wähle $u \in R$ gleichverteilt, bilde die Gruppe $\{u\} \cup (R \cap N^+(u))$, setze $R$ auf $R \cap N^-(u)$.

**Zusage** (Ailon, Charikar, Newman; Theorem 6.1 in Ailons Dissertation), Erwartung über die Pivotwahl bei fester Eingabe:
"""
    )
    st.markdown(r"$$\mathbb{E}[\text{Kosten}] \le 3\cdot \mathrm{OPT}.$$")
    st.markdown(
        r"""
Wegen Kosten $\ge \mathrm{OPT}$ folgt nach Markov (eigene Folgerung, eine Zeile) für $\varepsilon > 0$, dass ein Lauf mit Wahrscheinlichkeit höchstens $2/(2+\varepsilon)$ über $(3+\varepsilon)\cdot\mathrm{OPT}$ liegt; $k$ unabhängige Läufe verfehlen die Marke alle höchstens mit $(2/(2+\varepsilon))^k$. Dass Wiederholen unter $3\cdot\mathrm{OPT}$ führt, folgt daraus nicht.

**Exakte Verteilung ohne Stichprobe.** Nach dem Pivot $u$ bleibt $R \cap N^-(u)$. Die erreichbaren Restmengen sind Schnitte der „−“-Nachbarschaften paarweise unverträglicher Pivots; ein Merkspeicher darüber liefert die ganze Verteilung. Im ungünstigsten Fall sind es exponentiell viele (alle Paare „−“: alle Teilmengen).

**Bedingte Erwartung.** Mit $c(u,R)$ als den Widersprüchen, die der Schritt festlegt:
"""
    )
    st.markdown(r"$$E(R) = \frac{1}{|R|}\sum_{u \in R}\Big(c(u,R) + E\big(R \cap N^-(u)\big)\Big), \qquad E(\emptyset) = 0.$$")
    st.markdown(
        r"""
Weil $E(R)$ das Mittel dieser Werte ist, gibt es in jedem Zustand einen Pivot, dessen Wert höchstens $E(R)$ ist. Wer stets den kleinsten wählt, zahlt höchstens $E(V) \le 3\cdot\mathrm{OPT}$.

**LP-Ladung und feste Regel** (Rahmen van Zuylen und Williamson, in der Fassung von Fischer u. a. 2025, Algorithmus 4). Ladungs-LP über die schlechten Dreiecke $T$ (zweimal „+“, einmal „−“):
"""
    )
    st.markdown(r"$$\min \sum_{e} x_e \quad \text{mit} \quad x_{uv}+x_{vw}+x_{uw} \ge 1 \;\; \forall\, uvw \in T, \quad x \ge 0.$$")
    st.markdown(
        r"""
Gewählt wird der Pivot mit dem kleinsten Quotienten „neue Widersprüche / Ladung dieser Paare“. Für jede zulässige Ladung $x$ kostet jeder so gebildete Lauf höchstens $3\sum_e x_e$ (Lemma 15), und das LP-Optimum ist höchstens $\mathrm{OPT}$.

**Gebaute Familie.** $n \ge 3$ Elemente, $m'$ „−“-Paare ohne gemeinsames Element, $1 \le m' \le n/2$, alle anderen Paare „+“; $\mathrm{OPT} = m'$. Mit Wahrscheinlichkeit $1 - 2m'/n$ ist der erste Pivot unbeteiligt: eine Gruppe, Kosten $m'$. Sonst bleibt nur sein Partner draußen, Kosten $n + m' - 3$. Daraus:
"""
    )
    st.markdown(r"$$\frac{\mathbb{E}[\text{Kosten}]}{\mathrm{OPT}} = 3 - \frac{6}{n}, \qquad "
                r"\frac{\mathbb{E}[\min \text{ von } k]}{\mathrm{OPT}} = 1 + \Big(\frac{2m'}{n}\Big)^k \frac{n-3}{m'}.$$")
    st.markdown(
        r"""
Die Endfälle stehen in der Literatur: $m' = 1$ ist das enge Beispiel, das Ailon in seiner Dissertation (Teil II, Kapitel 7) Warren Schudy zuschreibt ($3(n-2)/n$); $m' = n/2$ ist die Familie im Beweis von Satz 3 bei Fischer u. a. (jede Pivotfolge kostet $3n/2 - 3$). Die Reihe dazwischen ist die Rechnung oben; ob sie veröffentlicht ist, wurde nicht gesucht.

**Ein Verschmelzen genügt auf dieser Familie.** Im teuren Lauf steht genau ein Element allein. Zwischen ihm und der großen Gruppe liegen $n-2$ „+“- und ein „−“-Paar; Verschmelzen spart $n-3$ und liefert $m'$ Widersprüche.

**Nachbessern (Lokalsuche).** Ein Element in eine andere oder neue Gruppe verschieben oder zwei Gruppen verschmelzen, solange das die Widersprüche echt senkt. Ein nachgebesserter Pivot-Lauf kostet deshalb höchstens so viel wie der Lauf davor; damit gilt auch für Pivot + Nachbessern $\mathbb{E}[\text{Kosten}] \le 3\cdot\mathrm{OPT}$. Darüber hinaus wird hier keine Zusage behauptet.

**Literatur.** N. Ailon, M. Charikar, A. Newman: Aggregating inconsistent information: ranking and clustering. Journal of the ACM 55(5), 2008. Gelesen ist die Darstellung in N. Ailons [Dissertation](https://www.cs.princeton.edu/techreports/2006/763.pdf) (*Studies in Algorithms*, Princeton 2006), deren Teil II auf der gemeinsamen Arbeit beruht; die Nummern sind die der Dissertation (Theorem 6.1, 6.2, 6.6; Teil II, Kapitel 7). N. Fischer, E. Kipouridis, J. Klausen, M. Thorup: A Faster Algorithm for Constrained Correlation Clustering, arXiv:2501.03154 (Satz 3 mit Beweis, Algorithmus 4, Lemma 15). A. van Zuylen, D. P. Williamson: Deterministic pivoting algorithms for constrained ranking and clustering problems, Mathematics of Operations Research (2009), gelesen als [Preprint](https://people.orie.cornell.edu/dpw/papers/pivoting.pdf) (Satz 3.1: Pivot mit dem kleinsten Quotienten aus Kosten und Budget; Satz 3.4: Faktor 3 mit Budgets aus einem LP mit Dreiecksungleichungen, gepivotet auf dem daraus gerundeten Graphen). Die hier gerechnete Regel mit Ladungs-LP und Pivot auf der Eingabe steht in der Fassung von Fischer u. a.
"""
    )

# --- PDF -----------------------------------------------------------------------------------------------------------------------------------

pdf_state = (main.m, main.k, main.seed, family, int(e2_seed), kind, eps, int(e3_seed), int(groups), int(flips), int(e4_seed))
if st.button("PDF mit den aktuellen Ergebnissen erstellen", key="pdf_button"):
    order_lines = [f"{C.ROW_LABELS[row]}: {num(order.rows[row][0], 2, True)} Widersprüche" for row in C.TABLE_ROWS]
    order_lines += [E.verdict_order(order.rows, order.random_range, family)[1], E.verdict_lp_greedy(order.rows, order.lp_range)[1],
                    E.verdict_lp_repeat(order.rows, order.lp_range)[1],
                    E.verdict_repair(order.rows, order.ls, family)[1]] + ([trivial[1]] if trivial else [])
    sections = [
        ("Experiment 1: Ein Erwartungswert, zehn Verhalten", PDF.main_lines(main, main_verdict[1], run_verdict[1])),
        (f"Experiment 2: {C.FAMILY_LABELS[family]}" + ("" if family == "pair" else f", Zufalls-Seed {e2_seed}") + f", Optimum {order.opt}",
         order_lines),
        (f"Experiment 3: {C.KIND_LABELS[kind]}, Rate {fmt_eps(eps)}, Zufalls-Seed {e3_seed}",
         [f"Gekippte Urteile {dist3.flips}, Optimum {dist3.opt}.",
          E.verdict_disturbed(dist3.flips, dist3.opt, dist3.mean, dist3.best100, dist3.share_opt, dist3.free, dist3.one)[1]]),
        (f"Experiment 4: {groups} Gruppen, f = {flips}, Zufalls-Seed {e4_seed}",
         [f"Optimum {pl.opt}, Median-Lauf {pl.median}, Erwartungswert {num(pl.mean, 2, True)}.",
          E.verdict_planted(pl.opt, pl.proven, pl.mean, pl.median, pl.share_opt, pl.best100)[1],
          E.verdict_planted_repair(pl.opt, pl.proven, pl.ls)[1]]),
    ]
    st.session_state["pdf_bytes"] = (pdf_state, PDF.build_pdf(sections))
stored_pdf = st.session_state.get("pdf_bytes")
if stored_pdf and stored_pdf[0] == pdf_state:
    st.download_button("PDF herunterladen", data=stored_pdf[1], file_name="zufallspivot.pdf", mime="application/pdf", key="pdf_download")

st.markdown("---")
st.caption(
    "Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – "
    "Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). "
    "Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html)."
)
