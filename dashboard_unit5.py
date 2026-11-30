"""
Dashboard Unit 5.
Panel I: vecinos aproximados de un chunk y sus bins compartidos.
Panel J: diseño de bandas y prueba de resultado sobre bajo stock.
"""
import hashlib

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from unit5 import MinHashBanding as mh
from unit5 import NeighborComparison as nc


def _huella_chunks():
    return hashlib.sha256(nc.RUTA_CHUNKS.read_bytes()).hexdigest()


@st.cache_resource
def _indice(huella):
    """Índice compartido, reconstruido cuando cambia el archivo de entrada."""
    return nc.IndiceVecinos(nc.cargar_chunks())


@st.cache_data
def _resultados_chunk(huella, cid):
    indice = _indice(huella)
    return {metodo: indice.vecinos_top5(cid, metodo) for metodo in nc.METODOS}


def panel_i():
    st.subheader("Panel I — Vecinos de un chunk")
    st.caption(
        "MinHash y coseno buscan candidatos; LCS examina solo su unión. "
        "Cada ranking usa similitud exacta sobre candidatos y desempata por chunk_id."
    )
    huella = _huella_chunks()
    with st.spinner("Construyendo índices y firmas de los chunks..."):
        indice = _indice(huella)
    cid = st.selectbox("Chunk", indice.ids, key="panel_i_chunk")
    chunk = indice.chunks[cid]
    st.markdown(f"**Robot:** {chunk['robot_id']} · **Cluster plantado:** {chunk['cluster']}")
    st.write("Secuencia de bins: " + " → ".join(chunk["bin_sequence"]))

    with st.spinner("Calculando vecinos sobre los candidatos..."):
        resultados = _resultados_chunk(huella, cid)

    nombres = {"jaccard": "MinHash / Jaccard", "coseno": "Coseno LSH (101 dimensiones)",
               "lcs": "LCS (unión de candidatos)"}
    pestanas = st.tabs([nombres[m] for m in nc.METODOS])
    for metodo, pestana in zip(nc.METODOS, pestanas):
        with pestana:
            resultado = resultados[metodo]
            st.caption(
                f"Candidatos examinados: {resultado['candidatos']} de {len(indice.ids) - 1}; "
                f"ahorro frente a fuerza bruta: {resultado['ahorro']:.1%}."
            )
            vecinos = resultado["vecinos"]
            if len(vecinos) < 5:
                st.warning(
                    f"Solo hay {len(vecinos)} candidatos; no se añaden vecinos fuera del índice."
                )
            if vecinos:
                filas = [{
                    "Chunk": v["chunk_id"], "Robot": v["robot_id"], "Score": v["score"],
                    "Mismo cluster": "Sí" if v["mismo_cluster"] else "No",
                    "Bins compartidos": len(v["bins_compartidos"]),
                    "Lista de bins compartidos": ", ".join(v["bins_compartidos"]),
                } for v in vecinos]
                st.dataframe(pd.DataFrame(filas), hide_index=True, width="stretch",
                             column_config={"Score": st.column_config.NumberColumn(format="%.4f")})
            else:
                st.info("No se encontraron candidatos para este método.")

    st.markdown("**Overlap@5 de este chunk**")
    filas = []
    for a, b in (("jaccard", "coseno"), ("jaccard", "lcs"), ("coseno", "lcs")):
        filas.append({"Métodos": f"{nombres[a]} / {nombres[b]}",
                      "Overlap@5": nc.overlap(resultados[a]["vecinos"], resultados[b]["vecinos"])})
    st.dataframe(pd.DataFrame(filas), hide_index=True, width="stretch",
                 column_config={"Overlap@5": st.column_config.NumberColumn(format="%.2f")})
    st.caption("Overlap@5 = vecinos compartidos / 5, incluso si alguna lista está incompleta.")


@st.cache_data
def _diseno_umbral():
    """Experimento propio de Task 4, sin lanzar procesos hijos desde Streamlit."""
    chunks = mh.generar_chunks()
    eleccion = mh.elegir_br()
    b, r = eleccion["b"], eleccion["r"]
    coefs = mh.coeficientes()
    firmas = [mh.firma_minhash(mh.shingles(c["bin_sequence"]), coefs) for c in chunks]
    candidatos = mh.candidatos_secuencial(firmas, b, r)
    exacto = mh.jaccard_exacto(chunks)
    return {
        "eleccion": eleccion,
        "evaluacion": mh.evaluar(candidatos, exacto, len(chunks)),
        "por_similitud": mh.tabla_por_similitud(candidatos, exacto, b, r),
    }


@st.cache_data
def _validacion_comun(huella):
    indice = _indice(huella)
    return nc.validar_br_en_chunks(list(indice.chunks.values()), indice.b, indice.r)


@st.cache_data
def _analisis_comun(huella):
    return nc.analizar(_indice(huella))


def panel_j():
    st.subheader("Panel J — Diseño del umbral y prueba de resultado")
    st.caption(
        "El diseño de Task 4 se mide en sus propios chunks sintéticos; la validación "
        "y la prueba de resultado usan por separado los chunks comunes de Task 5."
    )
    with st.spinner("Calculando el diseño de bandas de Task 4..."):
        diseno = _diseno_umbral()
    eleccion = diseno["eleccion"]
    b, r = eleccion["b"], eleccion["r"]
    opciones = pd.DataFrame(mh.tabla_opciones())
    opciones["Elegida"] = (opciones["b"] == b) & (opciones["r"] == r)
    st.markdown("**Opciones de bandas (b · r = 100)**")
    st.dataframe(
        opciones.style.apply(
            lambda fila: ["background-color: #d4edda" if fila["Elegida"] else ""] * len(fila),
            axis=1,
        ),
        hide_index=True, width="stretch",
    )
    st.caption(
        "Se elige la mayor r que satisface P(candidato | s=0,6) ≥ 95 % "
        "y falsos negativos teóricos en s=0,8 ≤ 1 %."
    )

    similitudes = [i / 200 for i in range(201)]
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=similitudes, y=[mh.prob_candidato(s, b, r) for s in similitudes],
        mode="lines", name="Teórica: 1 − (1 − sʳ)ᵇ",
    ))
    filas = diseno["por_similitud"]
    fig.add_trace(go.Scatter(
        x=[(f["rango"][0] + f["rango"][1]) / 2 for f in filas],
        y=[f["empirica"] for f in filas], mode="markers", name="Empírica por rango",
        customdata=[[f["rango"][0], f["rango"][1], f["pares"], f["candidatos"]]
                    for f in filas],
        hovertemplate="Rango: %{customdata[0]:.1f}–%{customdata[1]:.1f}"
                      "<br>Pares: %{customdata[2]}<br>Candidatos: %{customdata[3]}"
                      "<br>Fracción: %{y:.3f}<extra></extra>",
    ))
    for s in (0.6, 0.8):
        fig.add_vline(x=s, line_dash="dash", line_color="gray",
                      annotation_text=f"s = {s:.1f}")
    fig.update_layout(title=f"Task 4: probabilidad de ser candidato ({b} bandas × {r} filas)",
                      xaxis_title="Jaccard exacto", yaxis_title="Fracción candidata",
                      yaxis_range=[0, 1.05])
    st.plotly_chart(fig, width="stretch")
    st.caption(
        "Cada punto empírico representa un rango de similitud. La función de Task 4 "
        "omite los pares con Jaccard exactamente cero; el primer rango incluye solo s > 0."
    )

    ev = diseno["evaluacion"]
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Precisión Task 4 (s ≥ 0,6)", f"{ev['precision']:.3f}")
    col2.metric("Recall Task 4 (s ≥ 0,6)", f"{ev['recall']:.3f}")
    col3.metric("Pares candidatos Task 4", f"{ev['candidatos']:,} / {ev['total_pares']:,}")
    col4.metric("FN Task 4 (s ≥ 0,8)", f"{ev['fn_empirico_08']:.2%}")

    huella = _huella_chunks()
    with st.spinner("Validando el umbral y calculando la prueba de resultado..."):
        validacion = _validacion_comun(huella)
        analisis = _analisis_comun(huella)
    st.markdown("**Validación independiente sobre los chunks comunes**")
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Precisión común (s ≥ 0,6)", f"{validacion['precision']:.3f}")
    col2.metric("Recall común (s ≥ 0,6)", f"{validacion['recall']:.3f}")
    col3.metric("Pares candidatos comunes",
                f"{validacion['candidatos']:,} / {validacion['total_pares']:,}")
    col4.metric("FN común (s ≥ 0,8)", f"{validacion['fn_empirico_08']:.2%}")

    st.markdown("**Prueba de resultado: diferencia absoluta de low_stock_frac**")
    st.caption(
        "50 consultas (semilla 42); control pareado de 200 sorteos de cinco chunks "
        "por consulta (semilla 43). Solo se incluyen consultas con cinco vecinos. "
        "Diferencia = vecinos − azar; error estándar muestral de las diferencias pareadas."
    )
    nombres = {"jaccard": "MinHash / Jaccard", "coseno": "Coseno 101",
               "lcs": "LCS", "coseno_bins": "Coseno solo bins"}
    tabla = []
    for metodo in nc.TODOS:
        datos = analisis["outcome"][metodo]
        tabla.append({"Método": nombres[metodo], "Consultas": datos["n"],
                      "Vecinos": datos["vecinos"], "Azar": datos["azar"],
                      "Diferencia pareada": datos["diferencia"],
                      "Error estándar": datos["error_estandar"],
                      "Vecinos más cerca": datos["fraccion_mas_cerca"]})
    st.dataframe(pd.DataFrame(tabla), hide_index=True, width="stretch",
                 column_config={"Vecinos más cerca": st.column_config.NumberColumn(format="%.3f")})
    interpretaciones = []
    for metodo in nc.TODOS:
        datos = analisis["outcome"][metodo]
        diferencia, error = datos["diferencia"], datos["error_estandar"]
        if diferencia is None or error is None:
            lectura = "datos insuficientes"
        elif abs(diferencia) <= 2 * error:
            lectura = "diferencia pequeña respecto a dos errores estándar"
        else:
            lectura = "diferencia mayor que dos errores estándar"
        interpretaciones.append(f"{nombres[metodo]}: {lectura}")
    st.caption(
        "La última columna es una fracción entre 0 y 1. " + "; ".join(interpretaciones) + ". "
        "Este contraste es descriptivo, no una prueba causal: las consultas pueden compartir vecinos. "
        "Coseno 101 conserva avg_quantity, relacionada con bajo stock, y puede incluir "
        "información indirecta del resultado."
    )


def main():
    st.set_page_config(page_title="Dashboard Unit 5", layout="wide")
    st.title("Warehouse Robotics — Dashboard Unit 5")
    panel_i()
    st.divider()
    panel_j()


if __name__ == "__main__":
    main()
