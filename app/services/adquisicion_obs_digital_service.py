# app\services\adquisicion_obs_digital_service.py


# app/services/adquisicion_obs_digital_service.py

from __future__ import annotations

from datetime import datetime, timezone
from uuid import UUID
from google.genai.errors import ServerError, ClientError

from app.services.plan_adquisicion_observacion_digital import (
    PlanAdquisicionObservacionDigital,
)

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models.fuente_observacion_digital import (
    FuenteObservacionDigital,
)
from app.repositories.fuente_observacion_digital_repository import (
    FuenteObservacionDigitalRepository,
)
from app.schemas.planificador_adquisicion_observacion_digital import (
    PlanificadorAdquisicionObservacionDigitalInput,
)
from app.schemas.pertinencia_obs_digital import (
    PertinenciaObsDigitalInput,
)
from app.services.adquisicion_web_publica_service import (
    AdquisicionWebPublicaService,
)
from app.services.ejecucion_observacion_digital_service import (
    EjecucionObservacionDigitalService,
)
from app.services.pertinencia_obs_digital_service import (
    PertinenciaObsDigitalService,
)
from app.services.persistencia_adquisicion_obs_digital_service import (
    DocumentoAdquirido,
    PersistenciaAdquisicionObsDigitalService,
)
from app.services.plan_adquisicion_obs_digital_service import (
    PlanificadorAdquisicionObservacionDigitalService,
)
from app.services.buscador_contexto_provider import (
    DocumentoNoRecuperableError,
)


class AdquisicionObsDigitalService:
    """
    Coordinador de adquisición digital P4.8.

    Utiliza los servicios existentes sin duplicar
    sus responsabilidades.

    Flujo:
    1. Leer snapshots congelados.
    2. Generar plan.
    3. Descubrir candidatos.
    4. Recuperar documentos.
    5. Evaluar período.
    6. Evaluar pertinencia.
    7. Persistir fuente y evidencias.
    8. Finalizar ejecución.

    Las llamadas externas se realizan antes
    de la transacción de persistencia.
    """

    MAX_DOCUMENTOS = 30

    @staticmethod
    def _cumple_controles_admision(evaluacion) -> bool:
        return (
            evaluacion.estado_identidad == "SUSTENTADA"
            and evaluacion.relacion_marco == "SUSTENTADA"
            and evaluacion.suficiencia_documental == "SUFICIENTE"
        )
    
    def __init__(self) -> None:
        self.ejecuciones = (
            EjecucionObservacionDigitalService()
        )
        self.planificador = (
            PlanificadorAdquisicionObservacionDigitalService()
        )
        self.web = AdquisicionWebPublicaService()
        self.pertinencia = PertinenciaObsDigitalService()
        self.persistencia = (
            PersistenciaAdquisicionObsDigitalService()
        )
        self.fuentes = FuenteObservacionDigitalRepository()

    @staticmethod
    def _fecha_utc(
        valor: datetime | None,
    ) -> datetime | None:
        if valor is None:
            return None

        if valor.tzinfo is None:
            # La base local puede devolver datetimes naive.
            # Se interpretan como UTC por convención.
            return valor.replace(tzinfo=timezone.utc)

        return valor.astimezone(timezone.utc)

    def _evaluar_periodo(
        self,
        ejecucion,
        publicado_en: datetime | None,
    ) -> str:
        if publicado_en is None:
            return "NO_DETERMINABLE"

        desde = self._fecha_utc(ejecucion.fecha_desde)
        hasta = self._fecha_utc(ejecucion.fecha_hasta)
        fecha = self._fecha_utc(publicado_en)

        if fecha < desde or fecha > hasta:
            return "FUERA_PERIODO"

        return "DENTRO_PERIODO"

    @staticmethod
    def _identidades_congeladas(ejecucion) -> list[str]:
        valores = []
        vistos = set()

        for item in ejecucion.identidad_snapshot or []:
            if not isinstance(item, dict):
                continue

            if not item.get("activo", True):
                continue

            valor = item.get("valor")

            if not isinstance(valor, str):
                continue

            valor = valor.strip()
            clave = valor.casefold()

            if valor and clave not in vistos:
                vistos.add(clave)
                valores.append(valor)

        return valores

    def ejecutar(
        self,
        db: Session,
        ejecucion_id: UUID,
    ):
        ejecucion = self.ejecuciones.obtener_por_id(
            db,
            ejecucion_id,
        )

        if ejecucion.estado != "EN_PROCESO":
            raise HTTPException(
                status_code=409,
                detail=(
                    "La ejecución debe estar EN_PROCESO "
                    "para adquirir evidencia."
                ),
            )

        # No repetir una adquisición ya registrada.
        if self.fuentes.listar_por_ejecucion(
            db,
            ejecucion_id,
        ):
            raise HTTPException(
                status_code=409,
                detail=(
                    "La ejecución ya tiene fuentes registradas."
                ),
            )

        try:
            return self._procesar(db, ejecucion)

        except Exception:
            db.rollback()

            # La ejecución ya fue iniciada y confirmada
            # previamente. Registramos el fallo operativo.
            try:
                ejecucion = (
                    self.ejecuciones.obtener_por_id(
                        db,
                        ejecucion_id,
                    )
                )

                if ejecucion.estado == "EN_PROCESO":
                    ejecucion.estado = "FALLIDA"
                    ejecucion.finalizada_en = (
                        datetime.now(timezone.utc)
                    )
                    db.commit()

            except Exception:
                db.rollback()

            raise

    def _procesar(self, db: Session, ejecucion):
        marco = (
            (ejecucion.marco_snapshot or {})
            .get("marco_observacion", "")
            .strip()
        )

        identidades = self._identidades_congeladas(
            ejecucion
        )

        if not marco or not identidades:
            raise ValueError(
                "El corte no tiene Marco o identidades "
                "congeladas válidas."
            )

        # 1. Planificación con respaldo conservador.
        planificacion_respaldo = False
        motivo_respaldo = None

        try:
            plan = self.planificador.generar(
                PlanificadorAdquisicionObservacionDigitalInput(
                    marco_observacion=marco,
                    identidades=identidades,
                )
            )

        except (ServerError, ClientError) as error:
            codigo = getattr(error, "code", None)

            if codigo not in (429, 503):
                raise

            planificacion_respaldo = True
            motivo_respaldo = f"GEMINI_HTTP_{codigo}"

            plan = PlanAdquisicionObservacionDigital(
                identidades=list(identidades),
                contextos=[],
                dimensiones=[],
            )

        if plan.esta_vacio():
            raise ValueError(
                "El plan de adquisición está vacío."
            )

        # 2. Descubrimiento existente.
        # No reconstruimos consultas ni repetimos buscar().
        descubrimiento = self.web.descubrir(plan)

        consultas = descubrimiento.consultas
        candidatos = descubrimiento.resultados

        documentos = []

        estadisticas = {
            "modo_planificacion": (
                "RESPALDO_IDENTIDAD"
                if planificacion_respaldo
                else "GEMINI"
            ),
            "motivo_respaldo": motivo_respaldo,
            "contextos_planificados": len(plan.contextos),
            "dimensiones_planificadas": len(plan.dimensiones),
            "consultas_ejecutadas": len(consultas),
            "diagnostico_candidatos": [],
            "urls_candidatas": len(candidatos),
            "documentos_procesados": 0,
            "documentos_recuperados": 0,
            "documentos_no_recuperables": 0,
            "fuera_periodo": 0,
            "fecha_no_determinable": 0,
            "sin_fecha_pertinentes": 0,
            "sin_fecha_no_pertinentes": 0,
            "no_pertinentes": 0,
            "errores_pertinencia": 0,
            "evaluaciones_realizadas": 0,
            "pertinentes_admitidos": 0,
            "evidencias_incorporadas": 0,
            "limite_documentos": self.MAX_DOCUMENTOS,
            "candidatos_no_procesados": max(
                0,
                len(candidatos) - self.MAX_DOCUMENTOS,
            ),
            "alcance": "WEB_PUBLICA",
        }

        # 3. Recuperación y validación.
        for candidato in candidatos[:self.MAX_DOCUMENTOS]:
            estadisticas["documentos_procesados"] += 1
            diagnostico = {
                "url": str(candidato.url),
                "consulta": candidato.consulta,
                "resultado": "PENDIENTE",
                "temporalidad": "NO_EVALUADA",
                "identidad_encontrada": None,
                "estado_identidad": None,
                "relacion_marco": None,
                "suficiencia_documental": None,
                "fundamento": None,
            }

            estadisticas["diagnostico_candidatos"].append(diagnostico)

            try:
                documento = self.web.buscador.recuperar(
                    str(candidato.url)
                )
            except DocumentoNoRecuperableError:
                estadisticas[
                    "documentos_no_recuperables"
                ] += 1

                diagnostico["resultado"] = "NO_RECUPERABLE"

                continue

            estadisticas["documentos_recuperados"] += 1

            # 4. Control temporal.
            cobertura = self._evaluar_periodo(
                ejecucion,
                documento.publicado_en,
            )
            diagnostico["temporalidad"] = cobertura

            if cobertura == "FUERA_PERIODO":
                estadisticas["fuera_periodo"] += 1
                diagnostico["resultado"] = "FUERA_PERIODO"
                continue

            if cobertura == "NO_DETERMINABLE":
                estadisticas[
                    "fecha_no_determinable"
                ] += 1

            # 5. Pertinencia existente.
            try:
                evaluacion = self.pertinencia.evaluar(
                    PertinenciaObsDigitalInput(
                        marco_observacion=marco,
                        identidades=identidades,
                        url=str(documento.url),
                        titulo=documento.titulo,
                        contenido=documento.contenido,
                    )
                )
            except Exception:
                estadisticas[
                    "errores_pertinencia"
                ] += 1
                diagnostico["resultado"] = "ERROR_PERTINENCIA"
                continue

            estadisticas["evaluaciones_realizadas"] += 1
            diagnostico["identidad_encontrada"] = (
                evaluacion.identidad_encontrada
            )
            diagnostico["fundamento"] = (
                str(evaluacion.fundamento)[:500]
                if evaluacion.fundamento
                else None
            )

            # P4.8.3.2 — Controles de admisión
            diagnostico["estado_identidad"] = (
                evaluacion.estado_identidad
            )
            diagnostico["relacion_marco"] = (
                evaluacion.relacion_marco
            )
            diagnostico["suficiencia_documental"] = (
                evaluacion.suficiencia_documental
            )

            controles_admision = self._cumple_controles_admision(
                evaluacion
            )

            if evaluacion.pertinente and not controles_admision:
                estadisticas["no_pertinentes"] += 1

                if cobertura == "NO_DETERMINABLE":
                    estadisticas["sin_fecha_no_pertinentes"] += 1

                diagnostico["resultado"] = (
                    "RECHAZADO_CONTROLES_ADMISION"
                )
                continue

            if not evaluacion.pertinente:
                estadisticas["no_pertinentes"] += 1

                if cobertura == "NO_DETERMINABLE":
                    estadisticas[
                        "sin_fecha_no_pertinentes"
                    ] += 1
                
                diagnostico["resultado"] = "NO_PERTINENTE"
                continue

            if not evaluacion.tipo_aparicion:
                estadisticas[
                    "errores_pertinencia"
                ] += 1

                diagnostico["resultado"] = "ERROR_PERTINENCIA"
                continue

            if cobertura == "NO_DETERMINABLE":
                estadisticas[
                    "sin_fecha_pertinentes"
                ] += 1

            diagnostico["resultado"] = "ADMITIDO"
            documentos.append(
                DocumentoAdquirido(
                    url=str(documento.url),
                    titulo=documento.titulo,
                    contenido=documento.contenido,
                    publicado_en=documento.publicado_en,
                    tipo_aparicion=(
                        evaluacion.tipo_aparicion
                    ),
                )
            )

        estadisticas["pertinentes_admitidos"] = (
            len(documentos)
        )

        # La cobertura describe solamente las consultas
        # procesadas por el proveedor, no toda Internet.
        cobertura_parcial = any([
            planificacion_respaldo,
            estadisticas["documentos_no_recuperables"] > 0,
            estadisticas["fecha_no_determinable"] > 0,
            estadisticas["errores_pertinencia"] > 0,
            estadisticas["candidatos_no_procesados"] > 0,
        ])

        estadisticas["cobertura_parcial"] = (
            cobertura_parcial
        )
        # Distinguir ausencia de evidencia de imposibilidad de evaluación.

        estadisticas["pertinencia_no_evaluable"] = (
            estadisticas["errores_pertinencia"] > 0
            and estadisticas["evaluaciones_realizadas"] == 0
        )
        if estadisticas["pertinencia_no_evaluable"]:
            estado_evaluacion = "NO_EVALUABLE"
        elif estadisticas["errores_pertinencia"] > 0:
            estado_evaluacion = "PARCIAL"
        elif estadisticas["evaluaciones_realizadas"] > 0:
            estado_evaluacion = "EVALUADA"
        else:
            estado_evaluacion = "SIN_DOCUMENTOS_EVALUABLES"

        estadisticas["estado_evaluacion_pertinencia"] = (
            estado_evaluacion
        )
        # P4.8.5.14 — Una indisponibilidad total del evaluador
        # no constituye una observación parcialmente evaluada.
        #
        # Se interrumpe antes de crear la fuente o incorporar
        # evidencias. ejecutar() realizará rollback y dejará
        # la ejecución FALLIDA, habilitando su reintento.
        if estado_evaluacion == "NO_EVALUABLE":
            raise RuntimeError(
                "PERTINENCIA_NO_EVALUABLE: "
                "se recuperaron documentos que requerían "
                "evaluación, pero ninguna evaluación "
                "pudo completarse. "
                f"Errores: {estadisticas['errores_pertinencia']}."
            )                
        ahora = datetime.now(timezone.utc)

        # 6. Persistencia transaccional.
        # Los repositories no ejecutan commit.
        fuente = FuenteObservacionDigital(
            ejecucion_id=ejecucion.id,
            plataforma="WEB_PUBLICA",
            provider=self.web.buscador.nombre,
            estado=(
                "PARCIAL"
                if cobertura_parcial
                else "FINALIZADA"
            ),
            capacidades={
                "busqueda_web": True,
                "recuperacion_documental": True,
                "evaluacion_pertinencia": True,
                "metricas_sociales": False,
            },
            detalle_cobertura=dict(estadisticas),
            mensaje_estado=(
                "Pertinencia no evaluable: los documentos recuperados "
                "no pudieron ser evaluados."
                if estado_evaluacion == "NO_EVALUABLE"
                else (
                    "Cobertura parcial: algunas evaluaciones de "
                    "pertinencia no pudieron completarse."
                    if estado_evaluacion == "PARCIAL"
                    else (
                        "Cobertura parcial de web pública."
                        if cobertura_parcial
                        else (
                            "Búsqueda web procesada; no representa "
                            "cobertura total de Internet."
                        )
                    )
                )
            ),
            iniciada_en=ejecucion.iniciada_en or ahora,
            finalizada_en=ahora,
        )

        self.fuentes.crear(db, fuente)

        for documento in documentos:
            _, _, creada = self.persistencia.incorporar(
                db,
                observacion_digital_id=(
                    ejecucion.observacion_digital_id
                ),
                ejecucion_id=ejecucion.id,
                documento=documento,
            )

            if creada:
                estadisticas[
                    "evidencias_incorporadas"
                ] += 1

        fuente.detalle_cobertura = dict(estadisticas)

        ejecucion.estado = (
            "PARCIAL"
            if cobertura_parcial
            else "FINALIZADA"
        )
        ejecucion.finalizada_en = ahora

        db.commit()
        db.refresh(ejecucion)

        return ejecucion


