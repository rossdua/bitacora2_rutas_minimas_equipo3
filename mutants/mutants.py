# -*- coding: utf-8 -*-
"""Banco de 6 mutantes con errores sembrados (incluye mutante sutil) para Dijkstra y Bellman-Ford."""

import heapq
from typing import Any, Dict, List, Optional, Set, Tuple
from algorithms.ejercico_rutas_minimas import GrafoRed, NegativeCycleError, NegativeWeightError


def _vertices_y_aristas(grafo: GrafoRed) -> Tuple[Set[Any], List[Tuple[Any, Any, float]]]:
    vertices: Set[Any] = set(grafo.keys())
    aristas: List[Tuple[Any, Any, float]] = []
    for u, vecinos in grafo.items():
        vertices.add(u)
        for v, w in vecinos.items():
            vertices.add(v)
            aristas.append((u, v, float(w)))
    return vertices, aristas


def mutante_1_bf_sutil_v_menos_2(grafo: GrafoRed, origen: Any):
    """Error sutil de frontera: ejecuta V-2 pasadas en vez de V-1 sin lanzar error falso."""
    vertices, aristas = _vertices_y_aristas(grafo)
    dist = {v: float("inf") for v in vertices}
    prev: Dict[Any, Optional[Any]] = {v: None for v in vertices}
    if origen in dist:
        dist[origen] = 0.0

    for _ in range(max(0, len(vertices) - 2)):
        for u, v, w in aristas:
            if dist[u] != float("inf") and dist[u] + w < dist[v]:
                dist[v] = dist[u] + w
                prev[v] = u

    for u, v, w in aristas:
        if dist[u] != float("inf") and dist[u] + w < dist[v]:
            raise NegativeCycleError("Ciclo negativo detectado.")
    return dist, prev


def mutante_2_bf_sin_chequeo_ciclo(grafo: GrafoRed, origen: Any):
    """Error: omite la detección de ciclo negativo en la pasada |V|."""
    vertices, aristas = _vertices_y_aristas(grafo)
    dist = {v: float("inf") for v in vertices}
    prev: Dict[Any, Optional[Any]] = {v: None for v in vertices}
    if origen in dist:
        dist[origen] = 0.0

    for _ in range(max(0, len(vertices) - 1)):
        for u, v, w in aristas:
            if dist[u] != float("inf") and dist[u] + w < dist[v]:
                dist[v] = dist[u] + w
                prev[v] = u
    return dist, prev


def mutante_3_bf_relajacion_invertida(grafo: GrafoRed, origen: Any):
    """Error de condición: relaja cuando dist[u] + w > dist[v] en vez de <."""
    vertices, aristas = _vertices_y_aristas(grafo)
    dist = {v: float("inf") for v in vertices}
    prev: Dict[Any, Optional[Any]] = {v: None for v in vertices}
    if origen in dist:
        dist[origen] = 0.0

    for _ in range(max(0, len(vertices) - 1)):
        for u, v, w in aristas:
            if dist[u] != float("inf") and dist[u] + w > dist[v]:
                dist[v] = dist[u] + w
                prev[v] = u

    for u, v, w in aristas:
        if dist[u] != float("inf") and dist[u] + w < dist[v]:
            raise NegativeCycleError("Ciclo negativo detectado.")
    return dist, prev


def mutante_4_bf_no_actualiza_prev(grafo: GrafoRed, origen: Any):
    """Error: actualiza distancias pero no actualiza predecesores."""
    vertices, aristas = _vertices_y_aristas(grafo)
    dist = {v: float("inf") for v in vertices}
    prev: Dict[Any, Optional[Any]] = {v: None for v in vertices}
    if origen in dist:
        dist[origen] = 0.0

    for _ in range(max(0, len(vertices) - 1)):
        for u, v, w in aristas:
            if dist[u] != float("inf") and dist[u] + w < dist[v]:
                dist[v] = dist[u] + w
    return dist, prev


def mutante_5_dijkstra_permite_negativos(grafo: GrafoRed, origen: Any):
    """Error: acepta aristas con peso negativo en Dijkstra sin lanzar NegativeWeightError."""
    vertices, _ = _vertices_y_aristas(grafo)
    dist = {v: float("inf") for v in vertices}
    prev: Dict[Any, Optional[Any]] = {v: None for v in vertices}
    if origen not in dist:
        return dist, prev

    dist[origen] = 0.0
    cola = [(0.0, origen)]
    pasos = 0
    max_pasos = max(100, (len(vertices) + 1) ** 2 * 4)
    while cola:
        pasos += 1
        if pasos > max_pasos:
            raise RuntimeError("Bucle infinito en Dijkstra mutado al procesar ciclo negativo.")
        d_actual, u = heapq.heappop(cola)
        if d_actual > dist[u]:
            continue
        for v, w in grafo.get(u, {}).items():
            w = float(w)
            if dist[u] + w < dist[v]:
                dist[v] = dist[u] + w
                prev[v] = u
                heapq.heappush(cola, (dist[v], v))
    return dist, prev


def mutante_6_dijkstra_origen_uno(grafo: GrafoRed, origen: Any):
    """Error: inicializa dist[origen] = 1.0 en vez de 0.0."""
    vertices, _ = _vertices_y_aristas(grafo)
    dist = {v: float("inf") for v in vertices}
    prev: Dict[Any, Optional[Any]] = {v: None for v in vertices}
    if origen not in dist:
        return dist, prev

    dist[origen] = 1.0
    cola = [(1.0, origen)]
    while cola:
        d_actual, u = heapq.heappop(cola)
        if d_actual > dist[u]:
            continue
        for v, w in grafo.get(u, {}).items():
            w = float(w)
            if w < 0:
                raise NegativeWeightError("Peso negativo no permitido en Dijkstra.")
            if dist[u] + w < dist[v]:
                dist[v] = dist[u] + w
                prev[v] = u
                heapq.heappush(cola, (dist[v], v))
    return dist, prev


MUTANTES: List[Dict[str, Any]] = [
    {
        "id": "M1_BF_SUTIL_V_MENOS_2",
        "algoritmo": "Bellman-Ford",
        "tipo": "Sutil (frontera V-2)",
        "error": "Ejecuta V-2 pasadas en lugar de V-1",
        "fn": mutante_1_bf_sutil_v_menos_2,
    },
    {
        "id": "M2_BF_SIN_CICLO",
        "algoritmo": "Bellman-Ford",
        "tipo": "Directo",
        "error": "Omite detección de ciclo negativo",
        "fn": mutante_2_bf_sin_chequeo_ciclo,
    },
    {
        "id": "M3_BF_RELAJACION_INVERSA",
        "algoritmo": "Bellman-Ford",
        "tipo": "Directo",
        "error": "Condición de relajación invertida (>)",
        "fn": mutante_3_bf_relajacion_invertida,
    },
    {
        "id": "M4_BF_SIN_PREV",
        "algoritmo": "Bellman-Ford",
        "tipo": "Directo",
        "error": "No actualiza predecesores",
        "fn": mutante_4_bf_no_actualiza_prev,
    },
    {
        "id": "M5_DJ_NEGATIVOS",
        "algoritmo": "Dijkstra",
        "tipo": "Directo",
        "error": "Acepta pesos negativos sin error",
        "fn": mutante_5_dijkstra_permite_negativos,
    },
    {
        "id": "M6_DJ_ORIGEN_1",
        "algoritmo": "Dijkstra",
        "tipo": "Directo",
        "error": "Distancia inicial del origen = 1.0",
        "fn": mutante_6_dijkstra_origen_uno,
    },
]