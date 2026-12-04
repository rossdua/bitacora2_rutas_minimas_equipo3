# Guía de Exposición, Guion para 5 Personas (10 min) y Defensa — Producto 3 (Grupo 3)
**Orden de exposición:** G7 → G1 (Grupo 3 expone quinto) · **Tiempo:** **10 min exposición + 5 min preguntas**.

---

## 1. Guion para 5 personas (10 minutos exactos · ~2 min c/u)

| Persona | Bloque del Producto 3 (PDF) | Apoyo visual en pantalla | Tiempo |
| :--- | :--- | :--- | :---: |
| **Persona 1** | Síntesis desde el martes, alcance y anatomía del agente | Láminas + `README.md` / `logs/registro_ia.md` | **1:30** |
| **Persona 2** | Demo en vivo (Parte 1): Cálculo, prueba matemática y selección de motor | Interfaz web `http://127.0.0.1:8765` (Pestaña 1) | **2:30** |
| **Persona 3** | Demo en vivo (Parte 2) + Matriz VP/FP/FN y hallazgo `M1_BF_SUTIL_V_MENOS_2` | Pestaña 2 (`Auditoría de Defectos`) + `make_all.py` | **2:30** |
| **Persona 4** | Resultados experimentales, reproducibilidad y lo que NO permiten concluir | Pestaña 3 (`Reproducibilidad`) + `grafica_comparativa_familias.png` | **2:00** |
| **Persona 5** | Análisis crítico Unidad 5, valor empresarial, juicio humano y límites | Pestaña 3 / Láminas 4–5 | **1:30** |

---

### Persona 1 — Síntesis desde el martes y arquitectura (0:00 – 1:30)
> "Buenos días. Somos el Grupo 3 (Rutas Mínimas: **Dijkstra** y **Bellman-Ford**). Un programa convencional solo calcula una ruta; nuestro **Agente de Auditoría Algorítmica** además demuestra matemáticamente si el resultado es válido, atrapa implementaciones defectuosas y genera evidencia reproducible.
>
> Respecto al avance del martes (`v0.1-parte1`), para esta entrega final (`v1.0-final`) completamos:
> 1. El ciclo completo de **2 iteraciones** con parada alcanzada (`VP=6/6, FP=0, FN=0`).
> 2. La suite ampliada a **26 pruebas deterministas** (`pytest`, `Hypothesis` y contraste diferencial contra `NetworkX`).
> 3. El estudio experimental en **3 familias de grafos** y una interfaz visual offline para inspección en vivo.
>
> La arquitectura cumple los cinco componentes: **Generador** (`mutants.py` y escenarios evolutivos), **Ejecutor** aislado sin red externa, **Evaluador** (`validar_ruta_y_relajacion` y `validar_ciclo_negativo`), **Registro** (`auditoria_log.jsonl`, `registro_ia.md`, etiqueta `v1.0-final`) y **Juicio humano** del equipo bajo **Nivel B / Ámbar** (`delegado_a_ia: false`). Doy pase a [Persona 2] con la demostración en vivo."

### Persona 2 — Demo en vivo: Cálculo correcto y demostración matemática (1:30 – 4:00)
*Acciones: En `http://127.0.0.1:8765` (Pestaña 1), pulsar **`▶ Calcular Ruta`** en `Red Vial Real (km)`, señalar el **Certificado Matemático**, cambiar un peso (`192 → 260`) y mostrar `Bellman-Ford: Bonos ($)` + `Alerta: Ciclo Negativo`.*
> "En la interfaz en vivo respondemos las dos primeras preguntas: ¿resuelve correctamente y puede demostrarlo matemáticamente?
>
> En este caso vial real (`Caracas → Barquisimeto`), al pulsar **Calcular Ruta**, el agente selecciona **Dijkstra** por tener pesos no negativos y muestra paso a paso cómo evalúa cada tramo hasta hallar **`Caracas → Maracay → Valencia → Barquisimeto = 355 km`**, ahorrando **22 km (5.8%)** frente a la vía alternativa de `377 km`.
>
> A la izquierda está la prueba formal del **Certificado Matemático Determinista**: `dist[origen] = 0`, todas las aristas alcanzables verificadas con **0 violaciones de relajación** (`d[v] ≤ d[u] + w`) y coincidencia exacta contra `NetworkX`. Si modifico un tramo en tiempo real (`192 → 260`), recalcula al instante. Y si pasamos al escenario con créditos negativos (`Bellman-Ford: Bonos ($)`), Dijkstra rechaza la entrada con `NegativeWeightError` y el agente cambia automáticamente a **Bellman-Ford** (`150 $`); mientras que en `Alerta: Ciclo Negativo` certifica el ciclo con `validar_ciclo_negativo` y bloquea el cálculo. Continúa [Persona 3]."

### Persona 3 — Demo en vivo: Matriz de detección y hallazgo instructivo (4:00 – 6:30)
*Acciones: Pasar a **Pestaña 2 (`2. Auditoría de Defectos`)**; señalar Iteración 1 vs Iteración 2 y pulsar **`Auditar Implementación`** en `E5_CADENA_INVERSA_ADVERSA` + `M1_BF_SUTIL_V_MENOS_2`.*
> "Aquí respondemos la tercera pregunta: ¿el agente identifica implementaciones defectuosas? Enfrentamos el evaluador a **6 mutantes sembrados** (`M1` a `M6`), exigiendo `0` falsos positivos y `100%` de detección.
>
> En la **Iteración 1**, con los 4 escenarios base, obtuvimos `VP=5/6, FP=0, FN=1`. El mutante sutil **`M1_BF_SUTIL_V_MENOS_2`** —que ejecuta `V-2` pasadas en lugar de `V-1`— sobrevivió porque los grafos simples convergen antes. Ese falso negativo refutó nuestra hipótesis inicial.
>
> En la **Iteración 2**, el generador propuso el escenario adverso **`E5_CADENA_INVERSA_ADVERSA`** con aristas en orden inverso, donde al auditar `M1` *(pulsa `Auditar Implementación`)* el mutante falla y queda atrapado (`VP=6/6, FP=0, FN=0`), cumpliendo el criterio de parada. Además, documentamos el caso real rechazado del borrador previo donde `M1` lanzaba una excepción `NegativeCycleError` espuria sin existir ciclo real."

### Persona 4 — Reproducibilidad, pruebas y resultados experimentales (6:30 – 8:30)
*Acciones: Pasar a **Pestaña 3 (`3. Reproducibilidad y Uso Empresarial`)**, pulsar **`▶ Ejecutar 26 Pruebas (pytest)`** y señalar la gráfica y tabla experimental.*
> "Para demostrar reproducibilidad y confiabilidad *(pulsa ejecutar `pytest`)*, el comando único `python make_all.py` reproduce desde clon limpio las **26 pruebas** (unitarias, 5+4 pruebas negativas para los validadores, `Hypothesis` y diferenciales vs. `NetworkX`), las 2 iteraciones del agente y el experimento completo con semillas fijas (`42` y `2026`) y `11` repeticiones tras warm-up.
>
> En la gráfica observamos un resultado clave en `|V|=800`: en red aleatoria dispersa (`12.68 ms` BF vs `3.49 ms` DJ) y en rejilla (`4.15 ms` vs `2.72 ms`), la parada temprana oculta el costo cuadrático de Bellman-Ford. Solo en la cadena inversa adversa emerge la complejidad `O(V·E)`: Bellman-Ford sube a **`491.47 ms`** frente a **`2.94 ms`** de Dijkstra (**`167.41x`**).
>
> **Qué NO permiten concluir:** no demuestran cotas asintóticas universales más allá de `|V|=800` ni constantes transferibles a otro hardware o lenguajes compilados."

### Persona 5 — Análisis crítico Unidad 5, valor empresarial y cierre (8:30 – 10:00)
> "Para cerrar, nuestro análisis crítico sobre los componentes del agente:
> 1. **Generador y sobreajuste:** si solo genera casos aleatorios o pequeños, produce falsa confianza (como ocurrió en la Iteración 1).
> 2. **Alcance del certificado:** `validar_ruta_y_relajacion` garantiza cota de relajación y suma de caminos, pero no detecta por sí solo la omisión de ciclos negativos (`M2`) si no se acompaña de escenarios específicos y pruebas diferenciales.
> 3. **Impacto empresarial y juicio humano:** para una empresa, **RutaÓptima** no es solo un calculador: optimiza rutas logísticas, maneja bonos negativos de forma segura, bloquea arbitrajes o ciclos de pérdida y previene regresiones silenciosas antes de producción. Todo bajo juicio humano del Equipo 3 (`delegado_a_ia: false`). Muchas gracias; quedamos atentos a sus preguntas."

---

## 2. Guion rápido para el video de respaldo (~3 min)
1. Mostrar `git status` limpio y etiqueta `v1.0-final`.
2. Correr `.venv\Scripts\python.exe make_all.py` completo en terminal.
3. Abrir brevemente `logs/auditoria_log.jsonl`, `experiments/grafica_comparativa_familias.png` y `http://127.0.0.1:8765`.
