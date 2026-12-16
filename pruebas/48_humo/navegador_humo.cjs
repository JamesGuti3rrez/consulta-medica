// Recorrido de humo en Chromium: portada, consulta de invitado iniciada y primer turno visible.
// Complementa humo.cjs (que prueba la API y la portada) con las capturas que cita el informe PDF de humo:
// portada_en_chromium.png, consulta_iniciada.png, primer_turno_visible.png, navegador.json y navegador.log.
// Arranca su propio backend aislado (catálogo local, sesiones en memoria, sin Groq ni Supabase).
// El micrófono se sustituye por un reconocimiento de voz falso que «dice» una pregunta, como en las demás pruebas.
// Uso desde la raíz: node pruebas/48_humo/navegador_humo.cjs [carpeta_salida]
const fs = require('node:fs');
const path = require('node:path');
const net = require('node:net');
const { spawn } = require('node:child_process');
const { chromium } = require('playwright');

const ROOT = path.resolve(__dirname, '..', '..');
const stamp = new Date().toISOString().replace(/[-:]/g, '').replace(/\.\d{3}Z$/, 'Z');
const OUT = path.resolve(process.argv[2] || path.join(__dirname, 'resultados', `${stamp}_navegador`));
const CASO = 'CIR-005';
const PREGUNTA = '¿Desde cuándo tiene esos síntomas?';
const pasos = [];
const logLines = [];
let server; let browser; let baseUrl;

const log = line => { const l = `[${new Date().toISOString()}] ${line}`; logLines.push(l); };

async function freePort() {
  const listener = net.createServer();
  await new Promise((resolve, reject) => listener.once('error', reject).listen(0, '127.0.0.1', resolve));
  const { port } = listener.address();
  await new Promise(resolve => listener.close(resolve));
  return port;
}

async function paso(id, accion, fn) {
  const t0 = performance.now();
  try {
    const detalle = await fn();
    pasos.push({ id, accion, resultado: 'PASA', detalle, duracion_ms: Math.round(performance.now() - t0) });
  } catch (error) {
    pasos.push({ id, accion, resultado: 'FALLA', detalle: error.message.split('\n')[0],
      duracion_ms: Math.round(performance.now() - t0) });
  }
  const p = pasos.at(-1);
  console.log(`${p.resultado.padEnd(5)} ${id} · ${accion} · ${p.detalle} · ${p.duracion_ms} ms`);
  return p.resultado === 'PASA';
}

async function startServer() {
  const port = await freePort();
  baseUrl = `http://127.0.0.1:${port}`;
  const python = process.env.PYTHON || path.join(ROOT, 'backend', '.venv',
    process.platform === 'win32' ? 'Scripts/python.exe' : 'bin/python');
  const env = { ...process.env, PORT: String(port), CASE_STORE: 'local', SESSION_STORE: 'memoria',
    RAG_BACKEND: 'local', RAG_EMBEDDED: 'false', RAG_SERVICE_URL: '', GROQ_API_KEYS: '', GROQ_API_KEY: '',
    SUPABASE_URL: '', SUPABASE_PUBLISHABLE_KEY: '', SUPABASE_SECRET_KEY: '', LANGSMITH_TRACING: 'false',
    HISTORIAL_ALUMNOS: 'false', SYNTHETIC_CASE_DATA: 'false', SYNTHETIC_EXAM_DATA: 'false', TTS_PROVIDER: '' };
  server = spawn(python, ['-m', 'uvicorn', 'server.main:app', '--host', '127.0.0.1', '--port', String(port)],
    { cwd: path.join(ROOT, 'backend'), env, stdio: ['ignore', 'pipe', 'pipe'], windowsHide: true });
  server.stdout.setEncoding('utf8').on('data', c => c.split('\n').filter(Boolean).forEach(l => log(`servidor ${l}`)));
  server.stderr.setEncoding('utf8').on('data', c => c.split('\n').filter(Boolean).forEach(l => log(`servidor ${l}`)));
  for (let i = 0; i < 60; i += 1) {
    try { if ((await fetch(`${baseUrl}/api/status`)).ok) return; } catch { /* aún no */ }
    await new Promise(r => setTimeout(r, 500));
  }
  throw new Error('El backend no respondió en 30 s');
}

async function main() {
  fs.mkdirSync(OUT, { recursive: true });
  console.log(`Recorrido de humo en Chromium · ${stamp}`);
  await startServer();
  browser = await chromium.launch({ headless: true, args: ['--mute-audio'] });
  const page = await browser.newPage({ viewport: { width: 1440, height: 1000 } });
  await page.addInitScript(texto => {
    class FakeRecognition {
      start() {
        const result = { resultIndex: 0, results: [Object.assign([{ transcript: texto }], { isFinal: true })] };
        setTimeout(() => this.onstart?.(), 50);
        setTimeout(() => this.onresult?.(result), 500);
        setTimeout(() => this.onend?.(), 800);
      }
      stop() { setTimeout(() => this.onend?.(), 50); }
      abort() { this.stop(); }
    }
    window.SpeechRecognition = FakeRecognition;
    window.webkitSpeechRecognition = FakeRecognition;
  }, PREGUNTA);
  const jsErrors = [];
  page.on('pageerror', e => { jsErrors.push(e.message); log(`pageerror ${e.message}`); });
  page.on('console', m => log(`console.${m.type()} ${m.text()}`));
  page.on('response', r => { if (r.url().includes('/api/')) log(`HTTP ${r.status()} ${r.request().method()} ${new URL(r.url()).pathname}`); });

  await paso('NV-01', 'Chromium · abrir portada', async () => {
    const r = await page.goto(baseUrl, { waitUntil: 'networkidle', timeout: 20000 });
    const title = await page.title();
    await page.screenshot({ path: path.join(OUT, 'portada_en_chromium.png') });
    if (r.status() !== 200 || !title.toLowerCase().includes('consulta')) throw new Error(`HTTP ${r.status()}; título ${title}`);
    return `HTTP ${r.status()}; título: ${title}`;
  });

  let sesionOk = false;
  await paso('NV-02', `Chromium · iniciar consulta ${CASO}`, async () => {
    await page.goto(`${baseUrl}/simulacion.html?caso=${CASO}`, { waitUntil: 'networkidle', timeout: 20000 });
    await page.waitForFunction(() => !document.querySelector('[data-role="start-simulation"]').disabled, null, { timeout: 15000 });
    const sesion = page.waitForResponse(r => r.url().endsWith('/api/ai/sessions') && r.request().method() === 'POST', { timeout: 20000 });
    await page.getByRole('button', { name: /Iniciar simulaci/ }).click();
    const r = await sesion;
    const mic = page.locator('[aria-label="Micrófono"]');
    for (let i = 0; i < 200 && !(await mic.isEnabled().catch(() => false)); i += 1) {
      const skip = page.locator('[data-role="skip-speech"]:visible').first();
      if (await skip.count()) await skip.click().catch(() => null);
      await page.waitForTimeout(300);
    }
    await page.waitForFunction(() => document.querySelector('[data-role="conversation-status"]')?.textContent.trim() === 'Tu turno', null, { timeout: 30000 });
    await page.screenshot({ path: path.join(OUT, 'consulta_iniciada.png') });
    sesionOk = r.status() === 200;
    if (!sesionOk) throw new Error(`POST /api/ai/sessions HTTP ${r.status()}`);
    const ficha = await page.locator('[data-role="record-name"]').innerText().catch(() => '');
    return `POST /api/ai/sessions HTTP ${r.status()}; estado «Tu turno»; ficha: ${ficha}`;
  });

  if (sesionOk) {
    await paso('NV-03', 'Chromium · enviar un turno por el micrófono', async () => {
      const antes = await page.locator('.chat-row').count();
      const reply = page.waitForResponse(r => r.url().includes('/message'), { timeout: 30000 });
      await page.locator('[aria-label="Micrófono"]').click();
      const r = await reply;
      for (let i = 0; i < 100; i += 1) {
        const skip = page.locator('[data-role="skip-speech"]:visible').first();
        if (await skip.count()) await skip.click().catch(() => null);
        const estado = await page.locator('[data-role="conversation-status"]').innerText().catch(() => '');
        if (estado.trim() === 'Tu turno' && (await page.locator('.chat-row').count()) > antes + 1) break;
        await page.waitForTimeout(300);
      }
      const despues = await page.locator('.chat-row').count();
      await page.screenshot({ path: path.join(OUT, 'primer_turno_visible.png') });
      if (r.status() !== 200 || despues <= antes) throw new Error(`HTTP ${r.status()}; filas de chat ${antes}→${despues}`);
      return `POST /message HTTP ${r.status()}; filas de chat ${antes}→${despues}`;
    });
  }
  await paso('NV-04', 'Sin errores de JavaScript', async () => {
    if (jsErrors.length) throw new Error(`${jsErrors.length} errores: ${jsErrors.join(' | ')}`);
    return '0 errores';
  });

  const fallidas = pasos.filter(p => p.resultado !== 'PASA').length;
  const informe = { fecha: new Date().toISOString(), base_url: baseUrl, caso: CASO, pregunta: PREGUNTA,
    perfil: { case_store: 'local', session_store: 'memoria', rag_backend: 'local', llamadas_externas: false },
    navegador: `Chromium ${browser.version()}`, pasos, aprobados: pasos.length - fallidas, fallidos: fallidas,
    errores_javascript: jsErrors };
  fs.writeFileSync(path.join(OUT, 'navegador.json'), `${JSON.stringify(informe, null, 2)}\n`, 'utf8');
  console.log(`Resumen: ${informe.aprobados}/${pasos.length} pasos aprobados; evidencia en ${path.relative(ROOT, OUT)}`);
  if (fallidas) process.exitCode = 1;
}

main().catch(e => { console.error(`FALLA navegador: ${e.message}`); process.exitCode = 1; }).finally(async () => {
  if (browser) await browser.close().catch(() => {});
  if (server && server.exitCode === null) {
    server.kill('SIGTERM');
    await new Promise(r => { const t = setTimeout(() => { server.kill('SIGKILL'); r(); }, 3000); server.once('exit', () => { clearTimeout(t); r(); }); });
  }
  fs.mkdirSync(OUT, { recursive: true });
  fs.writeFileSync(path.join(OUT, 'navegador.log'), `${logLines.join('\n')}\n`, 'utf8');
});
