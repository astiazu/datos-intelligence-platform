from uuid import uuid4
from app.services.semantic.consolidator import SemanticConsolidator

a, b = str(uuid4()), str(uuid4())
def hallazgo(etiqueta, identificador):
    return {"etiqueta": etiqueta, "evidencias": [{"contenido_id": identificador, "confianza": 0.9}]}
def lote(numero, identificador, etiqueta):
    return {"numero_lote": numero, "contenido_ids": [identificador], "resultado": {
        "hallazgos_universales": {},
        "hallazgos_contextuales": {"dimensiones_contextuales": [{
            "nombre": "Valoración dirigida", "origen": "MARCO_ANALISIS",
            "hallazgos": [hallazgo(etiqueta, identificador)]
        }]}
    }}
consolidador = SemanticConsolidator.__new__(SemanticConsolidator)
salida = consolidador.consolidar({
    "ingesta_id": str(uuid4()), "total_contenidos": 2, "total_lotes": 2,
    "lotes": [lote(1, a, "Positiva hacia Porretti"), lote(2, b, "Positiva hacia otra lista")],
})
dimensiones = salida.get("dimensiones_contextuales", [])
assert len(dimensiones) == 1, dimensiones
hallazgos = dimensiones[0]["hallazgos"]
assert len(hallazgos) == 2, hallazgos
assert {h["etiqueta"] for h in hallazgos} == {"Positiva hacia Porretti", "Positiva hacia otra lista"}
assert {e["contenido_id"] for h in hallazgos for e in h["evidencias"]} == {a, b}
assert all(h["cantidad_evidencias"] == 1 for h in hallazgos)
print("P4.8.7 OK: destinatarios separados y evidencias conservadas")
