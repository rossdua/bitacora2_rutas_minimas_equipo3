# Agente de Auditoría Algorítmica — Rutas Mínimas (`v0.1-parte1`)

Prototipo del **Producto 1** para el **Proyecto Integrador** (Equipo 3 — Maestría en TI, UNEG). Audita implementaciones de **Dijkstra** (pesos no negativos) y **Bellman-Ford** (pesos reales y detección de ciclos negativos) mediante validación determinista, pruebas con `unittest` y `Hypothesis`, pruebas diferenciales contra `NetworkX` y pruebas de mutación.

## Anatomía del agente
- **Generador:** `mutants/mutants.py` (6 mutantes, incluyendo el mutante sutil `M1_BF_SUTIL_V_MENOS_2`) y escenarios en `agent/agente_auditoria.py`.
- **Ejecutor:** `agent/agente_auditoria.py` y `tests/` en entorno local aislado (sin red ni credenciales externas).
- **Evaluador:** `validators/validators.py` (`validar_ruta_y_relajacion` y `validar_ciclo_negativo`), pruebas unitarias, propiedades (`Hypothesis`) y contraste con `NetworkX`.
- **Registro:** `logs/auditoria_log.jsonl`, `bitacora/bitacora_producto1.md`, `report/resumen_producto1.md` y etiqueta Git `v0.1-parte1`.
- **Juicio humano:** El Equipo 3 revisa y valida los hallazgos; la decisión técnica no se delega a la IA.

## Entorno y nivel de IA
- **Nivel de IA:** Ámbar (apoyo asistido revisado y verificado por el equipo).
- **Entorno aislado:** Sí (sin red ni credenciales externas).
- **Ambiente base:** Python 3.13.14 en Windows 10 (CPU 4 núcleos, 7.9 GB RAM).

## Ejecución rápida
Desde la raíz del proyecto:

```bash
python make_all.py