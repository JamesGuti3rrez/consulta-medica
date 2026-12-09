// Pruebas end to end (E2E) con Playwright: recorridos completos de un usuario por la interfaz del sitio publicado,
// de la portada al cierre, sin llamar a la API directamente. Cada recorrido es una secuencia de pasos; si un paso
// falla, los siguientes del mismo recorrido no se ejecutan («NO EJECUTADO»).
//
// Recorridos:
//   R1  Invitado en escritorio: portada → elegir especialidad → consulta → pregunta → examen → diagnóstico →
//       hoja de evaluación → probar otro caso → cerrar simulador.
//   R2  Invitado en celular (390 × 844): portada → consulta → pregunta → diagnóstico → hoja de evaluación.
//   R3  Alumno: iniciar sesión en la portada → consulta → diagnóstico → hoja de evaluación → cerrar sesión.
//   R4  Doctor y alumno: el doctor crea un grupo, añade al alumno y asigna un caso; el alumno lo resuelve desde
//       «Mis grupos»; el doctor ve la entrega en el panel.
// Las cuentas de alumno y doctor son temporales (Supabase Auth) y se borran al terminar, con sus datos en cascada.
//
// Uso, desde la raíz del repositorio:
//   node pruebas/47_e2e/e2e.cjs [carpeta_resultados]        (BASE_URL para otro servidor; RECORRIDOS=1,3 para algunos)
const fs = require('node:fs');
const path = require('node:path');
const crypto = require('node:crypto');
const { chromium, devices } = require('playwright');

const RAIZ = path.resolve(__dirname, '..', '..');
const BASE_URL = (process.env.BASE_URL || 'https://consulta-medica-three.vercel.app').replace(/\/$/, '');
const SALIDA = path.resolve(process.argv[2] || path.join(__dirname, 'resultados', new Date().toISOString().slice(0, 10).replace(/-/g, '')));
const SOLO = (process.env.RECORRIDOS || '').split(',').filter(Boolean).map(Number);
const RECORRIDOS = {
  1: 'Invitado en escritorio: de la portada al cierre del simulador',
  2: 'Invitado en celular (390 × 844)',
  3: 'Alumno con cuenta: iniciar sesión, consultar, cerrar y salir',
  4: 'Doctor y alumno: grupo, actividad asignada, entrega y resultados',
};

function leerEnv() {
  const env = {};
  const f = path.join(RAIZ, '.env');
  if (fs.existsSync(f)) for (const l of fs.readFileSync(f, 'utf8').split(/\r?\n/)) {
    const m = l.match(/^([A-Z_]+)=(.*)$/);
    if (m) env[m[1]] = m[2].trim().replace(/^['"]|['"]$/g, '');
  }
  return env;
}
const ENV = leerEnv();
const SUPA = ENV.SUPABASE_URL;
const ADMIN = ENV.SUPABASE_SECRET_KEY ? { apikey: ENV.SUPABASE_SECRET_KEY, 'Content-Type': 'application/json',
  ...(ENV.SUPABASE_SECRET_KEY.startsWith('sb_') ? {} : { Authorization: `Bearer ${ENV.SUPABASE_SECRET_KEY}` }) } : null;
const cuentas = [];
const sesiones = [];
const filas = [];
let browser;

async function cuenta(rol, nombre) {
  const email = `e2e-${crypto.randomBytes(6).toString('hex')}@example.com`;
  const password = crypto.randomBytes(18).toString('base64url');
  const r = await fetch(`${SUPA}/auth/v1/admin/users`, { method: 'POST', headers: ADMIN, body: JSON.stringify({
    email, password, email_confirm: true, app_metadata: { rol },
    user_metadata: { nombres: nombre, apellidos: 'E2E', privacidad_version: '1', privacidad_aceptada_en: new Date().toISOString() } }) });
  if (!r.ok) throw new Error(`cuenta temporal: HTTP ${r.status}`);
  const u = await r.json();
  cuentas.push(u.id);
  return { id: u.id, email, password };
}

async function limpiar() {
  const hecho = { cuentas: 0, sesiones: 0, errores: [] };
  if (!ADMIN) return hecho;
  for (const id of new Set(sesiones)) {
    const r = await fetch(`${SUPA}/rest/v1/sma_sesiones?session_id=eq.${id}`, { method: 'DELETE', headers: ADMIN });
    if (r.ok) hecho.sesiones += 1; else hecho.errores.push(`sesión ${id}: ${r.status}`);
  }
  for (const id of cuentas) {
    const r = await fetch(`${SUPA}/auth/v1/admin/users/${id}`, { method: 'DELETE', headers: ADMIN });
    if (r.ok) hecho.cuentas += 1; else hecho.errores.push(`cuenta ${id}: ${r.status}`);
  }
  return hecho;
}

async function pagina(opciones = {}) {
  const ctx = await browser.newContext({ viewport: { width: 1440, height: 1000 }, ...opciones });
  const page = await ctx.newPage();
  page.setDefaultTimeout(30000);
  page.__errores = [];
  page.__503 = 0;
  page.on('pageerror', e => page.__errores.push(e.message));
  page.on('response', async r => {
    if (r.url().includes('/message') && r.status() === 503) page.__503 += 1;
    if (r.request().method() === 'POST' && /\/api\/(ai\/sessions|grupos\/actividades\/[^/]+\/iniciar)$/.test(new URL(r.url()).pathname)) {
      const b = await r.json().catch(() => null);
      const id = b?.session?.session_id || b?.session_id;
      if (id) sesiones.push(id);
    }
  });
  await page.addInitScript(() => {
    window.__preguntas = ['¿Desde cuándo tiene la molestia?', 'Solicito un hemograma completo', '¿Toma algún medicamento?'];
    class FakeRecognition {
      start() {
        const transcript = window.__preguntas.shift() || '¿Algo más que quiera contarme?';
        const result = { resultIndex: 0, results: [Object.assign([{ transcript }], { isFinal: true })] };
        setTimeout(() => this.onstart?.(), 50);
        setTimeout(() => this.onresult?.(result), 400);
        setTimeout(() => this.onend?.(), 700);
      }
      stop() { setTimeout(() => this.onend?.(), 50); }
      abort() { this.stop(); }
    }
    window.SpeechRecognition = FakeRecognition;
    window.webkitSpeechRecognition = FakeRecognition;
  });
  return page;
}

// Ejecuta los pasos de un recorrido en orden; si uno falla, los siguientes quedan «NO EJECUTADO».
async function recorrido(n, pasos, page) {
  console.log(`\n== R${n}: ${RECORRIDOS[n]}`);
  let cortado = false;
  for (const [i, [descripcion, fn]] of pasos.entries()) {
    const fila = { recorrido: n, paso: i + 1, descripcion, resultado: 'NO EJECUTADO', duracion_ms: 0, detalle: '' };
    if (!cortado) {
      const t0 = performance.now();
      const antes503 = page?.__503 || 0;
      try {
        const r = await fn();
        fila.resultado = (r?.ok ?? r) ? 'PASA' : 'FALLA';
        fila.detalle = String(r?.detalle ?? '');
      } catch (e) {
        fila.resultado = 'FALLA';
        fila.detalle = String(e.message || e).split('\n')[0];
      }
      if (fila.resultado === 'FALLA' && (page?.__503 || 0) > antes503) {
        fila.resultado = 'BLOQUEADA';
        fila.detalle = `respuesta 503 por cuota del modelo; ${fila.detalle}`;
      }
      fila.duracion_ms = Math.round(performance.now() - t0);
      cortado = fila.resultado !== 'PASA';
      if (page) await page.screenshot({ path: path.join(SALIDA, `R${n}_paso${String(i + 1).padStart(2, '0')}.png`) }).catch(() => null);
    }
    filas.push(fila);
    console.log(`${fila.resultado.padEnd(12)} R${n}.${i + 1}  ${descripcion}  (${fila.duracion_ms} ms)${fila.detalle ? `  ${fila.detalle.slice(0, 110)}` : ''}`);
  }
}

// Pasos reutilizables de la consulta.
const iniciar = page => async () => {
  await page.waitForFunction(() => !document.querySelector('[data-role="start-simulation"]').disabled, null, { timeout: 60000 });
  // En una consulta libre el botón dice «Iniciar simulación» y pide /api/caso; en una actividad asignada dice
  // «Comenzar actividad» y el caso llega con la sesión.
  const casoResp = page.waitForResponse(r => r.url().includes('/api/caso'), { timeout: 15000 }).catch(() => null);
  await page.locator('[data-role="start-simulation"]').click();
  const caso = (await (await casoResp)?.json().catch(() => null)) || {};
  page.__caso = caso;
  const mic = page.locator('[aria-label="Micrófono"]');
  const limite = Date.now() + 240000;
  while (!(await mic.isVisible())) {
    if (Date.now() > limite) throw new Error('el doctor no terminó la presentación');
    const skip = page.locator('[data-role="skip-speech"]:visible').first();
    if (await skip.count()) await skip.click().catch(() => null);
    await page.waitForTimeout(300);
  }
  return { ok: true, detalle: `${caso.case_id || ''} ${caso.specialty || ''}; paciente ${await page.locator('[data-role="record-name"]').innerText()}` };
};
const preguntar = (page, esperado) => async () => {
  const antes = await page.locator('.chat-row').count();
  const resp = page.waitForResponse(r => r.url().includes('/message'), { timeout: 120000 });
  await page.locator('[aria-label="Micrófono"]').click();
  const r = await resp;
  const cuerpo = await r.json().catch(() => ({}));
  await page.waitForFunction(() => document.querySelector('[data-role="conversation-status"]').textContent === 'Tu turno', null, { timeout: 180000 });
  const despues = await page.locator('.chat-row').count();
  return { ok: r.status() === 200 && despues > antes && (!esperado || esperado.includes(cuerpo.agent)),
    detalle: `HTTP ${r.status()}, agente ${cuerpo.agent}, ${despues - antes} mensajes nuevos` };
};
const diagnosticar = (page, texto = 'Diagnóstico de la prueba end to end') => async () => {
  await page.click('[data-role="diagnosis-button"]');
  await page.fill('[data-role="diagnosis-input"]', texto);
  await page.click('[data-role="save-diagnosis"]');
  await page.locator('[data-role="confirm-diagnosis"]').waitFor({ state: 'visible' });
  const resp = page.waitForResponse(r => r.url().includes('/finish'), { timeout: 120000 });
  await page.click('[data-role="confirm-diagnosis"]');
  const r = await resp;
  page.__cierre = await r.json().catch(() => ({}));
  await page.locator('[data-role="evaluation-panel"]').waitFor({ state: 'visible', timeout: 60000 });
  return { ok: r.status() === 200, detalle: `HTTP ${r.status()}, registro ${JSON.stringify(page.__cierre.registro)}` };
};
const hoja = page => async () => {
  const propuesto = await page.locator('[data-role="evaluation-student-diagnosis"]').innerText();
  const puntaje = page.__cierre?.evaluation?.score;
  return { ok: propuesto.length > 3 && typeof puntaje === 'number', detalle: `puntaje del proceso ${puntaje}; diagnóstico «${propuesto.slice(0, 50)}»` };
};
const desdePortada = (page, especialidad) => async () => {
  await page.goto(`${BASE_URL}/index.html`, { waitUntil: 'networkidle' });
  await page.locator('[data-role="open-case-picker"]').first().click();
  const f = page.locator('[data-role="case-picker"]');
  await f.locator('[name="nombres"]').fill('Estudiante');
  await f.locator('[name="apellidos"]').fill('De Prueba');
  await f.locator(`input[name="especialidad"][value="${especialidad}"]`).check({ force: true });
  await Promise.all([page.waitForURL(/simulacion\.html\?especialidad=/), f.locator('button[type="submit"]').click()]);
  return { ok: true, detalle: new URL(page.url()).search };
};
const iniciarSesion = (page, c) => async () => {
  await page.goto(`${BASE_URL}/index.html`, { waitUntil: 'networkidle' });
  await page.locator('[data-role="login"]').first().click();
  const f = page.locator('[data-role="login-form"]');
  await f.locator('[name="correo"]').fill(c.email);
  await f.locator('[name="clave"]').fill(c.password);
  await f.locator('button[type="submit"]').click();
  // Un alumno se queda en la portada con su nombre en el menú; a un doctor la portada lo lleva al Panel Doctor.
  await Promise.race([
    page.locator('[data-role="auth-user"]').waitFor({ state: 'visible', timeout: 30000 }),
    page.waitForURL(/docente\.html/, { timeout: 30000 }),
  ]);
  await page.waitForLoadState('networkidle').catch(() => null);
  const donde = new URL(page.url()).pathname;
  return { ok: true, detalle: donde.includes('docente') ? 'sesión iniciada; redirigido al Panel Doctor'
    : `sesión iniciada: ${await page.locator('[data-role="user-name"]').innerText().catch(() => '')}` };
};

async function r1() {
  const page = await pagina();
  let paciente1;
  await recorrido(1, [
    ['Elegir especialidad en la portada (Cirugía general)', desdePortada(page, 'cirugia_general')],
    ['Iniciar la simulación: el doctor presenta el caso', async () => { const r = await iniciar(page)(); paciente1 = await page.locator('[data-role="record-name"]').innerText(); return r; }],
    ['Preguntar al paciente por voz', preguntar(page, ['paciente', 'medico_asistente'])],
    ['Pedir un examen de laboratorio', preguntar(page, ['laboratorio', 'medico_asistente'])],
    ['Registrar el diagnóstico final con confirmación', diagnosticar(page)],
    ['Ver la hoja de evaluación con el puntaje del proceso', hoja(page)],
    ['«Probar otro caso»: otro paciente de la misma especialidad', async () => {
      const resp = page.waitForResponse(r => r.url().includes('/api/caso'), { timeout: 60000 });
      await page.click('[data-role="another-case"]');
      const c = await (await resp).json();
      const mic = page.locator('[aria-label="Micrófono"]');
      const limite = Date.now() + 240000;
      while (!(await mic.isVisible())) {
        if (Date.now() > limite) throw new Error('no apareció el micrófono');
        const skip = page.locator('[data-role="skip-speech"]:visible').first();
        if (await skip.count()) await skip.click().catch(() => null);
        await page.waitForTimeout(300);
      }
      const paciente2 = await page.locator('[data-role="record-name"]').innerText();
      return { ok: c.specialty === 'cirugia_general' && paciente2 !== paciente1, detalle: `${paciente1} → ${paciente2}` };
    }],
    ['«Cerrar simulador» vuelve a la portada', async () => {
      await page.click('[data-role="diagnosis-button"]');
      await page.fill('[data-role="diagnosis-input"]', 'Segundo diagnóstico de la prueba');
      await page.click('[data-role="save-diagnosis"]');
      await page.click('[data-role="confirm-diagnosis"]');
      await page.locator('[data-role="evaluation-panel"]').waitFor({ state: 'visible', timeout: 120000 });
      await Promise.all([page.waitForURL(u => !u.pathname.includes('simulacion')), page.click('[data-role="close-simulator"]')]);
      return { ok: true, detalle: new URL(page.url()).pathname };
    }],
    ['Sin errores de JavaScript en todo el recorrido', async () => ({ ok: page.__errores.length === 0, detalle: page.__errores.join(' | ') })],
  ], page);
  await page.context().close();
}

async function r2() {
  const page = await pagina({ ...devices['iPhone 13'], viewport: { width: 390, height: 844 } });
  await recorrido(2, [
    ['Elegir especialidad en la portada (Pediatría)', desdePortada(page, 'pediatria')],
    ['Iniciar la simulación en el celular', iniciar(page)],
    ['Preguntar al paciente', preguntar(page)],
    ['Registrar el diagnóstico final', diagnosticar(page)],
    ['Ver la hoja de evaluación', hoja(page)],
    ['La página no se desborda a lo ancho', async () => {
      const ancho = await page.evaluate(() => document.documentElement.scrollWidth);
      return { ok: ancho <= 392, detalle: `ancho del documento ${ancho} px` };
    }],
  ], page);
  await page.context().close();
}

async function r3() {
  const alumno = await cuenta('alumno', 'Alumno');
  const page = await pagina();
  await recorrido(3, [
    ['Iniciar sesión desde la portada', iniciarSesion(page, alumno)],
    ['Abrir una consulta de Medicina interna con la sesión iniciada', async () => {
      await page.goto(`${BASE_URL}/simulacion.html?especialidad=medicina_interna`, { waitUntil: 'networkidle' });
      return iniciar(page)();
    }],
    ['Preguntar al paciente', preguntar(page)],
    ['Registrar el diagnóstico final', diagnosticar(page, 'Diagnóstico del alumno E2E')],
    ['Ver la hoja de evaluación', hoja(page)],
    ['Cerrar sesión desde el menú del perfil', async () => {
      await page.goto(`${BASE_URL}/index.html`, { waitUntil: 'networkidle' });
      await page.locator('[data-role="profile-toggle"]').click();
      await page.locator('[data-role="logout"]').click();
      await page.locator('[data-role="auth-guest"]').waitFor({ state: 'visible' });
      return { ok: true, detalle: 'la portada vuelve al modo invitado' };
    }],
  ], page);
  await page.context().close();
}

async function r4() {
  const doctor = await cuenta('profesor', 'Doctor');
  const alumno = await cuenta('alumno', 'Alumno');
  const pd = await pagina({ viewport: { width: 1550, height: 1100 } });
  const pa = await pagina();
  const nombre = `Grupo E2E ${crypto.randomBytes(3).toString('hex')}`;
  let aid = null;
  await recorrido(4, [
    ['El doctor inicia sesión', iniciarSesion(pd, doctor)],
    ['El doctor crea un grupo en el Panel Doctor', async () => {
      // Tras iniciar sesión, la portada puede redirigir sola al doctor; se espera y se reintenta si se aborta.
      await pd.waitForLoadState('networkidle').catch(() => null);
      for (let i = 0; i < 3; i += 1) {
        try { await pd.goto(`${BASE_URL}/docente.html?seccion=grupos`, { waitUntil: 'networkidle' }); break; } catch (e) {
          if (i === 2 || !String(e.message).includes('ERR_ABORTED')) throw e;
          await pd.waitForTimeout(1500);
        }
      }
      await pd.locator('#create-group-form').waitFor({ state: 'visible' });
      await pd.locator('#group-name').fill(nombre);
      await pd.locator('#group-description').fill('Prueba end to end; se elimina al terminar.');
      await pd.getByRole('button', { name: 'Crear grupo', exact: true }).click();
      await pd.locator('#member-email').waitFor();
      return { ok: true, detalle: nombre };
    }],
    ['El doctor añade al alumno registrado', async () => {
      await pd.locator('#member-email').fill(alumno.email);
      await pd.getByRole('button', { name: 'Añadir alumno', exact: true }).click();
      await pd.locator('.group-member').filter({ hasText: alumno.email }).waitFor();
      return { ok: true };
    }],
    ['El doctor asigna el caso MED-008 al grupo', async () => {
      await pd.locator('#assign-case').selectOption('MED-008');
      await pd.locator('#assignment-title').fill('Actividad E2E');
      const resp = pd.waitForResponse(r => r.url().endsWith('/actividades') && r.request().method() === 'POST');
      await pd.getByRole('button', { name: 'Asignar caso al grupo', exact: true }).click();
      const r = await resp;
      aid = (await r.json()).actividades?.[0]?.id;
      return { ok: r.status() === 201 && Boolean(aid), detalle: `HTTP ${r.status()}` };
    }],
    ['El alumno inicia sesión y ve la actividad en «Mis grupos»', async () => {
      await iniciarSesion(pa, alumno)();
      await pa.goto(`${BASE_URL}/grupos.html`, { waitUntil: 'networkidle' });
      await pa.getByRole('link', { name: 'Resolver caso', exact: true }).first().waitFor();
      return { ok: (await pa.locator('#student-groups-list').innerText()).includes(nombre), detalle: nombre };
    }],
    ['El alumno resuelve el caso asignado', async () => {
      await Promise.all([pa.waitForURL(/simulacion\.html\?actividad=/), pa.getByRole('link', { name: 'Resolver caso', exact: true }).first().click()]);
      await iniciar(pa)();
      await preguntar(pa)();
      return diagnosticar(pa, 'Basalioma')();
    }],
    ['El doctor ve la entrega en los resultados del grupo', async () => {
      await pd.locator('#refresh-groups').click();
      await pd.locator('#group-results').waitFor();
      await pd.waitForTimeout(1500);
      const t = await pd.locator('#group-results').innerText();
      return { ok: /Finalizad|Pendiente de revisi/i.test(t), detalle: t.replace(/\s+/g, ' ').slice(0, 120) };
    }],
  ], pa);
  await pd.screenshot({ path: path.join(SALIDA, 'R4_panel_doctor_final.png') }).catch(() => null);
  await pd.context().close();
  await pa.context().close();
}

(async () => {
  fs.mkdirSync(SALIDA, { recursive: true });
  const inicio = new Date().toISOString();
  console.log(`E2E contra ${BASE_URL}`);
  browser = await chromium.launch({ args: ['--mute-audio', '--autoplay-policy=no-user-gesture-required'] });
  let limpieza;
  try {
    for (const [n, fn] of [[1, r1], [2, r2], [3, r3], [4, r4]]) {
      if (SOLO.length && !SOLO.includes(n)) continue;
      try { await fn(); } catch (e) {
        filas.push({ recorrido: n, paso: 0, descripcion: 'Preparar el recorrido', resultado: 'FALLA', duracion_ms: 0, detalle: e.message });
      }
    }
  } finally {
    await browser.close().catch(() => null);
    limpieza = await limpiar();
  }
  const salida = { base_url: BASE_URL, navegador: 'Chromium (Playwright 1.63.0)', inicio, fin: new Date().toISOString(),
    recorridos: RECORRIDOS, limpieza, filas };
  // Con RECORRIDOS se repiten solo esos recorridos y se fusionan con la corrida existente de la misma carpeta.
  const previo = path.join(SALIDA, 'resultados.json');
  if (SOLO.length && fs.existsSync(previo)) {
    const anterior = JSON.parse(fs.readFileSync(previo, 'utf8'));
    salida.filas = [...anterior.filas.filter(f => !SOLO.includes(f.recorrido)), ...filas].sort((a, b) => a.recorrido - b.recorrido || a.paso - b.paso);
    salida.inicio = anterior.inicio;
    salida.repeticiones = [...(anterior.repeticiones || []), { recorridos: SOLO, inicio, fin: salida.fin }];
    salida.limpieza = { cuentas: anterior.limpieza.cuentas + limpieza.cuentas, sesiones: anterior.limpieza.sesiones + limpieza.sesiones,
      errores: [...anterior.limpieza.errores, ...limpieza.errores] };
  }
  fs.writeFileSync(previo, JSON.stringify(salida, null, 2));
  const cuenta_ = r => filas.filter(f => f.resultado === r).length;
  console.log(`\nPasos: ${cuenta_('PASA')} pasan, ${cuenta_('FALLA')} fallan, ${cuenta_('BLOQUEADA')} bloqueados, ` +
    `${cuenta_('NO EJECUTADO')} no ejecutados de ${filas.length}. Limpieza: ${limpieza.cuentas} cuentas, ${limpieza.sesiones} sesiones.`);
})();
