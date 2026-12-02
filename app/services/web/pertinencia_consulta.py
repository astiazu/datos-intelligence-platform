# app\services\web\pertinencia_consulta.py


from dataclasses import dataclass
import re

from app.services.web.verificacion_marco_busqueda import (
    contiene,
    evaluar_admision,
    marco_operativo,
    tokens as tokens_marco,
)

@dataclass
class ResultadoPertinencia:
    estado: str
    score: int
    motivo: str
    relaciones_matcheadas: list

@dataclass
class PlanConsulta:
    objeto: str
    relaciones: list

def _normalizar(texto: str) -> str:
    import unicodedata
    texto = unicodedata.normalize("NFKD", texto.casefold())
    texto = "".join(c for c in texto if not unicodedata.combining(c))
    return re.sub(r"[^\w]+", " ", texto).strip()


def _palabras(texto: str) -> list[str]:
    return _normalizar(texto).split()


def interpretar_consulta(consulta: str) -> PlanConsulta:
    # Soporta "Juan Zamora, candidato..." o "entidad: Juan Zamora"
    if "," in consulta:
        partes = [p.strip() for p in consulta.split(",")]
        objeto = partes[0]
        relaciones = [p for p in partes[1:] if p]
    elif consulta.lower().startswith("entidad:"):
        objeto = consulta.split(":",1)[1].strip()
        relaciones = []
    else:
        objeto = consulta.strip()
        relaciones = []
    return PlanConsulta(objeto=objeto, relaciones=relaciones)

class EvaluadorPertinenciaConsulta:
    def _extraer_objeto(self, consulta: str) -> str:
        return interpretar_consulta(consulta).objeto
    
    def _extraer_relaciones(self, consulta: str) -> list:
        return interpretar_consulta(consulta).relaciones

    def evaluar(self, titulo: str, descripcion: str, consulta: str) -> ResultadoPertinencia:
        if ";" in consulta:
            marco = marco_operativo(consulta)
            texto = f"{titulo} {descripcion}"
            nombres = marco["entidades"]
            if not any(contiene(texto, nombre) for nombre in nombres):
                palabras_texto = set(tokens_marco(texto))
                parcial = any(
                    palabra in palabras_texto
                    for nombre in nombres for palabra in tokens_marco(nombre)
                    if len(palabra) >= 3
                )
                motivo = (
                    "Coincidencia nominal parcial en el texto disponible"
                    if parcial else "Sin coincidencia nominal en el texto disponible"
                )
                return ResultadoPertinencia("POR_VERIFICAR", 0, motivo, [])

            coincide, _, faceta = evaluar_admision(titulo, descripcion, marco)
            if coincide:
                return ResultadoPertinencia(
                    "PERTINENTE", 2,
                    "Coincidencia textual de denominación, contexto y territorio",
                    [faceta],
                )
            return ResultadoPertinencia(
                "POR_VERIFICAR", 1,
                "Denominación presente con respaldo textual insuficiente de contexto o territorio",
                [],
            )

        palabras = _palabras(f"{titulo} {descripcion}")
        plan = interpretar_consulta(consulta)
        objeto = _palabras(plan.objeto)
        if not objeto:
            return ResultadoPertinencia("NO_PERTINENTE", 0, "Objeto vacío", [])

        # Exigir la secuencia completa del objeto, no subcadenas ni homónimos parciales.
        objeto_exacto = any(palabras[i:i + len(objeto)] == objeto
                            for i in range(len(palabras) - len(objeto) + 1))
        if not objeto_exacto:
            return ResultadoPertinencia("NO_PERTINENTE", 0, "No aparece el objeto exacto", [])

        # Sin relaciones explícitas, el nombre por sí solo NO habilita análisis.
        if not plan.relaciones:
            return ResultadoPertinencia("BAJA_PERTINENCIA", 1,
                                        "Objeto presente, sin contexto exigido", [])

        # Equivalencias conceptuales transversales, no específicas de una identidad.
        # Una equivalencia es señal PRELIMINAR, nunca verificación de identidad.
        stopwords = {"de", "del", "la", "el", "los", "las", "en", "y", "a", "por", "para"}
        familias = (
            {"musico", "musica", "music", "musical", "cantante", "cantar", "canto", "concierto", "recital", "folk", "folklore", "folclore", "folclorico", "folklorico", "escenario", "banda", "cancion", "disco"},
            {"cordoba", "cba", "cordobes", "cordobesa"},
            {"turismo", "turistico", "turistica", "turista", "viajes", "viaje"},
            {"cultura", "cultural", "culturales"},
            {"candidato", "candidata", "candidatura", "elecciones", "electoral", "intendencia", "intendente", "intendenta"},
        )
        presentes = set(palabras)

        def expandir(token: str) -> set[str]:
            for familia in familias:
                if token in familia:
                    return familia
            return {token}

        coincidencias = []
        equivalencias = []
        for relacion in plan.relaciones:
            tokens = list(dict.fromkeys(t for t in _palabras(relacion) if t not in stopwords))
            if not tokens:
                continue
            directos = sum(t in presentes for t in tokens)
            minimo = 1 if len(tokens) == 1 else 2
            if directos >= minimo:
                coincidencias.append(relacion)
                continue
            conceptuales = [t for t in tokens if expandir(t) & presentes]
            if len(conceptuales) >= minimo:
                equivalencias.append(relacion)

        if coincidencias:
            return ResultadoPertinencia(
                "PERTINENTE", 1 + len(coincidencias),
                "Objeto exacto y contexto textual coincidente; identidad no verificada",
                coincidencias,
            )
        if equivalencias:
            return ResultadoPertinencia(
                "POR_VERIFICAR", 1 + len(equivalencias),
                "Objeto exacto y equivalencias conceptuales del Marco; requiere confirmar identidad",
                equivalencias,
            )
        return ResultadoPertinencia(
            "BAJA_PERTINENCIA", 1,
            "Objeto presente sin relación contextual suficiente; conservar para revisión técnica",
            [],
        )
