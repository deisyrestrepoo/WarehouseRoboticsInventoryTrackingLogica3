"""
Selector de dashboards.
Ejecutar con: streamlit run main.py
"""
import streamlit as st

import dashboard_unit1
import dashboard_unit2
import dashboard_unit3
import dashboard_unit4
import dashboard_unit5


def main():
    st.set_page_config(page_title="Warehouse Robotics — Dashboards", layout="wide")

    st.sidebar.title("Warehouse Robotics")
    unidad = st.sidebar.radio("Elegir dashboard", ["Unit 1", "Unit 2", "Unit 3", "Unit 4", "Unit 5"])

    if unidad == "Unit 1":
        dashboard_unit1.panel_a()
        dashboard_unit1.panel_b()
        st.divider()
        dashboard_unit1.panel_c()
    elif unidad == "Unit 2":
        dashboard_unit2.panel_a()
        st.divider()
        dashboard_unit2.panel_b()
        st.divider()
        dashboard_unit2.panel_c()
    elif unidad == "Unit 3":
        dashboard_unit3.panel_a()
        st.divider()
        dashboard_unit3.panel_d()
    elif unidad == "Unit 4":
        dashboard_unit4.panel_e()
        st.divider()
        dashboard_unit4.panel_f()
    else:
        dashboard_unit5.panel_i()
        st.divider()
        dashboard_unit5.panel_j()


if __name__ == "__main__":
    main()
