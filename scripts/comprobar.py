#!/usr/bin/env python3
"""Comprobaciones de La Puerta. Termina en «Todo correcto» o lista los problemas."""
import glob
import json
import os
import re
import sys
from comprobar_formato import comprobar_formato

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
problemas = []
avisos = []
numeros = []


def textos(o, ruta=''):
    if isinstance(o, dict):
        for k, v in o.items():
            yield from textos(v, f'{ruta}.{k}')
    elif isinstance(o, list):
        for i, v in enumerate(o):
            yield from textos(v, f'{ruta}[{i}]')
    elif isinstance(o, str):
        yield ruta, o


def piezas(d):
    p = d['portada']
    yield 'portada.principal', p['principal']
    yield 'portada.lateral', p['lateral']
    for i, b in enumerate(p['breves']):
        yield f'portada.breves[{i}]', b
    for pg in d.get('paginas', []):
        if pg.get('principal'):
            yield f'{pg["slug"]}.principal', pg['principal']
        for i, s in enumerate(pg.get('segundas', [])):
            yield f'{pg["slug"]}.segundas[{i}]', s
        if pg.get('poema'):
            yield f'{pg["slug"]}.poema', pg['poema']
        for clave in ('satira', 'paradoja'):
            if pg.get(clave):
                yield f'{pg["slug"]}.{clave}', dict(pg[clave], atlas=pg[clave].get('atlas') or [{'url': 'interno'}])
        for i, ley in enumerate(pg.get('leyes', {}).get('items', [])):
            yield f'{pg["slug"]}.leyes[{i}]', {'fuentes': [ley['fuente']]}


for f in sorted(glob.glob(os.path.join(RAIZ, 'contenido', '*.json'))):
    nombre = os.path.relpath(f, RAIZ)
    try:
        d = json.load(open(f, encoding='utf-8'))
    except Exception as e:
        problemas.append(f'{nombre}: JSON inválido ({e})')
        continue
    numeros.append(d)
    if 'registro' in d:
        d_sin_registro = {k: v for k, v in d.items() if k != 'registro'}
    else:
        d_sin_registro = d
    for ruta, t in textos(d_sin_registro):
        if '\u2014' in t:
            problemas.append(f'{nombre}{ruta}: raya larga (—)')
        if ', y ' in re.sub(r'<[^>]+>', '', t) and '.estrofas' not in ruta:
            problemas.append(f'{nombre}{ruta}: «, y»')
        if 'concordancia.ernestocisneros.art' in t:
            problemas.append(f'{nombre}{ruta}: dirección antigua del Atlas')
        if 'verificad' in t.lower():
            problemas.append(f'{nombre}{ruta}: «verificado» (usar «Cotejado por el proyecto»)')
    if not d.get('version'):
        problemas.append(f'{nombre}: falta la versión')
    for ruta, p in piezas(d):
        fuentes = [x for x in p.get('fuentes', []) if x.get('url', '').startswith('https://')]
        if not fuentes and not p.get('atlas'):
            problemas.append(f'{nombre} {ruta}: noticia sin fuente enlazada')
        im = p.get('imagen')
        if im:
            for campo in ('src', 'alt', 'pie', 'credito'):
                if not im.get(campo):
                    problemas.append(f'{nombre} {ruta}: a la imagen le falta «{campo}»')
            if not im.get('src', '').endswith('.webp'):
                problemas.append(f'{nombre} {ruta}: la imagen no es WebP')
            elif not os.path.exists(os.path.join(RAIZ, im['src'].lstrip('/'))):
                problemas.append(f'{nombre} {ruta}: no existe {im["src"]}')
            if im.get('tipo') == 'ilustracion' and not im.get('pie', '').startswith('Ilustración'):
                problemas.append(f'{nombre} {ruta}: una ilustración debe llevar el pie «Ilustración…»')
            if im.get('tipo') not in ('foto', 'ilustracion'):
                problemas.append(f'{nombre} {ruta}: tipo de imagen desconocido')
    op = d['portada'].get('opinion', {})
    if op.get('pendiente'):
        avisos.append(f'{nombre}: la columna de opinión está pendiente (marcador visible)')
    if d.get('estado') == 'borrador':
        avisos.append(f'{nombre}: número en borrador')

# Páginas generadas: versión visible en el pie y ningún enlace a la dirección antigua
for h in glob.glob(os.path.join(RAIZ, '**', 'index.html'), recursive=True):
    s = open(h, encoding='utf-8').read()
    r = os.path.relpath(h, RAIZ)
    if not re.search(r'<footer>.*?· v\d', s, re.S):
        problemas.append(f'{r}: la versión no se ve en el pie')
    if 'concordancia.ernestocisneros.art' in s:
        problemas.append(f'{r}: dirección antigua del Atlas')
    if '\u2014' in re.sub(r'<style.*?</style>', '', s, flags=re.S):
        problemas.append(f'{r}: raya larga (—)')

for a in avisos:
    print('Aviso:', a)
if problemas:
    print('\n'.join(problemas))
    sys.exit(1)
comprobar_formato(RAIZ, numeros)
print('Todo correcto.')
