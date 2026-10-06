from __future__ import annotations

from dataclasses import dataclass, field
from uuid import UUID

from app.schemas.investigador_contexto import (
    InvestigadorContextoInput,
    ResultadoInvestigacionContexto,
)


@dataclass
class ErrorValidacionInvestigacion:
    codigo: str
    mensaje: str
    contenido_id: UUID | None = None


@dataclass
class ResultadoValidacionInvestigacion:
    valido: bool
    errores: list[ErrorValidacionInvestigacion] = field(
        default_factory=list
    )


class ValidadorInvestigacionContextoService:
    """
    Valida determinísticamente una respuesta del Investigador
    contra el corpus que DATOS realmente le entregó.

    Este servicio:
    - valida referencias al corpus;
    - valida existencia literal de fragmentos citados;
    - valida reglas estructurales de atribución;
    - valida niveles epistemológicos permitidos.

    No interpreta significado.
    No decide verdad.
    No determina relevancia semántica.
    No persiste resultados.
    """

    NIVELES_CERTEZA = {
        "DOCUMENTADO",
        "PARCIAL",
        "CONTRADICTORIO",
        "INCIERTO",
    }

    TIPOS_CON_ATRIBUCION_OBLIGATORIA = {
        "DECLARACION_OBJETO",
        "AFIRMACION_TERCERO",
    }

    def validar(
        self,
        entrada: InvestigadorContextoInput,
        resultado: ResultadoInvestigacionContexto,
    ) -> ResultadoValidacionInvestigacion:

        documentos = {
            documento.contenido_id: documento
            for documento in entrada.documentos
        }

        errores: list[ErrorValidacionInvestigacion] = []

        # ---------------------------------------------------------
        # FUENTES
        # ---------------------------------------------------------
        # El Investigador no descubre fuentes.
        # Trabaja exclusivamente con el corpus recibido.
        # Por lo tanto, resultado.fuentes debe permanecer vacío.
        # ---------------------------------------------------------

        if resultado.fuentes:
            errores.append(
                ErrorValidacionInvestigacion(
                    codigo="FUENTES_NO_PERMITIDAS",
                    mensaje=(
                        "El Investigador devolvió fuentes nuevas, "
                        "pero sólo puede trabajar con el corpus "
                        "entregado por DATOS."
                    ),
                )
            )

        # ---------------------------------------------------------
        # HALLAZGOS
        # ---------------------------------------------------------

        for indice, hallazgo in enumerate(
            resultado.hallazgos,
            start=1,
        ):
            # -----------------------------------------------------
            # NIVEL DE CERTEZA
            # -----------------------------------------------------

            if hallazgo.nivel_certeza not in self.NIVELES_CERTEZA:
                errores.append(
                    ErrorValidacionInvestigacion(
                        codigo="NIVEL_CERTEZA_INVALIDO",
                        mensaje=(
                            f"Hallazgo {indice}: nivel_certeza "
                            f"'{hallazgo.nivel_certeza}' no permitido."
                        ),
                    )
                )

            # -----------------------------------------------------
            # TIPO DE AFIRMACIÓN / ATRIBUCIÓN
            # -----------------------------------------------------

            tipo_afirmacion = hallazgo.tipo_afirmacion.value

            if (
                tipo_afirmacion
                in self.TIPOS_CON_ATRIBUCION_OBLIGATORIA
                and not hallazgo.atribuido_a
            ):
                errores.append(
                    ErrorValidacionInvestigacion(
                        codigo="ATRIBUCION_REQUERIDA",
                        mensaje=(
                            f"Hallazgo {indice}: tipo_afirmacion "
                            f"{tipo_afirmacion} requiere "
                            "atribuido_a."
                        ),
                    )
                )

            # -----------------------------------------------------
            # EVIDENCIA OBLIGATORIA
            # -----------------------------------------------------

            if not hallazgo.evidencias:
                errores.append(
                    ErrorValidacionInvestigacion(
                        codigo="HALLAZGO_SIN_EVIDENCIA",
                        mensaje=(
                            f"Hallazgo {indice}: no contiene "
                            "evidencia asociada."
                        ),
                    )
                )

            # -----------------------------------------------------
            # VALIDACIÓN DE CADA EVIDENCIA
            # -----------------------------------------------------

            for evidencia in hallazgo.evidencias:
                documento = documentos.get(
                    evidencia.contenido_id
                )

                # El contenido citado debe pertenecer exactamente
                # al corpus entregado al Investigador.
                if documento is None:
                    errores.append(
                        ErrorValidacionInvestigacion(
                            codigo="CONTENIDO_NO_AUTORIZADO",
                            mensaje=(
                                f"Hallazgo {indice}: contenido_id "
                                f"{evidencia.contenido_id} no pertenece "
                                "al corpus entregado."
                            ),
                            contenido_id=evidencia.contenido_id,
                        )
                    )
                    continue

                # Si Gemini devuelve un fragmento, éste debe existir
                # literalmente en el documento.
                #
                # Sólo normalizamos espacios y mayúsculas/minúsculas.
                # No usamos similitud difusa porque una paráfrasis
                # no debe convertirse en una cita textual válida.
                if evidencia.fragmento:
                    fragmento = self._normalizar(
                        evidencia.fragmento
                    )

                    texto = self._normalizar(
                        documento.texto
                    )

                    if fragmento not in texto:
                        errores.append(
                            ErrorValidacionInvestigacion(
                                codigo="FRAGMENTO_NO_ENCONTRADO",
                                mensaje=(
                                    f"Hallazgo {indice}: el fragmento "
                                    "citado no aparece literalmente en "
                                    f"el contenido "
                                    f"{evidencia.contenido_id}."
                                ),
                                contenido_id=evidencia.contenido_id,
                            )
                        )

        # ---------------------------------------------------------
        # CONTRADICCIONES
        # ---------------------------------------------------------

        for indice, contradiccion in enumerate(
            resultado.contradicciones,
            start=1,
        ):
            for contenido_id in (
                contradiccion.contenidos_relacionados
            ):
                if contenido_id not in documentos:
                    errores.append(
                        ErrorValidacionInvestigacion(
                            codigo=(
                                "CONTRADICCION_CONTENIDO_NO_AUTORIZADO"
                            ),
                            mensaje=(
                                f"Contradicción {indice}: contenido_id "
                                f"{contenido_id} no pertenece al corpus."
                            ),
                            contenido_id=contenido_id,
                        )
                    )

        # ---------------------------------------------------------
        # RESULTADO
        # ---------------------------------------------------------

        return ResultadoValidacionInvestigacion(
            valido=not errores,
            errores=errores,
        )

    @staticmethod
    def _normalizar(texto: str) -> str:
        """
        Normalización mínima destinada únicamente a comprobar
        citas textuales.

        No corrige palabras.
        No elimina puntuación.
        No realiza matching aproximado.
        """
        return " ".join(
            texto.split()
        ).strip().lower()