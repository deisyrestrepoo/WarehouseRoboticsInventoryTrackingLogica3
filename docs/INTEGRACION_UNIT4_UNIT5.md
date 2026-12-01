# Registro de integración — Units 4 y 5

## Contexto

- Fecha: 30 de noviembre de 2026; Windows 11, PowerShell.
- Base: `develop` en `a046e29`, igual a `origin/develop` tras `git fetch origin` (`git rev-list --left-right --count develop...origin/develop`: `0 0`).
- Rama de integración: `integracion/unit4-unit5`.
- Unit 4: `feature/Task-6-unit-4-dashboard`, cabeza `0d4e324`.
- Unit 5: `feature/unit5-vecinos-dashboard`, cabeza `d49398c`.
- `git merge-base --is-ancestor feature/Task-6-unit-4-dashboard feature/unit5-vecinos-dashboard` devolvió 0: Unit 5 partía de Unit 4.
- Merges explícitos: `b2a4c14` (Unit 4) y `df17f61` (Unit 5).

## Conflictos y decisiones

Ambos merges terminaron sin conflictos; no hubo archivos en conflicto ni resoluciones manuales. `main.py` conserva los imports y el selector de las cinco unidades; Unit 4 llama a E y F y Unit 5 a I y J, con un separador entre cada par.

Con autorización del usuario se conservaron las rutas reales: la trazabilidad de Unit 4 está en `TRAZABILIDAD_UNIT4.md`, no en `docs/TRAZABILIDAD_UNIT4.md`; `unit4/DashboardData.py` no existe en la rama integrada, que incluye `dashboard_unit4_benchmark.py`. El README se actualizó para reflejar las cinco unidades, sus estados, las trazabilidades y un índice de navegación.

## Verificaciones

- `python -m unittest discover -s tests`: **337 pruebas, OK**, en 57,960 s; se observaron advertencias de Streamlit por ejecución fuera de su runtime. El resultado final fue confirmado por el usuario desde la terminal.
- `python -c "import main, dashboard_unit1, dashboard_unit2, dashboard_unit3, dashboard_unit4, dashboard_unit5"`: código 0; advertencias de Streamlit fuera del runtime.
- `python unit5/NeighborComparison.py`: código 0, confirmado por el usuario desde la terminal. Se procesaron 1.000 chunks con 25 bandas de 4 filas; se obtuvieron 10.435 candidatos entre 499.500 pares y recall 0,9900 para Jaccard ≥ 0,6.
- Outcome, diferencia media vecinos menos azar: Jaccard −0,000378 (n=41, error estándar 0,003589); coseno 101 −0,020363 (n=50, 0,003937); LCS −0,003283 (n=50, 0,002432); coseno solo bins −0,001605 (n=50, 0,002933). El resultado es descriptivo, no causal; coseno 101 conserva `avg_quantity`, que puede aportar información indirecta sobre el bajo stock.
- Conteo de `data/chunks_neighbors.json`: 1.000 registros, 227 con menos de cinco vecinos. El JSON no contiene un campo `n_candidatos`; el dashboard muestra los candidatos examinados.
- `streamlit run main.py --server.headless true`: servidor iniciado en `http://localhost:8501`. En el navegador se seleccionaron Units 1 a 5 y se observó contenido sin errores visibles ni registros nuevos en la consola del navegador. Se vieron los paneles iniciales, incluido E con su gráfica e I con el selector de chunk. El desplazamiento automatizado no permitió inspeccionar visualmente los paneles F y J; la suite incluye pruebas de los dashboards.
- Revisión visual pendiente: ejecutar `streamlit run main.py`, abrir Unit 4 y desplazarse hasta el Panel F; abrir Unit 5 y desplazarse hasta el Panel J. Comprobar que ambos se muestran sin errores y probar sus controles.
- Archivos presentes: `dashboard_unit4.py`, `dashboard_unit5.py`, `dashboard_unit4_benchmark.py`, `unit5/NeighborComparison.py`, `data/chunks_neighbors.json`, `TRAZABILIDAD_UNIT4.md`, `docs/TRAZABILIDAD_UNIT5.md`, `tests/test_dashboard_unit4.py`, `tests/test_dashboard_unit5.py`, `tests/test_neighbor_comparison.py` y `tests/test_selector_unit5.py`. Las dos rutas esperadas ausentes se indican en la sección anterior.
- `git grep -n -I -E '^(<<<<<<< |=======|>>>>>>> )' HEAD --`: sin marcadores en los archivos versionados.
- `git status --short` y `git diff --stat` tras las ejecuciones: sin cambios versionados; únicamente `.graphify/` y `.graphifyignore` sin seguimiento, excepciones autorizadas. La posterior edición intencional de `README.md` y este registro se confirman en la rama de integración.
- Las comparaciones con `develop` no incluyen cambios en `data/chunks.json`, `data/nodes.json`, `data/edges.json` ni `data/distance_measures.png`; `data/chunks_neighbors.json` es un archivo derivado añadido intencionalmente.
