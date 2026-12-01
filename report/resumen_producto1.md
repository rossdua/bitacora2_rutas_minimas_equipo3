# Resumen Ejecutivo — Producto 1 (`v0.1-parte1`)

## 1. Alcance y estado
- **Línea algorítmica:** Rutas mínimas — **Dijkstra** (comparación con pesos >= 0) y **Bellman-Ford** (auditoría de pesos reales y ciclos negativos).
- **Ciclo ejecutado:** `proponer -> ejecutar -> verificar -> corregir` (Iteración 1 registrada en `logs/auditoria_log.jsonl`).
- **Estado:** Operativo para `v0.1-parte1` en entorno aislado (`red_habilitada: false`, `credenciales_externas: false`), con nivel de IA **Ámbar** y supervisión humana del Equipo 3.

## 2. Resultados de verificación y mutación
- **Suite de pruebas:** 22 pruebas ejecutadas con `unittest` (`OK`), cubriendo casos base, bordes, propiedades, pruebas diferenciales con `NetworkX` y escenarios de fallo.
- **Pruebas de mutación:** **6/6 mutantes detectados** (`VP: 6`, `FP: 0`, `FN: 0`), incluyendo `M1_BF_SUTIL_V_MENOS_2` (`d[F]=inf > d[E]+1.0=5.0` en `grafo_cadena_larga`), `M2_BF_SIN_CICLO`, `M3_BF_RELAJACION_INVERSA`, `M4_BF_SIN_PREV`, `M5_DJ_NEGATIVOS` y `M6_DJ_ORIGEN_1`.

## 3. Medición preliminar de rendimiento
Topologías con `|E| ≈ 4|V|`, `seed=42`, pesos en `[1, 50]`, mediana de 15 repeticiones con `time.perf_counter()` (Python 3.13.14, Windows 10):

| Topología | Dijkstra | Bellman-Ford | Relación BF / DJ |
| :--- | :--- | :--- | :--- |
| `|V|=50, |E|=200` | `0.1429 ms` | `0.5984 ms` | `4.19x` |
| `|V|=150, |E|=600` | `0.4816 ms` | `1.3196 ms` | `2.74x` |
| `|V|=300, |E|=1200` | `0.8982 ms` | `2.7393 ms` | `3.05x` |
| `|V|=600, |E|=2400` | `1.6616 ms` | `7.6078 ms` | `4.58x` |

*Nota:* Medición preliminar acotada a tamaños pequeños/medianos y un único régimen; se ampliará en el Producto 2 (`v1.0`).