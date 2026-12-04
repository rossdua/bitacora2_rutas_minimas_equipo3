# -*- coding: utf-8 -*-
"""Interfaz gráfica web local (100% offline, sin dependencias extra) para el Agente de Auditoría."""

import heapq
import json
import math
import os
import subprocess
import sys
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer
from typing import Any, Dict, List, Optional, Tuple
import networkx as nx

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if RAIZ not in sys.path:
    sys.path.insert(0, RAIZ)

from agent.agente_auditoria import (  # noqa: E402
    _escenarios_iteracion_2,
    _evaluar_funcion_en_escenario,
    ejecutar_ciclo,
)
from algorithms.ejercico_rutas_minimas import (  # noqa: E402
    NegativeCycleError,
    NegativeWeightError,
    bellman_ford,
    dijkstra,
    reconstruir_ruta,
)
from mutants.mutants import MUTANTES  # noqa: E402
from validators.validators import (  # noqa: E402
    validar_ciclo_negativo,
    validar_ruta_y_relajacion,
)

DIR_UI = os.path.dirname(os.path.abspath(__file__))


def _cargar_iteraciones() -> List[Dict[str, Any]]:
    ruta_log = os.path.join(RAIZ, "logs", "auditoria_log.jsonl")
    if not os.path.exists(ruta_log):
        ejecutar_ciclo(ruta_log=ruta_log)
    registros = []
    with open(ruta_log, "r", encoding="utf-8") as fh:
        for linea in fh:
            if linea.strip():
                registros.append(json.loads(linea))
    return registros


def _cargar_experimento() -> Dict[str, Any]:
    ruta_exp = os.path.join(RAIZ, "experiments", "resumen_experimento.json")
    if not os.path.exists(ruta_exp):
        return {}
    with open(ruta_exp, "r", encoding="utf-8") as fh:
        return json.load(fh)


def _serializar_dist(dist: Dict[Any, float]) -> Dict[str, Any]:
    return {str(k): ("inf" if v == float("inf") else round(v, 4)) for k, v in dist.items()}


def _auditar_individual(escenario_id: str, objetivo_id: str) -> Dict[str, Any]:
    escenarios = {e["id"]: e for e in _escenarios_iteracion_2()}
    if escenario_id not in escenarios:
        return {"error": f"Escenario '{escenario_id}' no encontrado."}
    esc = escenarios[escenario_id]
    grafo = esc["grafo"]
    origen = esc["origen"]

    objetivos: Dict[str, Tuple[Any, str, bool]] = {
        "Dijkstra": (dijkstra, "Dijkstra", False),
        "Bellman-Ford": (bellman_ford, "Bellman-Ford", False),
    }
    for m in MUTANTES:
        objetivos[m["id"]] = (m["fn"], m["algoritmo"], True)

    if objetivo_id not in objetivos:
        return {"error": f"Objetivo '{objetivo_id}' no encontrado."}

    fn, algoritmo, es_mutante = objetivos[objetivo_id]
    aplica = algoritmo in esc["aplica_a"]
    fallo, detalle = _evaluar_funcion_en_escenario(fn, algoritmo, esc)

    dist: Dict[Any, float] = {}
    prev: Dict[Any, Any] = {}
    excepcion = None
    try:
        dist, prev = fn(grafo, origen)
    except (NegativeWeightError, NegativeCycleError) as exc:
        excepcion = f"{type(exc).__name__}: {exc}"
    except Exception as exc:
        excepcion = f"{type(exc).__name__}: {exc}"

    aristas_camino: List[List[str]] = []
    aristas_error: List[List[str]] = []

    if excepcion is None and dist:
        for nodo, p in prev.items():
            if p is not None and dist.get(nodo, float("inf")) != float("inf"):
                aristas_camino.append([str(p), str(nodo)])
        for u, vecinos in grafo.items():
            du = dist.get(u, float("inf"))
            if du == float("inf"):
                continue
            for v, w in vecinos.items():
                dv = dist.get(v, float("inf"))
                if dv > du + w + 1e-6:
                    aristas_error.append([str(u), str(v)])

    if es_mutante:
        clasificacion = "VP (Mutante atrapado)" if fallo else ("FN (No detectado en este escenario)" if aplica else "N/A (No aplica al algoritmo)")
    else:
        clasificacion = "FP (Falso positivo)" if fallo else "VÁLIDO (0 FP)"

    return {
        "escenario": esc,
        "objetivo": objetivo_id,
        "algoritmo": algoritmo,
        "es_mutante": es_mutante,
        "aplica": aplica,
        "fallo_detectado": fallo,
        "clasificacion": clasificacion,
        "veredicto": detalle,
        "excepcion": excepcion,
        "distancias": _serializar_dist(dist),
        "predecesores": {str(k): (None if v is None else str(v)) for k, v in prev.items()},
        "aristas_camino": aristas_camino,
        "aristas_error": aristas_error,
    }


def _parsear_aristas(texto: str) -> Tuple[Dict[str, Dict[str, float]], str]:
    """Parsea líneas como 'A -> B : 3', 'A <-> B : 3', 'A, B, 3' o 'A B 3' hacia un GrafoRed."""
    grafo: Dict[str, Dict[str, float]] = {}
    for num_linea, raw in enumerate(texto.splitlines(), start=1):
        linea = raw.strip()
        if not linea or linea.startswith("#"):
            continue
        bidireccional = "<->" in linea
        limpia = linea.replace("<->", " ").replace("->", " ").replace(":", " ").replace(",", " ")
        partes = limpia.split()
        if len(partes) == 1:
            grafo.setdefault(partes[0], {})
        elif len(partes) == 3:
            u, v, w_str = partes
            try:
                w = float(w_str)
            except ValueError:
                return {}, f"Línea {num_linea}: peso inválido '{w_str}'."
            if not math.isfinite(w):
                return {}, f"Línea {num_linea}: el peso debe ser un número finito."
            grafo.setdefault(u, {})[v] = w
            grafo.setdefault(v, {})
            if bidireccional:
                grafo[v][u] = w
        else:
            return {}, f"Línea {num_linea}: formato no reconocido '{raw}'. Usa 'Origen -> Destino : Peso'."
    if not grafo:
        return {}, "Ingresa al menos un nodo o una conexión."
    return grafo, ""


def _aristas_arbol(dist: Dict[Any, float], prev: Dict[Any, Any]) -> List[List[str]]:
    """Extrae las aristas activas del árbol de predecesores."""
    return [
        [str(p), str(nodo)]
        for nodo, p in prev.items()
        if p is not None and dist.get(nodo, float("inf")) != float("inf")
    ]


def _crear_paso(
    indice: int,
    titulo: str,
    detalle: str,
    estado: str,
    dist: Dict[Any, float],
    prev: Dict[Any, Any],
    nodo_actual: Optional[str] = None,
    arista_evaluada: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """Construye un snapshot serializable de un paso del algoritmo."""
    return {
        "indice": indice,
        "titulo": titulo,
        "detalle": detalle,
        "estado": estado,
        "nodo_actual": nodo_actual,
        "arista_evaluada": arista_evaluada,
        "aristas_relajadas": _aristas_arbol(dist, prev),
        "distancias": _serializar_dist(dist),
        "predecesores": {str(k): (None if v is None else str(v)) for k, v in prev.items()},
    }


def _fmt_dist(val: float, unidad: str) -> str:
    return "∞" if val == float("inf") else f"{round(val, 4):g} {unidad}"


def _trazar_pasos_algoritmo(
    grafo: Dict[str, Dict[str, float]],
    origen: str,
    destino: str,
    motor: str,
    unidad: str,
    ruta_optima: Optional[List[str]],
    ciclo_negativo: bool,
) -> List[Dict[str, Any]]:
    """Genera la secuencia paso a paso del cálculo de ruta para el motor activo."""
    vertices = list(grafo.keys())
    for u in grafo:
        for v in grafo[u]:
            if v not in vertices:
                vertices.append(v)

    dist: Dict[Any, float] = {v: float("inf") for v in vertices}
    prev: Dict[Any, Optional[Any]] = {v: None for v in vertices}
    if origen in dist:
        dist[origen] = 0.0

    pasos: List[Dict[str, Any]] = []

    if motor == "Dijkstra":
        pasos.append(
            _crear_paso(
                1,
                "1. Selección de motor: Dijkstra",
                f"Todos los tramos tienen costo >= 0. Se inicia con cola de prioridad (Min-Heap) en '{origen}' = 0 {unidad} y el resto en ∞.",
                "info",
                dist,
                prev,
                nodo_actual=origen,
            )
        )
        cola: List[Tuple[float, Any]] = [(0.0, origen)]
        visitados = set()
        while cola:
            costo_u, u = heapq.heappop(cola)
            if costo_u > dist[u] or u in visitados:
                continue
            visitados.add(u)

            es_dest = u == destino
            pasos.append(
                _crear_paso(
                    len(pasos) + 1,
                    f"Explorando nodo '{u}' ({_fmt_dist(dist[u], unidad)})",
                    (
                        f"Se extrae '{u}' de la cola de prioridad como nodo más cercano disponible."
                        + (f" Al alcanzar '{destino}', su distancia mínima queda asegurada." if es_dest else "")
                    ),
                    "mejora" if es_dest else "info",
                    dist,
                    prev,
                    nodo_actual=str(u),
                )
            )

            for v, peso in grafo.get(u, {}).items():
                nueva = dist[u] + peso
                anterior = dist[v]
                if nueva < anterior:
                    dist[v] = nueva
                    prev[v] = u
                    heapq.heappush(cola, (nueva, v))
                    pasos.append(
                        _crear_paso(
                            len(pasos) + 1,
                            f"Mejora encontrada: {u} → {v}",
                            f"Relajación exitosa: {_fmt_dist(dist[u], unidad)} + {peso:g} {unidad} = {_fmt_dist(nueva, unidad)} (mejora {_fmt_dist(anterior, unidad)}). Predecesor de '{v}' ahora es '{u}'.",
                            "mejora",
                            dist,
                            prev,
                            nodo_actual=str(u),
                            arista_evaluada=[str(u), str(v)],
                        )
                    )
                else:
                    pasos.append(
                        _crear_paso(
                            len(pasos) + 1,
                            f"Tramo descartado: {u} → {v}",
                            f"No mejora: {_fmt_dist(dist[u], unidad)} + {peso:g} {unidad} = {_fmt_dist(nueva, unidad)} no supera el mejor actual de '{v}' ({_fmt_dist(anterior, unidad)}).",
                            "sin_cambio",
                            dist,
                            prev,
                            nodo_actual=str(u),
                            arista_evaluada=[str(u), str(v)],
                        )
                    )
    else:
        pasos.append(
            _crear_paso(
                1,
                "1. Selección de motor: Bellman-Ford",
                f"Se detectaron pesos negativos (bonos/créditos). Se ejecutarán hasta {max(len(vertices) - 1, 1)} pasadas de relajación y verificación de ciclo negativo, partiendo de '{origen}' = 0 {unidad}.",
                "info",
                dist,
                prev,
                nodo_actual=origen,
            )
        )
        aristas = [(u, v, w) for u in grafo for v, w in grafo[u].items()]
        for ronda in range(1, max(len(vertices), 1)):
            hubo_cambio = False
            for u, v, peso in aristas:
                if dist[u] == float("inf"):
                    continue
                nueva = dist[u] + peso
                anterior = dist[v]
                if nueva < anterior:
                    dist[v] = nueva
                    prev[v] = u
                    hubo_cambio = True
                    pasos.append(
                        _crear_paso(
                            len(pasos) + 1,
                            f"Pasada {ronda}: mejora en {u} → {v}",
                            f"Relajación exitosa: {_fmt_dist(dist[u], unidad)} + ({peso:g}) = {_fmt_dist(nueva, unidad)} < {_fmt_dist(anterior, unidad)}.",
                            "mejora",
                            dist,
                            prev,
                            nodo_actual=str(u),
                            arista_evaluada=[str(u), str(v)],
                        )
                    )
                elif len(pasos) < 40:
                    pasos.append(
                        _crear_paso(
                            len(pasos) + 1,
                            f"Pasada {ronda}: sin mejora en {u} → {v}",
                            f"Evaluado {_fmt_dist(dist[u], unidad)} + ({peso:g}) = {_fmt_dist(nueva, unidad)} frente a {_fmt_dist(anterior, unidad)}.",
                            "sin_cambio",
                            dist,
                            prev,
                            nodo_actual=str(u),
                            arista_evaluada=[str(u), str(v)],
                        )
                    )
            if not hubo_cambio:
                pasos.append(
                    _crear_paso(
                        len(pasos) + 1,
                        f"Convergencia temprana en pasada {ronda}",
                        "Ningún tramo mejoró en esta pasada completa; las distancias ya alcanzaron su mínimo.",
                        "info",
                        dist,
                        prev,
                    )
                )
                break

        # Pasada V: verificación de ciclo negativo
        arista_ciclo = None
        for u, v, peso in aristas:
            if dist[u] != float("inf") and dist[u] + peso < dist[v]:
                arista_ciclo = [str(u), str(v)]
                break
        if arista_ciclo or ciclo_negativo:
            pasos.append(
                _crear_paso(
                    len(pasos) + 1,
                    "Alerta: Ciclo de absorción negativa detectado",
                    f"En la pasada de verificación V, el enlace {arista_ciclo[0] if arista_ciclo else '?'} → {arista_ciclo[1] if arista_ciclo else '?'} sigue reduciendo el costo indefinidamente. El motor detiene el cálculo.",
                    "alerta",
                    dist,
                    prev,
                    arista_evaluada=arista_ciclo,
                )
            )
            return pasos

    if ruta_optima:
        pasos.append(
            _crear_paso(
                len(pasos) + 1,
                f"Ruta óptima confirmada: {' → '.join(ruta_optima)}",
                f"Costo total mínimo hacia '{destino}': {_fmt_dist(dist.get(destino, float('inf')), unidad)}. Validado contra NetworkX.",
                "final",
                dist,
                prev,
                nodo_actual=destino,
            )
        )
    else:
        pasos.append(
            _crear_paso(
                len(pasos) + 1,
                f"Destino '{destino}' inalcanzable",
                f"No existe ningún camino dirigido desde '{origen}' hasta '{destino}'.",
                "alerta",
                dist,
                prev,
            )
        )
    return pasos


def _construir_certificado_y_decision(
    grafo: Dict[str, Dict[str, float]],
    g_nx: nx.DiGraph,
    origen: str,
    destino: str,
    dist_activa: Dict[Any, float],
    ruta_optima: Optional[List[str]],
    distancia_destino: Any,
    ciclo_negativo_real: bool,
    valido_mat: bool,
    dif_ok: bool,
) -> Tuple[Dict[str, Any], Optional[Dict[str, Any]]]:
    """Genera el certificado matemático formal y la comparativa de ahorro para decisiones."""
    if ciclo_negativo_real:
        ciclo: List[str] = []
        suma_ciclo = None
        cert_ok = False
        cert_msg = "Ciclo negativo detectado."
        try:
            ciclo = [str(n) for n in nx.find_negative_cycle(g_nx, origen)]
            cert_ok, cert_msg = validar_ciclo_negativo(grafo, ciclo)
            suma_ciclo = round(
                sum(grafo[ciclo[i]][ciclo[i + 1]] for i in range(len(ciclo) - 1)), 4
            )
        except Exception:
            pass
        return (
            {
                "tipo": "ciclo_negativo",
                "valido": cert_ok,
                "ciclo": ciclo,
                "suma_ciclo": suma_ciclo,
                "mensaje": cert_msg,
                "consistencia_networkx": dif_ok,
            },
            None,
        )

    aristas_verificadas = 0
    violaciones = 0
    for u, adj in grafo.items():
        du = dist_activa.get(u, float("inf"))
        if du == float("inf"):
            continue
        for v, w in adj.items():
            aristas_verificadas += 1
            if dist_activa.get(v, float("inf")) > du + w + 1e-6:
                violaciones += 1

    certificado = {
        "tipo": "optimalidad",
        "valido": valido_mat,
        "origen_cero": abs(dist_activa.get(origen, float("inf"))) <= 1e-6,
        "aristas_verificadas": aristas_verificadas,
        "violaciones_relajacion": violaciones,
        "consistencia_networkx": dif_ok,
        "mensaje": (
            f"Verificadas {aristas_verificadas} aristas alcanzables con {violaciones} violaciones de relajación."
        ),
    }

    comparativa = None
    if ruta_optima and isinstance(distancia_destino, (int, float)) and origen != destino and len(grafo) <= 12:
        alternativas: List[Tuple[float, List[str]]] = []
        try:
            for idx, camino in enumerate(nx.all_simple_paths(g_nx, origen, destino)):
                if idx >= 300:
                    break
                camino_str = [str(x) for x in camino]
                if camino_str == ruta_optima:
                    continue
                costo = sum(grafo[camino_str[i]][camino_str[i + 1]] for i in range(len(camino_str) - 1))
                alternativas.append((round(costo, 4), camino_str))
        except Exception:
            alternativas = []

        if alternativas:
            alternativas.sort(key=lambda par: par[0])
            alt_costo, alt_ruta = alternativas[0]
            ahorro = round(alt_costo - float(distancia_destino), 4)
            pct = round((ahorro / alt_costo) * 100.0, 1) if alt_costo > 0 else None
            comparativa = {
                "alternativa_ruta": alt_ruta,
                "alternativa_costo": alt_costo,
                "ahorro": ahorro,
                "ahorro_pct": pct,
            }

    return certificado, comparativa


def _construir_tramos_ruta(
    grafo: Dict[str, Dict[str, float]], ruta: Optional[List[str]]
) -> List[Dict[str, Any]]:
    """Convierte una secuencia de nodos en una lista de tramos con su peso."""
    if not ruta or len(ruta) < 2:
        return []
    tramos: List[Dict[str, Any]] = []
    for i in range(len(ruta) - 1):
        u, v = ruta[i], ruta[i + 1]
        tramos.append({"desde": u, "hasta": v, "peso": round(grafo[u][v], 4)})
    return tramos


def _auditar_grafo_libre(
    aristas_texto: str, origen: str, destino: str = "", unidad: str = "km"
) -> Dict[str, Any]:
    """Calcula la ruta óptima punto a punto, selecciona el motor y valida en tiempo real."""
    grafo, err = _parsear_aristas(aristas_texto)
    if err:
        return {"error": err}

    nodos_lista = list(grafo.keys())
    origen = (origen or "").strip()
    if not origen or origen not in grafo:
        origen = nodos_lista[0]

    tiene_negativos = any(w < 0 for adj in grafo.values() for w in adj.values())
    num_aristas = sum(len(adj) for adj in grafo.values())

    # 1. Referencia independiente NetworkX
    g_nx = nx.DiGraph()
    for u, adj in grafo.items():
        g_nx.add_node(u)
        for v, w in adj.items():
            g_nx.add_edge(u, v, weight=w)

    ciclo_negativo_real = False
    dist_nx: Dict[Any, float] = {}
    try:
        dist_nx = nx.single_source_bellman_ford_path_length(g_nx, origen)
    except nx.NetworkXUnbounded:
        ciclo_negativo_real = True

    # 2. Ejecutar Bellman-Ford y Dijkstra reales midiendo tiempo en ms
    dist_bf: Dict[Any, float] = {}
    prev_bf: Dict[Any, Any] = {}
    bf_ciclo_detectado = False
    bf_ok = False
    bf_msg = ""
    t0 = time.perf_counter()
    try:
        dist_bf, prev_bf = bellman_ford(grafo, origen)
        bf_ok, bf_msg = validar_ruta_y_relajacion(grafo, origen, dist_bf, prev_bf)
    except NegativeCycleError as exc:
        bf_ciclo_detectado = True
        bf_msg = str(exc)
    tiempo_bf_ms = round((time.perf_counter() - t0) * 1000.0, 4)

    dist_dj: Dict[Any, float] = {}
    prev_dj: Dict[Any, Any] = {}
    dj_peso_neg_rechazado = False
    dj_ok = False
    dj_msg = ""
    t1 = time.perf_counter()
    try:
        dist_dj, prev_dj = dijkstra(grafo, origen)
        dj_ok, dj_msg = validar_ruta_y_relajacion(grafo, origen, dist_dj, prev_dj)
    except NegativeWeightError as exc:
        dj_peso_neg_rechazado = True
        dj_msg = str(exc)
    tiempo_dj_ms = round((time.perf_counter() - t1) * 1000.0, 4)

    # Selección automática del motor óptimo
    motor_activo = "Bellman-Ford" if tiene_negativos else "Dijkstra"
    motor_razon = (
        "Se detectaron tramos con crédito/peso negativo; Bellman-Ford garantiza el óptimo y protege contra ciclos negativos."
        if tiene_negativos
        else "Todos los tramos tienen costo no negativo; Dijkstra calcula el óptimo con complejidad O((V + E) log V)."
    )
    dist_activa = dist_bf if tiene_negativos else dist_dj
    prev_activa = prev_bf if tiene_negativos else prev_dj
    tiempo_activo_ms = tiempo_bf_ms if tiene_negativos else tiempo_dj_ms

    # Resolver destino por defecto si no fue especificado o ya no existe
    destino = (destino or "").strip()
    if not destino or destino not in grafo:
        alcanzables = [
            (n, dist_activa.get(n, float("inf")))
            for n in nodos_lista
            if n != origen and dist_activa.get(n, float("inf")) != float("inf")
        ]
        if alcanzables:
            destino = max(alcanzables, key=lambda par: par[1])[0]
        else:
            destino = nodos_lista[-1]

    # 3. Construir hipótesis y consistencia diferencial
    h1_ok = (bf_ciclo_detectado == ciclo_negativo_real) and (ciclo_negativo_real or bf_ok)
    h2_ok = dj_peso_neg_rechazado if tiene_negativos else (not dj_peso_neg_rechazado and dj_ok)

    dif_ok = True
    dif_detalle = "Coincide 100% con la referencia independiente NetworkX."
    if ciclo_negativo_real:
        dif_ok = bf_ciclo_detectado
        dif_detalle = (
            "Ciclo negativo alcanzable confirmado por Bellman-Ford y NetworkX."
            if dif_ok
            else "Discrepancia en detección de ciclo negativo."
        )
    else:
        for u in grafo:
            d_val = dist_activa.get(u, float("inf"))
            if d_val == float("inf"):
                if u in dist_nx:
                    dif_ok = False
                    dif_detalle = f"Discrepancia en nodo inalcanzable '{u}'."
                    break
            elif u not in dist_nx or abs(d_val - dist_nx[u]) > 1e-5:
                dif_ok = False
                dif_detalle = f"Discrepancia en '{u}': {d_val} vs NetworkX {dist_nx.get(u)}."
                break

    hipotesis = [
        {
            "id": "Motor Activo",
            "enunciado": f"{motor_activo} — {motor_razon}",
            "aceptada": (not bf_ciclo_detectado) if tiene_negativos else dj_ok,
            "evidencia": bf_msg if tiene_negativos else dj_msg,
        },
        {
            "id": "Validación Matemática",
            "enunciado": "Cota de relajación y optimalidad de predecesores verificada.",
            "aceptada": h1_ok and h2_ok,
            "evidencia": bf_msg if tiene_negativos else dj_msg,
        },
        {
            "id": "Contraste NetworkX",
            "enunciado": "Consistencia exacta contra biblioteca independiente NetworkX.",
            "aceptada": dif_ok,
            "evidencia": dif_detalle,
        },
    ]

    # 4. Ruta punto a punto (Origen -> Destino) y tabla completa de rutas
    ruta_optima: Optional[List[str]] = None
    distancia_destino: Any = None
    ruta_tramos: List[Dict[str, Any]] = []
    aristas_ruta_optima: List[List[str]] = []
    rutas_desde_origen: List[Dict[str, Any]] = []

    if not ciclo_negativo_real and dist_activa:
        ruta_raw = reconstruir_ruta(prev_activa, origen, destino)
        if ruta_raw is not None:
            ruta_optima = [str(n) for n in ruta_raw]
            ruta_tramos = _construir_tramos_ruta(grafo, ruta_optima)
            aristas_ruta_optima = [[t["desde"], t["hasta"]] for t in ruta_tramos]
        d_dest = dist_activa.get(destino, float("inf"))
        distancia_destino = "inf" if d_dest == float("inf") else round(d_dest, 4)

        for n in nodos_lista:
            d_n = dist_activa.get(n, float("inf"))
            r_n = reconstruir_ruta(prev_activa, origen, n)
            rutas_desde_origen.append(
                {
                    "destino": str(n),
                    "alcanzable": d_n != float("inf"),
                    "distancia": "inf" if d_n == float("inf") else round(d_n, 4),
                    "saltos": (len(r_n) - 1) if r_n else None,
                    "ruta": [str(x) for x in r_n] if r_n else [],
                }
            )

    unidad_limpia = (unidad or "km").strip() or "km"
    certificado_mat, comparativa_decision = _construir_certificado_y_decision(
        grafo,
        g_nx,
        origen,
        destino,
        dist_activa,
        ruta_optima,
        distancia_destino,
        ciclo_negativo_real,
        h1_ok and h2_ok,
        dif_ok,
    )
    aristas_camino = (
        _aristas_arbol(dist_activa, prev_activa)
        if not ciclo_negativo_real and prev_activa
        else []
    )
    traza_pasos = _trazar_pasos_algoritmo(
        grafo,
        origen,
        destino,
        motor_activo,
        unidad_limpia,
        ruta_optima,
        ciclo_negativo_real,
    )

    aristas_error = [
        [str(u), str(v)]
        for u, adj in grafo.items()
        for v, w in adj.items()
        if w < 0
    ]

    return {
        "grafo": grafo,
        "nodos": nodos_lista,
        "origen": origen,
        "destino": destino,
        "unidad": unidad_limpia,
        "motor_activo": motor_activo,
        "motor_razon": motor_razon,
        "tiempo_activo_ms": tiempo_activo_ms,
        "tiempo_dj_ms": tiempo_dj_ms,
        "tiempo_bf_ms": tiempo_bf_ms,
        "dj_rechazado": dj_peso_neg_rechazado,
        "ruta_optima": ruta_optima,
        "distancia_destino": distancia_destino,
        "ruta_tramos": ruta_tramos,
        "aristas_ruta_optima": aristas_ruta_optima,
        "rutas_desde_origen": rutas_desde_origen,
        "traza_pasos": traza_pasos,
        "certificado_matematico": certificado_mat,
        "comparativa_decision": comparativa_decision,
        "resumen_grafo": {
            "vertices": len(grafo),
            "aristas": num_aristas,
            "tiene_negativos": tiene_negativos,
            "ciclo_negativo_real": ciclo_negativo_real,
        },
        "hipotesis": hipotesis,
        "distancias": _serializar_dist(dist_activa) if not ciclo_negativo_real else {},
        "predecesores": {str(k): (None if v is None else str(v)) for k, v in prev_activa.items()} if not ciclo_negativo_real else {},
        "aristas_camino": aristas_camino,
        "aristas_error": aristas_error if ciclo_negativo_real else [],
    }


class AuditoriaHandler(BaseHTTPRequestHandler):
    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
        return  # Silenciar logs HTTP ruidosos en consola

    def _send_json(self, data: Any, status: int = 200) -> None:
        cuerpo = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(cuerpo)))
        self.end_headers()
        self.wfile.write(cuerpo)

    def _send_file(self, path: str, content_type: str) -> None:
        if not os.path.exists(path):
            self.send_error(404, "Archivo no encontrado")
            return
        with open(path, "rb") as fh:
            data = fh.read()
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self) -> None:  # noqa: N802
        if self.path == "/" or self.path == "/index.html":
            self._send_file(os.path.join(DIR_UI, "index.html"), "text/html; charset=utf-8")
        elif self.path == "/experiments/grafica_comparativa_familias.png":
            self._send_file(
                os.path.join(RAIZ, "experiments", "grafica_comparativa_familias.png"),
                "image/png",
            )
        elif self.path == "/api/estado":
            mutantes_info = [
                {
                    "id": m["id"],
                    "algoritmo": m["algoritmo"],
                    "tipo": m["tipo"],
                    "error": m["error"],
                }
                for m in MUTANTES
            ]
            self._send_json(
                {
                    "escenarios": _escenarios_iteracion_2(),
                    "mutantes": mutantes_info,
                    "iteraciones": _cargar_iteraciones(),
                    "experimento": _cargar_experimento(),
                }
            )
        else:
            self.send_error(404, "Ruta no encontrada")

    def do_POST(self) -> None:  # noqa: N802
        length = int(self.headers.get("Content-Length", "0"))
        body = self.rfile.read(length).decode("utf-8") if length > 0 else "{}"
        payload = json.loads(body) if body else {}

        if self.path == "/api/auditar":
            res = _auditar_individual(
                payload.get("escenario_id", "E1_GRAFO_BASE"),
                payload.get("objetivo_id", "Bellman-Ford"),
            )
            self._send_json(res)
        elif self.path == "/api/auditar_libre":
            res = _auditar_grafo_libre(
                payload.get("aristas_texto", ""),
                payload.get("origen", ""),
                payload.get("destino", ""),
                payload.get("unidad", "km"),
            )
            self._send_json(res)
        elif self.path == "/api/pytest":
            env = os.environ.copy()
            env["PYTHONPATH"] = RAIZ
            proc = subprocess.run(
                [sys.executable, "-m", "pytest", "-v"],
                cwd=RAIZ,
                env=env,
                capture_output=True,
                text=True,
            )
            self._send_json(
                {
                    "returncode": proc.returncode,
                    "stdout": proc.stdout + ("\n" + proc.stderr if proc.stderr else ""),
                }
            )
        else:
            self.send_error(404, "Ruta no encontrada")


def main() -> None:
    host = "127.0.0.1"
    port = 8765
    server = HTTPServer((host, port), AuditoriaHandler)
    url = f"http://{host}:{port}"
    print(f"Dashboard visual del Agente de Auditoría activo en: {url}")
    print("Ejecución 100% local y sin red externa. Presiona Ctrl+C para detener.")
    threading.Timer(0.6, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServidor detenido.")
        server.server_close()


if __name__ == "__main__":
    main()
