from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
from xml.sax.saxutils import escape
import struct
import xml.etree.ElementTree as ET


ROOT = Path(__file__).resolve().parent
OUT = ROOT / "Informe_agroecologia_maiz_final.docx"
EMU_PER_INCH = 914400
FIGURES = {
    "growth": ("crecimiento_maiz_tratamientos.png", "Figura 1", "Altura promedio del maÃ­z por mediciÃ³n y tipo de frass, agrupada entre concentraciones y niveles de suelo donante."),
    "fungi": ("hongos_crecimiento.png", "Figura 2", "Porcentaje de plantas con hongos visibles en cada mediciÃ³n; M6 se excluye porque estÃ¡ vacÃ­a."),
    "effects": ("grafico_efectos_tratamiento_unificado.png", "Figura 3", "ComparaciÃ³n del crecimiento frente a controles correspondientes por suelo donante, tipo y concentraciÃ³n de frass."),
    "health": ("grafico_suelo_salud_planta.png", "Figura 4", "Crecimiento, SPAD, hojas con collar y hongos visibles en controles segÃºn concentraciÃ³n de suelo donante."),
}


def run(text, bold=False, italic=False):
    props = ""
    if bold or italic:
        props = "<w:rPr>" + ("<w:b/>" if bold else "") + ("<w:i/>" if italic else "") + "</w:rPr>"
    return f'<w:r>{props}<w:t xml:space="preserve">{escape(text)}</w:t></w:r>'


def paragraph(text="", style="Normal", align=None, keep=False, italic=False, bold=False):
    ppr = f'<w:pStyle w:val="{style}"/>' if style else ""
    if align:
        ppr += f'<w:jc w:val="{align}"/>'
    if keep:
        ppr += "<w:keepNext/>"
    if ppr:
        ppr = f"<w:pPr>{ppr}</w:pPr>"
    return f"<w:p>{ppr}{run(text, bold=bold, italic=italic) if text else ''}</w:p>"


def bullet(text):
    return (
        '<w:p><w:pPr><w:pStyle w:val="Normal"/><w:numPr><w:ilvl w:val="0"/>'
        '<w:numId w:val="1"/></w:numPr><w:ind w:left="720" w:hanging="360"/></w:pPr>'
        f"{run(text)}</w:p>"
    )


def page_break():
    return '<w:p><w:r><w:br w:type="page"/></w:r></w:p>'


def image_paragraph(filename, rid, drawing_id, alt, width_inches=6.35):
    data = (ROOT / filename).read_bytes()
    width_px, height_px = struct.unpack(">II", data[16:24])
    cx = int(width_inches * EMU_PER_INCH)
    cy = int(cx * height_px / width_px)
    safe_name = escape(filename)
    safe_alt = escape(alt)
    return f'''<w:p><w:pPr><w:jc w:val="center"/><w:keepNext/></w:pPr><w:r><w:drawing>
      <wp:inline distT="0" distB="0" distL="0" distR="0">
        <wp:extent cx="{cx}" cy="{cy}"/><wp:effectExtent l="0" t="0" r="0" b="0"/>
        <wp:docPr id="{drawing_id}" name="{safe_name}" descr="{safe_alt}"/>
        <wp:cNvGraphicFramePr><a:graphicFrameLocks noChangeAspect="1"/></wp:cNvGraphicFramePr>
        <a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture">
          <pic:pic><pic:nvPicPr><pic:cNvPr id="{drawing_id}" name="{safe_name}" descr="{safe_alt}"/><pic:cNvPicPr><a:picLocks noChangeAspect="1"/></pic:cNvPicPr></pic:nvPicPr>
          <pic:blipFill><a:blip r:embed="{rid}"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill>
          <pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom><a:ln><a:noFill/></a:ln></pic:spPr>
          </pic:pic>
        </a:graphicData></a:graphic>
      </wp:inline>
    </w:drawing></w:r></w:p>'''


def figure(key, caption, rid, drawing_id, width=6.35):
    filename, label, alt = FIGURES[key]
    return image_paragraph(filename, rid, drawing_id, alt, width) + paragraph(caption, "Caption", "center")


parts = []

# Page 1: executive summary.
parts += [
    paragraph("Crecimiento y estado del maÃ­z bajo tratamientos de suelo y frass", "Title", "center", keep=True),
    paragraph("Informe de resultados descriptivos, revisiÃ³n del diseÃ±o y conclusiÃ³n", "Subtitle", "center", keep=True),
    paragraph("Resumen ejecutivo", "Heading1", keep=True),
    paragraph("Los datos muestran respuestas distintas segÃºn la combinaciÃ³n de suelo donante, tipo de frass y concentraciÃ³n. En el diseÃ±o factorial de 1â€“20% de frass, algunos tratamientos seco a 65 Â°C y autoclavado produjeron mayor crecimiento entre M1 y M5 que sus controles correspondientes. El efecto no fue uniforme: el frass hÃºmedo tendiÃ³ a quedar mÃ¡s cerca del control. Tras ajustar por las 75 comparaciones, ocho combinaciones presentaron diferencias estadÃ­sticamente significativas."),
    paragraph("La asignaciÃ³n de rÃ©plicas y las cantidades registradas son consistentes en el diseÃ±o principal. Sin embargo, no hay mediciones de crecimiento completas para las 18 plantas de frass al 100%, y esa preparaciÃ³n contiene 50 g por planta frente a 100 g en el control. No se puede estimar ni atribuir un efecto para esa dosis."),
    paragraph("ConclusiÃ³n principal", "Heading2", keep=True),
    paragraph("Los resultados apoyan continuar evaluando frass seco a 65 Â°C y autoclavado en combinaciones especÃ­ficas, pero todavÃ­a no demuestran recuperaciÃ³n de la microbiota ni mejorÃ­a directa de la salud del suelo. Las grÃ¡ficas de salud usan indicadores de la planta y la proporciÃ³n de suelo donante, no anÃ¡lisis microbiolÃ³gicos o quÃ­micos del suelo."),
    paragraph("Alcance", "Heading2", keep=True),
    bullet("Se analizaron las mediciones de maÃ­z de las hojas de crecimiento, desarrollo SPAD y diseÃ±o de tratamientos."),
    bullet("La respuesta de crecimiento se calculÃ³ como altura en M5 menos altura en M1. M1 ya ocurriÃ³ despuÃ©s de sembrar y aplicar los tratamientos."),
    bullet("Los resultados son descriptivos y exploratorios, con cuatro a seis pares completos por combinaciÃ³n en los contrastes principales."),
    page_break(),
]

# Page 2: design, data and quality checks.
parts += [
    paragraph("DiseÃ±o, variables y revisiÃ³n de datos", "Heading1", keep=True),
    paragraph("El archivo de diseÃ±o contiene 84 condiciones para maÃ­z: 75 combinaciones factoriales con cinco niveles de suelo donante (0, 2.5, 5, 10 y 20%), tres tipos de frass y cinco concentraciones de frass (1, 2, 5, 10 y 20%); seis controles sin frass, uno por nivel de suelo donante; y tres condiciones adicionales con frass al 100% y suelo donante al 0%."),
    paragraph("Cada condiciÃ³n tiene seis plantas, asignadas a las rÃ©plicas R1â€“R6. Se desplegaron los seis IDs de cada condiciÃ³n y se compararon con los IDs de las hojas de crecimiento y SPAD."),
    paragraph("RevisiÃ³n de rÃ©plicas y cantidades", "Heading2", keep=True),
    bullet("Los 504 IDs de planta coinciden entre el diseÃ±o y la hoja de crecimiento. No hay IDs duplicados ni plantas de crecimiento sin tratamiento asignado."),
    bullet("Las etiquetas R1â€“R6 coinciden con las columnas de rÃ©plica del diseÃ±o para las 504 plantas. Cada condiciÃ³n tiene seis IDs Ãºnicos."),
    bullet("Las 504 cantidades registradas se reconcilian: suelo preparado mÃ¡s frass coincide con los gramos por muestra, y suelo receptor mÃ¡s suelo donante coincide con el suelo preparado."),
    bullet("Las 486 muestras del diseÃ±o principal contienen 100 g por planta. Las 18 muestras de frass al 100% contienen 50 g, segÃºn la nota de alta densidad del frass."),
    bullet("Solo 438 plantas tienen mediciones de altura disponibles tanto en M1 como en M5. No se imputaron los 66 pares incompletos."),
    paragraph("MÃ©todo de comparaciÃ³n", "Heading2", keep=True),
    paragraph("Para cada una de las 75 combinaciones factoriales, se calculÃ³ el crecimiento M1â€“M5 de cada planta y se restÃ³ el crecimiento del control con el mismo porcentaje de suelo donante, usando la misma clave R1â€“R6. Se estimaron intervalos de confianza del 95% y pruebas t pareadas. Los valores p se ajustaron con el mÃ©todo de Holm para las 75 comparaciones."),
    paragraph("Para aislar el suelo donante, la grÃ¡fica de controles compara cada nivel con el control de 0% de suelo donante. El 100% de frass se dejÃ³ fuera de los contrastes factoriales porque no tiene pares M1â€“M5 completos y su masa difiere del control."),
    paragraph("Las hojas SPAD registran lecturas de hoja 2; el promedio de hoja 3 estÃ¡ vacÃ­o. La hoja de cosecha no contiene mediciones de biomasa, raÃ­z ni Ã¡rea foliar."),
    page_break(),
]

# Page 3: growth overview.
parts += [
    paragraph("Crecimiento promedio por tratamiento", "Heading1", keep=True),
    paragraph("La primera grÃ¡fica resume la altura promedio a travÃ©s de las mediciones M1â€“M5. Agrupa las concentraciones de frass y los porcentajes de suelo donante, por lo que sirve como panorama general, no como comparaciÃ³n aislada de un factor."),
    figure("growth", "Figura 1. Altura promedio del maÃ­z por mediciÃ³n y tipo de frass, agrupada entre concentraciones y niveles de suelo donante.", "rId3", 1),
    paragraph("En M5, las alturas promedio agrupadas fueron 39.9 cm para frass seco a 65 Â°C, 35.9 cm para autoclavado, 22.3 cm para hÃºmedo y 21.4 cm para control. Las medias de los tratamientos con frass incluyen varias concentraciones y niveles de suelo donante; no deben leerse como un efecto del tipo de frass por sÃ­ solo."),
    page_break(),
]

# Page 4: visible fungi.
parts += [
    paragraph("Hongos visibles en las plantas", "Heading1", keep=True),
    paragraph("La variable registrada es presencia o ausencia de hongos visibles por planta en cada mediciÃ³n. La grÃ¡fica presenta el porcentaje de plantas con registro positivo, agrupado entre concentraciones de frass y suelo donante."),
    figure("fungi", "Figura 2. Porcentaje de plantas con hongos visibles en cada mediciÃ³n; M6 se excluye porque estÃ¡ vacÃ­a.", "rId4", 2),
    paragraph("En M5, el registro fue 72.4% para frass hÃºmedo, 61.5% para seco a 65 Â°C, 61.5% para autoclavado y 27.8% para el control. Estos registros no identifican la especie ni distinguen hongos benÃ©ficos de patÃ³genos. Tampoco representan un conteo de microorganismos en el suelo."),
    page_break(),
]

# Page 5: matched-control treatment effects.
parts += [
    paragraph("Efectos de tratamientos frente a sus controles", "Heading1", keep=True),
    paragraph("Cada celda muestra cuÃ¡nto cambiÃ³ el crecimiento M1â€“M5 respecto al control del mismo porcentaje de suelo donante. Las tres matrices separan el tipo de frass; las columnas muestran la concentraciÃ³n de frass y las filas el suelo donante."),
    figure("effects", "Figura 3. Diferencia de crecimiento frente al control correspondiente. Azul indica mÃ¡s crecimiento; rojo, menos. El panel izquierdo compara controles de suelo donante frente al control con 0%.", "rId5", 3, 6.2),
    paragraph("Ocho de las 75 comparaciones del bloque factorial conservaron significaciÃ³n despuÃ©s del ajuste de Holm. Entre las diferencias positivas mÃ¡s claras se encontraron:", "Heading2", keep=True),
    bullet("Suelo donante 2.5% y frass seco a 65 Â°C al 5%: +29.3 cm frente al control, n=5, p ajustada=0.0043."),
    bullet("Suelo donante 10% y frass seco a 65 Â°C al 10%: +25.4 cm, n=5, p ajustada=0.0015."),
    bullet("Suelo donante 10% y frass autoclavado al 20%: +25.9 cm, n=6, p ajustada=0.0017."),
    paragraph("El crecimiento en controles con distintos niveles de suelo donante no mostrÃ³ diferencias estadÃ­sticamente claras frente al control con 0% despuÃ©s del ajuste. Los tamaÃ±os de muestra fueron pequeÃ±os y los intervalos amplios."),
    page_break(),
]

# Page 6: soil and plant indicators, conclusion.
parts += [
    paragraph("Suelo donante e indicadores de la planta", "Heading1", keep=True),
    paragraph("Esta figura usa Ãºnicamente los controles sin frass para observar la relaciÃ³n entre el porcentaje de suelo donante y cuatro indicadores de planta. Los puntos son promedios y las barras muestran intervalos de confianza del 95%."),
    figure("health", "Figura 4. Crecimiento, SPAD, hojas con collar y presencia visible de hongos en controles segÃºn la concentraciÃ³n de suelo donante.", "rId6", 4, 6.15),
    paragraph("En los controles, el crecimiento promedio M1â€“M5 fue 20.0 cm con 0% de suelo donante y 14.5 cm con 10%; la lectura SPAD promedio se mantuvo entre 4.3 y 4.9. La proporciÃ³n con hongos visibles en M5 subiÃ³ de 0% con 0% de suelo donante a 50% en los niveles de 20% y 100%. Con seis plantas por nivel, esta tendencia requiere mÃ¡s observaciones y no implica por sÃ­ sola una peor salud: el registro no indica si los hongos son benÃ©ficos o patÃ³genos."),
    page_break(),
    paragraph("ConclusiÃ³n y siguientes pasos", "Heading1", keep=True),
    paragraph("Los datos actuales sugieren que el frass seco a 65 Â°C y el autoclavado pueden favorecer el crecimiento del maÃ­z en combinaciones especÃ­ficas de concentraciÃ³n y suelo donante. El frass hÃºmedo no mostrÃ³ una ventaja consistente frente a los controles. La respuesta al suelo donante en los controles fue incierta, mientras que los hongos visibles aumentaron en algunos niveles, sin identificaciÃ³n del organismo."),
    paragraph("El proyecto todavÃ­a no puede concluir que se haya recuperado la microbiota o la salud del suelo, porque no hay mediciones directas de pH, nutrientes, materia orgÃ¡nica, actividad microbiana ni composiciÃ³n de microorganismos. Para fortalecer la conclusiÃ³n, conviene completar M6 y cosecha, medir variables fÃ­sicas y quÃ­micas del suelo, identificar o cuantificar los microorganismos y recuperar mediciones M1â€“M5 completas para las condiciones de frass al 100%."),
]

document_xml = '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing" xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture">
<w:body>''' + "".join(parts) + '''
<w:sectPr><w:footerReference w:type="default" r:id="rId2"/><w:pgSz w:w="12240" w:h="15840"/><w:pgMar w:top="1440" w:right="1440" w:bottom="1440" w:left="1440" w:header="720" w:footer="720" w:gutter="0"/></w:sectPr>
</w:body></w:document>'''

styles_xml = '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:styles xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
 <w:docDefaults><w:rPrDefault><w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:eastAsia="Times New Roman" w:cs="Times New Roman"/><w:sz w:val="24"/><w:szCs w:val="24"/><w:color w:val="000000"/></w:rPr></w:rPrDefault><w:pPrDefault><w:pPr><w:spacing w:after="120" w:line="276" w:lineRule="auto"/></w:pPr></w:pPrDefault></w:docDefaults>
 <w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/><w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:eastAsia="Times New Roman"/><w:color w:val="000000"/><w:sz w:val="24"/></w:rPr><w:pPr><w:spacing w:after="120" w:line="276" w:lineRule="auto"/></w:pPr></w:style>
 <w:style w:type="paragraph" w:styleId="Title"><w:name w:val="Title"/><w:basedOn w:val="Normal"/><w:pPr><w:jc w:val="center"/><w:spacing w:after="160"/><w:keepNext/></w:pPr><w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman"/><w:b/><w:sz w:val="36"/><w:color w:val="000000"/></w:rPr></w:style>
 <w:style w:type="paragraph" w:styleId="Subtitle"><w:name w:val="Subtitle"/><w:basedOn w:val="Normal"/><w:pPr><w:jc w:val="center"/><w:spacing w:after="240"/><w:keepNext/></w:pPr><w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman"/><w:sz w:val="24"/><w:color w:val="000000"/></w:rPr></w:style>
 <w:style w:type="paragraph" w:styleId="Heading1"><w:name w:val="heading 1"/><w:basedOn w:val="Normal"/><w:next w:val="Normal"/><w:pPr><w:keepNext/><w:spacing w:before="200" w:after="120"/></w:pPr><w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman"/><w:b/><w:sz w:val="30"/><w:color w:val="000000"/></w:rPr></w:style>
 <w:style w:type="paragraph" w:styleId="Heading2"><w:name w:val="heading 2"/><w:basedOn w:val="Normal"/><w:next w:val="Normal"/><w:pPr><w:keepNext/><w:spacing w:before="120" w:after="80"/></w:pPr><w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman"/><w:b/><w:sz w:val="26"/><w:color w:val="000000"/></w:rPr></w:style>
 <w:style w:type="paragraph" w:styleId="Caption"><w:name w:val="Caption"/><w:basedOn w:val="Normal"/><w:pPr><w:jc w:val="center"/><w:spacing w:before="60" w:after="120"/><w:keepNext/></w:pPr><w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman"/><w:i/><w:sz w:val="18"/><w:color w:val="000000"/></w:rPr></w:style>
 <w:style w:type="numbering" w:styleId="ListBullet"><w:name w:val="List Bullet"/><w:basedOn w:val="Normal"/></w:style>
</w:styles>'''

numbering_xml = '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:numbering xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
 <w:abstractNum w:abstractNumId="0"><w:multiLevelType w:val="singleLevel"/><w:lvl w:ilvl="0"><w:start w:val="1"/><w:numFmt w:val="bullet"/><w:lvlText w:val="â€¢"/><w:lvlJc w:val="left"/><w:pPr><w:tabs><w:tab w:val="num" w:pos="720"/></w:tabs><w:ind w:left="720" w:hanging="360"/></w:pPr><w:rPr><w:rFonts w:ascii="Symbol" w:hAnsi="Symbol"/></w:rPr></w:lvl></w:abstractNum>
 <w:num w:numId="1"><w:abstractNumId w:val="0"/></w:num>
</w:numbering>'''

footer_xml = '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:ftr xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:p><w:pPr><w:jc w:val="center"/></w:pPr><w:r><w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman"/><w:sz w:val="18"/></w:rPr><w:t>Proyecto de agroecologÃ­a, informe de maÃ­z  </w:t></w:r><w:fldSimple w:instr="PAGE"><w:r><w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman"/><w:sz w:val="18"/></w:rPr><w:t>1</w:t></w:r></w:fldSimple></w:p></w:ftr>'''

rels = ['''<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>''',
        '''<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/footer" Target="footer1.xml"/>''']
for i, key in enumerate(FIGURES, start=3):
    rels.append(f'<Relationship Id="rId{i}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="media/{FIGURES[key][0]}"/>')
rels.append('<Relationship Id="rId7" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/numbering" Target="numbering.xml"/>')
document_rels_xml = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">' + "".join(rels) + "</Relationships>"

content_types_xml = '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
 <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
 <Default Extension="xml" ContentType="application/xml"/>
 <Default Extension="png" ContentType="image/png"/>
 <Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>
 <Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>
 <Override PartName="/word/numbering.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.numbering+xml"/>
 <Override PartName="/word/footer1.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.footer+xml"/>
 <Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>
 <Override PartName="/docProps/app.xml" ContentType="application/vnd.openxmlformats-officedocument.extended-properties+xml"/>
</Types>'''
package_rels_xml = '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
 <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>
 <Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/>
 <Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/extended-properties" Target="docProps/app.xml"/>
</Relationships>'''
core_xml = '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:dcterms="http://purl.org/dc/terms/" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"><dc:title>Efectos del suelo donante y del frass en el maÃ­z</dc:title><dc:subject>Informe descriptivo de crecimiento y observaciones de planta</dc:subject><dc:creator>Proyecto de agroecologÃ­a</dc:creator><cp:keywords>maÃ­z, suelo donante, frass, agroecologÃ­a</cp:keywords></cp:coreProperties>'''
app_xml = '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties" xmlns:vt="http://schemas.openxmlformats.org/officeDocument/2006/docPropsVTypes"><Application>Microsoft Word</Application></Properties>'''

with ZipFile(OUT, "w", ZIP_DEFLATED) as z:
    z.writestr("[Content_Types].xml", content_types_xml)
    z.writestr("_rels/.rels", package_rels_xml)
    z.writestr("word/document.xml", document_xml)
    z.writestr("word/_rels/document.xml.rels", document_rels_xml)
    z.writestr("word/styles.xml", styles_xml)
    z.writestr("word/numbering.xml", numbering_xml)
    z.writestr("word/footer1.xml", footer_xml)
    for key in FIGURES:
        filename = FIGURES[key][0]
        z.write(ROOT / filename, f"word/media/{filename}")
    z.writestr("docProps/core.xml", core_xml)
    z.writestr("docProps/app.xml", app_xml)

with ZipFile(OUT, "r") as z:
    for member in [
        "[Content_Types].xml", "_rels/.rels", "word/document.xml",
        "word/_rels/document.xml.rels", "word/styles.xml", "word/numbering.xml",
        "word/footer1.xml", "docProps/core.xml", "docProps/app.xml",
    ]:
        ET.fromstring(z.read(member))
    image_parts = [name for name in z.namelist() if name.startswith("word/media/")]
    assert len(image_parts) == len(FIGURES), f"Expected {len(FIGURES)} figures, got {len(image_parts)}"

print(OUT)

