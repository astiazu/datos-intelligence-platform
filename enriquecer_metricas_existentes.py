"""Backfill idempotente de métricas sin llamar a Gemini ni editar informes."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from app.services.metricas_interaccion import enriquecer_captura


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--aplicar", action="store_true", help="Escribir archivos complementarios")
    args = parser.parse_args()
    raiz = Path(__file__).resolve().parent
    entradas = []
    historica = raiz / "capturas" / "Facebook.mhtml"
    if historica.is_file():
        entradas.append((historica, raiz / "capturas" / "Facebook.metricas_interaccion.json", None))
    for mhtml in sorted((raiz / "capturas" / "observaciones_sociales").glob("*/*/captura.mhtml")):
        estado_path = mhtml.parent / "estado.json"
        estado = json.loads(estado_path.read_text(encoding="utf-8")) if estado_path.is_file() else {}
        entradas.append((mhtml, mhtml.parent / "metricas_interaccion.json", estado.get("recibida_en")))

    print(f"Capturas localizadas: {len(entradas)}")
    for origen, salida, fecha in entradas:
        if salida.exists():
            print(f"YA EXISTE: {salida}")
            continue
        resultado = enriquecer_captura(origen, fecha_captura=fecha, ruta_salida=salida if args.aplicar else None)
        valores = {k: v["valor"] for k, v in resultado["metricas"].items()}
        print(f"{'GUARDADO' if args.aplicar else 'PREVISUALIZACION'}: {resultado['fecha_publicacion']} {valores} -> {salida}")
    if not args.aplicar:
        print("Sin cambios. Ejecutá con --aplicar para persistir los complementos.")


if __name__ == "__main__":
    main()
