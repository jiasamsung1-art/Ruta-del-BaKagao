// Acceso privado con doble factor (contraseña + código por correo) para los paneles de administración.
// Solo panel.html pide la contraseña; las demás páginas privadas reutilizan la sesión o vuelven al panel.
// Uso: bkLogin(API, elementoContenedor, async token => { ...cargar el panel...; si el token no vale, lanzar 401 })
function bkLogin(API, box, onToken) {
  const KEY = 'bk_tok';
  const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const post = async (path, data) => {
    const r = await fetch(API + path, { method: 'POST', body: new URLSearchParams(data) });
    let j = {}; try { j = await r.json(); } catch (e) {}
    return { status: r.status, j };
  };
  const paso1 = (aviso = '') => {
    box.innerHTML = `<h2>Acceso privado</h2>
      <p class="note">Paso 1 de 2: contraseña de administrador.</p>
      <form id="bk1"><input id="bkpw" type="password" placeholder="Contraseña" autocomplete="current-password" required>
      <button class="btn" type="submit">Continuar</button></form><div id="err">${esc(aviso)}</div>`;
    box.querySelector('#bk1').onsubmit = async e => {
      e.preventDefault();
      const err = box.querySelector('#err'); err.textContent = 'Comprobando…';
      try {
        const { status, j } = await post('bakagao-login', { pw: box.querySelector('#bkpw').value });
        if (j.ok) return paso2(j.correo || 'tu correo');
        err.textContent = status === 429 ? 'Demasiados intentos fallidos. Espera 15 minutos.' : 'Contraseña incorrecta.';
      } catch (x) { err.textContent = 'No se pudo conectar. Inténtalo de nuevo.'; }
    };
  };
  const paso2 = correo => {
    box.innerHTML = `<h2>Acceso privado</h2>
      <p class="note">Paso 2 de 2: te hemos enviado un código de 6 cifras a ${esc(correo)}. Caduca en 10 minutos.</p>
      <form id="bk2"><input id="bkcode" inputmode="numeric" pattern="[0-9]{6}" maxlength="6" placeholder="Código de 6 cifras" autocomplete="one-time-code" required>
      <button class="btn" type="submit">Entrar</button></form><div id="err"></div>`;
    box.querySelector('#bkcode').focus();
    box.querySelector('#bk2').onsubmit = async e => {
      e.preventDefault();
      const err = box.querySelector('#err'); err.textContent = 'Comprobando…';
      try {
        const { j } = await post('bakagao-verificar', { codigo: box.querySelector('#bkcode').value.trim() });
        if (!j.ok) return paso1('Código incorrecto o caducado. Vuelve a empezar.');
        try { sessionStorage.setItem(KEY, JSON.stringify({ t: j.token, c: j.caduca })); } catch (x) {}
        await entrar(j.token);
      } catch (x) { err.textContent = 'No se pudo conectar. Inténtalo de nuevo.'; }
    };
  };
  const esPanel = /panel\.html$/.test(location.pathname) || box.dataset.panel === '1';
  const alPanel = () => location.replace('panel.html');
  const entrar = async t => {
    try { await onToken(t); box.style.display = 'none'; }
    catch (x) {
      try { sessionStorage.removeItem(KEY); } catch (y) {}
      if (!esPanel) return alPanel();
      box.style.display = '';
      paso1(x === 401 ? 'La sesión ha caducado. Vuelve a entrar.' : 'No se pudo cargar el panel. Inténtalo de nuevo.');
    }
  };
  let s = null; try { s = JSON.parse(sessionStorage.getItem(KEY)); } catch (e) {}
  if (s && s.t && s.c > Date.now()) entrar(s.t); else if (esPanel) paso1(); else { alPanel(); }
  return () => { try { sessionStorage.removeItem(KEY); } catch (e) {} esPanel ? location.reload() : alPanel(); };
}
