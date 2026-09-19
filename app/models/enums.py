from enum import Enum

class OrigenContacto(str, Enum):
    CLIENTE = "CLIENTE"
    PANEL = "PANEL"
    IMPORTACION = "IMPORTACION"
    MANUAL = "MANUAL"
    WHATSAPP = "WHATSAPP"
    FORMULARIO = "FORMULARIO"
    API = "API"
    OTRO = "OTRO"


class EstadoValidacionContacto(str, Enum):
    PENDIENTE = "PENDIENTE"
    VALIDADO = "VALIDADO"
    OBSERVADO = "OBSERVADO"
    POSIBLE_DUPLICADO = "POSIBLE_DUPLICADO"
    INVALIDO = "INVALIDO"


class CanalPreferido(str, Enum):
    WHATSAPP = "WHATSAPP"
    TELEFONO = "TELEFONO"
    EMAIL = "EMAIL"
    SMS = "SMS"
    OTRO = "OTRO"

class EstadoInvestigacion(str, Enum):
    BORRADOR = "BORRADOR"
    DISENO = "DISENO"
    LISTA_PARA_CAMPO = "LISTA_PARA_CAMPO"
    EN_CAMPO = "EN_CAMPO"
    PAUSADA = "PAUSADA"
    CERRADA = "CERRADA"
    ARCHIVADA = "ARCHIVADA"


class TipoInvestigacion(str, Enum):
    OPINION_PUBLICA = "OPINION_PUBLICA"
    ELECTORAL = "ELECTORAL"
    SATISFACCION = "SATISFACCION"
    MERCADO = "MERCADO"
    SOCIAL = "SOCIAL"
    INSTITUCIONAL = "INSTITUCIONAL"
    EXPERIENCIA_CLIENTE = "EXPERIENCIA_CLIENTE"
    OTRO = "OTRO"


class MetodologiaInvestigacion(str, Enum):
    CUANTITATIVA = "CUANTITATIVA"
    CUALITATIVA = "CUALITATIVA"
    MIXTA = "MIXTA"


class TipoMuestreo(str, Enum):
    CENSO = "CENSO"
    ALEATORIO_SIMPLE = "ALEATORIO_SIMPLE"
    ESTRATIFICADO = "ESTRATIFICADO"
    SISTEMATICO = "SISTEMATICO"
    CONGLOMERADOS = "CONGLOMERADOS"
    CUOTAS = "CUOTAS"
    PANEL = "PANEL"
    CONVENIENCIA = "CONVENIENCIA"
    OTRO = "OTRO"

class EstadoUniverso(str, Enum):
    BORRADOR = "BORRADOR"
    CONGELADO = "CONGELADO"
    ARCHIVADO = "ARCHIVADO"


class EstadoMuestra(str, Enum):
    BORRADOR = "BORRADOR"
    SELECCIONADA = "SELECCIONADA"
    CONGELADA = "CONGELADA"
    CERRADA = "CERRADA"


class MetodoSeleccionMuestra(str, Enum):
    CENSO = "CENSO"
    ALEATORIO_SIMPLE = "ALEATORIO_SIMPLE"
    ESTRATIFICADO = "ESTRATIFICADO"
    SISTEMATICO = "SISTEMATICO"
    CUOTAS = "CUOTAS"
    MANUAL = "MANUAL"
    OTRO = "OTRO"

class EstadoEncuesta(str, Enum):
    BORRADOR = "BORRADOR"
    CONGELADA = "CONGELADA"
    ARCHIVADA = "ARCHIVADA"


class TipoPregunta(str, Enum):
    ABIERTA_CORTA = "ABIERTA_CORTA"
    ABIERTA_LARGA = "ABIERTA_LARGA"
    OPCION_UNICA = "OPCION_UNICA"
    OPCION_MULTIPLE = "OPCION_MULTIPLE"
    SI_NO = "SI_NO"
    ESCALA = "ESCALA"
    NUMERICA = "NUMERICA"

class EstadoCampana(str, Enum):
    BORRADOR = "BORRADOR"
    LISTA_PARA_CAMPO = "LISTA_PARA_CAMPO"
    EN_CURSO = "EN_CURSO"
    PAUSADA = "PAUSADA"
    CERRADA = "CERRADA"
    ARCHIVADA = "ARCHIVADA"


class CanalCampana(str, Enum):
    WEB = "WEB"
    WHATSAPP = "WHATSAPP"
    TELEFONICA = "TELEFONICA"
    PRESENCIAL = "PRESENCIAL"
    EMAIL = "EMAIL"
    MIXTA = "MIXTA"
    OTRO = "OTRO"

class EstadoParticipacion(str, Enum):
    PENDIENTE = "PENDIENTE"
    CONTACTADA = "CONTACTADA"
    INICIADA = "INICIADA"
    COMPLETADA = "COMPLETADA"
    RECHAZADA = "RECHAZADA"
    NO_RESPONDE = "NO_RESPONDE"
    ABANDONADA = "ABANDONADA"
    INHABILITADA = "INHABILITADA"

class TipoUsuario(str, Enum):
    USUARIO = "USUARIO"
    ADMIN_PLATAFORMA = "ADMIN_PLATAFORMA"


class RolUsuarioCliente(str, Enum):
    ADMIN_CLIENTE = "ADMIN_CLIENTE"
    OPERADOR = "OPERADOR"
    ANALISTA = "ANALISTA"
    LECTURA = "LECTURA"

# =========================================================
# ESCUCHA
# =========================================================

class TipoFuente(str, Enum):
    RED_SOCIAL = "RED_SOCIAL"
    MENSAJERIA = "MENSAJERIA"
    DATOS = "DATOS"
    WEB = "WEB"
    OTRO = "OTRO"


class CanalFuente(str, Enum):
    FACEBOOK = "FACEBOOK"
    INSTAGRAM = "INSTAGRAM"
    THREADS = "THREADS"
    WHATSAPP = "WHATSAPP"
    TELEGRAM = "TELEGRAM"
    WEB = "WEB"
    DATOS = "DATOS"
    OTRO = "OTRO"

class TipoContextoFuente(str, Enum):
    PUBLICACION = "PUBLICACION"
    CONVERSACION = "CONVERSACION"
    GRUPO = "GRUPO"
    CANAL = "CANAL"
    HILO = "HILO"
    FORMULARIO = "FORMULARIO"
    ENCUESTA = "ENCUESTA"
    OTRO = "OTRO"

class MetodoIngesta(str, Enum):
    INTERNA = "INTERNA"
    PDF_MANUAL = "PDF_MANUAL"
    CSV = "CSV"
    XLSX = "XLSX"
    API = "API"
    WEBHOOK = "WEBHOOK"
    MANUAL = "MANUAL"
    OTRO = "OTRO"


class EstadoIngesta(str, Enum):
    PENDIENTE = "PENDIENTE"
    PROCESANDO = "PROCESANDO"
    COMPLETADA = "COMPLETADA"
    COMPLETADA_CON_ADVERTENCIAS = "COMPLETADA_CON_ADVERTENCIAS"
    FALLIDA = "FALLIDA"


class EstadoExtraccionArchivo(str, Enum):
    NO_APLICA = "NO_APLICA"
    PENDIENTE = "PENDIENTE"
    PARCIAL = "PARCIAL"
    COMPLETA = "COMPLETA"
    FALLIDA = "FALLIDA"


class CompletitudFuente(str, Enum):
    COMPLETA = "COMPLETA"
    PARCIAL = "PARCIAL"
    NO_VERIFICADA = "NO_VERIFICADA"

class TipoContenidoFuente(str, Enum):
    PUBLICACION = "PUBLICACION"
    COMENTARIO = "COMENTARIO"
    RESPUESTA = "RESPUESTA"
    MENSAJE = "MENSAJE"
    OTRO = "OTRO"


class ConfianzaExtraccion(str, Enum):
    ALTA = "ALTA"
    MEDIA = "MEDIA"
    BAJA = "BAJA"
    NO_DETERMINADA = "NO_DETERMINADA"

class RolContextoInvestigacion(str, Enum):
    ORIGEN = "ORIGEN"
    EVIDENCIA = "EVIDENCIA"
    COMPLEMENTO = "COMPLEMENTO"
    SEGUIMIENTO = "SEGUIMIENTO"
    OTRO = "OTRO"