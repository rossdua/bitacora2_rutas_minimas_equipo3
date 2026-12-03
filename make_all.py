# -*- coding: utf-8 -*-
"""Comando único reproducible para Producto 2 (v1.0-final)."""

import os
import subprocess
import sys

RAIZ = os.path.dirname(os.path.abspath(__file__))


def main() -> int:
    env = os.environ.copy()
    env["PYTHONPATH"] = RAIZ
    env.setdefault("MPLCONFIGDIR", os.path.join(os.path.dirname(RAIZ), ".mplconfig_tmp")
                   if os.access(os.path.dirname(RAIZ), os.W_OK) else "/tmp/matplotlib_cache")

    print("[1/3] Ejecutando suite completa de pruebas (pytest)...")
    r_tests = subprocess.run(
        [sys.executable, "-m", "pytest", "-v"],
        cwd=RAIZ,
        env=env,
    )
    if r_tests.returncode != 0:
        return r_tests.returncode

    print("\n[2/3] Ejecutando agente de auditoría (2 iteraciones -> logs/auditoria_log.jsonl)...")
    r_agent = subprocess.run(
        [sys.executable, os.path.join("agent", "agente_auditoria.py")],
        cwd=RAIZ,
        env=env,
    )
    if r_agent.returncode != 0:
        return r_agent.returncode

    print("\n[3/3] Ejecutando experimento reproducible (datos crudos y gráficas)...")
    r_exp = subprocess.run(
        [sys.executable, os.path.join("experiments", "experimento_completo.py")],
        cwd=RAIZ,
        env=env,
    )
    return r_exp.returncode


if __name__ == "__main__":
    raise SystemExit(main())
