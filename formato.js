/* Ajusta la escala, nunca las proporciones ni la composición del pliego. */
(() => {
  const hoja = document.querySelector('.pliego');
  const boton = document.getElementById('modo-lectura');
  if (!hoja || !boton) return;
  const cuerpo = document.body;
  // Si la hoja de estilos aún no está disponible, el ancho del pliego es el de la regla (1200 px).
  const anchoPliego = () => {
    const v = parseFloat(getComputedStyle(document.documentElement).getPropertyValue('--ancho-pliego'));
    return Number.isFinite(v) && v > 0 ? v : 1200;
  };
  const ajustar = () => {
    const escala = (document.documentElement.clientWidth - 16) / anchoPliego();
    cuerpo.style.setProperty('--escala-pliego', String(Number.isFinite(escala) ? Math.min(1, Math.max(0.1, escala)) : 1));
  };
  const modo = (lectura, guardar = false) => {
    cuerpo.classList.toggle('modo-lectura', lectura);
    boton.setAttribute('aria-pressed', String(lectura));
    boton.textContent = lectura ? 'Ver pliego original' : 'Modo de lectura';
    if (guardar) try { sessionStorage.setItem('la-puerta-lectura', lectura ? '1' : '0'); } catch (_) {}
    ajustar();
  };
  // Sin preferencia guardada, el teléfono abre en modo de lectura; el botón devuelve el pliego original.
  let guardada = null;
  try { guardada = sessionStorage.getItem('la-puerta-lectura'); } catch (_) {}
  const lectura = guardada === null ? matchMedia('(max-width: 700px)').matches : guardada === '1';
  modo(lectura);
  boton.hidden = false;
  boton.addEventListener('click', () => modo(!cuerpo.classList.contains('modo-lectura'), true));
  addEventListener('resize', ajustar, {passive:true});
  let lecturaAntesDeImprimir = false;
  addEventListener('beforeprint', () => {
    lecturaAntesDeImprimir = cuerpo.classList.contains('modo-lectura');
    modo(false);
  });
  addEventListener('afterprint', () => modo(lecturaAntesDeImprimir));

})();
