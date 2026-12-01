import unittest
from pathlib import Path

from streamlit.testing.v1 import AppTest


class TestDashboardUnit5(unittest.TestCase):
    def test_panel_i_y_consulta_sin_candidatos(self):
        ruta = Path(__file__).resolve().parent.parent / "dashboard_unit5.py"
        app = AppTest.from_file(str(ruta), default_timeout=120).run()
        self.assertFalse(app.exception)
        self.assertEqual(len(app.tabs), 3)
        self.assertTrue(any("Panel J" in titulo.value for titulo in app.subheader))
        metricas = {m.label: m.value for m in app.metric}
        self.assertIn("Pares candidatos Task 4", metricas)
        self.assertIn("Pares candidatos comunes", metricas)
        self.assertIn("10,435", metricas["Pares candidatos comunes"])
        tablas_outcome = [t.value for t in app.dataframe if "Diferencia pareada" in t.value.columns]
        self.assertEqual(len(tablas_outcome), 1)
        self.assertEqual(len(tablas_outcome[0]), 4)
        self.assertEqual(tablas_outcome[0].iloc[0]["Consultas"], 41)
        self.assertEqual(app.selectbox[0].value, "chunk_0")
        app.selectbox[0].select("chunk_11").run(timeout=120)
        self.assertFalse(app.exception)
        self.assertTrue(any("Solo hay 0 candidatos" in aviso.value for aviso in app.warning))
        self.assertTrue(any("Overlap@5" in texto.value for texto in app.markdown))


if __name__ == "__main__":
    unittest.main()
