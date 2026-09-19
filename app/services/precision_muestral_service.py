# app\services\precision_muestral_service.py
from math import ceil
from app.schemas.precision_muestral import ConfiguracionPrecisionMuestral

class PrecisionMuestralService:

    Z_POR_CONFIANZA = {
        90.0: 1.645,
        95.0: 1.96,
        99.0: 2.576,
    }
    NIVELES_PRECISION_DEFAULT = {
        "MUY_ALTA": 4.0,
        "ALTA": 5.0,
        "ADECUADA": 7.5,
        "BAJA": 10.0,
    }

    @staticmethod
    def calcular_n_requerido(
        margen_error: float,
        nivel_confianza: float = 95.0,
        proporcion_esperada: float = 0.5,
        tamano_universo: int | None = None,
    ) -> int:
        """
        Calcula el tamaño muestral requerido para estimar una proporción.

        margen_error:
            Porcentaje, por ejemplo 5 para ±5%.

        nivel_confianza:
            90, 95 o 99.

        proporcion_esperada:
            Entre 0 y 1. Si no hay información previa, usar 0.5.

        tamano_universo:
            Si se conoce, aplica corrección por población finita.
            Si es None, usa aproximación para población grande/desconocida.
        """

        if margen_error <= 0 or margen_error >= 100:
            raise ValueError(
                "El margen de error debe ser mayor que 0 y menor que 100."
            )

        if nivel_confianza not in PrecisionMuestralService.Z_POR_CONFIANZA:
            raise ValueError(
                "Nivel de confianza no soportado. Use 90, 95 o 99."
            )

        if not 0 < proporcion_esperada < 1:
            raise ValueError(
                "La proporción esperada debe ser mayor que 0 y menor que 1."
            )

        if tamano_universo is not None and tamano_universo <= 0:
            raise ValueError(
                "El tamaño del universo debe ser mayor que 0."
            )

        z = PrecisionMuestralService.Z_POR_CONFIANZA[nivel_confianza]
        p = proporcion_esperada
        q = 1 - p
        e = margen_error / 100

        n_infinita = (z ** 2 * p * q) / (e ** 2)

        if tamano_universo is None:
            return ceil(n_infinita)

        n_corregida = (
            tamano_universo * n_infinita
        ) / (
            tamano_universo + n_infinita - 1
        )

        return ceil(n_corregida)

    @staticmethod
    def calcular_margen_error(
        n_observado: int,
        nivel_confianza: float = 95.0,
        proporcion_esperada: float = 0.5,
        tamano_universo: int | None = None,
    ) -> float:
        """
        Calcula el margen de error teórico aproximado para una proporción.

        Devuelve el resultado en porcentaje.
        Por ejemplo: 5.0 representa ±5%.

        Si tamano_universo es conocido, aplica corrección
        por población finita.
        """

        if n_observado <= 0:
            raise ValueError(
                "El tamaño muestral observado debe ser mayor que 0."
            )

        if nivel_confianza not in PrecisionMuestralService.Z_POR_CONFIANZA:
            raise ValueError(
                "Nivel de confianza no soportado. Use 90, 95 o 99."
            )

        if not 0 < proporcion_esperada < 1:
            raise ValueError(
                "La proporción esperada debe ser mayor que 0 y menor que 1."
            )

        if tamano_universo is not None:
            if tamano_universo <= 0:
                raise ValueError(
                    "El tamaño del universo debe ser mayor que 0."
                )

            if n_observado > tamano_universo:
                raise ValueError(
                    "La muestra observada no puede ser mayor que el universo."
                )

        z = PrecisionMuestralService.Z_POR_CONFIANZA[nivel_confianza]
        p = proporcion_esperada
        q = 1 - p

        error = z * ((p * q) / n_observado) ** 0.5

        if tamano_universo is not None and tamano_universo > 1:
            correccion = (
                (tamano_universo - n_observado)
                / (tamano_universo - 1)
            ) ** 0.5

            error *= correccion

        return error * 100

    @staticmethod
    def generar_tabla_precision(
        tamano_universo: int | None = None,
        nivel_confianza: float = 95.0,
        proporcion_esperada: float = 0.5,
        niveles: dict[str, float] | None = None,
    ) -> list[dict]:

        if niveles is None:
            niveles = PrecisionMuestralService.NIVELES_PRECISION_DEFAULT

        if not niveles:
            raise ValueError(
                "Debe existir al menos un nivel de precisión."
            )

        tabla = []

        for nivel, margen_error in niveles.items():

            n_requerido = PrecisionMuestralService.calcular_n_requerido(
                margen_error=margen_error,
                nivel_confianza=nivel_confianza,
                proporcion_esperada=proporcion_esperada,
                tamano_universo=tamano_universo,
            )

            tabla.append(
                {
                    "nivel": nivel,
                    "margen_error_maximo": float(margen_error),
                    "n_requerido": n_requerido,
                }
            )

        tabla.sort(
            key=lambda x: x["margen_error_maximo"]
        )

        return tabla

    @staticmethod
    def clasificar_precision(
        n_observado: int,
        tamano_universo: int | None = None,
        nivel_confianza: float = 95.0,
        proporcion_esperada: float = 0.5,
        niveles: dict[str, float] | None = None,
    ) -> dict:

        if niveles is None:
            niveles = PrecisionMuestralService.NIVELES_PRECISION_DEFAULT

        if not niveles:
            raise ValueError(
                "Debe existir al menos un nivel de precisión."
            )

        margen_error = PrecisionMuestralService.calcular_margen_error(
            n_observado=n_observado,
            nivel_confianza=nivel_confianza,
            proporcion_esperada=proporcion_esperada,
            tamano_universo=tamano_universo,
        )

        niveles_ordenados = sorted(
            niveles.items(),
            key=lambda item: item[1],
        )

        nivel_alcanzado = "MUY_BAJA"

        for nivel, margen_maximo in niveles_ordenados:
            if margen_error <= margen_maximo:
                nivel_alcanzado = nivel
                break

        return {
            "n_observado": n_observado,
            "tamano_universo": tamano_universo,
            "nivel_confianza": nivel_confianza,
            "proporcion_esperada": proporcion_esperada,
            "margen_error_estimado": round(margen_error, 2),
            "nivel_precision": nivel_alcanzado,
        }
    
    @staticmethod
    def diagnosticar_configuracion(
        tamano_universo: int | None = None,
        nivel_confianza: float | None = 95.0,
        proporcion_esperada: float | None = None,
        usar_precision_muestral: bool = True,
    ) -> dict:

        if not usar_precision_muestral:
            return {
                "precision_disponible": False,
                "modo": "DESACTIVADO",
                "tamano_universo": tamano_universo,
                "nivel_confianza": nivel_confianza,
                "proporcion_esperada": proporcion_esperada,
                "proporcion_asumida": False,
                "advertencias": [],
            }

        advertencias = []

        if nivel_confianza is None:
            nivel_confianza = 95.0
            advertencias.append(
                "NIVEL_CONFIANZA_ASUMIDO_95"
            )

        if (
            nivel_confianza
            not in PrecisionMuestralService.Z_POR_CONFIANZA
        ):
            raise ValueError(
                "Nivel de confianza no soportado. Use 90, 95 o 99."
            )

        proporcion_asumida = False

        if proporcion_esperada is None:
            proporcion_esperada = 0.5
            proporcion_asumida = True
            advertencias.append(
                "PROPORCION_ASUMIDA_0_50"
            )

        if not 0 < proporcion_esperada < 1:
            raise ValueError(
                "La proporción esperada debe ser mayor que 0 y menor que 1."
            )

        if tamano_universo is None:
            modo = "UNIVERSO_DESCONOCIDO"
            advertencias.append(
                "UNIVERSO_NO_INFORMADO"
            )
        else:
            if tamano_universo <= 0:
                raise ValueError(
                    "El tamaño del universo debe ser mayor que 0."
                )

            modo = "UNIVERSO_CONOCIDO"

        return {
            "precision_disponible": True,
            "modo": modo,
            "tamano_universo": tamano_universo,
            "nivel_confianza": nivel_confianza,
            "proporcion_esperada": proporcion_esperada,
            "proporcion_asumida": proporcion_asumida,
            "advertencias": advertencias,
        }

    @staticmethod
    def evaluar_precision(
        n_observado: int | None = None,
        margen_error_objetivo: float | None = None,
        tamano_universo: int | None = None,
        nivel_confianza: float | None = 95.0,
        proporcion_esperada: float | None = None,
        niveles: dict[str, float] | None = None,
        usar_precision_muestral: bool = True,
    ) -> dict:

        diagnostico = PrecisionMuestralService.diagnosticar_configuracion(
            tamano_universo=tamano_universo,
            nivel_confianza=nivel_confianza,
            proporcion_esperada=proporcion_esperada,
            usar_precision_muestral=usar_precision_muestral,
        )

        resultado = {
            **diagnostico,
            "margen_error_objetivo": margen_error_objetivo,
            "n_requerido_objetivo": None,
            "n_observado": n_observado,
            "margen_error_estimado": None,
            "nivel_precision": None,
            "avance_requerimiento_estadistico_porcentaje": None,
        }

        if not diagnostico["precision_disponible"]:
            return resultado

        confianza = diagnostico["nivel_confianza"]
        proporcion = diagnostico["proporcion_esperada"]
        universo = diagnostico["tamano_universo"]

        if margen_error_objetivo is not None:
            n_requerido = PrecisionMuestralService.calcular_n_requerido(
                margen_error=margen_error_objetivo,
                nivel_confianza=confianza,
                proporcion_esperada=proporcion,
                tamano_universo=universo,
            )

            resultado["n_requerido_objetivo"] = n_requerido

        if n_observado is not None:
            if n_observado < 0:
                raise ValueError(
                    "El tamaño muestral observado no puede ser negativo."
                )

            # n_observado = 0 es un estado válido:
            # todavía no existen observaciones para calcular precisión.
            if n_observado > 0:
                clasificacion = (
                    PrecisionMuestralService.clasificar_precision(
                        n_observado=n_observado,
                        tamano_universo=universo,
                        nivel_confianza=confianza,
                        proporcion_esperada=proporcion,
                        niveles=niveles,
                    )
                )

                resultado["margen_error_estimado"] = (
                    clasificacion["margen_error_estimado"]
                )

                resultado["nivel_precision"] = (
                    clasificacion["nivel_precision"]
                )

        if (
            n_observado is not None
            and resultado["n_requerido_objetivo"] is not None
        ):
            resultado["avance_requerimiento_estadistico_porcentaje"] = round(
                (
                    n_observado
                    / resultado["n_requerido_objetivo"]
                )
                * 100,
                2,
            )

        return resultado

    @staticmethod
    def evaluar_desde_configuracion(
        configuracion: ConfiguracionPrecisionMuestral,
        n_observado: int | None = None,
        niveles: dict[str, float] | None = None,
    ) -> dict:

        resultado = PrecisionMuestralService.evaluar_precision(
            n_observado=n_observado,
            margen_error_objetivo=configuracion.margen_error_objetivo,
            tamano_universo=configuracion.tamano_universo,
            nivel_confianza=configuracion.nivel_confianza,
            proporcion_esperada=configuracion.proporcion_esperada,
            niveles=niveles,
            usar_precision_muestral=configuracion.usar_precision_muestral,
        )

        resultado["cantidad_marco_contactos"] = (
            configuracion.cantidad_marco_contactos
        )

        resultado["cantidad_elegibles"] = (
            configuracion.cantidad_elegibles
        )

        resultado["muestra_objetivo_configurada"] = (
            configuracion.muestra_objetivo
        )
        resultado["avance_muestra_planificada_porcentaje"] = None

        if (
            n_observado is not None
            and configuracion.muestra_objetivo is not None
        ):
            resultado["avance_muestra_planificada_porcentaje"] = round((n_observado / configuracion.muestra_objetivo) * 100,
                2,
            )
        return resultado

    @staticmethod
    def generar_diagnostico_metodologico(
        evaluacion: dict,
    ) -> dict:
        alertas = []

        precision_disponible = evaluacion.get("precision_disponible", False)
        modo = evaluacion.get("modo")

        tamano_universo = evaluacion.get("tamano_universo")
        marco = evaluacion.get("cantidad_marco_contactos")
        elegibles = evaluacion.get("cantidad_elegibles")

        n_requerido = evaluacion.get("n_requerido_objetivo")
        muestra_objetivo = evaluacion.get("muestra_objetivo_configurada")
        n_observado = evaluacion.get("n_observado")

        nivel_precision = evaluacion.get("nivel_precision")
        proporcion_asumida = evaluacion.get("proporcion_asumida", False)

        # ---------------------------------------------------------
        # 1. Precisión
        # ---------------------------------------------------------
        if not precision_disponible or modo == "DESACTIVADO":
            precision = "NO_EVALUABLE"
        else:
            precision = nivel_precision or "NO_EVALUABLE"

        # ---------------------------------------------------------
        # 2. Indicadores descriptivos
        # ---------------------------------------------------------
        cobertura_marco_porcentaje = None

        if (
            tamano_universo is not None
            and tamano_universo > 0
            and marco is not None
        ):
            cobertura_marco_porcentaje = round(
                (marco / tamano_universo) * 100,
                3,
            )

        tasa_elegibilidad_porcentaje = None

        if marco is not None and marco > 0 and elegibles is not None:
            tasa_elegibilidad_porcentaje = round(
                (elegibles / marco) * 100,
                2,
            )

        # ---------------------------------------------------------
        # 3. Cobertura y factibilidad
        # ---------------------------------------------------------
        cobertura_marco = "NO_EVALUABLE"
        factibilidad = "NO_EVALUABLE"

        if precision == "NO_EVALUABLE":
            pass

        elif marco is None or elegibles is None:
            alertas.append({
                "codigo": "MARCO_NO_INFORMADO",
                "severidad": "ADVERTENCIA",
                "mensaje": (
                    "No hay información suficiente del marco muestral "
                    "para evaluar cobertura y factibilidad."
                ),
            })

        elif marco == 0:
            cobertura_marco = "SIN_COBERTURA"
            factibilidad = "NO_FACTIBLE"

            alertas.append({
                "codigo": "MARCO_VACIO",
                "severidad": "CRITICA",
                "mensaje": (
                    "El marco muestral disponible no contiene unidades "
                    "para realizar trabajo de campo."
                ),
            })

        elif elegibles == 0:
            cobertura_marco = "SIN_COBERTURA"
            factibilidad = "NO_FACTIBLE"

            alertas.append({
                "codigo": "SIN_ELEGIBLES",
                "severidad": "CRITICA",
                "mensaje": (
                    "No existen unidades elegibles dentro del marco "
                    "muestral disponible."
                ),
            })

        elif n_requerido is not None and elegibles < n_requerido:
            cobertura_marco = "INSUFICIENTE"
            factibilidad = "NO_FACTIBLE"

            alertas.append({
                "codigo": "MARCO_MENOR_REQUERIDO",
                "severidad": "CRITICA",
                "mensaje": (
                    "El marco elegible actual no permite alcanzar "
                    "el tamaño estadístico requerido."
                ),
            })

            if (
                muestra_objetivo is not None
                and elegibles < muestra_objetivo
            ):
                alertas.append({
                    "codigo": "MARCO_MENOR_PLANIFICADO",
                    "severidad": "ADVERTENCIA",
                    "mensaje": (
                        "El marco elegible actual tampoco permite alcanzar "
                        "la muestra planificada."
                    ),
                })

        else:
            cobertura_marco = "SUFICIENTE"

            if (
                muestra_objetivo is not None
                and elegibles < muestra_objetivo
            ):
                factibilidad = "EN_RIESGO"

                alertas.append({
                    "codigo": "MARCO_MENOR_PLANIFICADO",
                    "severidad": "ADVERTENCIA",
                    "mensaje": (
                        "El marco permite alcanzar el tamaño estadístico "
                        "requerido, pero no la muestra planificada."
                    ),
                })
            else:
                factibilidad = "FACTIBLE"

        # ---------------------------------------------------------
        # 4. Estado actual de precisión
        # ---------------------------------------------------------
        if precision == "MUY_BAJA":
            alertas.append({
                "codigo": "PRECISION_MUY_BAJA",
                "severidad": "CRITICA",
                "mensaje": (
                    "La precisión estadística actual es muy baja."
                ),
            })

        elif precision == "BAJA":
            alertas.append({
                "codigo": "PRECISION_BAJA",
                "severidad": "ADVERTENCIA",
                "mensaje": (
                    "La precisión estadística actual es baja."
                ),
            })

        # ---------------------------------------------------------
        # 5. Supuesto de p
        # ---------------------------------------------------------
        if proporcion_asumida:
            alertas.append({
                "codigo": "P_ASUMIDA",
                "severidad": "INFO",
                "mensaje": (
                    "Se utilizó p=0,5 como supuesto conservador "
                    "para el cálculo de precisión."
                ),
            })

        # ---------------------------------------------------------
        # 6. Representatividad
        # ---------------------------------------------------------
        alertas.append({
            "codigo": "REPRESENTATIVIDAD_NO_DETERMINADA",
            "severidad": "INFO",
            "mensaje": (
                "El tamaño y la precisión muestral no determinan "
                "por sí solos la representatividad del estudio."
            ),
        })

        return {
            "precision": precision,
            "cobertura_marco": cobertura_marco,
            "factibilidad": factibilidad,
            "representatividad": "NO_DETERMINADA",

            "tamano_universo": tamano_universo,
            "cantidad_marco_contactos": marco,
            "cantidad_elegibles": elegibles,

            "n_requerido_objetivo": n_requerido,
            "muestra_objetivo_configurada": muestra_objetivo,
            "n_observado": n_observado,

            "cobertura_marco_porcentaje": cobertura_marco_porcentaje,
            "tasa_elegibilidad_porcentaje": tasa_elegibilidad_porcentaje,

            "alertas": alertas,
        }