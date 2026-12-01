# -*- coding: utf-8 -*-
"""Validadores deterministas para rutas mínimas (Dijkstra y Bellman-Ford)."""

from typing import Any, Dict, List, Optional, Set, Tuple
from algorithms.ejercico_rutas_minimas import GrafoRed, reconstruir_ruta


def _obtener_vertices(grafo: GrafoRed) -> Set[Any]:
    vertices: Set[Any] = set(grafo.keys())
    for u, vecinos in grafo.items():
        vertices.add(u)
        for v in vecinos:
            vertices.add(v)
    return vertices


def validar_ruta_y_relajacion(
    grafo: GrafoRed,
    origen: Any,
    distancias: Dict[Any, float],
    predecesores: Dict[Any, Optional[Any]],
    tol: float = 1e-6,
) -> Tuple[bool, str]:
    """Valida distancias, cotas de relajación, desconexión y reconstrucción de caminos."""
    vertices = _obtener_vertices(grafo)
    if not vertices:
        return (True, "Grafo vacío válido.") if (distancias == {} and predecesores == {}) else (
            False,
            "Grafo vacío con salidas no vacías.",
        )

    if origen not in vertices:
        return False, f"El origen '{origen}' no existe en el grafo."

    if abs(distancias.get(origen, float("inf")) - 0.0) > tol:
        return False, f"Distancia del origen '{origen}' debe ser 0.0, se obtuvo {distancias.get(origen)}."

    for u, vecinos in grafo.items():
        du = distancias.get(u, float("inf"))
        if du == float("inf"):
            continue
        for v, peso in vecinos.items():
            dv = distancias.get(v, float("inf"))
            if dv > du + peso + tol:
                return False, f"Violación de relajación en {u}->{v}: d[{v}]={dv} > d[{u}]+{peso}={du + peso}."

    for v in vertices:
        if v == origen:
            continue
        dv = distancias.get(v, float("inf"))
        if dv == float("inf"):
            if predecesores.get(v) is not None:
                return False, f"Nodo inalcanzable '{v}' tiene predecesor {predecesores.get(v)}."
            continue

        camino = reconstruir_ruta(predecesores, origen, v)
        if not camino or camino[0] != origen or camino[-1] != v:
            return False, f"Camino inválido hacia '{v}': {camino}."

        costo_camino = 0.0
        for i in range(len(camino) - 1):
            a, b = camino[i], camino[i + 1]
            if b not in grafo.get(a, {}):
                return False, f"Arista inexistente en camino {a}->{b}."
            costo_camino += grafo[a][b]

        if abs(costo_camino - dv) > tol:
            return False, f"Suma de ruta ({costo_camino}) != dist[{v}] ({dv})."

    return True, "Ruta, relajación y desconexión válidas."


def validar_ciclo_negativo(
    grafo: GrafoRed,
    ciclo: List[Any],
    tol: float = 1e-6,
) -> Tuple[bool, str]:
    """Valida que una lista de nodos forme un ciclo real con peso total estrictamente negativo."""
    if len(ciclo) < 2 or ciclo[0] != ciclo[-1]:
        return False, "La secuencia no forma un ciclo cerrado."

    suma_pesos = 0.0
    for i in range(len(ciclo) - 1):
        u, v = ciclo[i], ciclo[i + 1]
        if v not in grafo.get(u, {}):
            return False, f"Arista {u}->{v} no existe en el grafo."
        suma_pesos += grafo[u][v]

    if suma_pesos >= -tol:
        return False, f"El ciclo no es negativo: suma={suma_pesos}."

    return True, f"Ciclo negativo válido (suma={suma_pesos})."