# Registro de Uso de IA y Prompts Guía — Grupo 3 (`v1.0-final`)

- **Nivel de disponibilidad declarado:** **Nivel B** (asistencia de IA revisada, inspeccionada y validada independientemente por el equipo).
- **Semáforo de uso:** **Ámbar**.
- **Entorno de ejecución:** 100% local y aislado (`red_habilitada: false`, `credenciales_externas: false` durante pruebas, agente y experimentos).
- **Regla de control:** Ninguna decisión de aceptación, rechazo, interpretación algorítmica o criterio de parada fue delegada a la IA (`delegado_a_ia: false`).

---

## Bitácora de Prompts de Guía / Asistencia

| # | Fase | Propósito de la consulta (guía) | Prompt guía utilizado | Qué aceptó, corrigió o rechazó el equipo |
| :---: | :--- | :--- | :--- | :--- |
| **1** | Validadores y casos límite | Verificar qué invariantes matemáticos mínimos deben comprobarse en rutas mínimas. | *"¿Qué condiciones necesarias y suficientes debe verificar un validador determinista de Dijkstra y Bellman-Ford para detectar rutas o predecesores alterados sin depender de una sola prueba fija?"* | El equipo implementó `validar_ruta_y_relajacion` y `validar_ciclo_negativo` en `validators/validators.py` y escribió 9 pruebas negativas (`5` + `4`) para comprobar que rechazan salidas manipuladas. |
| **2** | Pruebas basadas en propiedades | Orientación para evitar ciclos negativos al generar grafos aleatorios en `Hypothesis`. | *"¿Cómo diseñar una estrategia de Hypothesis que genere grafos dirigidos con pesos positivos y negativos (DAGs) para validar Bellman-Ford sin provocar ciclos negativos no deseados?"* | Se adoptó la estrategia `dag_con_pesos_mixtos` y `grafo_con_ciclos_no_negativos` en `tests/test_auditoria_mutantes.py`, verificando además contraste diferencial contra `NetworkX`. |
| **3** | Análisis de falso negativo (`M1`) | Diagnosticar por qué un mutante sutil sobrevivía a los escenarios base. | *"Si una implementación de Bellman-Ford ejecuta V-2 pasadas en lugar de V-1, ¿qué estructura de grafo y orden de aristas garantiza que falle la última relajación?"* | El equipo diseñó `E5_CADENA_INVERSA_ADVERSA` en `agent/agente_auditoria.py` y `generar_adversa_cadena_inversa` en `experiments/experimento_completo.py`, elevando la detección de `5/6` a `6/6` (`FN=0`). |
| **4** | Revisión de caso espurio | Detectar una excepción falsa en el borrador inicial del mutante `V-2`. | *"Al revisar un mutante que ejecuta V-2 pasadas pero conserva el chequeo final de ciclos negativos, ¿por qué lanza `NegativeCycleError` en un DAG sin ciclos?"* | El equipo confirmó el error de diseño del borrador, documentó el hallazgo en `bitacora_consolidada.md` (Sección 5) y verificó los escenarios con el validador determinista. |
| **5** | Entorno reproducible | Resolver error de carga DLL de `numpy` en Windows sobre CPU sin SSE4.2. | *"Al ejecutar `experiments/experimento_completo.py` falla `import matplotlib` con `WinError 1114` en `_multiarray_umath` de `numpy==2.4.6` en un procesador Pentium E5400. ¿Qué versión compatible con `matplotlib==3.11.2` evita este fallo?"* | El equipo verificó compatibilidad con `numpy==2.2.6`, fijó la versión en `requirements.txt` y re-ejecutó `make_all.py` completo verificando las 26 pruebas y la generación de gráficas. |
| **6** | Interfaz visual de auditoría | Mejorar contraste, trazado paso a paso y presentación de evidencias en `ui/`. | *"Sugiere mejoras de usabilidad y contraste claro en `ui/index.html` para mostrar el paso a paso de Dijkstra/Bellman-Ford, los certificados deterministas y la matriz de mutantes en vivo sin depender de red externa."* | El equipo integró el dashboard offline en `ui/app_visual.py` y `ui/index.html`, comprobando manualmente cada endpoint local y las pruebas de `pytest`. |
