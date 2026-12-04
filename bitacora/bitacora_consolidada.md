# Bitácora Consolidada (`v1.0-final`) — Grupo 3: Rutas Mínimas

## 1. Identificación y trazabilidad
- **Identificador:** `AYDA-G3-RUTAS-MINIMAS-V1.0`
- **Línea / Algoritmos:** Rutas mínimas — **Dijkstra** (pesos `>= 0`, $O((V+E)\log V)$) y **Bellman-Ford** (pesos reales y detección de ciclos negativos alcanzables, $O(V \cdot E)$).
- **Repositorio y etiquetas:** Rama `agente-v0.2` -> consolidación `v1.0-final` (incluye avance previo `v0.1-parte1` del 1 de diciembre de 2026).
- **Comando único reproducible:** `python make_all.py` (ejecuta `pytest -v`, `agent/agente_auditoria.py` y `experiments/experimento_completo.py`).
- **Python y dependencias fijadas:** Python `3.13.17` (`Windows 10`, CPU `Intel64 Family 6 Model 23 Stepping 10, GenuineIntel`, 2 núcleos); `pytest==9.2.0`, `hypothesis==6.170.27`, `networkx==3.7`, `matplotlib==3.11.2`, `numpy==2.2.6`. (Medición piloto previa del 1 de diciembre en Windows 10, Python `3.13.14`, 4 núcleos, 7.9 GB RAM).
- **Disponibilidad de IA y semáforo:** **Nivel B** · Semáforo **Ámbar** en generación de código auxiliar, pruebas y estructuración documental (ver `logs/registro_ia.md`); todo código fue inspeccionado y verificado por el Equipo 3 en entorno aislado (`red_habilitada: false`, `credenciales_externas: false`).

---

## 2. Registro de iteraciones del agente (`proponer → ejecutar → verificar → corregir`)
**Criterio de parada declarado:** Detener cuando `iteraciones >= 2`, `FN == 0` en el banco de 6 mutantes y `FP == 0` en implementaciones base.

| Iteración | Hipótesis | Escenarios | Resultado (VP / FP / FN) | Decisión humana y justificación |
| :--- | :--- | :--- | :--- | :--- |
| **1** | Los escenarios base (`E1_GRAFO_BASE`, `E2_DESCONECTADO`, `E3_PESO_NEGATIVO`, `E4_CICLO_NEGATIVO`) bastan para detectar los 6 mutantes sin FP. | 4 iniciales | **VP=5, FP=0, FN=1** (`Parada=False`) | **Hipótesis refutada:** `M1_BF_SUTIL_V_MENOS_2` sobrevivió porque `E1_GRAFO_BASE` converge en menos de `|V|-1` pasadas. Se ordena proponer un escenario adverso en orden inverso. |
| **2** | Al añadir `E5_CADENA_INVERSA_ADVERSA` (`|V|=6`, aristas en orden inverso) y `E6_CICLO_PESO_CERO`, se detectan 6/6 mutantes manteniendo `FP=0`. | 6 refinados | **VP=6, FP=0, FN=0** (`Parada=True`) | **Criterio de parada alcanzado:** `M1` falla en `E5` por violación de relajación. Resultados aceptados tras verificación determinista. |

---

## 3. Matriz de detección (Iteración final)
| Mutante | Algoritmo | Tipo | Error sembrado | Iter. 1 | Iter. 2 | Evidencia determinista (Iter. 2) |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `M1_BF_SUTIL_V_MENOS_2` | Bellman-Ford | Sutil (frontera) | Ejecuta `V-2` pasadas en vez de `V-1` | **FN** | **VP** | `E5_CADENA_INVERSA_ADVERSA`: violación de relajación (`d[F]=inf > d[E]+1.0`). |
| `M2_BF_SIN_CICLO` | Bellman-Ford | Directo | Omite pasada `V` de detección de ciclo | **VP** | **VP** | `E4_CICLO_NEGATIVO`: no lanzó `NegativeCycleError`. |
| `M3_BF_RELAJACION_INVERSA` | Bellman-Ford | Directo | Relaja con `>` en vez de `<` | **VP** | **VP** | `E1_GRAFO_BASE`: excepción espuria / violación de relajación. |
| `M4_BF_SIN_PREV` | Bellman-Ford | Directo | No actualiza `predecesores` | **VP** | **VP** | `E1_GRAFO_BASE`: `Camino inválido hacia 'D': None`. |
| `M5_DJ_NEGATIVOS` | Dijkstra | Directo | Acepta aristas negativas sin error | **VP** | **VP** | `E3_PESO_NEGATIVO`: no lanzó `NegativeWeightError`. |
| `M6_DJ_ORIGEN_1` | Dijkstra | Directo | Inicializa `dist[origen] = 1.0` | **VP** | **VP** | `E1_GRAFO_BASE`: `Distancia del origen 'A' debe ser 0.0, se obtuvo 1.0`. |
| Implementaciones base (`dijkstra`, `bellman_ford`) | Ambos | Control | Implementaciones correctas | **0 FP** | **0 FP** | Validadas sin falsos positivos en todos los escenarios aplicables. |

---

## 4. Matriz mínima de cobertura de pruebas
| Tipo | Entrada / Condición | Expectativa | Resultado observado y referencia |
| :--- | :--- | :--- | :--- |
| **Caso normal** | Grafo dirigido con pesos positivos (`A->B->C->D`) | Distancias mínimas exactas y caminos válidos | Aprobado (`test_ruta_valida_positiva`, `test_auditoria_mutantes.py`). |
| **Caso límite** | Pesos `0.0`; ciclo de suma `0.0`; ciclo negativo inalcanzable | `dist=0.0`; sin error de ciclo negativo; `dist[X]=inf` | Aprobado (`test_limite_pesos_cero_dijkstra_y_bf`, `test_limite_ciclo_suma_cero_no_es_negativo`, `test_limite_ciclo_negativo_inalcanzable_desde_origen`). |
| **Entrada vacía/mínima** | Grafo `{}` y grafo de 1 nodo `{"A": {}}` | `{}` en vacío; `dist["A"]=0.0` en aislado | Aprobado (`test_grafo_vacio`, `test_un_solo_nodo` en `test_rutas_minimas.py`). |
| **Entrada inválida** | Salidas alteradas en validadores y arista negativa en Dijkstra | Validadores retornan `False`; Dijkstra lanza `NegativeWeightError` | Aprobado (5 negativas en validador 1, 4 en validador 2, `test_dijkstra_falla_pesos_negativos`). |
| **Caso adverso** | Cadena inversa `E5` (`|V|=6`) y experimento `|V|=50..800` | Fuerza `|V|-1` pasadas en BF (`O(VE)`) | Aprobado (`E5_CADENA_INVERSA_ADVERSA` en agente y `adversa_cadena_inversa` en `experimento_completo.py`). |
| **Mutante sutil** | `M1_BF_SUTIL_V_MENOS_2` (`V-2` pasadas) | Rechazado por violación de relajación en `E5` | Aprobado (`VP` en Iteración 2, `test_todos_los_mutantes_detectados_en_ciclo`). |
| **Diferencial** | Contraste contra `NetworkX` (`seed=42` y `seed=2026`) | Coincidencia hasta `1e-5` en pesos válidos | Aprobado (`test_prueba_diferencial_networkx` para Dijkstra y `test_diferencial_bellman_ford_vs_networkx` para BF). |

---

## 5. Caso real de afirmación falsa/no verificable rechazada
- **Caso 1 (Borrador previo en `v0.1`):** Un borrador inicial del mutante `V-2` lanzaba `NegativeCycleError` en un grafo sin ciclos negativos al final de `V-2` pasadas, y el evaluador lo contaba erróneamente como detección de mutante. El equipo lo detectó al revisar el código, corrigió `M1_BF_SUTIL_V_MENOS_2` para que incluya el chequeo real de ciclo y verificó con el validador determinista.
- **Caso 2 (Iteración 1 del agente `v1.0`):** La hipótesis inicial de que los escenarios base (`E1..E4`) bastaban para atrapar todos los mutantes fue **refutada** por el evaluador (`FN=1` en `M1_BF_SUTIL_V_MENOS_2`), obligando a diseñar el escenario adverso `E5_CADENA_INVERSA_ADVERSA` en la Iteración 2.

---

## 6. Estudio experimental reproducible (`experiments/`)
- **Configuración:** Semilla base `2026`, `11` repeticiones por punto con `time.perf_counter()` tras warm-up, reportando **mediana** y **rango intercuartílico (IQR)**.
- **Datos crudos y gráfica:** `experiments/resultados_crudos.csv`, `experiments/resumen_experimento.json` y `experiments/grafica_comparativa_familias.png`.
- **Resultados destacados (`|V|=800`):**
  - *Aleatoria dispersa* (`|E|=3200`): Dijkstra `3.4908 ms` (IQR `0.0613`) vs Bellman-Ford `12.6762 ms` (IQR `0.0848`) (`3.63x`).
  - *Estructurada rejilla* (`|V|=784, |E|=1762`): Dijkstra `2.7188 ms` (IQR `0.0497`) vs Bellman-Ford `4.1474 ms` (IQR `0.1950`) (`1.53x`).
  - *Adversa cadena inversa* (`|V|=800, |E|=1198`): Dijkstra `2.9358 ms` (IQR `0.0156`) vs Bellman-Ford `491.4683 ms` (IQR `12.3297`) (`167.41x`).
- **Limitaciones y conclusión respaldada:** La parada temprana oculta el costo cuadrático de Bellman-Ford en grafos aleatorios o topológicamente ordenados; solo la familia adversa evidencia el peor caso $O(V \cdot E)$. No se debe extrapolar la velocidad observada en grafos dispersos al peor caso general ni generalizar constantes entre distintos procesadores.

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
