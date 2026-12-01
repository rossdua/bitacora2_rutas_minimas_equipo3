# Bitácora Producto 1 (v0.1-parte1) — Rutas Mínimas

## 1. Identificación y ciclo del agente
- **Línea / Algoritmos:** Rutas mínimas — Dijkstra (comparación, pesos >= 0) y Bellman-Ford (núcleo de auditoría profunda, pesos reales y detección de ciclos negativos).
- **Ciclo:** `proponer -> ejecutar -> verificar -> corregir` (Iteración 1 registrada en `logs/auditoria_log.jsonl`).
- **Criterio de parada (Producto 1):** Ejecutar suite de pruebas, evaluar los 6 mutantes con validadores deterministas y registrar el log JSONL con entorno aislado y nivel de IA declarado.
- **Comando único:** `python make_all.py`.

## 2. Anatomía del agente
- **Generador:** `mutants/mutants.py` (6 mutantes, incluyendo el mutante sutil `M1_BF_SUTIL_V_MENOS_2`) y escenarios en `agent/agente_auditoria.py`.
- **Ejecutor:** `agent/agente_auditoria.py` y `tests/` ejecutados localmente en entorno aislado (sin red ni credenciales externas).
- **Evaluador:** `validators/validators.py` (`validar_ruta_y_relajacion` y `validar_ciclo_negativo`), pruebas unitarias, `Hypothesis` y comparaciones diferenciales contra `NetworkX`.
- **Registro:** `logs/auditoria_log.jsonl`, `bitacora/bitacora_producto1.md` y control de versiones Git (`v0.1-parte1`).
- **Juicio humano:** A cargo del Equipo 3; los resultados automatizados se interpretan y validan humanamente sin delegar decisiones a la IA.

## 3. Declaración de IA y entorno
- **Nivel de IA:** Ámbar (apoyo asistido revisado y verificado por el equipo).
- **Semáforo:** Ámbar.
- **Entorno aislado:** Sí (sin red ni credenciales en las ejecuciones del agente/pruebas).
- **Ambiente de medición preliminar:** Windows 10, CPU Intel64 Family 6 Model 158 Stepping 9 (4 núcleos), RAM 7.9 GB, Python 3.13.14.

## 4. Medición preliminar (Bitácora II)
- Topologías con `|E| ≈ 4|V|`, `seed=42`, pesos en `[1, 50]`, mediana de 15 repeticiones con `time.perf_counter()`:
  - `|V|=50, |E|=200`: Dijkstra `0.1429 ms`, Bellman-Ford `0.5984 ms` (`4.19x`).
  - `|V|=150, |E|=600`: Dijkstra `0.4816 ms`, Bellman-Ford `1.3196 ms` (`2.74x`).
  - `|V|=300, |E|=1200`: Dijkstra `0.8982 ms`, Bellman-Ford `2.7393 ms` (`3.05x`).
  - `|V|=600, |E|=2400`: Dijkstra `1.6616 ms`, Bellman-Ford `7.6078 ms` (`4.58x`).
- **Límite de interpretación:** Medición preliminar en tamaños pequeños/medianos con un solo régimen de densidad/pesos; se ampliará en el Producto 2.

## 5. Caso de afirmación / salida no verificable detectada
- **Caso:** En un borrador previo del mutante `V-2` sobre un grafo sin ciclos negativos, el bloque final lanzaba `NegativeCycleError` y el evaluador lo contaba como detección aun sin existir un ciclo negativo real.
- **Detección y corrección:** Se corrigió el mutante sutil (`M1_BF_SUTIL_V_MENOS_2`) para que no lance excepciones falsas de ciclo negativo y se verificó mediante `validar_ruta_y_relajacion` y las pruebas negativas en `tests/`.