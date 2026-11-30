import unittest
from pathlib import Path

from streamlit.testing.v1 import AppTest


class TestDashboardUnit5(unittest.TestCase):
    def test_panel_i_y_consulta_sin_candidatos(self):
        ruta = Path(__file__).resolve().parent.parent / "dashboard_unit5.py"
        app = AppTest.from_file(str(ruta), default_timeout=120).run()
        self.assertFalse(app.exception)
        self.assertEqual(len(app.tabs), 3)
        self.assertEqual(app.selectbox[0].value, "chunk_0")
        app.selectbox[0].select("chunk_11").run(timeout=120)
        self.assertFalse(app.exception)
        self.assertTrue(any("Solo hay 0 candidatos" in aviso.value for aviso in app.warning))
        self.assertTrue(any("Overlap@5" in texto.value for texto in app.markdown))


if __name__ == "__main__":
    unittest.main()
