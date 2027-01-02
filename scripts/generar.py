#!/usr/bin/env python3
"""Genera La Puerta a partir de contenido/N.json.

Salida: /N/ (portada de cada número), /N/<pagina>/, / (último número),
/archivo/, sitemap.xml, robots.txt. Las páginas generadas no se editan a mano.
"""
import glob
import html
import json
import os
import shutil
import tempfile
from comprobar_formato import comprobar_formato

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = 'https://cronica.lapuertadelatlas.com'
ATLAS = 'https://lapuertadelatlas.com'
GENERADOR = '1.1'

MESES = ['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio',
         'agosto', 'septiembre', 'octubre', 'noviembre', 'diciembre']

# Las tres señales: puerta (entrar en el Atlas), puente (cruzar a otra página), ventana (asomarse a la fuente)
ICONO = {  # Juego 2, cuadrícula de 12 × 12: puerta en arco, puente de Ernesto, ventana con alféizar
    'puerta': '<path fill-rule="evenodd" d="M2 11V4A4 4 0 0 1 10 4V11ZM3 10H9V4A3 3 0 0 0 3 4Z"/><path d="M7 6H8V8H7ZM1 11H11V12H1Z"/>',
    'puente': '<path d="M0 5H1L3 3H9L11 5H12V6H11V9H9V8C9 6.3 7.7 5 6 5S3 6.3 3 8V9H1V6H0Z"/><path d="M0 10.5Q2 9.5 4 10.5T8 10.5T12 10.5" stroke="currentColor" stroke-width="1" fill="none"/>',
    'ventana': '<path fill-rule="evenodd" d="M1 0H11V10H1ZM2 1V4H5V1ZM7 1V4H10V1ZM2 6V9H5V6ZM7 6V9H10V6Z"/><path d="M0 11H12V12H0Z"/>',
    # Signos de la edición (juego C, aprobado por Ernesto): nigredo = luna nueva, albedo = luna llena
    'nigredo': '<path fill-rule="evenodd" d="M6 1A5 5 0 1 1 6 11A5 5 0 1 1 6 1ZM6 1.7A4.3 4.3 0 1 0 6 10.3A4.3 4.3 0 1 0 6 1.7Z"/><path d="M6 2.4A3.6 3.6 0 1 1 6 9.6A3.6 3.6 0 1 1 6 2.4Z"/>',
    'albedo': '<path fill-rule="evenodd" d="M6 1A5 5 0 1 1 6 11A5 5 0 1 1 6 1ZM6 1.7A4.3 4.3 0 1 0 6 10.3A4.3 4.3 0 1 0 6 1.7Z"/><path d="M7.6 3.05A3.3 3.3 0 1 0 7.6 8.95A2.8 2.8 0 1 1 7.6 3.05Z"/>',
}
NOMBRE_SENAL = {'puerta': 'Entrar en el Atlas', 'puente': 'Cruzar a otra página', 'ventana': 'Fuente original'}


def esc(t):
    return html.escape(t, quote=True)


def signo_luna(luna, tam):
    tipo = 'albedo' if luna == 'llena' else 'nigredo'
    nombre = 'albedo, luna llena' if tipo == 'albedo' else 'nigredo, luna nueva'
    return (f'<svg class="signo-luna" width="{tam}" height="{tam}" viewBox="0 0 12 12" fill="currentColor" role="img" aria-label="{nombre}">'
            + ICONO[tipo] + '</svg>')


def icono(tipo):
    return ('<svg class="senal" width="12" height="12" viewBox="0 0 12 12" fill="currentColor" aria-hidden="true">'
            + ICONO[tipo] + '</svg>')


def enlace(tipo, e, prefijo=''):
    url = e['url']
    if tipo == 'puente' and not url.startswith('http'):
        url = prefijo + url
    ext = ' rel="noopener"' if tipo == 'ventana' else ''
    return (f'<a class="enl {tipo}" href="{esc(url)}"{ext} title="{NOMBRE_SENAL[tipo]}">'
            f'{icono(tipo)}<span>{e["texto"]}</span></a>')


def pie_pieza(p, prefijo=''):
    partes = [enlace('ventana', f) for f in p.get('fuentes', [])]
    partes += [enlace('puerta', a) for a in p.get('atlas', [])]
    if p.get('puente'):
        partes.append(enlace('puente', p['puente'], prefijo))
    return f'<div class="enlaces">{"".join(partes)}</div>' if partes else ''


def figura(p, clase=''):
    im = p.get('imagen')
    if not im:
        return ''
    pie = esc(im['pie'])
    cred = f'<a href="{esc(im["url"])}" rel="noopener">{esc(im["credito"])}</a>' if im.get('url') else esc(im['credito'])
    return (f'<figure class="img {clase}"><img src="{esc(im["src"])}" alt="{esc(im["alt"])}" width="{im["ancho"]}" height="{im["alto"]}" loading="lazy" decoding="async">'
            f'<figcaption>{pie} <span class="cred">{cred}</span></figcaption></figure>')


def caja(c):
    if not c:
        return ''
    return (f'<div class="caja"><p class="etiqueta">{esc(c["etiqueta"])}</p><h4>{esc(c["titulo"])}</h4>{parrafos(c)}'
            f'{pie_pieza(c)}</div>')


def parrafos(p):
    return ''.join(f'<p>{t}</p>' for t in p.get('texto', []))


def fecha_larga(f):
    a, m, d = f.split('-')
    return f'{int(d)} de {MESES[int(m) - 1]} de {a}'


def cabeza(titulo, descripcion, url, css):
    return f'''<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(titulo)}</title>
<meta name="description" content="{esc(descripcion)}">
<link rel="canonical" href="{esc(url)}">
<meta property="og:type" content="article"><meta property="og:title" content="{esc(titulo)}">
<meta property="og:description" content="{esc(descripcion)}"><meta property="og:url" content="{esc(url)}">
<meta property="og:image" content="{BASE}/icon-512.png"><meta property="og:locale" content="es_ES">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="icon" href="/favicon.ico" sizes="16x16 32x32 48x48">
<link rel="icon" href="/favicon-32.png" type="image/png" sizes="32x32">
<link rel="icon" href="/favicon-16.png" type="image/png" sizes="16x16">
<link rel="apple-touch-icon" href="/apple-touch-icon.png" sizes="180x180">
<link rel="manifest" href="/site.webmanifest">
<link rel="alternate" type="application/atom+xml" title="La Puerta" href="/feed.xml">
<meta name="theme-color" content="#0B0F0D">
<link rel="stylesheet" href="/fuentes.css?v={GENERADOR}">
<link rel="stylesheet" href="/estilo.css?v={GENERADOR}">
<script src="/formato.js?v={GENERADOR}" defer></script>
</head>
<body class="{css}">
'''


def cabecera(n, d, raiz='/'):
    return f'''<header>
<div class="franja"><span>Número {n} · {esc(d["semana"])}</span><span class="edicion-luna">{signo_luna(d.get("luna", "nueva"), 18)}Libre · edición de luna {esc(d.get("luna", "nueva"))}</span><span class="ver">v{esc(d["version"])}</span></div>
<a class="mancheta" href="{raiz}">
<img class="jano" src="/img/jano-escultura-oro.webp" alt="Jano, el dios de dos caras que mira al pasado y al futuro: emblema de La Puerta" width="560" height="528">
<span class="filete" aria-hidden="true"></span>
<span class="marca"><img class="rotulo" src="/img/la-puerta-rotulo.svg" alt="La Puerta" width="468" height="102"><span class="lema"><i aria-hidden="true"></i>La crónica del Atlas<i aria-hidden="true"></i></span></span>
</a>
</header>
'''


def nav(n, d, actual):
    items = [('', 'Portada')] + [(p['slug'] + '/', p['nombre']) for p in d.get('paginas', [])]
    li = ''.join(
        f'<a href="/{n}/{u}"{" aria-current=page" if u == actual else ""}>{esc(t)}</a>' for u, t in items)
    li += f'<a href="{ATLAS}/">El Atlas</a><a href="/archivo/">Archivo</a>'
    return f'<nav class="secciones" aria-label="Secciones">{li}</nav>\n'


def pie(n, d, pliego=False):
    return (f'<footer><p>La Puerta · La crónica del Atlas · '
            f'<a href="{ATLAS}/">lapuertadelatlas.com</a> · Número {n} · {fecha_larga(d["fecha"])} · '
            f'v{esc(d["version"])}</p>'
            f'<p class="leyenda">{icono("puerta")} entrar en el Atlas · {icono("puente")} cruzar a otra página · '
            f'{icono("ventana")} asomarse a la fuente</p></footer>\n'
            + ('</div>\n' if pliego else '') + '</body>\n</html>\n')


def portada(n, d):
    p = d['portada']
    pr, la = p['principal'], p['lateral']
    pref = f'/{n}/'
    out = []
    out.append('<main class="hoja">')
    out.append(cinta('Portada', 1, True))
    out.append('<section class="fila primera">')
    out.append(f'<article class="principal"><p class="volanta">{esc(pr["seccion"])}</p><h2>{esc(pr["titulo"])}</h2>'
               f'<p class="entradilla">{esc(pr["entradilla"])}</p>{figura(pr, "grande")}<div class="dos">{parrafos(pr)}</div>{pie_pieza(pr, pref)}</article>')
    out.append(f'<article class="lateral"><p class="volanta">{esc(la["seccion"])}</p><h3>{esc(la["titulo"])}</h3>'
               f'{parrafos(la)}{figura(la)}{pie_pieza(la, pref)}</article>')
    out.append('</section>')
    cv = p.get('convencion')
    if cv:
        sen = ''.join(
            f'<div class="sen {x["tipo"]}"><svg viewBox="0 0 12 12" width="48" height="48" fill="currentColor" aria-hidden="true">{ICONO[x["tipo"]]}</svg>'
            f'<div><p class="sen-nombre">{esc(x["nombre"])}<span>{esc(x["verbo"])}</span></p><p>{esc(x["texto"])}</p></div></div>'
            for x in cv['senales'])
        out.append(f'<section class="convencion"><div class="cv-cab"><p class="volanta">{esc(cv["titulo"])}</p><p>{esc(cv["texto"])}</p></div><div class="cv-sen">{sen}</div>'
                   + (f'<p class="cv-luna">{esc(cv["calendario"]).replace("[nigredo]", signo_luna("nueva", 17)).replace("[albedo]", signo_luna("llena", 17))}</p>' if cv.get('calendario') else '') + '</section>')
    out.append('<section class="fila breves">')
    for b in p['breves']:
        out.append(f'<article><p class="volanta">{esc(b["seccion"])}</p><h3>{esc(b["titulo"])}</h3>{figura(b)}{parrafos(b)}{pie_pieza(b, pref)}</article>')
    out.append('</section>')
    ef, op = p['efemerides'], p['opinion']
    items = ''.join(
        f'<p><b>{esc(i["anio"])}</b>{esc(i["texto"])} {enlace("puerta", i["atlas"])}</p>' for i in ef['items'])
    out.append(f'<section class="fila efop"><div class="efemerides"><p class="volanta">{esc(ef["titulo"])}</p>'
               f'<div class="tres">{items}</div></div>')
    pend = ' pendiente' if op.get('pendiente') else ''
    k = op.get('en_portada', len(op['texto']))
    sigue = enlace('puente', op['sigue'], pref) if op.get('sigue') and k < len(op['texto']) else ''
    out.append(f'<article class="opinion{pend}"><p class="volanta">Opinión</p><h3>{esc(op["titulo"])}</h3>'
               f'<p class="firma">{esc(op["firma"])}</p>{parrafos({"texto": op["texto"][:k]})}'
               f'<div class="enlaces">{sigue}</div></article></section>')
    h = p.get('humor')
    if h: out.append(f'<section class="humor"><div><p class="volanta">{esc(h["seccion"])}</p><h3>{esc(h["titulo"])}</h3></div>'
               f'<div>{parrafos(h)}{pie_pieza(h, pref)}</div></section>')
    out.append('</main>')
    return '\n'.join(out) + '\n'


def cinta(nombre, numero, fija):
    etiqueta = 'Sección fija' if fija else 'Esta semana'
    return (f'<p class="cinta"><span class="pastilla">{esc(nombre)}</span>'
            f'<span class="pagina">Página {numero} · {etiqueta}</span></p>')


def puerta_abierta(pa):
    es = ''.join(f'<li>{esc(x)}</li>' for x in pa['es'])
    no = ''.join(f'<li>{esc(x)}</li>' for x in pa['no_es'])
    return (f'<section class="puerta-abierta"><div class="pa-col">'
            f'<div class="pa-cab"><p class="volanta"><svg viewBox="0 0 12 12" width="16" height="16" fill="currentColor" aria-hidden="true">{ICONO["puerta"]}</svg>'
            f'{esc(pa["seccion"])}</p><h3>{esc(pa["titulo"])}</h3><p class="pa-entrada">{esc(pa["entrada"])}</p></div>'
            f'<div><p class="pa-tit">Lo que es</p><ul>{es}</ul></div>'
            f'<div><p class="pa-tit">Lo que no es</p><ul class="no">{no}</ul></div>'
            f'<div><p class="pa-tit">Se busca</p><p>{esc(pa["buscamos"])}</p>{pie_pieza(pa)}</div></div></section>')


def pagina_colaborar(c, n, ult):
    cuerpo = ''
    for sec in c['secciones']:
        cuerpo += f'<h3>{esc(sec["titulo"])}</h3>'
        cuerpo += ''.join((f'<p>{x}</p>' if sec.get('html') else f'<p>{esc(x)}</p>') for x in sec.get('parrafos', []))
        if sec.get('lista'):
            cuerpo += '<ul>' + ''.join(f'<li>{x}</li>' for x in sec['lista']) + '</ul>'
    return (cabecera(n, ult) + nav(n, ult, None)
            + f'<main class="hoja colaborar"><p class="volanta">{esc(c["estado"])} · v{esc(c["version"])}</p>'
            f'<h2>{esc(c["titulo"])}</h2><p class="entradilla">{esc(c["entrada"])}</p>{cuerpo}</main>\n' + pie(n, ult))


def interior(n, d, pg):
    pref = f'/{n}/'
    out = ['<main class="hoja interior">', cinta(pg['nombre'], pg.get('numero', ''), pg.get('fija', True))]
    pr, cu = pg.get('principal'), pg.get('cumple')
    if pr or cu:
        out.append('<section class="fila primera">')
        if pr:
            lado = ''
            if pr.get('cita'):
                lado += f'<blockquote><p>{esc(pr["cita"]["texto"])}</p><cite>{esc(pr["cita"]["de"])}</cite></blockquote>'
            if pr.get('explica'):
                ex = pr['explica']
                lado += (f'<div class="explica"><p class="etiqueta">El Atlas lo explica</p><p>{esc(ex["texto"])}</p>'
                         + ''.join(enlace('puerta', a) for a in ex['atlas']) + '</div>')
            out.append(f'<article class="principal"><p class="volanta">{esc(pr["seccion"])}</p><h2>{esc(pr["titulo"])}</h2>'
                       f'<p class="entradilla">{esc(pr["entradilla"])}</p>{figura(pr, "grande")}<div class="dos">{parrafos(pr)}</div>'
                       f'<div class="lado">{lado}</div>{pie_pieza({"fuentes": pr.get("fuentes", [])})}</article>')
        if cu:
            nums = ''.join(f'<div><b>{esc(i["n"])}</b><p>{esc(i["texto"])}</p></div>' for i in cu['items'])
            out.append(f'<aside class="lateral cumple"><p class="etiqueta">{esc(cu["titulo"])}</p><div class="nums">{nums}</div>'
                       f'<div class="sabias"><p class="etiqueta">¿Sabías que…?</p><p>{esc(cu["sabias"])}</p>'
                       f'{pie_pieza({"fuentes": cu.get("fuentes", []), "atlas": cu.get("atlas", [])})}</div>'
                       f'{caja(cu.get("caja"))}{figura(cu)}</aside>')
        out.append('</section>')
    if pg.get('segundas'):
        out.append(f'<section class="fila segundas n{len(pg["segundas"])}">')
        for s in pg['segundas']:
            out.append(f'<article><p class="volanta">{esc(s["seccion"])}</p><h3>{esc(s["titulo"])}</h3>{figura(s)}{parrafos(s)}{pie_pieza(s, pref)}</article>')
        out.append('</section>')
    po = pg.get('poema')
    if po:
        est = ''.join('<p class="estrofa">' + '<br>'.join(
            (f'<span class="quebrado">{esc(v)}</span>' if len(v) < 24 else esc(v)) for v in e) + '</p>' for e in po['estrofas'])
        out.append(f'<section class="poema"><div class="poema-cab"><p class="volanta">{esc(po["seccion"])}</p>'
                   f'<h2>{esc(po["titulo"])}</h2><p class="autor">{esc(po["autor"])}</p>'
                   f'<p class="obra">{esc(po["obra"])}</p>{figura(po)}<p class="nota">{esc(po["nota"])}</p>{pie_pieza(po, pref)}</div>'
                   f'<div class="versos"><p class="dedicatoria">{esc(po["dedicatoria"])}</p>{est}</div></section>')
    fr = pg.get('franja')
    if fr:
        items = ''.join(f'<article><h4>{esc(x["titulo"])}</h4>{parrafos(x)}{pie_pieza(x, pref)}</article>' for x in fr['items'])
        out.append(f'<section class="franja-pie"><p class="volanta">{esc(fr["titulo"])}</p><div class="tres-col">{items}</div></section>')
    if pg.get('columna'):
        op = d['portada']['opinion']
        k = op.get('en_portada', len(op['texto']))
        resto = op['texto'][k:]
        if resto:
            out.append(f'<section class="columna"><p class="volanta">Opinión · viene de la portada</p>'
                       f'<h2>{esc(op["titulo"])}</h2><p class="firma">{esc(op["firma"])}</p>'
                       f'<div class="tres">{parrafos({"texto": resto})}</div></section>')
    sa = pg.get('satira')
    if sa:
        piezas = ''.join(f'<article><h3>{esc(x["titulo"])}</h3><p>{esc(x["texto"])}</p></article>' for x in sa['piezas'])
        out.append(f'<section class="satira"><p class="volanta">{esc(sa["seccion"])}</p><h2>{esc(sa["titulo"])}</h2>'
                   f'{figura(sa, "grande")}<div class="tres-col">{piezas}</div></section>')
    ch, le = pg.get('chistes'), pg.get('leyes')
    if ch or le:
        out.append('<section class="fila dos-cajas">')
        if ch:
            out.append(f'<div class="chistes"><p class="volanta">{esc(ch["seccion"])}</p>'
                       + ''.join(f'<p>{esc(c)}</p>' for c in ch['items']) + '</div>')
        if le:
            items = ''.join(f'<li><b>{esc(x["lugar"])}.</b> {esc(x["texto"])} {enlace("ventana", x["fuente"])}</li>' for x in le['items'])
            out.append(f'<div class="leyes"><p class="volanta">{esc(le["seccion"])}</p><p class="nota">{esc(le["nota"])}</p><ul>{items}</ul></div>')
        out.append('</section>')
    h = pg.get('paradoja')
    if h:
        out.append(f'<section class="humor"><div><p class="volanta">{esc(h["seccion"])}</p><h3>{esc(h["titulo"])}</h3>{figura(h)}</div>'
                   f'<div>{parrafos(h)}{pie_pieza(h, pref)}</div></section>')
    pa = d.get('puerta_abierta')
    if pa and pa.get('en') == pg['slug']:
        out.append(puerta_abierta(pa))
    if pg.get('sigue'):
        out.append(f'<p class="sigue">{esc(pg["sigue"])}</p>')
    out.append('</main>')
    return '\n'.join(out) + '\n'


def escribir(ruta, texto):
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    with open(ruta, 'w', encoding='utf-8') as f:
        f.write(texto)


def pliego(n, d, actual, contenido):
    return ('<div class="modo-vista"><button type="button" id="modo-lectura" aria-pressed="false" hidden>Modo de lectura</button></div>\n'
            '<div class="pliego">\n' + cabecera(n, d, f'/{n}/') + nav(n, d, actual) + contenido + pie(n, d, pliego=True))


def generar(destino):
    numeros = []
    for f in glob.glob(os.path.join(RAIZ, 'contenido', '*.json')):
        with open(f, encoding='utf-8') as fh:
            numeros.append(json.load(fh))
    numeros.sort(key=lambda d: d['numero'])
    if not numeros:
        raise SystemExit('No hay números en contenido/.')

    urls = []
    for d in numeros:
        n = d['numero']
        carpeta = os.path.join(destino, str(n))
        if os.path.isdir(carpeta):
            shutil.rmtree(carpeta)
        pr = d['portada']['principal']
        desc = f'La Puerta, número {n}: {pr["titulo"]}. La crónica del Atlas Comparado de las Culturas.'
        url = f'{BASE}/{n}/'
        cuerpo = pliego(n, d, '', portada(n, d))
        escribir(os.path.join(carpeta, 'index.html'),
                 cabeza(f'La Puerta · número {n} · {pr["titulo"]}', desc, url, 'edicion') + cuerpo)
        urls.append((url, d['fecha']))
        for pg in d.get('paginas', []):
            u = f'{BASE}/{n}/{pg["slug"]}/'
            cuerpo = pliego(n, d, pg['slug'] + '/', interior(n, d, pg))
            escribir(os.path.join(carpeta, pg['slug'], 'index.html'),
                     cabeza(f'La Puerta · número {n} · {pg["nombre"]}', f'{pg["nombre"]} · La Puerta, número {n}.', u, 'edicion') + cuerpo)
            urls.append((u, d['fecha']))

    # Portada del sitio: el último número, con su dirección propia como canónica
    ult = numeros[-1]
    n = ult['numero']
    pr = ult['portada']['principal']
    cuerpo = pliego(n, ult, '', portada(n, ult))
    escribir(os.path.join(destino, 'index.html'),
             cabeza('La Puerta · La crónica del Atlas',
                    'Con cada luna nueva y cada luna llena, noticias culturales y científicas reales, con la puerta abierta al Atlas Comparado de las Culturas.',
                    f'{BASE}/{n}/', 'edicion') + cuerpo)

    filas = ''.join(
        f'<li><a href="/{d["numero"]}/">Número {d["numero"]}</a> · {fecha_larga(d["fecha"])} · {esc(d["portada"]["principal"]["titulo"])}</li>'
        for d in reversed(numeros))
    escribir(os.path.join(destino, 'archivo', 'index.html'),
             cabeza('Archivo · La Puerta', 'Todos los números de La Puerta, la crónica del Atlas.', f'{BASE}/archivo/', 'clasica')
             + cabecera(n, ult) + nav(n, ult, None)
             + f'<main class="hoja archivo"><h2>Archivo</h2><ul>{filas}</ul></main>\n' + pie(n, ult))
    urls.append((f'{BASE}/archivo/', ult['fecha']))
    ruta_col = os.path.join(RAIZ, 'contenido', 'sitio', 'colaborar.json')
    if os.path.exists(ruta_col):
        with open(ruta_col, encoding='utf-8') as fh:
            col = json.load(fh)
        escribir(os.path.join(destino, 'colaborar', 'index.html'),
                 cabeza('Colaborar con el Atlas · La Puerta', col['entrada'], f'{BASE}/colaborar/', 'clasica')
                 + pagina_colaborar(col, n, ult))
        urls.append((f'{BASE}/colaborar/', ult['fecha']))
    urls.insert(0, (f'{BASE}/', ult['fecha']))

    sm = ''.join(f'<url><loc>{u}</loc><lastmod>{f}</lastmod></url>\n' for u, f in urls)
    escribir(os.path.join(destino, 'sitemap.xml'),
             '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + sm + '</urlset>\n')
    entradas = ''
    for d in reversed(numeros):
        u = f'{BASE}/{d["numero"]}/'
        pr = d['portada']['principal']
        titulo = f'Número {d["numero"]} · {pr["titulo"]}'
        resumen = f'Edición de luna {d.get("luna", "nueva")} · {fecha_larga(d["fecha"])}. {pr.get("entradilla", "")}'
        entradas += (f'<entry><title>{esc(titulo)}</title><link href="{u}"/><id>{u}</id>'
                     f'<updated>{d["fecha"]}T12:00:00Z</updated><summary>{esc(resumen)}</summary></entry>\n')
    escribir(os.path.join(destino, 'feed.xml'),
             '<?xml version="1.0" encoding="utf-8"?>\n<feed xmlns="http://www.w3.org/2005/Atom">\n'
             f'<title>La Puerta · La crónica del Atlas</title><link href="{BASE}/"/><link rel="self" href="{BASE}/feed.xml"/>'
             f'<id>{BASE}/</id><updated>{ult["fecha"]}T12:00:00Z</updated><author><name>Ernesto Cisneros Cino</name></author>\n'
             + entradas + '</feed>\n')
    escribir(os.path.join(destino, 'robots.txt'),
             f'# La Puerta · La crónica del Atlas\n# {BASE}\n\nUser-agent: *\nAllow: /\n\nSitemap: {BASE}/sitemap.xml\n')
    return numeros, urls


def main():
    # Construcción provisional: no sustituir ningún número si el pliego no cabe.
    with tempfile.TemporaryDirectory(prefix='la-puerta-') as destino:
        numeros, urls = generar(destino)
        for archivo in ('estilo.css', 'formato.js', 'fuentes.css'):
            shutil.copy2(os.path.join(RAIZ, archivo), destino)
        for carpeta in ('img', 'fuentes'):
            shutil.copytree(os.path.join(RAIZ, carpeta), os.path.join(destino, carpeta))
        comprobar_formato(destino, numeros)
        for d in numeros:
            carpeta = str(d['numero'])
            final = os.path.join(RAIZ, carpeta)
            if os.path.isdir(final):
                shutil.rmtree(final)
            shutil.copytree(os.path.join(destino, carpeta), final)
        for archivo in ('index.html', 'archivo/index.html', 'colaborar/index.html', 'sitemap.xml', 'robots.txt', 'feed.xml'):
            final = os.path.join(RAIZ, archivo)
            os.makedirs(os.path.dirname(final), exist_ok=True)
            shutil.copy2(os.path.join(destino, archivo), final)
        print(f'Generados {len(numeros)} número(s), {len(urls)} direcciones en el sitemap.')


if __name__ == '__main__':
    main()
