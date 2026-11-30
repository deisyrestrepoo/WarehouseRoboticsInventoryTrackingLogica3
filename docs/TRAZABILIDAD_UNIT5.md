# Trazabilidad — Unit 5, Tasks 5 y 6

## Punto de partida

- Fecha de trabajo: 30 de noviembre de 2026; Windows 11, PowerShell y Python 3.12 del `venv` del proyecto.
- Rama inicial: `feature/Task-6-unit-4-dashboard`, commit `0d4e3246ca044a368bf5a7afcf3c88086a6190e3`. No era ancestro de `develop` y `main.py` y README ya dependían de Unit 4. Se creó `feature/unit5-vecinos-dashboard` desde esa rama, sin modificar `main` ni `develop`.
- Estado inicial: `.graphify/` y `.graphifyignore` sin seguimiento, conservados. El grafo correspondía a `a046e29`, anterior al commit actual; se contrastaron los archivos directamente.
- `python -m pip check` no encontró dependencias rotas; `streamlit`, `pandas`, `matplotlib`, `numpy` y `plotly` estaban disponibles en `venv`. No se instalaron dependencias nuevas.
- Se revisaron README, `main.py`, dashboards de Units 1, 3 y 4 y los cuatro módulos de Unit 5. Los paneles existentes no se modificaron; G y H no existían.

## Datos y discrepancias comprobadas

- `data/chunks.json`: 1.000 chunks, 1.000 `chunk_id` únicos y 20 `robot_id` distintos. Cada vector tiene 102 valores; todos los conteos de shingles coinciden con k=3.
- `DistanceMeasures.construir_representaciones` ordena las 100 participaciones por bin, `avg_quantity` z-score y finalmente `low_stock_frac` z-score. Se elimina únicamente el último valor para coseno 101; la variante de bins usa los primeros 100.
- Las secuencias difieren en 998 de las 1.000 posiciones frente a `MinHashBanding.generar_chunks()`, que tiene otro esquema de ruido. `CosineLSH.construir_chunks` produce 1.239 chunks reales con `bins`, sin `cluster`. Por eso se lee el mismo archivo para los tres métodos.
- SHA-256 inicial de `data/chunks.json`: `2acfa4bb8a01a53a3761c5d501e6415668144cd62c477f95fab885eeb21ec240`; tras generar el archivo derivado seguía igual. No se ejecutó `DistanceMeasures.py`, cuyo `main` regenera ese archivo.
- `elegir_br()` devuelve un diccionario, no una tupla: `b=25`, `r=4`. `tabla_por_similitud` omite pares con Jaccard cero: el panel lo indica.

## Construcción

1. `NeighborComparison.py` reutiliza shingles, firmas MinHash, hiperplanos, bandas, coseno y LCS de los módulos existentes, sin Streamlit ni cambios a su lógica. Se indexa por `chunk_id`; se excluye la consulta y se desempata por identificador. LCS solo evalúa la unión de candidatos MinHash y coseno 101.
2. Las 50 consultas se obtienen con `random.Random(42).sample`. El control usa `Random(43)`: 200 sorteos de cinco otros chunks por consulta, sin reemplazo dentro de cada sorteo; se reutiliza el mismo control para todos los métodos.
3. Se detectaron **227 chunks con menos de cinco candidatos MinHash**: 100 con 0, 36 con 1, 40 con 2, 31 con 3 y 20 con 4. El usuario aprobó guardar listas de 0 a 5, en lugar de agregar vecinos fuera del índice. `guardar_vecinos` produce los 1.000 registros en `data/chunks_neighbors.json`; protege explícitamente la ruta original.
4. Overlap y precisión@5 usan denominador fijo cinco, aun con listas incompletas. La prueba de resultado solo incluye consultas con cinco vecinos y reporta el n de cada método; su control aleatorio usa esas mismas consultas.
5. Panel I usa selector, pestañas, bins compartidos, scores, ahorro y aviso de listas incompletas. Panel J muestra el diseño propio de Task 4 y valida separadamente el conjunto común; usa las funciones secuenciales de banding para evitar lanzar workers desde Streamlit en Windows. El índice y los resultados se cachean; la huella del archivo invalida las cachés dependientes de chunks.
6. `main.py` conserva Units 1–4 e incorpora Unit 5. El dashboard independiente tiene `main()`, título y configuración de página.

## Resultados recalculados

- Conjunto propio de Task 4: 37.771 candidatos de 499.500 pares; 22.832 verdaderos positivos de 22.994 pares con s ≥ 0,6, precisión 0,604485 y recall 0,992955. Hay 10.689 pares con s ≥ 0,8 y cero falsos negativos. En s=0,5–0,6: fracción empírica 0,872321 frente a media teórica 0,879323.
- `chunks.json`: 10.435 candidatos de 499.500; 794 de 802 pares con s ≥ 0,6 recuperados, precisión 0,076090 y recall 0,990025. Los 91 pares con s ≥ 0,8 se recuperan.
- Overlap@5 Jaccard–coseno 0,108; Jaccard–LCS 0,500; coseno–LCS 0,200; coseno–solo bins 0,136. Precisión@5 por cluster: 0,856, 0,992, 1,000 y 1,000, respectivamente para Jaccard, coseno, LCS y coseno bins.
- Outcome, diferencia vecinos menos azar: Jaccard −0,000378 ± 0,003589 (n=41); coseno 101 −0,020363 ± 0,003937 (n=50); LCS −0,003283 ± 0,002432 (n=50); coseno bins −0,001605 ± 0,002933 (n=50). Son errores estándar descriptivos, no pruebas causales. En coseno 101, `avg_quantity` puede aportar información indirecta de bajo stock. El README incluye medias, fracción de consultas más cercanas y discusión de desacuerdos.

## Pruebas y control de versiones

- Se añadieron pruebas de rankings sobre candidatos, desempates, exclusión de stock, LCS, control pareado, listas incompletas, serialización y validación; pruebas de Streamlit verifican ambos paneles y un chunk sin candidatos, y otra verifica el enrutamiento del selector.
- Se ejecutó `python -m unittest discover -s tests` antes de cada commit. Tras detectar y corregir una ruta relativa de `AppTest`, la suite pasó con 336 pruebas para los paneles y 337 para la integración.
- Con `streamlit run main.py --server.headless true --server.port 8505` se abrió Unit 5 en el navegador y se observó el Panel I con su selector y tabla. El desplazamiento automatizado no permitió inspeccionar visualmente el Panel J; su renderizado y sus métricas se verificaron mediante `AppTest`.
- Commits en orden: `952fa69` comparación y pruebas; `39212d9` datos y README Task 5; `445499d` Panel I; `97321df` Panel J; `9ad7f81` integración; último commit: documentación del dashboard y esta trazabilidad.
- No se hizo push. Para reproducir: `python unit5/NeighborComparison.py`, `python -m unittest discover -s tests` y `streamlit run main.py`. Para regenerar únicamente el derivado: `python -c "from unit5.NeighborComparison import guardar_vecinos; guardar_vecinos()"`.
