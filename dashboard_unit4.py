"""
Dashboard Unit 4.
Panel E: escalamiento paralelo y tamaño del shuffle con y sin combiner.
Panel F: tráfico entrante, bajo stock y clusters de SKU por bin.
"""
import json
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

from unit4.CostAnalysis import ejecutar as analizar_costos
from unit4.MapReduceAlgorithm import cargar_scans, ejecutar as agrupar_skus
from unit4.MapReducePipeline import ejecutar_pipeline


@st.cache_data
def _paralelismo():
    ejecutable = Path(__file__).with_name("dashboard_unit4_benchmark.py")
    resultado = subprocess.run(
        [sys.executable, str(ejecutable)], check=True, capture_output=True, text=True, encoding="utf-8",
    )
    return json.loads(resultado.stdout)


@st.cache_data
def _costos():
    return analizar_costos(factores=(1, 2, 4), factor_validacion=None)


@st.cache_data
def _datos_bins():
    scans = cargar_scans()
    nodos = ejecutar_pipeline(scans, workers=1)["nodos"]
    clusters = agrupar_skus(scans)
    etiqueta_sku = {
        sku: clusters["etiquetas"][cluster]
        for sku, cluster in zip(clusters["skus"], clusters["asignaciones"])
    }
    por_bin = defaultdict(Counter)
    for scan in scans:
        if scan["is_low_stock"]:
            por_bin[scan["bin_location"]][etiqueta_sku[scan["sku"]]] += 1

    tasa_global = sum(s["is_low_stock"] for s in scans) / len(scans)
    filas = []
    for nodo in nodos:
        conteos = por_bin[nodo["bin_location"]]
        maximo = max(conteos.values(), default=0)
        dominantes = sorted(c for c, n in conteos.items() if n == maximo) if maximo else []
        filas.append({
            "Bin": nodo["bin_location"],
            "Llegadas": nodo["in_move_count"],
            "Salidas": nodo["out_move_count"],
            "Bajo stock": nodo["low_stock_frac"],
            "Crítico": nodo["in_move_count"] > 0 and nodo["low_stock_frac"] > tasa_global,
            "Cluster de SKU en scans de bajo stock": " / ".join(dominantes) if dominantes else "Sin scans en bajo stock",
            "Scans en bajo stock": sum(conteos.values()),
            "Detalle de clusters": ", ".join(f"{c}: {n}" for c, n in sorted(conteos.items())) or "Sin datos",
        })
    return pd.DataFrame(filas), tasa_global


def panel_e():
    st.subheader("Panel E — Speedup, eficiencia y tamaño del shuffle")
    st.caption(
        "Task 5: tiempos reales en estado estable, Sₚ = T₁/Tₚ y Eₚ = Sₚ/P; "
        "Task 3: shuffle de la agregación de SKU y K-Means con y sin combiner."
    )
    with st.spinner("Midiendo el paralelismo y el shuffle; la primera ejecución puede tardar..."):
        tiempos = pd.DataFrame(_paralelismo())
        costos = _costos()

    tiempos["Tamaño"] = tiempos["factor"].map(lambda f: f"{f}x")
    fig = make_subplots(
        rows=1, cols=2, subplot_titles=("Speedup", "Eficiencia"),
    )
    for factor, grupo in tiempos.groupby("Tamaño", sort=False):
        fig.add_trace(go.Scatter(
            x=grupo["p"], y=grupo["speedup"], mode="lines+markers", name=f"{factor} — speedup",
            customdata=grupo[["n_scans", "tiempo_s"]],
            hovertemplate="Workers: %{x}<br>Speedup: %{y:.2f}<br>Scans: %{customdata[0]}<br>Tiempo: %{customdata[1]:.4f} s<extra></extra>",
        ), row=1, col=1)
        fig.add_trace(go.Scatter(
            x=grupo["p"], y=grupo["eficiencia"], mode="lines+markers", name=f"{factor} — eficiencia",
        ), row=1, col=2)
    fig.add_trace(go.Scatter(x=[1, 2, 4, 8], y=[1, 2, 4, 8], mode="lines",
                             line={"dash": "dot", "color": "gray"}, name="Speedup ideal"), row=1, col=1)
    fig.add_hline(y=1, line_dash="dot", line_color="gray", row=1, col=2)
    fig.update_xaxes(title_text="Workers", tickvals=[1, 2, 4, 8])
    fig.update_yaxes(title_text="Speedup", row=1, col=1)
    fig.update_yaxes(title_text="Eficiencia", tickformat=".0%", row=1, col=2)
    st.plotly_chart(fig, width="stretch")
    st.caption(
        "La primera corrida se excluye de la medición estable; se toma el mínimo de las siguientes. "
        "Los resultados dependen de la máquina y pueden superar el speedup ideal por ruido, "
        "cachés o efectos de medición; no implican una eficiencia teórica garantizada."
    )

    filas = []
    for factor, datos in sorted(costos["por_factor"].items()):
        for nombre, clave in (("Sin combiner", "sin"), ("Con combiner", "con")):
            agregacion = datos["agregacion"][clave]
            km = datos["kmeans"]["total_" + clave]
            filas.append({
                "Datos": f"{factor}x", "Scans": datos["scans"], "Combiner": nombre,
                "Registros": agregacion["registros"] + km["registros"],
                "KiB": (agregacion["bytes"] + km["bytes"]) / 1024,
            })
    unidad = st.radio("Medida del shuffle", ["Registros", "KiB"], horizontal=True, key="panel_e_unidad")
    fig_shuffle = px.bar(
        pd.DataFrame(filas), x="Datos", y=unidad, color="Combiner", barmode="group",
        hover_data=["Scans"], title="Shuffle del pipeline de SKU + todas las iteraciones de K-Means",
    )
    st.plotly_chart(fig_shuffle, width="stretch")
    st.caption(
        "Datos generados a 1x, 2x y 4x; fragmentos de 1.250 scans para agregación "
        "y 8 map tasks para K-Means. KiB mide pares serializados como JSON compacto. "
        "El escalamiento paralelo, en cambio, repite el dataset a 1x y 20x: son experimentos distintos."
    )
    with st.expander("Ver mediciones de paralelismo y shuffle"):
        st.dataframe(tiempos, hide_index=True, width="stretch")
        st.dataframe(pd.DataFrame(filas), hide_index=True, width="stretch")


def panel_f():
    st.subheader("Panel F — Tráfico por bin, bajo stock y clusters de SKU")
    st.caption(
        "Barras: movimientos entrantes; línea: fracción de bajo stock al llegar. "
        "Un bin es crítico si su fracción supera la tasa global de scans."
    )
    df, tasa_global = _datos_bins()
    criticos = df[df["Crítico"]]
    col1, col2 = st.columns(2)
    col1.metric("Bins críticos", f"{len(criticos)} / {len(df)}")
    col2.metric("Tasa global de scans en bajo stock", f"{tasa_global:.2%}")

    top_n = st.slider("Bins por tráfico entrante", min_value=5, max_value=len(df),
                      value=min(20, len(df)), key="panel_f_top_n")
    top = df.sort_values(["Llegadas", "Bin"], ascending=[False, True]).head(top_n)
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_trace(go.Bar(
        x=top["Bin"], y=top["Llegadas"], name="Movimientos entrantes",
        customdata=top[["Crítico", "Cluster de SKU en scans de bajo stock"]],
        hovertemplate="%{x}<br>Llegadas: %{y}<br>Crítico: %{customdata[0]}<br>Cluster: %{customdata[1]}<extra></extra>",
    ), secondary_y=False)
    fig.add_trace(go.Scatter(
        x=top["Bin"], y=top["Bajo stock"], mode="lines+markers", name="Bajo stock al llegar",
        line={"color": "red"}, hovertemplate="%{x}<br>Bajo stock: %{y:.1%}<extra></extra>",
    ), secondary_y=True)
    fig.add_hline(y=tasa_global, line_dash="dot", line_color="red", secondary_y=True,
                  annotation_text=f"Tasa global de scans: {tasa_global:.2%}")
    fig.update_layout(title=f"Top {top_n} bins por tráfico entrante", xaxis_title="Bin")
    fig.update_yaxes(title_text="Movimientos entrantes", secondary_y=False)
    fig.update_yaxes(title_text="Fracción de bajo stock", tickformat=".0%", secondary_y=True)
    st.plotly_chart(fig, width="stretch")

    st.caption(
        "El cluster pertenece al SKU, no al bin: se muestra el cluster más frecuente entre los "
        "scans en bajo stock de cada bin; los empates se muestran juntos. Incluye todos los scans, "
        "mientras que la fracción del nodo solo usa llegadas y está redondeada a cuatro decimales. "
        "El primer scan de cada robot no es una llegada."
    )
    st.dataframe(
        criticos.sort_values(["Llegadas", "Bin"], ascending=[False, True]).drop(columns="Crítico"),
        hide_index=True, width="stretch",
        column_config={"Bajo stock": st.column_config.NumberColumn(format="%.4f")},
    )


def main():
    st.set_page_config(page_title="Dashboard Unit 4", layout="wide")
    st.title("Warehouse Robotics — Dashboard Unit 4")
    panel_e()
    st.divider()
    panel_f()


if __name__ == "__main__":
    main()
