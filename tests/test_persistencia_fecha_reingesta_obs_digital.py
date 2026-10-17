from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import Mock
from uuid import uuid4

from app.services.persistencia_adquisicion_obs_digital_service import (
    DocumentoAdquirido, PersistenciaAdquisicionObsDigitalService,
)


def preparar(publicado_en=None, evidencia_existente=None):
    servicio = PersistenciaAdquisicionObsDigitalService()
    publicacion = SimpleNamespace(id=uuid4(), publicado_en=publicado_en, ultima_observacion_en=None)
    servicio.publicaciones.obtener_por_url = Mock(return_value=publicacion)
    servicio.evidencias.crear = Mock(side_effect=lambda db, evidencia: evidencia)
    db = Mock()
    db.scalar.return_value = evidencia_existente
    return servicio, db, publicacion


def incorporar(servicio, db, fecha):
    return servicio.incorporar(
        db, observacion_digital_id=uuid4(), ejecucion_id=uuid4(),
        documento=DocumentoAdquirido(
            url='https://example.org/noticia', contenido='Contenido',
            tipo_aparicion='MENCION_TEXTUAL', publicado_en=fecha,
        ),
    )


def test_reingesta_completa_fecha_faltante():
    fecha = datetime(2021, 6, 1, tzinfo=timezone.utc)
    servicio, db, publicacion = preparar()
    _, evidencia, creada = incorporar(servicio, db, fecha)
    assert creada is True
    assert publicacion.publicado_en == fecha
    assert evidencia.contenido_en == fecha


def test_reingesta_no_sobrescribe_fecha_preexistente():
    original = datetime(2021, 6, 1, tzinfo=timezone.utc)
    distinta = datetime(2026, 10, 1, tzinfo=timezone.utc)
    servicio, db, publicacion = preparar(original)
    incorporar(servicio, db, distinta)
    assert publicacion.publicado_en == original


def test_reingesta_sin_fecha_no_borra_fecha():
    original = datetime(2021, 6, 1, tzinfo=timezone.utc)
    servicio, db, publicacion = preparar(original)
    incorporar(servicio, db, None)
    assert publicacion.publicado_en == original


def test_duplicado_mismo_corte_no_altera_fecha():
    fecha = datetime(2021, 6, 1, tzinfo=timezone.utc)
    existente = object()
    servicio, db, publicacion = preparar(evidencia_existente=existente)
    _, evidencia, creada = incorporar(servicio, db, fecha)
    assert creada is False
    assert evidencia is existente
    assert publicacion.publicado_en is None
    servicio.evidencias.crear.assert_not_called()
