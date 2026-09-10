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