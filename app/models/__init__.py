# app/models/__init__.py

from app.models.base import Base
from app.models.cliente import Cliente
from app.models.contacto import Contacto
from app.models.investigacion import Investigacion
from app.models.muestra import Muestra, MuestraMiembro
from app.models.proyecto import Proyecto
from app.models.contexto_inicial_proyecto import ContextoInicialProyecto
# == Observación Digital == 
from app.models.observacion_digital_proyecto import (
    ObservacionDigitalProyecto,
)
from app.models.identificador_observacion_digital import (
    IdentificadorObservacionDigital,
)
from app.models.ejecucion_observacion_digital import (
    EjecucionObservacionDigital,
)
from app.models.fuente_observacion_digital import (
    FuenteObservacionDigital,
)
from app.models.publicacion_digital_observada import (
    PublicacionDigitalObservada,
)
from app.models.metrica_publicacion_digital import (
    MetricaPublicacionDigital,
)
from app.models.evidencia_digital import EvidenciaDigital
from app.models.adquisicion_observacion_digital import (
    AdquisicionObservacionDigital,
)
from app.models.snapshot_metrica_publicacion_digital import (
    SnapshotMetricaPublicacionDigital,
)
from app.models.intento_reinspeccion_documental import (
    IntentoReinspeccionDocumental,
)

# == Investigación Encuestas ==
from app.models.plan_investigacion_contexto import (
    PlanInvestigacionContexto,
)
from app.models.fuente_contexto_proyecto import (
    FuenteContextoProyecto,
)
from app.models.hallazgo_contexto_proyecto import (
    HallazgoContextoProyecto,
)
from app.models.universo import UniversoMiembro, UniversoSnapshot
from app.models.encuesta import (
    Encuesta,
    EncuestaSeccion,
    Pregunta,
    PreguntaOpcion,
)
from app.models.campana import Campana
from app.models.participacion import Participacion
from app.models.respuesta import Respuesta, RespuestaOpcion
from app.models.usuario import Usuario
from app.models.usuario_cliente import UsuarioCliente

# == ESCUCHA ==
from app.models.fuente import Fuente
from app.models.contexto_fuente import ContextoFuente
from app.models.actor_fuente import ActorFuente
from app.models.ingesta import Ingesta
from app.models.resultado_semantico import ResultadoSemantico
from app.models.presentacion_contextual import PresentacionContextual
from app.models.contenido import Contenido
from app.models.escucha import Escucha
from app.models.escucha_contexto import EscuchaContexto
from app.models.investigacion_contexto import InvestigacionContexto

__all__ = [
    "Base",
    "Cliente",
    "Contacto",
    "Investigacion",
    "Muestra",
    "MuestraMiembro",
    "Proyecto",
    "ContextoInicialProyecto",
    # == Observación Digital ==
    "ObservacionDigitalProyecto",
    "IdentificadorObservacionDigital",
    "EjecucionObservacionDigital",
    "FuenteObservacionDigital",
    "PublicacionDigitalObservada",
    "MetricaPublicacionDigital",
    "EvidenciaDigital",
    "AdquisicionObservacionDigital",
    "SnapshotMetricaPublicacionDigital",
    "IntentoReinspeccionDocumental",
    # == Investigacion / Encuestas ==
    "PlanInvestigacionContexto", 
    "FuenteContextoProyecto",
    "HallazgoContextoProyecto",  
    "UniversoMiembro",
    "UniversoSnapshot",
    "Encuesta",
    "EncuestaSeccion",
    "Pregunta",
    "PreguntaOpcion",
    "Campana",
    "Participacion",
    "Respuesta",
    "RespuestaOpcion",
    "Usuario",
    "UsuarioCliente",
    # aca - ESCUCHA
    "Fuente",
    "ContextoFuente",
    "ActorFuente",
    "Ingesta",
    "ResultadoSemantico",  
    "PresentacionContextual",  
    "Contenido",
    "Escucha",
    "EscuchaContexto",    
    "InvestigacionContexto",    
]
