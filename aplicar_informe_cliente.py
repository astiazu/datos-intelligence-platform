"""Parche localizado P4.8.9: solo la nueva vista cliente; conserva análisis técnico."""
from pathlib import Path
import shutil
import sys

raiz = Path(__file__).resolve().parent
pagina = raiz / 'frontend/src/pages/ObservacionDigitalDetallePage.tsx'
componente = raiz / 'frontend/src/components/InformeObservatorioCliente.tsx'
if not pagina.is_file() or not componente.is_file():
    sys.exit('ERROR: ejecutá este script desde la raíz del proyecto y colocá los archivos en sus rutas originales.')

texto = pagina.read_text(encoding='utf-8')
importacion = 'import { InformeObservatorioCliente } from "../components/InformeObservatorioCliente";'
marcador_import = 'import { InformeSocialHistorico } from "../components/InformeSocialHistorico";'
inicio = '{vistaCorte === "cliente" && corteSeleccionadoId && ('
fin = '{vistaCorte === "evidencias" && corteSeleccionadoId && ('
if marcador_import not in texto:
    sys.exit('ERROR: no se encontró el import esperado. No se modificó nada.')
if inicio not in texto or fin not in texto or texto.index(inicio) > texto.index(fin):
    sys.exit('ERROR: falta la vista cliente provisional o no está donde se espera. No se modificó nada.')

# Reemplazar únicamente el bloque provisional, conservando el selector del usuario.
pos_inicio = texto.index(inicio)
pos_fin = texto.index(fin, pos_inicio)
seccion = texto[pos_inicio:pos_fin]
if 'Informe para el cliente' not in seccion and 'InformeObservatorioCliente' not in seccion:
    sys.exit('ERROR: el bloque cliente fue modificado por el usuario. Revisar manualmente; nada se modifica.')
nuevo = '''{vistaCorte === "cliente" && corteSeleccionadoId && (
        <section id="resultado-observatorio" className="dashboard-section" style={{ marginTop: 24 }}>
          <InformeObservatorioCliente
            nombreObservacion={observacion.nombre}
            corte={corteActual}
            informes={informeCorte}
            capturas={capturasInforme}
            cargando={cargandoInformes}
            error={errorInformes}
          />
        </section>
      )}

      '''
texto = texto[:pos_inicio] + nuevo + texto[pos_fin:]
if importacion not in texto:
    texto = texto.replace(marcador_import, marcador_import + '\n' + importacion, 1)

copia = pagina.with_suffix('.tsx.bak_p489_cliente')
if not copia.exists():
    shutil.copy2(pagina, copia)
pagina.write_text(texto, encoding='utf-8')
print('OK: Vista cliente conectada. Vista técnica y evidencias conservadas.')
print('Respaldo de la página:', copia)
