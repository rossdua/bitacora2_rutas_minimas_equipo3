# Guía de Exposición, Video de Respaldo y Defensa — Producto 3 (Grupo 3)
**Orden de exposición:** G7 → G1 (Grupo 3 expone quinto) · **Tiempo:** 10 min exposición + 5 min preguntas.

## 1. Estructura recomendada de la exposición (10 min)
1. **Síntesis y cambios desde el martes (1 min):**
   - Evolución de `v0.1-parte1` (1 iteración, medición piloto) a `v1.0-final` (2 iteraciones registradas en `logs/auditoria_log.jsonl`, `pytest`, 3 familias experimentales y análisis crítico).
2. **Demo de extremo a extremo (3 min):**
   - Ejecutar `python make_all.py` (o `.venv/bin/python make_all.py`):
     - `[1/3]` 26 pruebas `pytest` (positivas, ≥4 negativas por validador, `Hypothesis`, diferenciales vs `NetworkX`).
     - `[2/3]` Agente: mostrar **Iteración 1** (`VP=5/6, FN=1` donde sobrevive `M1_BF_SUTIL_V_MENOS_2`) → **Iteración 2** (`VP=6/6, FP=0, FN=0` al añadir `E5_CADENA_INVERSA_ADVERSA`).
     - `[3/3]` Experimento reproducible y gráfica `experiments/grafica_comparativa_familias.png`.
3. **Matriz de detección y hallazgo instructivo (2 min):**
   - Explicar por qué `M1_BF_SUTIL_V_MENOS_2` fue `FN` en la Iteración 1 y cómo el escenario adverso lo atrapó en la Iteración 2.
   - Recordar el caso real rechazado del borrador previo (excepción espuria `NegativeCycleError`).
4. **Resultados experimentales y límites (2 min):**
   - Contraste clave en `|V|=800`: en aleatoria dispersa (`4.88 ms` BF vs `1.81 ms` DJ) y rejilla (`1.64 ms` vs `1.38 ms`) la parada temprana oculta el costo cuadrático; en cadena inversa adversa Bellman-Ford sube a `183.77 ms` (~`113x` más lento que Dijkstra).
   - **Qué NO permiten concluir:** cotas universales fuera del rango medido o constantes en otros lenguajes/hardware.
5. **Análisis crítico Unidad 5, conclusiones y contribución (2 min):**
   - Riesgo de sobreajuste en escenarios ingenuos, alcance del certificado de relajación, y papel del juicio humano (Nivel B, Ámbar, `delegado_a_ia: false`).

## 2. Guion rápido para el video de respaldo (~3 min)
1. Mostrar `git status` limpio y etiqueta `v1.0-final`.
2. Correr `.venv/bin/python make_all.py` completo en terminal.
3. Abrir brevemente `logs/auditoria_log.jsonl` (mostrando las 2 líneas de iteración) y `experiments/grafica_comparativa_familias.png`.
