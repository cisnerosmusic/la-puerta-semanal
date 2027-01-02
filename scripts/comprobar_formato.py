#!/usr/bin/env python3
"""Contrato renderizado de La Puerta. Sin navegador, la prueba no se omite."""
import functools
import http.server
import os
import threading

ANCHO, ALTO, MARGEN = 1200, 2400, 56
TOL = 2

class ServidorLocal(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass


def comprobar_formato(raiz, numeros):
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        raise SystemExit('Falta Playwright. Instala: python -m pip install -r requirements.txt && python -m playwright install chromium.')
    rutas = ['/']
    for d in numeros:
        base = f'/{d["numero"]}/'
        rutas += [base] + [base + pg['slug'] + '/' for pg in d.get('paginas', [])]
    handler = functools.partial(ServidorLocal, directory=raiz)
    server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f'http://127.0.0.1:{server.server_port}'
    errores = []
    try:
        with sync_playwright() as p:
            opciones = {'headless': True}
            if os.environ.get('LA_PUERTA_CHROMIUM'):
                opciones['executable_path'] = os.environ['LA_PUERTA_CHROMIUM']
            browser = p.chromium.launch(**opciones)
            for ancho_ventana in (1440, 768, 390):
                page = browser.new_page(viewport={'width': ancho_ventana, 'height': 900})
                # Se comprueba el pliego original: en teléfono el sitio abre en modo de lectura.
                page.add_init_script("try { sessionStorage.setItem('la-puerta-lectura', '0'); } catch (e) {}")
                # La composición usa las fuentes locales, no depende de un CDN.
                for ruta in rutas:
                    respuesta = page.goto(base + ruta, wait_until='load', timeout=30000)
                    if not respuesta or not respuesta.ok:
                        errores.append(f'{ruta}: no se pudo cargar')
                        continue
                    page.evaluate("""async () => {
                      for (const im of document.images) im.loading = 'eager';
                      await Promise.all([...document.images].map(im => im.decode().catch(() => {})));
                      await document.fonts.ready;
                    }""")
                    m = page.evaluate("""() => {
                      const h = document.querySelector('.pliego');
                      if (!h || document.querySelectorAll('.pliego').length !== 1) return null;
                      const main = h.querySelector(':scope > main');
                      const header = h.querySelector(':scope > header');
                      const nav = h.querySelector(':scope > nav');
                      const footer = h.querySelector(':scope > footer');
                      if (!main || !header || !nav || !footer) return null;
                      const r = h.getBoundingClientRect(), s = r.width / h.offsetWidth;
                      const rect = e => e.getBoundingClientRect();
                      const box = rect(main), pie = rect(footer);
                      const fuera = [...main.querySelectorAll('*')].filter(e => {
                        const q = rect(e);
                        return q.width && q.height && (q.bottom > box.bottom + 2*s || q.right > box.right + 2*s || q.left < box.left - 2*s);
                      }).slice(0,5).map(e => e.tagName + '.' + (typeof e.className === 'string' ? e.className : ''));
                      const relative = e => [(rect(e).left-r.left)/s,(rect(e).top-r.top)/s,rect(e).width/s,rect(e).height/s];
                      return {
                        ancho:h.offsetWidth, alto:h.offsetHeight, escala:s,
                        visible:[r.width,r.height], rects:[header,nav,main,footer].map(relative),
                        desborde:Math.max(0,main.scrollHeight-main.clientHeight),
                        desbordeX:Math.max(0,main.scrollWidth-main.clientWidth),
                        fuera, pie:(pie.bottom-r.bottom)/s,
                        imagenes:[...h.querySelectorAll('img')].filter(im=>!im.complete||!im.naturalWidth).map(im=>im.getAttribute('src')),
                        tipografias:[...document.fonts].filter(f => f.status==='loaded').map(f => f.family),
                        cajasFuera:[header,nav,footer].filter(e=>e.scrollHeight>e.clientHeight+2||e.scrollWidth>e.clientWidth+2).map(e=>e.tagName),
                        margen:parseFloat(getComputedStyle(main).paddingLeft),
                        formato:document.body.classList.contains('edicion')&&!document.body.classList.contains('modo-lectura'),
                        cinta:main.querySelectorAll(':scope > .cinta').length,
                      };
                    }""")
                    prefijo = f'{ruta} ({ancho_ventana}px)'
                    if m is None:
                        errores.append(prefijo + ': falta el pliego o la estructura común')
                        continue
                    if (m['ancho'], m['alto']) != (ANCHO, ALTO) or m['margen'] != MARGEN or not m['formato'] or m['cinta'] != 1:
                        errores.append(prefijo + f': formato incorrecto ({m["ancho"]}×{m["alto"]})')
                    if abs(m['visible'][1] - ALTO*m['escala']) > TOL or m['visible'][0] > ancho_ventana + TOL:
                        errores.append(prefijo + ': escala o proporción incorrecta')
                    if m['desborde'] > TOL or m['desbordeX'] > TOL or m['fuera'] or abs(m['pie']) > TOL:
                        errores.append(prefijo + f': contenido fuera del pliego ({m["desborde"]}px vertical, {m["desbordeX"]}px horizontal; {m["fuera"]}); ajustar la composición, no ampliar la hoja ni ocultar texto')
                    if not {'Old Standard TT','Playfair Display','Inter','EB Garamond'}.issubset(set(m['tipografias'])):
                        errores.append(prefijo + ': no cargaron las cuatro tipografías del pliego')
                    if m['cajasFuera']:
                        errores.append(prefijo + f': cabecera, navegación o pie desborda: {m["cajasFuera"]}')
                    if m['imagenes']:
                        errores.append(prefijo + f': imágenes que no cargan: {m["imagenes"]}')
                    if ruta == rutas[0]:
                        referencia = m['rects']
                    elif any(abs(a-b)>TOL for x,y in zip(referencia,m['rects']) for a,b in zip(x,y)):
                        errores.append(prefijo + ': cabecera, navegación, área editorial o pie no coincide con el formato')
                page.close()
            browser.close()
    except Exception as e:
        raise SystemExit(f'No se pudo comprobar el formato con Chromium: {e}\nInstala: python -m playwright install chromium (o indica LA_PUERTA_CHROMIUM).')
    finally:
        server.shutdown()
        server.server_close()
    if errores:
        raise SystemExit('Formato incorrecto:\n' + '\n'.join(errores))
    print(f'Formato correcto: {len(rutas)} pliegos, {ANCHO}×{ALTO} px, comprobados a 1440, 768 y 390 px.')
