/* Ajusta la escala, nunca las proporciones ni la composición del pliego. */
(() => {
  const hoja = document.querySelector('.pliego');
  const boton = document.getElementById('modo-lectura');
  if (!hoja || !boton) return;
  const cuerpo = document.body;
  const ancho = parseFloat(getComputedStyle(document.documentElement).getPropertyValue('--ancho-pliego'));
  const ajustar = () => {
    cuerpo.style.setProperty('--escala-pliego', Math.min(1, Math.max(0.1, (document.documentElement.clientWidth - 16) / ancho)));
  };
  const modo = (lectura, guardar = false) => {
    cuerpo.classList.toggle('modo-lectura', lectura);
    boton.setAttribute('aria-pressed', String(lectura));
    boton.textContent = lectura ? 'Ver pliego original' : 'Modo de lectura';
    if (guardar) try { sessionStorage.setItem('la-puerta-lectura', lectura ? '1' : '0'); } catch (_) {}
    ajustar();
  };
  let lectura = false;
  try { lectura = sessionStorage.getItem('la-puerta-lectura') === '1'; } catch (_) {}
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
