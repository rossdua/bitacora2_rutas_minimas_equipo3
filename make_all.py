# -*- coding: utf-8 -*-
"""Comando único reproducible para Producto 1 (v0.1-parte1)."""

import os
import subprocess
import sys

RAIZ = os.path.dirname(os.path.abspath(__file__))


def main() -> int:
    env = os.environ.copy()
    env["PYTHONPATH"] = RAIZ

    print("[1/2] Ejecutando suite de pruebas (unittest)...")
    r_tests = subprocess.run(
        [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-v"],
        cwd=RAIZ,
        env=env,
    )
    if r_tests.returncode != 0:
        return r_tests.returncode

    print("[2/2] Ejecutando agente de auditoría y generando logs/auditoria_log.jsonl...")
    r_agent = subprocess.run(
        [sys.executable, os.path.join("agent", "agente_auditoria.py")],
        cwd=RAIZ,
        env=env,
    )
    return r_agent.returncode


if __name__ == "__main__":
    raise SystemExit(main())