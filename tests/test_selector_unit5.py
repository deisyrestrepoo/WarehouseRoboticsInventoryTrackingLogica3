import unittest
from unittest.mock import patch

import main


class TestSelectorUnit5(unittest.TestCase):
    def test_se_conserva_unit4_y_se_agrega_unit5(self):
        with (
            patch.object(main, "st") as st,
            patch.object(main.dashboard_unit4, "panel_e") as panel_e,
            patch.object(main.dashboard_unit4, "panel_f") as panel_f,
            patch.object(main.dashboard_unit5, "panel_i") as panel_i,
            patch.object(main.dashboard_unit5, "panel_j") as panel_j,
        ):
            st.sidebar.radio.return_value = "Unit 4"
            main.main()
            self.assertEqual(st.sidebar.radio.call_args.args[1],
                             ["Unit 1", "Unit 2", "Unit 3", "Unit 4", "Unit 5"])
            panel_e.assert_called_once()
            panel_f.assert_called_once()
            panel_i.assert_not_called()
            panel_j.assert_not_called()
            st.divider.assert_called_once()

            st.divider.reset_mock()
            st.sidebar.radio.return_value = "Unit 5"
            main.main()
            panel_i.assert_called_once()
            panel_j.assert_called_once()
            st.divider.assert_called_once()
            self.assertEqual(panel_e.call_count, 1)
            self.assertEqual(panel_f.call_count, 1)


if __name__ == "__main__":
    unittest.main()
