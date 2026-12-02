from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class PublicacionDigitalObservadaRead(BaseModel):
    id: UUID
    observacion_digital_id: UUID
    plataforma: str
    external_id: str | None
    url_canonica: str | None
    autor: str | None
    cuenta: str | None
    tipo_publicacion: str | None
    tipo_aparicion: str
    titulo: str | None
    contenido: str | None
    publicado_en: datetime | None
    primera_observacion_en: datetime
    ultima_observacion_en: datetime

    model_config = ConfigDict(from_attributes=True)
