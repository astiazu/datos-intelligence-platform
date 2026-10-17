# app\services\persistencia_adquisicion_obs_digital_service.py


from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.evidencia_digital import EvidenciaDigital
from app.models.publicacion_digital_observada import (
    PublicacionDigitalObservada,
)
from app.repositories.evidencia_digital_repository import (
    EvidenciaDigitalRepository,
)
from app.repositories.publicacion_digital_repository import (
    PublicacionDigitalRepository,
)


@dataclass(frozen=True)
class DocumentoAdquirido:
    url: str
    contenido: str
    tipo_aparicion: str
    publicado_en: datetime | None = None
    titulo: str | None = None


class PersistenciaAdquisicionObsDigitalService:
    """
    Persiste documentos ya recuperados y evaluados.

    No realiza búsquedas ni llamadas a IA.
    No ejecuta commit: la transacción pertenece al coordinador.
    """

    TIPOS_APARICION = {
        "PUBLICACION_PROPIA",
        "MENCION_TEXTUAL",
        "ETIQUETA",
        "REFERENCIA_CONTEXTUAL_VERIFICADA",
        "OTRA",
    }

    def __init__(self) -> None:
        self.publicaciones = PublicacionDigitalRepository()
        self.evidencias = EvidenciaDigitalRepository()

    def incorporar(
        self,
        db: Session,
        *,
        observacion_digital_id: UUID,
        ejecucion_id: UUID,
        documento: DocumentoAdquirido,
    ) -> tuple[PublicacionDigitalObservada, EvidenciaDigital, bool]:
        url = documento.url.strip()
        contenido = documento.contenido.strip()

        if not url or not contenido:
            raise ValueError(
                "La evidencia requiere URL y contenido recuperado."
            )

        if documento.tipo_aparicion not in self.TIPOS_APARICION:
            raise ValueError("Tipo de aparición no reconocido.")

        ahora = datetime.now(timezone.utc)

        publicacion = self.publicaciones.obtener_por_url(
            db,
            observacion_digital_id,
            url,
        )

        nueva_publicacion = publicacion is None

        if nueva_publicacion:
            publicacion = PublicacionDigitalObservada(
                observacion_digital_id=observacion_digital_id,
                plataforma="WEB_PUBLICA",
                external_id=None,
                url_canonica=url,
                tipo_publicacion="DOCUMENTO_WEB",
                tipo_aparicion=documento.tipo_aparicion,
                titulo=documento.titulo,
                contenido=contenido,
                publicado_en=documento.publicado_en,
                primera_observacion_en=ahora,
                ultima_observacion_en=ahora,
            )
            publicacion = self.publicaciones.crear(
                db,
                publicacion,
            )

        # Evitar duplicar evidencia del mismo documento
        # dentro de la misma ejecución.
        evidencia_existente = db.scalar(
            select(EvidenciaDigital).where(
                EvidenciaDigital.publicacion_id == publicacion.id,
                EvidenciaDigital.ejecucion_id == ejecucion_id,
                EvidenciaDigital.tipo == "DOCUMENTO_WEB",
            )
        )

        if evidencia_existente is not None:
            return publicacion, evidencia_existente, False

        # Una fecha posterior verificable puede completar una publicación
        # anteriormente sin fecha, sin alterar las evidencias históricas.
        # Nunca se sobrescribe una fecha ya registrada: las discrepancias
        # requieren revisión documental, no una actualización silenciosa.
        if (
            not nueva_publicacion
            and publicacion.publicado_en is None
            and documento.publicado_en is not None
        ):
            publicacion.publicado_en = documento.publicado_en

        evidencia = EvidenciaDigital(
            publicacion_id=publicacion.id,
            ejecucion_id=ejecucion_id,
            tipo="DOCUMENTO_WEB",
            contenido=contenido,
            autor_publico=None,
            external_id=None,
            origen_adquisicion="WEB_PUBLICA",
            archivo_origen=None,
            contenido_en=documento.publicado_en,
            incorporado_en=ahora,
        )

        evidencia = self.evidencias.crear(db, evidencia)

        if not nueva_publicacion:
            publicacion.ultima_observacion_en = ahora

        return publicacion, evidencia, True



    def incorporar_social_desde_informe(
        self, db: Session, *, observacion_digital_id: UUID,
        ejecucion_id: UUID, informe: dict, archivo_origen: str,
        url_publicacion: str, fecha_publicacion: datetime,
    ) -> dict:
        """Incorpora evidencia social validada, sin IA ni commit propio.

        La clasificación permanece en analisis.json; los IDs externos enlazan
        cada evidencia con ese resultado. No inventa relaciones padre-hijo.
        """
        from app.models.ejecucion_observacion_digital import EjecucionObservacionDigital

        corte = db.get(EjecucionObservacionDigital, ejecucion_id)
        if corte is None or corte.observacion_digital_id != observacion_digital_id:
            raise ValueError("La ejecución no pertenece a la observación.")
        if corte.estado in ("CANCELADA", "FALLIDA", "FINALIZADA"):
            raise ValueError("El corte no admite incorporaciones en su estado actual.")
        if not corte.fecha_desde.date() <= fecha_publicacion.date() <= corte.fecha_hasta.date():
            raise ValueError("La publicación está fuera del período del corte.")
        if informe.get("ejecucion_referencia") != str(ejecucion_id):
            raise ValueError("El informe no pertenece al corte.")
        if informe.get("compatibilidad_temporal") == "FUERA_DEL_PERIODO":
            raise ValueError("El informe indica incompatibilidad temporal.")
        originales = informe.get("evidencias_originales") or {}
        referencias = informe.get("referencias_por_contenido_id") or {}
        clasificaciones = informe.get("clasificaciones") or []
        ids = [str(c["contenido_id"]) for c in clasificaciones]
        if (not ids or len(ids) != len(set(ids)) or
                set(ids) != set(originales) or set(ids) != set(referencias)):
            raise ValueError("No coincide el universo de evidencias y clasificaciones.")
        if not url_publicacion or not url_publicacion.startswith(("https://", "http://")):
            raise ValueError("Falta URL verificable de publicación.")
        plataforma = str(informe.get("plataforma") or "").upper()
        if plataforma not in ("FACEBOOK", "INSTAGRAM"):
            raise ValueError("Plataforma social no admitida.")

        publicacion = db.scalar(select(PublicacionDigitalObservada).where(
            PublicacionDigitalObservada.observacion_digital_id == observacion_digital_id,
            PublicacionDigitalObservada.plataforma == plataforma,
            PublicacionDigitalObservada.url_canonica == url_publicacion,
        ))
        ahora = datetime.now(timezone.utc)
        if publicacion is None:
            publicacion = self.publicaciones.crear(db, PublicacionDigitalObservada(
                observacion_digital_id=observacion_digital_id,
                plataforma=plataforma, external_id=None,
                url_canonica=url_publicacion, tipo_publicacion="PUBLICACION_SOCIAL",
                tipo_aparicion="MENCION_TEXTUAL",
                publicado_en=fecha_publicacion,
                primera_observacion_en=ahora, ultima_observacion_en=ahora,
            ))
        elif publicacion.publicado_en is not None and publicacion.publicado_en.date() != fecha_publicacion.date():
            raise ValueError("La publicación ya tiene otra fecha: requiere revisión.")
        elif publicacion.publicado_en is None:
            publicacion.publicado_en = fecha_publicacion

        existentes = {
            e.external_id: e for e in db.scalars(select(EvidenciaDigital).where(
                EvidenciaDigital.publicacion_id == publicacion.id,
                EvidenciaDigital.ejecucion_id == ejecucion_id,
                EvidenciaDigital.tipo == "COMENTARIO_RED_SOCIAL",
            )).all()
        }
        incorporadas = 0
        for contenido_id in ids:
            original = originales[contenido_id]
            texto = str(original.get("texto") or "").strip()
            if not texto:
                raise ValueError(f"Evidencia sin texto: {contenido_id}")
            if contenido_id in existentes:
                if existentes[contenido_id].contenido != texto:
                    raise ValueError(f"Conflicto con evidencia persistida: {contenido_id}")
                continue
            ref = referencias[contenido_id]
            fecha_comentario = ref.get("fecha_comentario")
            contenido_en = (datetime.fromisoformat(fecha_comentario).replace(tzinfo=timezone.utc)
                            if fecha_comentario else None)
            self.evidencias.crear(db, EvidenciaDigital(
                publicacion_id=publicacion.id, ejecucion_id=ejecucion_id,
                tipo="COMENTARIO_RED_SOCIAL", contenido=texto,
                autor_publico=ref.get("autor_publico"),
                external_id=contenido_id, origen_adquisicion=plataforma,
                archivo_origen=archivo_origen, contenido_en=contenido_en,
                incorporado_en=ahora,
            ))
            incorporadas += 1
        publicacion.ultima_observacion_en = ahora
        if corte.estado == "PENDIENTE":
            corte.estado = "PARCIAL"
            corte.iniciada_en = ahora
        return {"ejecucion_id": str(ejecucion_id), "publicacion_id": str(publicacion.id),
                "total_clasificaciones": len(ids), "incorporadas": incorporadas,
                "ya_existentes": len(ids) - incorporadas, "estado_corte": corte.estado}
