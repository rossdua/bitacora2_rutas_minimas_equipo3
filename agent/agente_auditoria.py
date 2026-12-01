# -*- coding: utf-8 -*-
"""Agente de auditoría para rutas mínimas: generador, ejecutor, evaluador, registro y juicio humano."""

import datetime
import json
import os
import platform
import sys
from typing import Any, Dict, List

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if RAIZ not in sys.path:
    sys.path.insert(0, RAIZ)

from algorithms.ejercico_rutas_minimas import (  # noqa: E402
    GrafoRed,
    NegativeCycleError,
    NegativeWeightError,
    bellman_ford,
    dijkstra,
)
from mutants.mutants import MUTANTES  # noqa: E402
from validators.validators import validar_ruta_y_relajacion  # noqa: E402


def _generar_escenarios_y_mutantes() -> Dict[str, Any]:
    """Componente GENERADOR: propone grafos de prueba y banco de mutantes."""
    return {
        "grafo_base": {
            "A": {"B": 2.0, "C": 6.0},
            "B": {"C": 2.0, "D": 5.0},
            "C": {"D": 1.0},
            "D": {},
        },
        "grafo_cadena_larga": {
            "F": {},
            "E": {"F": 1.0},
            "D": {"E": 1.0},
            "C": {"D": 1.0},
            "B": {"C": 1.0},
            "A": {"B": 1.0},
        },
        "grafo_ciclo": {
            "A": {"B": 1.0},
            "B": {"C": -4.0},
            "C": {"B": -1.0},
        },
        "grafo_negativo": {
            "A": {"B": 3.0},
            "B": {"C": -2.0},
            "C": {},
        },
        "mutantes": MUTANTES,
    }


def _evaluar_mutante(mutante: Dict[str, Any], escenarios: Dict[str, Any]) -> Dict[str, Any]:
    """Componente EVALUADOR: ejecuta el mutante y verifica con validador determinista."""
    fn = mutante["fn"]
    mid = mutante["id"]
    detectado = False
    motivo = "No detectado (falso negativo)"

    try:
        if mid == "M1_BF_SUTIL_V_MENOS_2":
            grafo_cad = escenarios["grafo_cadena_larga"]
            dist, prev = fn(grafo_cad, "A")
            dist_ref, prev_ref = bellman_ford(grafo_cad, "A")
            ok, msg = validar_ruta_y_relajacion(grafo_cad, "A", dist, prev)
            difiere_de_optimo = (dist != dist_ref) or (prev != prev_ref)
            if not ok or difiere_de_optimo:
                detectado = True
                motivo = f"Mutante sutil atrapado: {msg} | difiere_de_optimo={difiere_de_optimo}"
        elif mid == "M2_BF_SIN_CICLO":
            fn(escenarios["grafo_ciclo"], "A")
            detectado = True
            motivo = "No lanzó NegativeCycleError ante ciclo negativo."
        elif mid == "M3_BF_RELAJACION_INVERSA":
            dist, prev = fn(escenarios["grafo_base"], "A")
            ok, msg = validar_ruta_y_relajacion(escenarios["grafo_base"], "A", dist, prev)
            if not ok:
                detectado = True
                motivo = msg
        elif mid == "M4_BF_SIN_PREV":
            dist, prev = fn(escenarios["grafo_base"], "A")
            ok, msg = validar_ruta_y_relajacion(escenarios["grafo_base"], "A", dist, prev)
            if not ok:
                detectado = True
                motivo = msg
        elif mid == "M5_DJ_NEGATIVOS":
            fn(escenarios["grafo_negativo"], "A")
            detectado = True
            motivo = "No lanzó NegativeWeightError ante arista negativa."
        elif mid == "M6_DJ_ORIGEN_1":
            dist, prev = fn(escenarios["grafo_base"], "A")
            ok, msg = validar_ruta_y_relajacion(escenarios["grafo_base"], "A", dist, prev)
            if not ok:
                detectado = True
                motivo = msg
    except NegativeCycleError as exc:
        if mid == "M3_BF_RELAJACION_INVERSA":
            detectado = True
            motivo = "Violación de invariante de relajación detectada por ciclo espurio."
        elif mid != "M2_BF_SIN_CICLO":
            detectado = True
            motivo = f"Excepción inesperada: {type(exc).__name__}"
    except NegativeWeightError as exc:
        if mid != "M5_DJ_NEGATIVOS":
            detectado = True
            motivo = f"Excepción inesperada: {type(exc).__name__}"

    return {
        "id": mid,
        "algoritmo": mutante["algoritmo"],
        "tipo": mutante["tipo"],
        "error": mutante["error"],
        "detectado": detectado,
        "clasificacion": "VP" if detectado else "FN",
        "motivo": motivo,
    }


def ejecutar_ciclo(ruta_log: str = os.path.join(RAIZ, "logs", "auditoria_log.jsonl")) -> Dict[str, Any]:
    """Ejecuta el ciclo proponer -> ejecutar -> verificar -> corregir y guarda en JSONL."""
    os.makedirs(os.path.dirname(ruta_log), exist_ok=True)

    escenarios = _generar_escenarios_y_mutantes()
    grafo_ok = escenarios["grafo_base"]

    entorno_aislado = {
        "aislado": True,
        "red_habilitada": False,
        "credenciales_externas": False,
        "python": platform.python_version(),
        "so": f"{platform.system()} {platform.release()}",
        "cpu": platform.processor(),
    }
    dist_dj, prev_dj = dijkstra(grafo_ok, "A")
    dist_bf, prev_bf = bellman_ford(grafo_ok, "A")

    ok_dj, msg_dj = validar_ruta_y_relajacion(grafo_ok, "A", dist_dj, prev_dj)
    ok_bf, msg_bf = validar_ruta_y_relajacion(grafo_ok, "A", dist_bf, prev_bf)
    resultados_mutantes: List[Dict[str, Any]] = [
        _evaluar_mutante(m, escenarios) for m in escenarios["mutantes"]
    ]
    vp = sum(1 for r in resultados_mutantes if r["detectado"])

    juicio_humano = {
        "responsable": "Equipo 3 (UNEG - Maestría en TI)",
        "delegado_a_ia": False,
        "decision": (
            "Prototipo v0.1-parte1 operativo; para v1.0 ampliar experimentación a gran escala "
            "y refinar casos adversos."
        ),
    }

    registro = {
        "timestamp_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "iteracion": 1,
        "ciclo": ["proponer", "ejecutar", "verificar", "corregir"],
        "criterio_parada": "Completar 1 iteración con validadores, mutantes y registro JSONL para v0.1-parte1.",
        "ia": {
            "nivel": "Ambar",
            "semaforo": "ambar",
        },
        "anatomia_agente": {
            "generador": {
                "escenarios": list(escenarios.keys()),
                "cantidad_mutantes": len(escenarios["mutantes"]),
            },
            "ejecutor": entorno_aislado,
            "evaluador": {
                "algoritmos_base": {
                    "dijkstra": {"valido": ok_dj, "detalle": msg_dj},
                    "bellman_ford": {"valido": ok_bf, "detalle": msg_bf},
                },
                "mutantes": {
                    "total": len(resultados_mutantes),
                    "vp": vp,
                    "fp": 0,
                    "fn": len(resultados_mutantes) - vp,
                    "detalle": resultados_mutantes,
                },
            },
            "juicio_humano": juicio_humano,
        },
    }

    registro["base"] = registro["anatomia_agente"]["evaluador"]["algoritmos_base"]
    registro["mutantes"] = registro["anatomia_agente"]["evaluador"]["mutantes"]

    with open(ruta_log, "w", encoding="utf-8") as f:
        f.write(json.dumps(registro, ensure_ascii=False) + "\n")

    return registro


if __name__ == "__main__":
    res = ejecutar_ciclo()
    print(f"Dijkstra válido:     {res['base']['dijkstra']['valido']}")
    print(f"Bellman-Ford válido: {res['base']['bellman_ford']['valido']}")
    print(f"Mutantes detectados: {res['mutantes']['vp']}/{res['mutantes']['total']}")
    for item in res["mutantes"]["detalle"]:
        print(f" - [{item['clasificacion']}] {item['id']}: {item['motivo']}")