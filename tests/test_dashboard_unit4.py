"""Pruebas de los datos del dashboard de Unit 4."""
import unittest
from unittest.mock import patch

import dashboard_unit4 as dashboard


class TestDatosPanelF(unittest.TestCase):
    def tearDown(self):
        dashboard._datos_bins.clear()

    def test_dataset_real(self):
        df, tasa = dashboard._datos_bins()
        self.assertEqual(len(df), 100)
        self.assertAlmostEqual(tasa, 0.1241)
        self.assertEqual(int(df["Crítico"].sum()), 50)
        bin_79 = df.set_index("Bin").loc["bin_79"]
        self.assertEqual(bin_79["Llegadas"], 40)
        self.assertEqual(bin_79["Salidas"], 40)
        self.assertEqual(bin_79["Bajo stock"], 0.3)
        self.assertEqual(bin_79["Cluster de SKU en scans de bajo stock"], "critico")

    def test_empates_y_bin_sin_llegadas(self):
        scans = [
            {"bin_location": "bin_1", "sku": "a", "is_low_stock": True},
            {"bin_location": "bin_1", "sku": "b", "is_low_stock": True},
            {"bin_location": "bin_2", "sku": "a", "is_low_stock": False},
        ]
        nodos = [
            {"bin_location": "bin_1", "in_move_count": 2, "out_move_count": 1, "low_stock_frac": 1.0},
            {"bin_location": "bin_2", "in_move_count": 0, "out_move_count": 1, "low_stock_frac": 0.0},
        ]
        clusters = {
            "skus": ["a", "b"], "asignaciones": [0, 1],
            "etiquetas": {0: "critico", 1: "rotacion rapida"},
        }
        dashboard._datos_bins.clear()
        with patch.object(dashboard, "cargar_scans", return_value=scans), \
             patch.object(dashboard, "ejecutar_pipeline", return_value={"nodos": nodos}), \
             patch.object(dashboard, "agrupar_skus", return_value=clusters):
            df, _ = dashboard._datos_bins()
        filas = df.set_index("Bin")
        self.assertEqual(filas.loc["bin_1", "Cluster de SKU en scans de bajo stock"],
                         "critico / rotacion rapida")
        self.assertFalse(filas.loc["bin_2", "Crítico"])
        self.assertEqual(filas.loc["bin_2", "Cluster de SKU en scans de bajo stock"],
                         "Sin scans en bajo stock")


class TestCostosPanelE(unittest.TestCase):
    def test_shuffle_con_y_sin_combiner(self):
        costos = dashboard._costos()["por_factor"]
        for datos in costos.values():
            self.assertTrue(datos["resultados_iguales"])
            self.assertLess(datos["agregacion"]["con"]["registros"],
                            datos["agregacion"]["sin"]["registros"])
            self.assertLess(datos["kmeans"]["total_con"]["registros"],
                            datos["kmeans"]["total_sin"]["registros"])
        uno = costos[1]
        self.assertEqual(uno["agregacion"]["sin"]["registros"], 10000)
        self.assertEqual(uno["agregacion"]["con"]["registros"], 6243)


if __name__ == "__main__":
    unittest.main()
