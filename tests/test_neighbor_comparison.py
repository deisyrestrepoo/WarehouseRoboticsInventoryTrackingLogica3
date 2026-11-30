import copy
import json
import math
import random
import statistics
import tempfile
import unittest
from pathlib import Path

from unit5 import CosineLSH as cos
from unit5 import DistanceMeasures as dist
from unit5 import MinHashBanding as mh
from unit5 import NeighborComparison as nc


def chunks_de_prueba(n=8):
    secuencia = ["bin_1", "bin_2", "bin_3", "bin_4"]
    return [
        {
            "chunk_id": f"chunk_{i}", "robot_id": "robot_1", "cluster": i % 2,
            "bin_sequence": list(secuencia), "seq_length": len(secuencia),
            "avg_quantity": 10 + i, "low_stock_frac": i / 10,
            "shingle_count": len(mh.shingles(secuencia)),
            "occupancy_vector": [0.25] * 4 + [0.0] * 96 + [0.0, i / 10],
        }
        for i in range(n)
    ]


class TestNeighborComparison(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.chunks = chunks_de_prueba()
        cls.indice = nc.IndiceVecinos(cls.chunks)

    def test_dimensiones_y_exclusion_stock(self):
        cid = "chunk_0"
        self.assertEqual(len(self.indice.vectores[cid]), 101)
        self.assertEqual(len(self.indice.vectores_bins[cid]), 100)
        nuevos = copy.deepcopy(self.chunks)
        for c in nuevos:
            c["low_stock_frac"] = 0.99
            c["occupancy_vector"][-1] = 1000
        otro = nc.IndiceVecinos(nuevos)
        self.assertEqual(self.indice.firmas_coseno, otro.firmas_coseno)
        self.assertEqual(self.indice.firmas_bins, otro.firmas_bins)
        self.assertEqual(self.indice.vecinos_top5(cid, "coseno"), otro.vecinos_top5(cid, "coseno"))

    def test_minhash_top_y_desempate_por_chunk_id(self):
        resultado = self.indice.vecinos_top5("chunk_0", "jaccard")
        self.assertEqual(resultado["candidatos"], 7)
        self.assertEqual(resultado["ahorro"], 0)
        self.assertEqual([v["chunk_id"] for v in resultado["vecinos"]],
                         ["chunk_1", "chunk_2", "chunk_3", "chunk_4", "chunk_5"])
        self.assertTrue(all(v["score"] == 1 for v in resultado["vecinos"]))
        self.assertEqual(resultado["vecinos"][0]["bins_compartidos"],
                         ["bin_1", "bin_2", "bin_3", "bin_4"])

    def test_lcs_solo_union_de_candidatos(self):
        cid = "chunk_0"
        union = self.indice.candidatos(cid, "jaccard") | self.indice.candidatos(cid, "coseno")
        self.assertEqual(self.indice.candidatos(cid, "lcs"), union)
        resultado = self.indice.vecinos_top5(cid, "lcs")
        self.assertEqual(resultado["candidatos"], len(union))
        esperado = sorted(union, key=lambda x: (
            -dist.similitud_lcs(self.indice.chunks[cid]["bin_sequence"],
                                self.indice.chunks[x]["bin_sequence"]), x))[:5]
        self.assertEqual([v["chunk_id"] for v in resultado["vecinos"]], esperado)

    def test_resultados_reales_contra_calculo_exacto_sobre_candidatos(self):
        indice = nc.IndiceVecinos(nc.cargar_chunks()[:80])
        cid = indice.ids[0]
        funciones = {
            "jaccard": lambda x: mh.jaccard(indice.shingles[cid], indice.shingles[x]),
            "coseno": lambda x: cos.similitud_coseno(indice.vectores[cid], indice.vectores[x]),
            "coseno_bins": lambda x: cos.similitud_coseno(indice.vectores_bins[cid], indice.vectores_bins[x]),
            "lcs": lambda x: dist.similitud_lcs(indice.chunks[cid]["bin_sequence"],
                                                indice.chunks[x]["bin_sequence"]),
        }
        for metodo, funcion in funciones.items():
            with self.subTest(metodo=metodo):
                cands = indice.candidatos(cid, metodo)
                esperado = sorted(cands, key=lambda x: (-funcion(x), x))[:5]
                salida = indice.vecinos_top5(cid, metodo)
                self.assertEqual([v["chunk_id"] for v in salida["vecinos"]], esperado)
                self.assertNotIn(cid, cands)
                self.assertAlmostEqual(salida["ahorro"], 1 - len(cands) / 79)

    def test_analisis_pareado_reproducible(self):
        resultado = nc.analizar(self.indice, n_consultas=8, sorteos=10)
        self.assertEqual(resultado, nc.analizar(self.indice, n_consultas=8, sorteos=10))
        self.assertEqual(resultado["consultas"], random.Random(42).sample(self.indice.ids, 8))
        for metodo in nc.TODOS:
            filas = resultado["filas"]
            diferencias = [f["outcome"][metodo] - f["azar"] for f in filas]
            resumen = resultado["outcome"][metodo]
            self.assertAlmostEqual(resumen["diferencia"], statistics.mean(diferencias))
            self.assertAlmostEqual(resumen["error_estandar"], statistics.stdev(diferencias) / math.sqrt(8))
            self.assertEqual(resumen["fraccion_mas_cerca"], sum(d < 0 for d in diferencias) / 8)
            self.assertEqual(resumen["n"], 8)
        self.assertEqual(resultado["overlap"]["jaccard-lcs"], 1)

    def test_sin_cinco_vecinos_no_fabrica_outcome(self):
        indice = nc.IndiceVecinos(chunks_de_prueba(6))
        indice.candidatos = lambda cid, metodo: set()
        resultado = nc.analizar(indice, n_consultas=2, sorteos=2)
        self.assertEqual(resultado["outcome"]["jaccard"]["n"], 0)
        self.assertIsNone(resultado["outcome"]["jaccard"]["vecinos"])
        self.assertEqual(resultado["precision"]["jaccard"], 0)

    def test_guardar_y_proteger_original(self):
        with tempfile.TemporaryDirectory() as directorio:
            ruta = Path(directorio) / "salida.json"
            registros = nc.guardar_vecinos(self.indice, ruta)
            self.assertEqual(json.loads(ruta.read_text(encoding="utf-8")), registros)
            for c, original in zip(registros, self.chunks):
                self.assertEqual(c["occupancy_vector"], original["occupancy_vector"])
                self.assertEqual(len(c["minhash_signature"]), 100)
                self.assertEqual(len(c["neighbors"]), 5)
                self.assertEqual(set(c["neighbors"][0]), {"chunk_id", "robot_id", "jaccard"})
                self.assertNotIn(c["chunk_id"], [v["chunk_id"] for v in c["neighbors"]])
        with self.assertRaises(ValueError):
            nc.guardar_vecinos(self.indice, nc.RUTA_CHUNKS)

    def test_guardar_sin_candidatos(self):
        indice = nc.IndiceVecinos(chunks_de_prueba(6))
        indice.candidatos = lambda cid, metodo: set()
        with tempfile.TemporaryDirectory() as directorio:
            ruta = Path(directorio) / "salida.json"
            registros = nc.guardar_vecinos(indice, ruta)
            self.assertEqual(len(registros), 6)
            self.assertTrue(all(c["neighbors"] == [] for c in registros))
            self.assertEqual(json.loads(ruta.read_text(encoding="utf-8")), registros)

    def test_validacion_y_entradas_invalidas(self):
        resultado = nc.validar_br_en_chunks(self.chunks, 25, 4)
        self.assertEqual(resultado["total_pares"], 28)
        self.assertEqual(resultado["precision"], 1)
        self.assertEqual(resultado["recall"], 1)
        self.assertEqual(resultado["fn_empirico_08"], 0)
        duplicados = copy.deepcopy(self.chunks)
        duplicados[1]["chunk_id"] = duplicados[0]["chunk_id"]
        with self.assertRaises(ValueError):
            nc.IndiceVecinos(duplicados)
        incorrectos = copy.deepcopy(self.chunks)
        incorrectos[0]["shingle_count"] += 1
        with self.assertRaises(ValueError):
            nc.IndiceVecinos(incorrectos)


if __name__ == "__main__":
    unittest.main()
