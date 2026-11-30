# Trazabilidad — Unit 4, Task 6

## Estado inicial y alcance

- Rama inicial: `develop`, commit `a046e29`; había `.graphify/` y `.graphifyignore` sin seguimiento, que no se modificaron.
- Rama creada: `feature/Task-6-unit-4-dashboard`.
- Se revisaron `README.md`, `main.py`, los dashboards de Unit 1 y 3 y los cinco módulos de `unit4/`. La base real contiene los paneles A–D repartidos entre los dashboards existentes; no se modificaron.
- Las dependencias de `requirements.txt` ya estaban instaladas en `venv`; `pip check` no encontró conflictos. No se agregaron dependencias.
- El enunciado de control de versiones recibido terminaba en «Crea una rama»; se eligió el nombre anterior siguiendo la convención observada.

## Construcción

- Panel E: `ParallelEfficiency.experimento` entrega `factor`, `n_scans`, `p`, `tiempo_s`, `speedup` y `eficiencia`. Se ejecuta con factores 1 y 20, P = 1, 2, 4, 8 y cinco repeticiones. Un ejecutor independiente usa un directorio temporal y aísla los procesos hijos de Streamlit en Windows. Los tiempos estables son los utilizados por el módulo existente; no se modificó su lógica.
- `CostAnalysis.ejecutar(factores=(1, 2, 4), factor_validacion=None)` aporta shuffle de agregación y de todas las iteraciones de K-Means con y sin combiner. Se suman los registros o bytes de ambos jobs; KiB = bytes / 1024. Este experimento genera datos crecientes, mientras el de paralelismo repite el dataset.
- Panel F: `MapReducePipeline.ejecutar_pipeline(scans, workers=1)` produce nodos con `in_move_count`, `out_move_count` y `low_stock_frac`, calculada sobre llegadas y redondeada a cuatro decimales. La tasa de referencia es la fracción de todos los scans con `is_low_stock`; un bin con llegadas es crítico si su fracción es estrictamente mayor.
- `MapReduceAlgorithm.ejecutar` devuelve `skus`, `asignaciones` y `etiquetas` para los clusters de SKU. Para asociarlos a cada bin se cuenta el cluster de los SKU de sus scans en bajo stock, con multiplicidad de scans; se muestran todos los empatados. No es una clasificación intrínseca del bin. Estos conteos incluyen primeros scans de robot, a diferencia de la fracción por llegadas.
- Los cálculos se cachean con `st.cache_data`. Los paneles se conectaron al selector sin duplicar ni cambiar los paneles existentes.

## Resultados recalculados

- 10.000 scans, 100 bins; tasa global de scans en bajo stock: 0,1241. Con el criterio anterior hay **50 bins críticos**.
- Entre los 99 bins con al menos un scan en bajo stock, `Counter.most_common(1)` da dominante `critico` en 97; `bin_88` tiene empate 2–2 entre `critico` y `rotacion rapida` y `bin_40` tiene 2 frente a 3. El dashboard muestra los empates en lugar de resolverlos por orden de aparición. Los 50 bins críticos tienen dominante `critico`, sin empates.
- `bin_79`: `low_stock_frac` = 0,30; 40 llegadas y 40 salidas. La suma de ambos es 80 incidencias de movimiento, no 80 llegadas; se registran 40 scans en el bin.
- La tasa ponderada con las fracciones redondeadas de los nodos es aproximadamente 0,1243, distinta de la tasa de todos los scans, porque se excluyen los primeros scans por robot y existe redondeo. Con ambas referencias se obtienen 50 bins críticos en este dataset.
- CostAnalysis, agregación SKU a 1x: 10.000 registros sin combiner y 6.243 con él. K-Means con combiner a 4x produjo 285 registros en 12 iteraciones (23,75 por iteración), aunque el README existente presenta 24 redondeados.
- Medición independiente de Task 5 en esta máquina (14 núcleos lógicos): 1x con P = 1/2/4/8, speedup 1,00/1,27/0,72/0,55; 20x, 1,00/5,03/6,34/6,74. La superlinealidad observada es una medición sensible al sistema y no prueba una ganancia garantizada; el benchmark tardó unos 17,5 s. El hash por robot y los tiempos pueden variar entre ejecuciones.

## Verificación

- `python -m py_compile dashboard_unit4.py main.py`: sin errores.
- `python -m unittest discover -s tests -p "test_dashboard_unit4.py" -v`: 3 pruebas aprobadas, incluyendo datos reales, empates, ausencia de llegadas y shuffle.
- El primer intento con `AppTest` usó una ruta relativa incorrecta. Las siguientes pruebas detectaron advertencias de procesos hijos en Windows; se aisló la ejecución del benchmark en `dashboard_unit4_benchmark.py`. Con ese cambio, `AppTest` confirmó la selección Unit 4, los dos paneles, tres gráficos, 50 bins críticos y el cambio de registros a KiB sin excepciones. Un intento previo de cambiar la unidad seleccionó por error el radio de la barra lateral; la prueba corregida pasó.
