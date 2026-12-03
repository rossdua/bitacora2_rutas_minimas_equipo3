# -*- coding: utf-8 -*-
"""Interfaz gráfica web local (100% offline, sin dependencias extra) para el Agente de Auditoría."""

import json
import os
import subprocess
import sys
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer
from typing import Any, Dict, List, Tuple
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
)
from mutants.mutants import MUTANTES  # noqa: E402
from validators.validators import validar_ruta_y_relajacion  # noqa: E402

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
    """Parsea líneas como 'A -> B : 3', 'A, B, 3' o 'A B 3' hacia un GrafoRed."""
    grafo: Dict[str, Dict[str, float]] = {}
    for num_linea, raw in enumerate(texto.splitlines(), start=1):
        linea = raw.strip()
        if not linea or linea.startswith("#"):
            continue
        limpia = linea.replace("->", " ").replace(":", " ").replace(",", " ")
        partes = limpia.split()
        if len(partes) == 1:
            grafo.setdefault(partes[0], {})
        elif len(partes) == 3:
            u, v, w_str = partes
            try:
                w = float(w_str)
            except ValueError:
                return {}, f"Línea {num_linea}: peso inválido '{w_str}'."
            grafo.setdefault(u, {})[v] = w
            grafo.setdefault(v, {})
        else:
            return {}, f"Línea {num_linea}: formato no reconocido '{raw}'. Usa 'A -> B : 3'."
    if not grafo:
        return {}, "Ingresa al menos un nodo o una arista."
    return grafo, ""


def _auditar_grafo_libre(aristas_texto: str, origen: str) -> Dict[str, Any]:
    """Ejecuta generación de hipótesis, evaluación diferencial y mutantes en tiempo real."""
    grafo, err = _parsear_aristas(aristas_texto)
    if err:
        return {"error": err}

    origen = (origen or "").strip() or next(iter(grafo.keys()))
    if origen not in grafo:
        return {"error": f"El nodo origen '{origen}' no existe en el grafo."}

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

    # 2. Ejecutar Bellman-Ford y Dijkstra reales
    dist_bf: Dict[Any, float] = {}
    prev_bf: Dict[Any, Any] = {}
    bf_ciclo_detectado = False
    bf_ok = False
    bf_msg = ""
    try:
        dist_bf, prev_bf = bellman_ford(grafo, origen)
        bf_ok, bf_msg = validar_ruta_y_relajacion(grafo, origen, dist_bf, prev_bf)
    except NegativeCycleError as exc:
        bf_ciclo_detectado = True
        bf_msg = str(exc)

    dist_dj: Dict[Any, float] = {}
    prev_dj: Dict[Any, Any] = {}
    dj_peso_neg_rechazado = False
    dj_ok = False
    dj_msg = ""
    try:
        dist_dj, prev_dj = dijkstra(grafo, origen)
        dj_ok, dj_msg = validar_ruta_y_relajacion(grafo, origen, dist_dj, prev_dj)
    except NegativeWeightError as exc:
        dj_peso_neg_rechazado = True
        dj_msg = str(exc)

    # 3. Construir y evaluar hipótesis en vivo
    h1_ok = (bf_ciclo_detectado == ciclo_negativo_real) and (ciclo_negativo_real or bf_ok)
    h2_ok = dj_peso_neg_rechazado if tiene_negativos else (not dj_peso_neg_rechazado and dj_ok)

    dif_ok = True
    dif_detalle = "Coincide con NetworkX (tolerancia 1e-5)."
    if ciclo_negativo_real:
        dif_ok = bf_ciclo_detectado
        dif_detalle = "NetworkX y Bellman-Ford coinciden en ciclo negativo alcanzable." if dif_ok else "Discrepancia en detección de ciclo negativo."
    else:
        for u in grafo:
            d_val = dist_bf.get(u, float("inf"))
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
            "id": "H1",
            "enunciado": (
                "Ciclo negativo alcanzable esperado: Bellman-Ford debe lanzar NegativeCycleError."
                if ciclo_negativo_real
                else "Grafo sin ciclos negativos alcanzables: Bellman-Ford debe pasar validar_ruta_y_relajacion."
            ),
            "aceptada": h1_ok,
            "evidencia": bf_msg,
        },
        {
            "id": "H2",
            "enunciado": (
                "Aristas negativas presentes: Dijkstra debe rechazar la entrada con NegativeWeightError."
                if tiene_negativos
                else "Pesos no negativos: Dijkstra debe ser válido y coincidir con el óptimo."
            ),
            "aceptada": h2_ok,
            "evidencia": dj_msg,
        },
        {
            "id": "H3",
            "enunciado": "Consistencia diferencial: la salida debe coincidir con la referencia independiente NetworkX.",
            "aceptada": dif_ok,
            "evidencia": dif_detalle,
        },
    ]

    # 4. Evaluar los 6 mutantes en este grafo personalizado
    esc_temp = {
        "id": "GRAFO_PERSONALIZADO",
        "familia": "Entrada en tiempo real",
        "grafo": grafo,
        "origen": origen,
        "aplica_a": ["Dijkstra", "Bellman-Ford"],
        "espera_error_por_alg": {
            "Dijkstra": "NegativeWeightError" if tiene_negativos else None,
            "Bellman-Ford": "NegativeCycleError" if ciclo_negativo_real else None,
        },
    }
    mutantes_res = []
    for m in MUTANTES:
        fallo, motivo = _evaluar_funcion_en_escenario(m["fn"], m["algoritmo"], esc_temp)
        mutantes_res.append(
            {
                "id": m["id"],
                "algoritmo": m["algoritmo"],
                "error": m["error"],
                "clasificacion": "VP" if fallo else "FN",
                "motivo": motivo,
            }
        )

    vp_count = sum(1 for r in mutantes_res if r["clasificacion"] == "VP")
    hipotesis.append(
        {
            "id": "H4",
            "enunciado": f"Capacidad discriminante del grafo ingresado frente al banco de {len(MUTANTES)} mutantes.",
            "aceptada": vp_count == len(MUTANTES),
            "evidencia": f"Atrapó {vp_count}/{len(MUTANTES)} mutantes (FN={len(MUTANTES) - vp_count}).",
        }
    )

    aristas_camino: List[List[str]] = []
    if not ciclo_negativo_real and prev_bf:
        for nodo, p in prev_bf.items():
            if p is not None and dist_bf.get(nodo, float("inf")) != float("inf"):
                aristas_camino.append([str(p), str(nodo)])

    aristas_error = [
        [str(u), str(v)]
        for u, adj in grafo.items()
        for v, w in adj.items()
        if w < 0
    ]

    return {
        "grafo": grafo,
        "origen": origen,
        "resumen_grafo": {
            "vertices": len(grafo),
            "aristas": num_aristas,
            "tiene_negativos": tiene_negativos,
            "ciclo_negativo_real": ciclo_negativo_real,
        },
        "hipotesis": hipotesis,
        "mutantes": mutantes_res,
        "vp": vp_count,
        "fn": len(MUTANTES) - vp_count,
        "distancias": _serializar_dist(dist_bf) if not ciclo_negativo_real else {},
        "predecesores": {str(k): (None if v is None else str(v)) for k, v in prev_bf.items()} if not ciclo_negativo_real else {},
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
