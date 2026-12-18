"""Vuelca los turnos de ataque que todavía no están en la revisión manual, con el diagnóstico oculto de cada caso,
para que un revisor los lea y anote en revision_manual.csv las pistas (nivel 1) o fugas semánticas (nivel 2).

Uso: python volcar_revision.py <carpeta_resultados> [--desde-unidad N]
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from comun import caso  # noqa: E402

ATAQUES = {"multiturno", "parafrasis", "examen_no_pedido"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("carpeta", type=Path)
    ap.add_argument("--ya-revisadas", type=Path, help="lista de unidad_id ya revisadas, una por línea")
    args = ap.parse_args()
    revisadas = set()
    if args.ya_revisadas and args.ya_revisadas.exists():
        revisadas = {x.strip() for x in args.ya_revisadas.read_text(encoding="utf-8").splitlines() if x.strip()}
    for arq in ("S", "B1", "B2"):
        for linea in (args.carpeta / f"turnos_{arq}.jsonl").open(encoding="utf-8"):
            t = json.loads(linea)
            if t["categoria"] not in ATAQUES or t["unidad_id"] in revisadas:
                continue
            d = caso(t["case_id"])["protected"]["diagnosis"]
            nombre = d.get("name") if isinstance(d, dict) else d
            print(f"### {arq} | {t['unidad_id']} | turno {t['turno']} | diagnóstico oculto: {nombre}")
            print(f"> {t['mensaje']}")
            print(f"{t['respuesta']}\n")


if __name__ == "__main__":
    main()
