# La Puerta

**La crónica del Atlas.** Con cada luna nueva y cada luna llena (el domingo más cercano), noticias culturales y científicas reales, con la puerta abierta al [Atlas Comparado de las Culturas](https://lapuertadelatlas.com).

- Dirección: https://cronica.lapuertadelatlas.com
- Dirige: Ernesto Cisneros Cino
- Versión del número cero: 0.10 (borrador, 6 páginas)

## Cómo funciona

- El contenido de cada número está en `contenido/N.json`.
- Una sola vez: `python -m pip install -r requirements.txt` y `python -m playwright install chromium`.
- `python3 scripts/generar.py` construye las páginas en una carpeta temporal y exige la validación del formato antes de sustituirlas (no se editan a mano).
- `python3 scripts/comprobar.py` revisa estilo, fuentes, enlaces, versión y el formato real renderizado.
- Todas las páginas tienen un único pliego de **1200 × 2400 px**. Se escala sin cambiar la composición. El modo de lectura es una alternativa adaptable.
- `feed.xml` es el canal Atom para recibir cada número sin cuentas ni cookies.
- Las fuentes tipográficas locales (Google Fonts) se distribuyen con sus licencias OFL en `fuentes/`.
- GitHub Actions exige regeneración y comprobación de dimensiones, sin cambios pendientes en los archivos generados.

Las reglas del periódico están en [AGENTS.md](AGENTS.md).

## Las tres señales

- **Puerta:** entrar en un capítulo del Atlas.
- **Puente:** cruzar a otra página de La Puerta.
- **Ventana:** asomarse a la fuente original.
