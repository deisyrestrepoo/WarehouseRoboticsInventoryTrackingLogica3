"""
Task 5 (Unit 5): comparación de vecinos sobre el mismo archivo de chunks.

MinHash y coseno generan candidatos; LCS solo compara la unión de ambos índices.
El stock se excluye del vector de consulta y se reserva para la prueba de resultado.
"""
import json
import math
import random
import statistics
import sys
from itertools import combinations
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from unit5 import CosineLSH as cos
from unit5 import DistanceMeasures as dist
from unit5 import MinHashBanding as mh

RAIZ = Path(__file__).resolve().parent.parent
RUTA_CHUNKS = RAIZ / "data" / "chunks.json"
RUTA_VECINOS = RAIZ / "data" / "chunks_neighbors.json"
SEMILLA = 42
METODOS = ("jaccard", "coseno", "lcs")
TODOS = (*METODOS, "coseno_bins")


def cargar_chunks(ruta=RUTA_CHUNKS):
    with open(ruta, encoding="utf-8") as archivo:
        return json.load(archivo)


class IndiceVecinos:
    """Índices deterministas, identificados por chunk_id y sin modificar los chunks."""

    def __init__(self, chunks, semilla=SEMILLA):
        self.chunks = {c["chunk_id"]: c for c in chunks}
        if len(self.chunks) != len(chunks):
            raise ValueError("chunk_id debe ser único")
        self.ids = list(self.chunks)
        self.shingles = {}
        self.vectores = {}
        self.vectores_bins = {}
        for cid, c in self.chunks.items():
            conjunto = mh.shingles(c["bin_sequence"])
            if len(conjunto) != c["shingle_count"]:
                raise ValueError(f"shingle_count incorrecto: {cid}")
            vector = c["occupancy_vector"]
            if len(vector) != 102:
                raise ValueError(f"occupancy_vector debe tener 102 dimensiones: {cid}")
            self.shingles[cid] = conjunto
            self.vectores[cid] = tuple(vector[:-1])
            self.vectores_bins[cid] = tuple(vector[:100])

        eleccion = mh.elegir_br()
        self.b, self.r = eleccion["b"], eleccion["r"]
        coefs = mh.coeficientes()
        self.firmas_minhash = {cid: tuple(mh.firma_minhash(s, coefs))
                               for cid, s in self.shingles.items()}
        self.indice_minhash = cos.construir_indice_bandas(self.firmas_minhash, self.b, self.r)
        self.firmas_coseno, self.indice_coseno = self._indice_coseno(self.vectores, semilla)
        self.firmas_bins, self.indice_bins = self._indice_coseno(self.vectores_bins, semilla)

    @staticmethod
    def _indice_coseno(vectores, semilla):
        hiperplanos = cos.generar_hiperplanos(len(next(iter(vectores.values()))),
                                              cos.N_PRODUCCION, semilla)
        firmas = {cid: cos.firma(v, hiperplanos) for cid, v in vectores.items()}
        return firmas, cos.construir_indice_bandas(firmas)

    def candidatos(self, cid, metodo):
        if metodo == "jaccard":
            return cos.candidatos(cid, self.firmas_minhash, self.indice_minhash, self.b, self.r)
        if metodo == "coseno":
            return cos.candidatos(cid, self.firmas_coseno, self.indice_coseno)
        if metodo == "coseno_bins":
            return cos.candidatos(cid, self.firmas_bins, self.indice_bins)
        if metodo == "lcs":
            return self.candidatos(cid, "jaccard") | self.candidatos(cid, "coseno")
        raise ValueError(f"Método desconocido: {metodo}")

    def vecinos_top5(self, consulta, metodo):
        """Devuelve vecinos, candidatos y ahorro frente a todos los otros chunks."""
        c = self.chunks[consulta]
        candidatos = self.candidatos(consulta, metodo)
        if metodo == "jaccard":
            puntuar = lambda cid: mh.jaccard(self.shingles[consulta], self.shingles[cid])
        elif metodo == "coseno":
            puntuar = lambda cid: cos.similitud_coseno(self.vectores[consulta], self.vectores[cid])
        elif metodo == "coseno_bins":
            puntuar = lambda cid: cos.similitud_coseno(self.vectores_bins[consulta], self.vectores_bins[cid])
        elif metodo == "lcs":
            puntuar = lambda cid: dist.similitud_lcs(c["bin_sequence"], self.chunks[cid]["bin_sequence"])
        else:
            raise ValueError(f"Método desconocido: {metodo}")
        mejores = sorted(((puntuar(cid), cid) for cid in candidatos), key=lambda x: (-x[0], x[1]))[:5]
        bins = set(c["bin_sequence"])
        vecinos = []
        for score, cid in mejores:
            otro = self.chunks[cid]
            compartidos = sorted(bins.intersection(otro["bin_sequence"]), key=cos._orden_bin)
            vecinos.append({"chunk_id": cid, "robot_id": otro["robot_id"], "score": score,
                            "mismo_cluster": c["cluster"] == otro["cluster"],
                            "bins_compartidos": compartidos})
        total = len(self.chunks) - 1
        return {"vecinos": vecinos, "candidatos": len(candidatos),
                "ahorro": 1 - len(candidatos) / total if total else 0.0}


def vecinos_top5(indice, consulta, metodo):
    return indice.vecinos_top5(consulta, metodo)


def overlap(a, b):
    return len({x["chunk_id"] for x in a} & {x["chunk_id"] for x in b}) / 5


def analizar(indice, n_consultas=50, semilla=SEMILLA, sorteos=200):
    """Estadísticas por consulta y agregadas; el control aleatorio es común a los métodos."""
    if n_consultas < 1 or n_consultas > len(indice.ids):
        raise ValueError("n_consultas fuera de rango")
    if len(indice.ids) < 6 or sorteos < 1:
        raise ValueError("se necesitan al menos seis chunks y un sorteo")
    consultas = random.Random(semilla).sample(indice.ids, n_consultas)
    rng = random.Random(semilla + 1)
    filas = []
    for cid in consultas:
        resultados = {m: indice.vecinos_top5(cid, m) for m in TODOS}
        otros = [x for x in indice.ids if x != cid]
        stock = indice.chunks[cid]["low_stock_frac"]
        azar = statistics.mean(
            statistics.mean(abs(stock - indice.chunks[x]["low_stock_frac"]) for x in rng.sample(otros, 5))
            for _ in range(sorteos)
        )
        pares = {}
        for a, b in combinations(METODOS, 2):
            pares[f"{a}-{b}"] = overlap(resultados[a]["vecinos"], resultados[b]["vecinos"])
        pares["coseno-coseno_bins"] = overlap(resultados["coseno"]["vecinos"],
                                              resultados["coseno_bins"]["vecinos"])
        candidatos = {m: indice.candidatos(cid, m) for m in ("jaccard", "coseno", "coseno_bins")}
        fuera = {
            f"{a}_fuera_{b}": sum(v["chunk_id"] not in candidatos[b]
                                   for v in resultados[a]["vecinos"])
            for a, b in (("jaccard", "coseno"), ("coseno", "jaccard"),
                         ("coseno", "coseno_bins"), ("coseno_bins", "coseno"))
        }
        outcome = {}
        for m in TODOS:
            vecinos = resultados[m]["vecinos"]
            outcome[m] = (statistics.mean(abs(stock - indice.chunks[v["chunk_id"]]["low_stock_frac"])
                                          for v in vecinos) if len(vecinos) == 5 else None)
        filas.append({"chunk_id": cid, "resultados": resultados, "overlap": pares,
                      "fuera_candidatos": fuera, "azar": azar, "outcome": outcome})

    promedios_overlap = {p: statistics.mean(f["overlap"][p] for f in filas)
                         for p in filas[0]["overlap"]}
    precision = {m: statistics.mean(sum(v["mismo_cluster"] for v in f["resultados"][m]["vecinos"]) / 5
                                    for f in filas) for m in TODOS}
    resumen_outcome = {}
    for m in TODOS:
        validas = [f for f in filas if f["outcome"][m] is not None]
        if not validas:
            resumen_outcome[m] = {"n": 0, "vecinos": None, "azar": None,
                                  "diferencia": None, "error_estandar": None, "fraccion_mas_cerca": None}
            continue
        diferencias = [f["outcome"][m] - f["azar"] for f in validas]
        resumen_outcome[m] = {
            "n": len(validas),
            "vecinos": statistics.mean(f["outcome"][m] for f in validas),
            "azar": statistics.mean(f["azar"] for f in validas),
            "diferencia": statistics.mean(diferencias),
            "error_estandar": statistics.stdev(diferencias) / math.sqrt(len(diferencias))
            if len(diferencias) > 1 else None,
            "fraccion_mas_cerca": sum(d < 0 for d in diferencias) / len(diferencias),
        }
    exclusiones = {k: statistics.mean(f["fuera_candidatos"][k] for f in filas)
                   for k in filas[0]["fuera_candidatos"]}
    peores = {p: sorted(filas, key=lambda f: (f["overlap"][p], f["chunk_id"]))[:5]
              for p in promedios_overlap}
    return {"consultas": consultas, "filas": filas, "overlap": promedios_overlap,
            "precision": precision, "outcome": resumen_outcome,
            "exclusiones": exclusiones, "menor_overlap": peores, "sorteos": sorteos}


def validar_br_en_chunks(chunks, b, r):
    """Verdad exacta de todos los pares del conjunto proporcionado."""
    coefs = mh.coeficientes()
    firmas = [mh.firma_minhash(mh.shingles(c["bin_sequence"]), coefs) for c in chunks]
    candidatos = mh.candidatos_secuencial(firmas, b, r)
    exacto = mh.jaccard_exacto(chunks)
    return mh.evaluar(candidatos, exacto, len(chunks))


def guardar_vecinos(indice=None, ruta=RUTA_VECINOS):
    """Escribe hasta cinco candidatos por chunk; no modifica el archivo de entrada."""
    if Path(ruta).resolve() == RUTA_CHUNKS.resolve():
        raise ValueError("No se puede sobrescribir data/chunks.json")
    indice = indice if indice is not None else IndiceVecinos(cargar_chunks())
    registros = []
    for cid in indice.ids:
        c = indice.chunks[cid]
        vecinos = indice.vecinos_top5(cid, "jaccard")["vecinos"]
        registros.append({
            **{k: c[k] for k in ("chunk_id", "robot_id", "cluster", "bin_sequence",
                                  "seq_length", "avg_quantity", "low_stock_frac", "shingle_count")},
            "minhash_signature": list(indice.firmas_minhash[cid]),
            "occupancy_vector": c["occupancy_vector"],
            "neighbors": [{"chunk_id": v["chunk_id"], "robot_id": v["robot_id"],
                           "jaccard": v["score"]} for v in vecinos],
        })
    with open(ruta, "w", encoding="utf-8") as archivo:
        json.dump(registros, archivo, ensure_ascii=False, separators=(",", ":"))
    return registros


def main():
    chunks = cargar_chunks()
    indice = IndiceVecinos(chunks)
    analisis = analizar(indice)
    validacion = validar_br_en_chunks(chunks, indice.b, indice.r)
    print(f"Chunks: {len(chunks)}; bandas MinHash: {indice.b} x {indice.r}")
    print("Validación en chunks.json:", validacion)
    print("Overlap@5:", analisis["overlap"])
    print("Precisión@5 por cluster:", analisis["precision"])
    print("Vecinos fuera de candidatos del otro índice (promedio):", analisis["exclusiones"])
    print("Menor overlap por par:")
    for par, filas in analisis["menor_overlap"].items():
        print(f"  {par}: " + ", ".join(f"{f['chunk_id']}={f['overlap'][par]:.1f}" for f in filas))
    print("Outcome (diferencia = vecinos - azar):")
    for metodo, datos in analisis["outcome"].items():
        print(f"  {metodo}: {datos}")


if __name__ == "__main__":
    main()
