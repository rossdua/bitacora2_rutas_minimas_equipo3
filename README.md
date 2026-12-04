# Agente de Auditoría Algorítmica — Rutas Mínimas (`v1.0-final`)

Proyecto Integrador (Grupo 3 — Maestría en TI, UNEG). Audita implementaciones de **Dijkstra** (pesos no negativos) y **Bellman-Ford** (pesos reales y detección de ciclos negativos) mediante un agente de auditoría algorítmica con validadores deterministas, pruebas con `pytest` y `Hypothesis`, contraste diferencial contra `NetworkX`, banco de mutantes y experimentación reproducible.

## Anatomía del agente
- **Generador:** `mutants/mutants.py` (6 mutantes, incluyendo el mutante sutil `M1_BF_SUTIL_V_MENOS_2`) y escenarios evolutivos en `agent/agente_auditoria.py` (Iteración 1 base + Iteración 2 adversa).
- **Ejecutor:** `agent/agente_auditoria.py` y `tests/` en entorno local aislado (`red_habilitada: false`, `credenciales_externas: false`).
- **Evaluador:** `validators/validators.py` (`validar_ruta_y_relajacion` y `validar_ciclo_negativo`), `pytest`, `Hypothesis` y pruebas diferenciales contra `NetworkX`.
- **Registro:** `logs/auditoria_log.jsonl`, `logs/registro_ia.md`, `bitacora/bitacora_consolidada.md`, `report/informe_tecnico.pdf` y etiqueta Git `v1.0-final`.
- **Juicio humano:** A cargo del Equipo 3; ninguna decisión técnica se delega a la IA.

## Nivel de IA y entorno
- **Disponibilidad de IA declarada:** **Nivel B** (asistencia de IA revisada, inspeccionada y verificada independientemente por el equipo).
- **Semáforo de uso:** **Ámbar**.
- **Entorno aislado:** Sí (sin red ni credenciales externas durante pruebas, agente y experimentos).
- **Dependencias fijadas:** Ver `requirements.txt` (`pytest==9.2.0`, `hypothesis==6.170.27`, `networkx==3.7`, `matplotlib==3.11.2`, `numpy==2.2.6`).

## Instalación y ejecución desde clon limpio
```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python make_all.py
```

El comando único `make_all.py` reproduce en secuencia:
1. Suite completa de 26 pruebas con `pytest` (`unittest`, negativas, `Hypothesis` y diferenciales).
2. Ciclo completo del agente de auditoría (2 iteraciones registradas en `logs/auditoria_log.jsonl`).
3. Experimento reproducible en 3 familias de grafos (`experiments/resultados_crudos.csv`, `experiments/resumen_experimento.json` y `experiments/grafica_comparativa_familias.png`).

## Estructura del repositorio
- `agent/` — generador, ejecutor, ciclo de 2 iteraciones y criterio de parada.
- `algorithms/` — implementaciones de referencia (`dijkstra`, `bellman_ford`, `reconstruir_ruta`).
- `mutants/` — banco de 6 mutantes sembrados.
- `validators/` — validadores deterministas y certificados.
- `tests/` — suite `pytest` (unitarias, negativas, `Hypothesis` y diferenciales).
- `experiments/` — scripts reproducibles, datos crudos y gráficas.
- `logs/` — registro JSONL de iteraciones del agente y bitácora de prompts (`registro_ia.md`).
- `ui/` — interfaz web local (100% offline) para cálculo paso a paso, certificados y auditoría de mutantes (`ui/app_visual.py`).
- `bitacora/` — avance Producto 1 y bitácora consolidada final.
- `report/` — informe técnico PDF (`v1.0-final`) y guía de defensa.
