# Bitácora Consolidada (`v1.0-final`) — Grupo 3: Rutas Mínimas

## 1. Identificación y trazabilidad
- **Identificador:** `AYDA-G3-RUTAS-MINIMAS-V1.0`
- **Línea / Algoritmos:** Rutas mínimas — **Dijkstra** (pesos `>= 0`, $O((V+E)\log V)$) y **Bellman-Ford** (pesos reales y detección de ciclos negativos alcanzables desde el origen, $O(V \cdot E)$).
- **Rama y etiqueta de entrega:** Rama `agente-v0.2` (partiendo de `v0.1-parte1` del 1 de diciembre de 2026) hacia la entrega consolidada etiquetada como **`v1.0-final`**.
- **Comando único reproducible:** `python make_all.py` (ejecuta en orden: `[1/3]` `pytest`, `[2/3]` `agent/agente_auditoria.py` en 2 iteraciones hacia `logs/auditoria_log.jsonl`, y `[3/3]` `experiments/experimento_completo.py`).
- **Python y dependencias fijadas:** Python `3.13.17` (`Windows 10`, CPU `Intel64 Family 6 Model 23 Stepping 10, GenuineIntel`, 2 núcleos); `pytest==9.2.0`, `hypothesis==6.170.27`, `networkx==3.7`, `matplotlib==3.11.2`, `numpy==2.2.6`. (Con registro previo del 1 de diciembre de 2026 en Windows 10, Python `3.13.14`, 4 núcleos, 7.9 GB RAM).
- **Declaración de IA y entorno aislado:** **Nivel B** · Semáforo **Ámbar** en apoyo de generación/estructuración (ver `logs/registro_ia.md`); todo código, prueba, métrica y conclusión fue revisado y validado por el Equipo 3 en entorno aislado (`aislado: true`, `red_habilitada: false`, `credenciales_externas: false`).
- **Entregables vinculados:** `report/informe_tecnico.pdf` (máximo 12 páginas sin anexos), `bitacora/bitacora_consolidada.md`, `logs/auditoria_log.jsonl`, `logs/registro_ia.md`, `experiments/` (`resultados_crudos.csv`, `resumen_experimento.json`, `grafica_comparativa_familias.png`), `ui/` (`app_visual.py`, `index.html`), etiqueta `v1.0-final` y video breve de respaldo de la ejecución.

---

## 2. Registro de iteraciones del agente (`proponer → ejecutar → verificar → corregir`)
- **Criterio de parada declarado:** `Detener cuando iteraciones >= 2, FN == 0 en mutantes y FP == 0 en base.`
- **Juicio humano (`delegado_a_ia: false`):** El equipo define las hipótesis, el criterio de parada, la incorporación de escenarios adversos y la aceptación final de resultados tras verificación determinista.

| Iteración | Hipótesis | Escenarios evaluados | Resultado en log (`VP / FP / FN` y parada) | Decisión humana y justificación |
| :--- | :--- | :--- | :--- | :--- |
| **1** | Los escenarios base (`E1_GRAFO_BASE`, `E2_DESCONECTADO`, `E3_PESO_NEGATIVO`, `E4_CICLO_NEGATIVO`) son suficientes para detectar los 6 mutantes sembrados sin falsos positivos. | `E1` a `E4` (4 escenarios) | **VP=6/6, FP=0, FN=0** (`parada_alcanzada: false`) | Aunque los 6 mutantes quedan marcados como `VP` en esta corrida, el criterio exige `iteraciones >= 2` y se decide incorporar escenarios adversos (`E5_CADENA_INVERSA_ADVERSA` y `E6_CICLO_PESO_CERO`) para forzar `|V|-1` relajaciones y validar casos límite adicionales. |
| **2** | Al incorporar una cadena dirigida de `|V|=6` con aristas en orden inverso (`E5_CADENA_INVERSA_ADVERSA`) y ciclo de suma cero (`E6_CICLO_PESO_CERO`), el evaluador atrapa los 6/6 mutantes manteniendo `FP=0`. | `E1` a `E6` (6 escenarios) | **VP=6/6, FP=0, FN=0** (`parada_alcanzada: true`) | **Criterio de parada alcanzado (`iteraciones >= 2`, `FN == 0`, `FP == 0`).** Resultados aceptados por el Equipo 3 tras verificación determinista independiente. |

---

## 3. Matriz de detección (Iteraciones 1 y 2 según `logs/auditoria_log.jsonl`)
| Mutante | Algoritmo | Tipo de error | Error sembrado | Iter. 1 | Iter. 2 | Escenarios detectores y evidencia (Iter. 2) |
| :--- | :--- | :--- | :--- | :---: | :---: | :--- |
| `M1_BF_SUTIL_V_MENOS_2` | Bellman-Ford | Sutil (frontera V-2) | Ejecuta `V-2` pasadas en lugar de `V-1` | **VP** | **VP** | `E4_CICLO_NEGATIVO`, `E5_CADENA_INVERSA_ADVERSA` |
| `M2_BF_SIN_CICLO` | Bellman-Ford | Directo | Omite detección de ciclo negativo | **VP** | **VP** | `E4_CICLO_NEGATIVO` (no lanzó `NegativeCycleError`) |
| `M3_BF_RELAJACION_INVERSA` | Bellman-Ford | Directo | Relaja con `>` en vez de `<` | **VP** | **VP** | `E1_GRAFO_BASE`, `E2_DESCONECTADO`, `E3_PESO_NEGATIVO`, `E5_CADENA_INVERSA_ADVERSA`, `E6_CICLO_PESO_CERO` |
| `M4_BF_SIN_PREV` | Bellman-Ford | Directo | No actualiza predecesores | **VP** | **VP** | `E1` a `E6` (validador determinista rechaza camino inválido, ej. hacia `'D'`) |
| `M5_DJ_NEGATIVOS` | Dijkstra | Directo | Acepta pesos negativos sin error | **VP** | **VP** | `E3_PESO_NEGATIVO` (no lanzó `NegativeWeightError`) |
| `M6_DJ_ORIGEN_1` | Dijkstra | Directo | Inicializa `dist[origen] = 1.0` | **VP** | **VP** | `E1_GRAFO_BASE`, `E2_DESCONECTADO`, `E5_CADENA_INVERSA_ADVERSA` (`dist['A'] = 1.0 != 0.0`) |
| Implementaciones base (`dijkstra`, `bellman_ford`) | Ambos | Control | Implementaciones correctas | **0 FP** | **0 FP** | Válidas en todos los escenarios aplicables; `validador_ciclo` válido (`suma=-5.0`). |

---

## 4. Matriz mínima de cobertura de pruebas (`pytest` — 26 pruebas aprobadas)
| Categoría | Escenario / Condición | Comportamiento esperado | Referencia en `tests/` |
| :--- | :--- | :--- | :--- |
| **Caso normal** | Grafo dirigido con pesos positivos | Distancias mínimas y rutas válidas | `test_ruta_valida_positiva` (`test_auditoria_mutantes.py`) |
| **Caso límite** | Pesos `0.0`; ciclo de suma `0.0`; ciclo negativo inalcanzable desde el origen | `dist=0.0`; no dispara error de ciclo negativo; `dist[X]=inf` | `test_limite_pesos_cero_dijkstra_y_bf`, `test_limite_ciclo_suma_cero_no_es_negativo`, `test_limite_ciclo_negativo_inalcanzable_desde_origen` |
| **Entrada vacía / mínima** | Grafo vacío `{}` y grafo de 1 nodo `{"A": {}}` | `{}` en vacío; `dist["A"]=0.0` en 1 nodo | `test_grafo_vacio`, `test_un_solo_nodo` (`test_rutas_minimas.py`) |
| **Entrada inválida** | Distancias alteradas, predecesor roto, origen `!= 0.0`, origen inexistente, arista negativa en Dijkstra, ciclo inválido | Validadores retornan `False`; Dijkstra lanza `NegativeWeightError` | Pruebas negativas de `validar_ruta_y_relajacion` y `validar_ciclo_negativo`; `test_dijkstra_falla_pesos_negativos` |
| **Caso adverso** | Cadena en orden inverso (`E5` y `adversa_cadena_inversa`) y grafos con ciclos no negativos | Fuerza `|V|-1` pasadas en Bellman-Ford; mantiene consistencia | `E5_CADENA_INVERSA_ADVERSA`, `test_propiedad_dijkstra_y_bf_en_grafos_con_ciclos` |
| **Mutante sutil** | `M1_BF_SUTIL_V_MENOS_2` (`V-2` pasadas) | Evaluado y detectado con respaldo de escenarios/validadores | `test_todos_los_mutantes_detectados_en_ciclo` |
| **Diferencial / Propiedad** | `Hypothesis` en DAGs/grafos con ciclos y contraste contra `NetworkX` (`seed=2026`) | Invariantes cumplidas y coincidencia numérica dentro de tolerancia | `test_propiedad_validador_en_dag_mixto`, `test_diferencial_bellman_ford_vs_networkx`, `test_prueba_diferencial_networkx` |

---

## 5. Casos de afirmaciones / salidas no verificables detectadas y corregidas
- **Caso 1 — Excepción falsa de ciclo negativo en `M1_BF_SUTIL_V_MENOS_2`:** En un borrador previo del mutante sutil (`V-2` pasadas), el bloque final lanzaba `NegativeCycleError` sobre grafos sin ciclos negativos, simulando una detección por error de ciclo inexistente. El equipo rechazó ese comportamiento, eliminó la excepción espuria del mutante sutil y verificó la detección mediante `validar_ruta_y_relajacion` y las pruebas negativas.
- **Caso 2 — Alcance de los escenarios iniciales frente a errores de frontera (`V-2` vs `V-1`):** Asumir que grafos pequeños con orden favorable bastan para exponer errores de frontera en Bellman-Ford es insuficiente cuando el grafo converge antes de `|V|-1` pasadas; por ello se incorporó `E5_CADENA_INVERSA_ADVERSA` en la Iteración 2 y la familia adversa en el experimento reproducible.

---

## 6. Estudio experimental reproducible (`experiments/experimento_completo.py`)
- **Parámetros:** `SEMILLA_BASE = 2026`, `REPETICIONES = 11` (tras *warm-up*) usando `time.perf_counter()`, reportando **mediana** y **rango intercuartílico (`IQR`)**.
- **Artefactos generados:** `experiments/resultados_crudos.csv`, `experiments/resumen_experimento.json` y `experiments/grafica_comparativa_familias.png`.
- **Resultados en el tamaño mayor (`|V|=800` o `|V|=784` en rejilla):**
  - *Aleatoria dispersa* (`|V|=800, |E|=3200`): Dijkstra mediana `3.6868 ms` (`IQR=0.3704`) vs. Bellman-Ford mediana `12.8977 ms` (`IQR=0.7337`) (`3.50x`).
  - *Estructurada rejilla* (`|V|=784, |E|=1762`): Dijkstra mediana `2.7930 ms` (`IQR=0.0539`) vs. Bellman-Ford mediana `4.1362 ms` (`IQR=0.0770`) (`1.48x`).
  - *Adversa cadena inversa* (`|V|=800, |E|=1198`): Dijkstra mediana `3.3911 ms` (`IQR=0.8939`) vs. Bellman-Ford mediana `581.2633 ms` (`IQR=76.9397`) (`171.41x`).
- **Límites de interpretación y conclusiones respaldadas:**
  - Las mediciones empíricas en un rango acotado de tamaños (`49..800`), una semilla base y una implementación en Python puro **no demuestran por sí solas una cota asintótica**; su valor es contrastar el comportamiento observado frente al análisis teórico y exponer cómo la parada temprana reduce el costo en grafos favorables mientras el orden adverso aproxima a Bellman-Ford al peor caso $O(V \cdot E)$.
  - En la defensa (`10 min` de exposición + `5 min` de preguntas), no se repite la presentación del martes: se presenta el sistema consolidado `v1.0-final`, la auditoría por invariantes y mutantes, y las conclusiones respaldadas por evidencia.

---

## 7. Evidencia de contribución individual y registro de IA
- **Registro de prompts y supervisión:** Ver `logs/registro_ia.md` (prompts guía de Nivel B / Ámbar, criterios aceptados y correcciones humanas).
- **Distribución de roles en el Equipo 3** *(completar nombres antes de entregar si se requiere listado nominal)*:

| Rol asignado (Guía del Proyecto) | Responsable / Evidencia en repositorio | Contribución principal |
| :--- | :--- | :--- |
| **1. Arquitecto del agente** | `agent/agente_auditoria.py`, `make_all.py` (commits `77fffab`, `4a55252`) | Diseño del ciclo de 2 iteraciones, entorno aislado y criterio de parada. |
| **2. Responsable de algoritmos y validadores** | `algorithms/ejercico_rutas_minimas.py`, `validators/validators.py` (commit `dbc8541`) | Implementación de Dijkstra/Bellman-Ford y validadores deterministas de relajación y ciclos. |
| **3. Responsable de pruebas y mutantes** | `mutants/mutants.py`, `tests/` (26 pruebas `pytest`, `Hypothesis`, `NetworkX`) | Banco de 6 mutantes (incluyendo `M1_BF_SUTIL_V_MENOS_2`), 9 pruebas negativas y contraste diferencial. |
| **4. Responsable de experimentos** | `experiments/experimento_completo.py`, CSV/JSON/PNG | Diseño de las 3 familias de grafos, 11 repeticiones, mediana/IQR y análisis de límites. |
| **5. Responsable de trazabilidad, IA e interfaz** | `logs/`, `bitacora/`, `report/`, `ui/` (`DionnerFigueras`, `rossdua`) | Bitácora consolidada, registro de prompts (`logs/registro_ia.md`), informe PDF y dashboard visual offline. |
