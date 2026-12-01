from pathlib import Path
from zipfile import ZipFile
from xml.etree import ElementTree as ET
from html import escape
import base64

rootdir = Path.cwd()
src = rootdir / 'Informe_agroecologia_maiz_final.docx'
out = rootdir / 'Informe_agroecologia_maiz.html'
ns = {'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main','r':'http://schemas.openxmlformats.org/officeDocument/2006/relationships','a':'http://schemas.openxmlformats.org/drawingml/2006/main'}
with ZipFile(src) as z:
    doc = ET.fromstring(z.read('word/document.xml'))
    relroot = ET.fromstring(z.read('word/_rels/document.xml.rels'))
    relns = {'rel':'http://schemas.openxmlformats.org/package/2006/relationships'}
    rels = {x.attrib['Id']: x.attrib['Target'] for x in relroot.findall('rel:Relationship', relns)}
    blocks=[]
    list_open=False
    for p in doc.findall('.//w:body/w:p', ns):
        txt=''.join(t.text or '' for t in p.findall('.//w:t', ns)).strip()
        style_el=p.find('./w:pPr/w:pStyle',ns)
        style=style_el.attrib.get('{%s}val'%ns['w'],'') if style_el is not None else ''
        is_bullet=p.find('./w:pPr/w:numPr',ns) is not None
        drawing=p.find('.//w:drawing',ns)
        if drawing is not None:
            rid_el=drawing.find('.//a:blip',ns)
            rid=rid_el.attrib.get('{%s}embed'%ns['r']) if rid_el is not None else None
            target=rels.get(rid,'')
            media='word/'+target.replace('..','') if not target.startswith('/') else target.lstrip('/')
            data=z.read(media)
            img='data:image/png;base64,'+base64.b64encode(data).decode('ascii')
            alt=''
            descr=drawing.find('.//{http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing}docPr')
            if descr is not None: alt=descr.attrib.get('descr','')
            blocks.append(f'<figure><img src="{img}" alt="{escape(alt, quote=True)}"></figure>')
        if txt:
            if is_bullet:
                if not list_open: blocks.append('<ul>'); list_open=True
                blocks.append(f'<li>{escape(txt)}</li>')
            else:
                if list_open: blocks.append('</ul>'); list_open=False
                if style=='Title': tag='h1'
                elif style=='Subtitle': tag='p'
                elif style=='Heading1': tag='h2'
                elif style=='Heading2': tag='h3'
                elif style=='Caption': tag='figcaption'
                else: tag='p'
                blocks.append(f'<{tag}>{escape(txt)}</{tag}>')
        elif list_open:
            blocks.append('</ul>'); list_open=False
    if list_open: blocks.append('</ul>')
html='''<!doctype html>
<html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Informe de agroecología: crecimiento del maíz</title>
<style>
:root{color-scheme:light}body{font:16px/1.6 Georgia,"Times New Roman",serif;color:#202820;background:#edf2ed;margin:0;padding:2rem}.report{max-width:900px;margin:auto;background:#fff;padding:3rem;box-shadow:0 4px 24px #20302020;border-radius:8px}h1,h2,h3{font-family:Arial,sans-serif;line-height:1.25;color:#234a35}h1{text-align:center;font-size:2rem}h1+p{text-align:center;color:#526655}h2{border-bottom:1px solid #d4e0d6;padding-bottom:.35rem;margin-top:2rem}figure{margin:1.5rem auto;text-align:center}figure img{max-width:100%;height:auto}figcaption{font-size:.92rem;color:#526655;text-align:center;margin:0 0 1.5rem}li{margin:.4rem 0}.edit-note{max-width:900px;margin:0 auto 1rem;color:#405545;font:14px Arial,sans-serif}.page-break{break-before:page}@media print{body{background:#fff;padding:0}.report{box-shadow:none;padding:1.5cm}.edit-note{display:none}}
</style></head><body><div class="edit-note">Este reporte es editable: haz clic en el texto para modificarlo. Las gráficas están incrustadas en el archivo.</div><main class="report" contenteditable="true" spellcheck="true">'''+''.join(blocks)+'''</main></body></html>'''
out.write_text(html,encoding='utf-8')
print(f'{out.resolve()} ({out.stat().st_size} bytes; {html.count("<figure>")} gráficas incrustadas)')
