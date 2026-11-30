"""
Dashboard Unit 5.
Panel I: vecinos aproximados de un chunk y sus bins compartidos.
"""
import hashlib

import pandas as pd
import streamlit as st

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


def main():
    st.set_page_config(page_title="Dashboard Unit 5", layout="wide")
    st.title("Warehouse Robotics — Dashboard Unit 5")
    panel_i()


if __name__ == "__main__":
    main()
