# -*- coding: utf-8 -*-
"""Pruebas de validadores (positivas y >=4 negativas c/u), mutantes y ciclo del agente."""

import os
import random
import sys
import tempfile
import unittest
import networkx as nx
from hypothesis import HealthCheck, given, settings, strategies as st

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if RAIZ not in sys.path:
    sys.path.insert(0, RAIZ)

from agent.agente_auditoria import ejecutar_ciclo  # noqa: E402
from algorithms.ejercico_rutas_minimas import bellman_ford, dijkstra  # noqa: E402
from mutants.mutants import MUTANTES  # noqa: E402
from validators.validators import validar_ciclo_negativo, validar_ruta_y_relajacion  # noqa: E402


class TestAuditoriaMutantes(unittest.TestCase):
    def setUp(self):
        self.grafo = {
            "A": {"B": 3.0, "C": 10.0},
            "B": {"C": 2.0, "D": 6.0},
            "C": {"D": 1.0},
            "D": {},
        }

    # --- Validador 1: validar_ruta_y_relajacion (1 positiva + 5 negativas) ---

    def test_ruta_valida_positiva(self):
        dist, prev = bellman_ford(self.grafo, "A")
        ok, _ = validar_ruta_y_relajacion(self.grafo, "A", dist, prev)
        self.assertTrue(ok)

    def test_ruta_negativa_1_viola_relajacion(self):
        dist, prev = bellman_ford(self.grafo, "A")
        dist["D"] = 50.0
        ok, _ = validar_ruta_y_relajacion(self.grafo, "A", dist, prev)
        self.assertFalse(ok)

    def test_ruta_negativa_2_suma_incorrecta(self):
        dist, prev = bellman_ford(self.grafo, "A")
        dist["C"] = 1.0
        ok, _ = validar_ruta_y_relajacion(self.grafo, "A", dist, prev)
        self.assertFalse(ok)

    def test_ruta_negativa_3_predecesor_roto(self):
        dist, prev = bellman_ford(self.grafo, "A")
        prev["C"] = None
        ok, _ = validar_ruta_y_relajacion(self.grafo, "A", dist, prev)
        self.assertFalse(ok)

    def test_ruta_negativa_4_origen_distinto_cero(self):
        dist, prev = bellman_ford(self.grafo, "A")
        dist["A"] = 1.5
        ok, _ = validar_ruta_y_relajacion(self.grafo, "A", dist, prev)
        self.assertFalse(ok)

    def test_ruta_negativa_5_origen_inexistente(self):
        dist, prev = bellman_ford(self.grafo, "A")
        ok, _ = validar_ruta_y_relajacion(self.grafo, "Z_NO_EXISTE", dist, prev)
        self.assertFalse(ok)

    # --- Validador 2: validar_ciclo_negativo (1 positiva + 4 negativas) ---

    def test_ciclo_negativo_positivo(self):
        grafo_ciclo = {"X": {"Y": -4.0}, "Y": {"X": 1.0}}
        ok, _ = validar_ciclo_negativo(grafo_ciclo, ["X", "Y", "X"])
        self.assertTrue(ok)

    def test_ciclo_negativo_1_suma_positiva(self):
        ok, _ = validar_ciclo_negativo(self.grafo, ["A", "B", "C"])
        self.assertFalse(ok)

    def test_ciclo_negativo_2_suma_cero(self):
        grafo_cero = {"A": {"B": 2.0}, "B": {"A": -2.0}}
        ok, _ = validar_ciclo_negativo(grafo_cero, ["A", "B", "A"])
        self.assertFalse(ok)

    def test_ciclo_negativo_3_no_cerrado(self):
        grafo_ciclo = {"X": {"Y": -4.0}, "Y": {"X": 1.0}}
        ok, _ = validar_ciclo_negativo(grafo_ciclo, ["X", "Y"])
        self.assertFalse(ok)

    def test_ciclo_negativo_4_arista_inexistente(self):
        grafo_ciclo = {"X": {"Y": -4.0}, "Y": {"X": 1.0}}
        ok, _ = validar_ciclo_negativo(grafo_ciclo, ["X", "Z", "X"])
        self.assertFalse(ok)

    # --- Propiedad Hypothesis + Diferencial NetworkX ---

    @st.composite
    def dag_con_pesos_mixtos(draw):
        n = draw(st.integers(min_value=2, max_value=10))
        nodos = [f"V{i}" for i in range(n)]
        grafo = {u: {} for u in nodos}
        for i in range(n):
            for j in range(i + 1, n):
                if draw(st.booleans()):
                    grafo[nodos[i]][nodos[j]] = draw(
                        st.floats(min_value=-10.0, max_value=30.0, allow_nan=False, allow_infinity=False)
                    )
        return grafo, nodos[0]

    @settings(suppress_health_check=[HealthCheck.too_slow], deadline=None)
    @given(dag_con_pesos_mixtos())
    def test_propiedad_validador_en_dag_mixto(self, datos):
        grafo, origen = datos
        dist, prev = bellman_ford(grafo, origen)
        ok, msg = validar_ruta_y_relajacion(grafo, origen, dist, prev)
        self.assertTrue(ok, msg=msg)

    def test_diferencial_bellman_ford_vs_networkx(self):
        rng = random.Random(2026)
        nodos = [f"U{i}" for i in range(25)]
        grafo = {u: {} for u in nodos}
        g_nx = nx.DiGraph()
        for i, u in enumerate(nodos):
            g_nx.add_node(u)
            for j in range(i + 1, len(nodos)):
                if rng.random() < 0.3:
                    peso = round(rng.uniform(-10.0, 25.0), 3)
                    grafo[u][nodos[j]] = peso
                    g_nx.add_edge(u, nodos[j], weight=peso)

        dist_bf, _ = bellman_ford(grafo, "U0")
        dist_nx = nx.single_source_bellman_ford_path_length(g_nx, "U0")
        for u in nodos:
            d_val = dist_bf.get(u, float("inf"))
            if d_val == float("inf"):
                self.assertNotIn(u, dist_nx)
            else:
                self.assertAlmostEqual(d_val, dist_nx[u], places=5)

    # --- Casos límite adicionales (pesos cero, ciclo suma cero, ciclo negativo inalcanzable) ---

    def test_limite_pesos_cero_dijkstra_y_bf(self):
        grafo_cero = {"A": {"B": 0.0}, "B": {"C": 0.0}, "C": {}}
        for fn in (dijkstra, bellman_ford):
            dist, prev = fn(grafo_cero, "A")
            ok, msg = validar_ruta_y_relajacion(grafo_cero, "A", dist, prev)
            self.assertTrue(ok, msg=msg)
            self.assertEqual(dist["C"], 0.0)

    def test_limite_ciclo_suma_cero_no_es_negativo(self):
        grafo = {"A": {"B": 2.0}, "B": {"A": -2.0, "C": 1.0}, "C": {}}
        dist, prev = bellman_ford(grafo, "A")
        ok, msg = validar_ruta_y_relajacion(grafo, "A", dist, prev)
        self.assertTrue(ok, msg=msg)
        self.assertEqual(dist["C"], 3.0)

    def test_limite_ciclo_negativo_inalcanzable_desde_origen(self):
        """Condición declarada: Bellman-Ford desde 'A' no alcanza ciclos en componente desconectado."""
        grafo = {
            "A": {"B": 3.0},
            "B": {},
            "X": {"Y": -5.0},
            "Y": {"X": 1.0},
        }
        dist, prev = bellman_ford(grafo, "A")
        ok, msg = validar_ruta_y_relajacion(grafo, "A", dist, prev)
        self.assertTrue(ok, msg=msg)
        self.assertEqual(dist["X"], float("inf"))

    @st.composite
    def grafo_con_ciclos_no_negativos(draw):
        n = draw(st.integers(min_value=2, max_value=10))
        nodos = [f"C{i}" for i in range(n)]
        grafo = {u: {} for u in nodos}
        for u in nodos:
            for v in nodos:
                if u != v and draw(st.booleans()):
                    grafo[u][v] = draw(
                        st.floats(min_value=0.0, max_value=25.0, allow_nan=False, allow_infinity=False)
                    )
        return grafo, nodos[0]

    @settings(suppress_health_check=[HealthCheck.too_slow], deadline=None)
    @given(grafo_con_ciclos_no_negativos())
    def test_propiedad_dijkstra_y_bf_en_grafos_con_ciclos(self, datos):
        grafo, origen = datos
        dist_dj, prev_dj = dijkstra(grafo, origen)
        dist_bf, prev_bf = bellman_ford(grafo, origen)
        ok_dj, msg_dj = validar_ruta_y_relajacion(grafo, origen, dist_dj, prev_dj)
        ok_bf, msg_bf = validar_ruta_y_relajacion(grafo, origen, dist_bf, prev_bf)
        self.assertTrue(ok_dj, msg=msg_dj)
        self.assertTrue(ok_bf, msg=msg_bf)
        for u in dist_dj:
            if dist_dj[u] == float("inf"):
                self.assertEqual(dist_bf[u], float("inf"))
            else:
                self.assertAlmostEqual(dist_dj[u], dist_bf[u], places=5)

    # --- Mutantes y ciclo del agente (2 iteraciones) ---

    def test_todos_los_mutantes_detectados_en_ciclo(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            log_temp = os.path.join(tmpdir, "log_test.jsonl")
            res = ejecutar_ciclo(ruta_log=log_temp)
            self.assertEqual(len(res["iteraciones"]), 2)
            self.assertEqual(res["iteraciones"][0]["mutantes"]["total"], len(MUTANTES))
            self.assertEqual(res["iteraciones"][0]["mutantes"]["fp"], 0)
            self.assertEqual(res["mutantes"]["total"], len(MUTANTES))
            self.assertEqual(res["mutantes"]["vp"], len(MUTANTES))
            self.assertEqual(res["mutantes"]["fp"], 0)
            self.assertEqual(res["mutantes"]["fn"], 0)
            self.assertTrue(res["parada_alcanzada"])
            self.assertTrue(os.path.exists(log_temp))


if __name__ == "__main__":
    unittest.main()