# app\analytics\reporting\plan_informe_contextual.py

from __future__ import annotations

from typing import Any


class PlanInformeContextual:
    """
    Construye el plan analítico de presentación de una Escucha.

    Responsabilidad:
    - decidir qué tipo de lectura corresponde;
    - seleccionar componentes apropiados;
    - definir qué métricas pueden ser protagonistas;
    - preservar reglas metodológicas de presentación.

    No:
    - modifica evidencia;
    - ejecuta V4;
    - reclasifica contenidos;
    - recalcula resultados contextuales;
    - persiste resultados;
    - genera texto narrativo;
    - genera gráficos.
    """

    VERSION = "1.0"

    TIPO_DISTRIBUCION_CATEGORICA = (
        "DISTRIBUCION_CATEGORICA"
    )

    TIPO_OPINION_ABIERTA = (
        "OPINION_ABIERTA"
    )

    TIPO_ESCALA_NUMERICA = (
        "ESCALA_NUMERICA"
    )

    TIPO_EXPERIENCIA_ABIERTA = (
        "EXPERIENCIA_ABIERTA"
    )

    TIPO_EXPLORATORIO = (
        "EXPLORATORIO"
    )

    TIPO_HIBRIDO = (
        "HIBRIDO"
    )

    def construir(
        self,
        *,
        contexto_interpretado: dict[str, Any],
        resultado_contextual: dict[str, Any],
        resultado_semantico: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """
        Construye un plan sin modificar los resultados recibidos.

        En V1 la decisión se apoya principalmente en la
        interpretación estructural del Marco.

        resultado_semantico se recibe desde ahora para que el
        contrato pueda evolucionar hacia decisiones enriquecidas
        con V4 sin cambiar la interfaz pública.
        """

        contexto = dict(
            contexto_interpretado or {}
        )

        resultado = dict(
            resultado_contextual or {}
        )

        estructura = str(
            contexto.get("estructura")
            or resultado.get("tipo_estructura")
            or "OTRA"
        ).strip().upper()

        categorias = self._obtener_categorias(
            contexto=contexto,
            resultado=resultado,
        )

        tipo_principal = (
            self._determinar_tipo_principal(
                estructura=estructura,
                categorias=categorias,
                contexto=contexto,
            )
        )

        componentes = (
            self._construir_componentes(
                tipo_principal=tipo_principal,
            )
        )

        metricas = (
            self._construir_metricas(
                tipo_principal=tipo_principal,
            )
        )

        return {
            "version": self.VERSION,

            "tipo_principal": tipo_principal,

            "tipos_secundarios": [],

            "estructura_marco": estructura,

            "componentes": componentes,

            "metricas": metricas,

            "trazabilidad": {
                "mostrar_evidencias": True,
                "mostrar_metodologia": True,
                "mostrar_cobertura": True,
            },

            "reglas": {
                "marco_orienta_interpretacion": True,
                "v4_permanece_independiente": True,
                "no_recalcular_resultado_contextual": True,
                "no_inventar_categorias": True,
            },
        }

    @staticmethod
    def _obtener_categorias(
        *,
        contexto: dict[str, Any],
        resultado: dict[str, Any],
    ) -> list[str]:

        categorias_raw = (
            contexto.get("categorias")
            or resultado.get("categorias_contexto")
            or []
        )

        salida: list[str] = []
        vistas: set[str] = set()

        for categoria in categorias_raw:

            etiqueta = str(
                categoria or ""
            ).strip()

            if not etiqueta:
                continue

            clave = etiqueta.casefold()

            if clave in vistas:
                continue

            vistas.add(clave)
            salida.append(etiqueta)

        return salida

    def _determinar_tipo_principal(
        self,
        *,
        estructura: str,
        categorias: list[str],
        contexto: dict[str, Any],
    ) -> str:
        """
        V1 deliberadamente conservadora.

        No intentamos todavía inferir escalas, experiencias
        o estructuras híbridas mediante heurísticas frágiles.

        CERRADA + categorías:
            distribución categórica.

        ABIERTA:
            opinión abierta.

        DIMENSIONAL u otras:
            exploratorio hasta disponer de un contrato
            semántico más rico.
        """

        if (
            estructura == "CERRADA"
            and categorias
        ):
            return (
                self.TIPO_DISTRIBUCION_CATEGORICA
            )

        if estructura == "ABIERTA":
            return self.TIPO_OPINION_ABIERTA

        return self.TIPO_EXPLORATORIO

    def _construir_componentes(
        self,
        *,
        tipo_principal: str,
    ) -> list[dict[str, Any]]:

        if (
            tipo_principal
            == self.TIPO_DISTRIBUCION_CATEGORICA
        ):
            nombres = [
                "RESUMEN_EJECUTIVO",
                "COBERTURA",
                "DISTRIBUCION_CATEGORICA",
                "LECTURA_CUALITATIVA",
                "EMERGENTES",
                "EVIDENCIAS",
                "METODOLOGIA",
            ]

        elif (
            tipo_principal
            == self.TIPO_OPINION_ABIERTA
        ):
            nombres = [
                "RESUMEN_EJECUTIVO",
                "COBERTURA",
                "MAPA_POSICIONES",
                "ARGUMENTOS",
                "TENSIONES",
                "PROBLEMAS_NECESIDADES",
                "EMERGENTES",
                "EVIDENCIAS",
                "METODOLOGIA",
            ]

        else:
            nombres = [
                "RESUMEN_EJECUTIVO",
                "COBERTURA",
                "TEMAS",
                "HALLAZGOS",
                "EMERGENTES",
                "EVIDENCIAS",
                "METODOLOGIA",
            ]

        return [
            {
                "tipo": nombre,
                "prioridad": indice,
            }
            for indice, nombre in enumerate(
                nombres,
                start=1,
            )
        ]

    def _construir_metricas(
        self,
        *,
        tipo_principal: str,
    ) -> dict[str, Any]:

        if (
            tipo_principal
            == self.TIPO_DISTRIBUCION_CATEGORICA
        ):
            return {
                "mostrar_cantidades": True,
                "mostrar_proporciones": True,
                "proporciones_protagonistas": True,
                "base_proporcion": (
                    "TOTAL_CLASIFICABLE"
                ),
            }

        if (
            tipo_principal
            == self.TIPO_OPINION_ABIERTA
        ):
            return {
                "mostrar_cantidades": True,
                "mostrar_proporciones": False,
                "proporciones_protagonistas": False,
                "base_proporcion": None,
            }

        return {
            "mostrar_cantidades": True,
            "mostrar_proporciones": False,
            "proporciones_protagonistas": False,
            "base_proporcion": None,
        }