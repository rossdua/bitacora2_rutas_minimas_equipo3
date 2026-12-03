# -*- coding: utf-8 -*-
"""Experimento reproducible (Producto 2 v1.0) para Dijkstra y Bellman-Ford.

Evalúa tamaños crecientes en tres familias de grafos:
1. Aleatoria dispersa (|E| ≈ 4|V|)
2. Estructurada (rejilla 2D dirigida)
3. Adversa para Bellman-Ford (cadena en orden inverso que fuerza V-1 pasadas)

Reporta mediana y dispersión (Q1, Q3, IQR), exporta datos crudos (CSV/JSON)
y genera gráfica comparativa en experiments/.
"""

import csv
import json
import math
import os
import platform
import random
import statistics
import sys
import time
from typing import Any, Callable, Dict, List, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if RAIZ not in sys.path:
    sys.path.insert(0, RAIZ)

from algorithms.ejercico_rutas_minimas import GrafoRed, bellman_ford, dijkstra  # noqa: E402

SEMILLA_BASE = 2026
REPETICIONES = 11


def obtener_entorno() -> Dict[str, Any]:
    return {
        "python": platform.python_version(),
        "so": f"{platform.system()} {platform.release()}",
        "cpu": platform.processor() or "x86_64",
        "nucleos": os.cpu_count(),
        "semilla_base": SEMILLA_BASE,
        "repeticiones": REPETICIONES,
    }


def generar_aleatorio_disperso(n: int, seed: int) -> Tuple[GrafoRed, str, int]:
    rng = random.Random(seed)
    nodos = [f"N{i}" for i in range(n)]
    grafo: GrafoRed = {u: {} for u in nodos}
    for i, u in enumerate(nodos):
        if i + 1 < n:
            grafo[u][nodos[i + 1]] = round(rng.uniform(1.0, 20.0), 2)
        while len(grafo[u]) < min(4, n - 1):
            v = rng.choice(nodos)
            if v != u and v not in grafo[u]:
                grafo[u][v] = round(rng.uniform(1.0, 50.0), 2)
    aristas = sum(len(adj) for adj in grafo.values())
    return grafo, "N0", aristas


def generar_rejilla_dirigida(n_objetivo: int, seed: int) -> Tuple[GrafoRed, str, int]:
    rng = random.Random(seed)
    lado = max(2, int(round(math.sqrt(n_objetivo))))
    nodos = [f"G_{r}_{c}" for r in range(lado) for c in range(lado)]
    grafo: GrafoRed = {u: {} for u in nodos}
    for r in range(lado):
        for c in range(lado):
            u = f"G_{r}_{c}"
            if c + 1 < lado:
                grafo[u][f"G_{r}_{c + 1}"] = round(rng.uniform(1.0, 20.0), 2)
            if r + 1 < lado:
                grafo[u][f"G_{r + 1}_{c}"] = round(rng.uniform(1.0, 20.0), 2)
            if r + 1 < lado and c + 1 < lado and rng.random() < 0.35:
                grafo[u][f"G_{r + 1}_{c + 1}"] = round(rng.uniform(2.0, 25.0), 2)
    aristas = sum(len(adj) for adj in grafo.values())
    return grafo, "G_0_0", aristas


def generar_adversa_cadena_inversa(n: int, seed: int) -> Tuple[GrafoRed, str, int]:
    """Inserta los vértices y aristas en orden inverso para forzar |V|-1 pasadas en BF."""
    rng = random.Random(seed)
    grafo: GrafoRed = {f"A{i}": {} for i in range(n - 1, -1, -1)}
    for i in range(n - 2, -1, -1):
        grafo[f"A{i}"][f"A{i + 1}"] = round(rng.uniform(1.0, 10.0), 2)
    # Atajos costosos que no mejoran la ruta óptima pero añaden aristas de relajación
    for i in range(0, n - 2, 2):
        grafo[f"A{i}"][f"A{i + 2}"] = 1000.0 + i
    aristas = sum(len(adj) for adj in grafo.values())
    return grafo, "A0", aristas


def medir_repeticiones(
    func: Callable[[GrafoRed, Any], Any],
    grafo: GrafoRed,
    origen: str,
    repeticiones: int = REPETICIONES,
) -> Dict[str, Any]:
    func(grafo, origen)  # warm-up
    muestras_ms: List[float] = []
    for _ in range(repeticiones):
        t0 = time.perf_counter()
        func(grafo, origen)
        t1 = time.perf_counter()
        muestras_ms.append((t1 - t0) * 1000.0)

    ordenadas = sorted(muestras_ms)
    mediana = statistics.median(ordenadas)
    q1 = statistics.quantiles(ordenadas, n=4)[0]
    q3 = statistics.quantiles(ordenadas, n=4)[2]
    return {
        "mediana_ms": round(mediana, 4),
        "q1_ms": round(q1, 4),
        "q3_ms": round(q3, 4),
        "iqr_ms": round(q3 - q1, 4),
        "min_ms": round(ordenadas[0], 4),
        "max_ms": round(ordenadas[-1], 4),
        "muestras_ms": [round(x, 4) for x in muestras_ms],
    }


def ejecutar_experimento() -> Dict[str, Any]:
    dir_exp = os.path.dirname(os.path.abspath(__file__))
    entorno = obtener_entorno()

    familias = [
        ("aleatoria_dispersa", "Aleatoria dispersa (|E| ≈ 4|V|)", generar_aleatorio_disperso, [50, 150, 300, 500, 800]),
        ("estructurada_rejilla", "Estructurada (rejilla 2D)", generar_rejilla_dirigida, [49, 144, 289, 484, 784]),
        ("adversa_cadena_inversa", "Adversa BF (cadena inversa)", generar_adversa_cadena_inversa, [50, 150, 300, 500, 800]),
    ]

    filas_csv: List[Dict[str, Any]] = []
    resumen_familias: Dict[str, List[Dict[str, Any]]] = {}

    for fid, titulo, generador, tamanos in familias:
        resumen_familias[fid] = []
        for idx, n in enumerate(tamanos):
            semilla = SEMILLA_BASE + idx
            grafo, origen, num_e = generador(n, semilla)
            num_v = len(grafo)

            for alg_nombre, alg_fn in [("Dijkstra", dijkstra), ("Bellman-Ford", bellman_ford)]:
                stats = medir_repeticiones(alg_fn, grafo, origen, REPETICIONES)
                registro = {
                    "familia": fid,
                    "titulo_familia": titulo,
                    "semilla": semilla,
                    "v": num_v,
                    "e": num_e,
                    "algoritmo": alg_nombre,
                    "mediana_ms": stats["mediana_ms"],
                    "q1_ms": stats["q1_ms"],
                    "q3_ms": stats["q3_ms"],
                    "iqr_ms": stats["iqr_ms"],
                    "min_ms": stats["min_ms"],
                    "max_ms": stats["max_ms"],
                }
                resumen_familias[fid].append(registro)

                for rep_idx, val_ms in enumerate(stats["muestras_ms"], start=1):
                    filas_csv.append(
                        {
                            "familia": fid,
                            "semilla": semilla,
                            "v": num_v,
                            "e": num_e,
                            "algoritmo": alg_nombre,
                            "repeticion": rep_idx,
                            "tiempo_ms": val_ms,
                        }
                    )

    ruta_csv = os.path.join(dir_exp, "resultados_crudos.csv")
    with open(ruta_csv, "w", newline="", encoding="utf-8") as fh:
        campos = ["familia", "semilla", "v", "e", "algoritmo", "repeticion", "tiempo_ms"]
        writer = csv.DictWriter(fh, fieldnames=campos)
        writer.writeheader()
        writer.writerows(filas_csv)

    salida_json = {"entorno": entorno, "familias": resumen_familias}
    ruta_json = os.path.join(dir_exp, "resumen_experimento.json")
    with open(ruta_json, "w", encoding="utf-8") as fh:
        json.dump(salida_json, fh, indent=2, ensure_ascii=False)

    # Gráfica comparativa de las 3 familias con banda Q1-Q3
    fig, axes = plt.subplots(1, 3, figsize=(14, 4.3), dpi=200)
    for ax, (fid, titulo, _, _) in zip(axes, familias):
        datos = resumen_familias[fid]
        for alg, color, marker in [("Dijkstra", "#1f77b4", "o"), ("Bellman-Ford", "#d62728", "s")]:
            sub = [d for d in datos if d["algoritmo"] == alg]
            xs = [d["v"] for d in sub]
            med = [d["mediana_ms"] for d in sub]
            q1 = [d["q1_ms"] for d in sub]
            q3 = [d["q3_ms"] for d in sub]
            ax.plot(xs, med, marker=marker, linewidth=2, color=color, label=alg)
            ax.fill_between(xs, q1, q3, color=color, alpha=0.18)

        ax.set_title(titulo, fontsize=10)
        ax.set_xlabel("|V| (vértices)")
        ax.grid(True, linestyle="--", alpha=0.45)
        ax.legend(fontsize=8)

    axes[0].set_ylabel("Tiempo mediano (ms) + banda IQR")
    fig.suptitle("Comparación Experimental Reproducible: Dijkstra vs Bellman-Ford", fontsize=12, y=1.02)
    plt.tight_layout()
    ruta_png = os.path.join(dir_exp, "grafica_comparativa_familias.png")
    plt.savefig(ruta_png, bbox_inches="tight")
    plt.close(fig)

    return salida_json


if __name__ == "__main__":
    res = ejecutar_experimento()
    print("=== Experimento reproducible completado ===")
    print("Entorno:", res["entorno"])
    for fid, items in res["familias"].items():
        print(f"\n[{fid}]")
        for it in items:
            print(
                f"  {it['algoritmo']:12s} | V={it['v']:>4d} E={it['e']:>4d} | "
                f"med={it['mediana_ms']:>8.4f} ms (IQR={it['iqr_ms']:.4f})"
            )
