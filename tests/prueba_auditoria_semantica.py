
from app.services.semantic.consolidator import SemanticConsolidator


class ProveedorSimulado:
    def resolver_global(self, *, hallazgos, evidencias_contexto=None):
        temas = hallazgos["temas"]
        assert len(temas) == 3, f"Se esperaban 3 temas, llegaron {len(temas)}"

        return {
            "relaciones": {
                "temas": [
                    {
                        "tipo": "EQUIVALENTE",
                        "ids": [
                            temas[0]["_hallazgo_id"],
                            temas[1]["_hallazgo_id"],
                        ],
                        "etiqueta_canonica": "Actividad turística",
                        "confianza": 0.95,
                    },
                    {
                        "tipo": "EQUIVALENTE",
                        "ids": [
                            temas[0]["_hallazgo_id"],
                            temas[2]["_hallazgo_id"],
                        ],
                        "etiqueta_canonica": "Fusión no autorizada",
                        "confianza": 0.40,
                    },
                ]
            },
            "lectura_analitica": None,
        }


def hallazgo(etiqueta, contenido_id):
    return {
        "etiqueta": etiqueta,
        "descripcion": etiqueta,
        "confianza": 0.95,
        "evidencias": [
            {"contenido_id": contenido_id, "confianza": 0.95}
        ],
    }


datos = {
    "ingesta_id": "prueba_local",
    "total_contenidos": 3,
    "lotes": [
        {
            "numero_lote": 1,
            "contenido_ids": ["c1", "c2", "c3"],
            "resultado": {
                "hallazgos_universales": {
                    "temas": [
                        hallazgo("Turismo", "c1"),
                        hallazgo("Actividad turística", "c2"),
                        hallazgo("Estado de las rutas", "c3"),
                    ]
                }
            },
        }
    ],
}

consolidador = SemanticConsolidator(
    relation_provider=ProveedorSimulado()
)

resultado = consolidador.consolidar(datos)
auditoria = resultado["auditoria_consolidacion"]["categorias"]["temas"]
temas_finales = resultado["hallazgos"]["temas"]

fusionados = [
    tema for tema in temas_finales
    if tema.get("consolidacion_semantica") is True
]

assert auditoria["propuestas_recibidas"] == 2, auditoria
assert auditoria["propuestas_validadas"] == 1, auditoria
assert auditoria["relaciones_aceptadas"] == 1, auditoria
assert auditoria["descartadas_validacion"] == 1, auditoria
assert auditoria["fusiones_efectivas"] == 1, auditoria
assert auditoria["hallazgos_originales_fusionados"] == 2, auditoria

assert len(temas_finales) == 2, temas_finales
assert len(fusionados) == 1, fusionados
assert len(fusionados[0]["hallazgos_origen_ids"]) == 2
assert fusionados[0]["cantidad_evidencias"] == 2

print("PRUEBA_FUNCIONAL_OK")
print("Auditoría:", auditoria)
print("Temas finales:", len(temas_finales))
