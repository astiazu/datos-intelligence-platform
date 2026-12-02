from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes.clientes import router as clientes_router
from app.api.routes.proyectos import router as proyectos_router
from app.api.routes.busqueda_digital import router as busqueda_digital_router
from app.api.routes.conocimiento_contexto_proyecto import (
    router as conocimiento_contexto_proyecto_router,
)
from app.api.routes.planes_investigacion_contexto import (
    router as planes_investigacion_contexto_router,
)
from app.api.routes.contextos_iniciales_proyecto import (
    router as contextos_iniciales_proyecto_router,
)
# == Observaciones Digitales ==
from app.api.routes.observaciones_digitales_proyecto import (
    router as observaciones_digitales_proyecto_router,
)
from app.api.routes.identificadores_observacion_digital import (
    router as identificadores_observacion_digital_router,
)
from app.api.routes.ejecuciones_observacion_digital import (
    router as ejecuciones_observacion_digital_router,
)

from app.api.routes.contactos import router as contactos_router
from app.api.routes.investigaciones import router as investigaciones_router
from app.api.routes.universo_router import router as universo_router
from app.api.routes.muestra_router import router as muestra_router
from app.api.routes.encuesta_router import router as encuesta_router
from app.api.routes.pregunta_router import router as pregunta_router
from app.api.routes.campana_router import router as campana_router
from app.api.routes.participacion_router import router as participacion_router
from app.api.routes.respuesta_router import router as respuesta_router
from app.api.routes.analytics_router import router as analytics_router
from app.api.routes.auth_router import router as auth_router
from app.api.routes.usuario_cliente_router import router as usuario_cliente_router
from app.api.routes.usuario_router import router as usuario_router
from app.api.routes.escucha_router import router as escucha_router
from app.api.routes.escucha_contexto_router import router as escucha_contexto_router
from app.api.routes.fuente_router import router as fuente_router
from app.api.routes.contexto_fuente_router import router as contexto_fuente_router
from app.api.routes.ingesta_router import router as ingesta_router
from app.api.routes.contenido_router import router as contenido_router
from app.api.routes.actor_fuente_router import router as actor_fuente_router
from app.api.routes.resultados_ingesta_router import router as resultados_ingesta_router
from app.api.routes.capturas_sociales_observacion import (
    router as capturas_sociales_router,
)

from app.core.config import settings

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description=(
        "Plataforma de investigación, escucha "
        "y análisis de opinión pública."
    ),
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(clientes_router)
app.include_router(proyectos_router)
app.include_router(busqueda_digital_router)
app.include_router(conocimiento_contexto_proyecto_router)
app.include_router(planes_investigacion_contexto_router)
app.include_router(contextos_iniciales_proyecto_router)
app.include_router(contactos_router)
app.include_router(investigaciones_router)
app.include_router(universo_router)
app.include_router(muestra_router)
app.include_router(encuesta_router)
app.include_router(pregunta_router)
app.include_router(campana_router)
app.include_router(participacion_router)
app.include_router(respuesta_router)
app.include_router(analytics_router)
app.include_router(auth_router)
app.include_router(usuario_cliente_router)
app.include_router(usuario_router)
app.include_router(escucha_router)
app.include_router(escucha_contexto_router)
app.include_router(fuente_router)
app.include_router(contexto_fuente_router)
app.include_router(ingesta_router)
app.include_router(contenido_router)
app.include_router(actor_fuente_router)
app.include_router(resultados_ingesta_router)
app.include_router(observaciones_digitales_proyecto_router)
app.include_router(identificadores_observacion_digital_router)
app.include_router(ejecuciones_observacion_digital_router)
app.include_router(capturas_sociales_router)

@app.get("/")
def root():
    return {
        "app": settings.app_name,
        "version": settings.app_version,
        "status": "ok",
    }


@app.get("/health")
def health():
    return {
        "status": "healthy"
    }

