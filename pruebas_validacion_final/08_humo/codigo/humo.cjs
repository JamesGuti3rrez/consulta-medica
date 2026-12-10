// Prueba de humo local y autocontenida. Arranca backend con stores locales, sin Groq ni Supabase.
// Uso desde la raíz: npm run test:smoke
const fs = require('node:fs');
const path = require('node:path');
const net = require('node:net');
const { spawn } = require('node:child_process');
const { chromium } = require('playwright');

const ROOT = path.resolve(__dirname, '..', '..');
const RUNS = path.join(__dirname, 'resultados');
const stamp = new Date().toISOString().replace(/[-:]/g, '').replace(/\.\d{3}Z$/, 'Z');
const OUT = path.join(RUNS, stamp);
const checks = [];
const jsErrors = [];
let server;
let browser;
let logStream;
let baseUrl;

async function freePort() {
  const listener = net.createServer();
  await new Promise((resolve, reject) => listener.once('error', reject).listen(0, '127.0.0.1', resolve));
  const { port } = listener.address();
  await new Promise(resolve => listener.close(resolve));
  return port;
}

function record(id, ok, detail, started, extra = {}) {
  const result = { id, resultado: ok ? 'PASA' : 'FALLA', detalle: detail,
    duracion_ms: Math.round((performance.now() - started) * 100) / 100, ...extra };
  checks.push(result);
  console.log(`${result.resultado.padEnd(5)} ${id} · ${detail} · ${result.duracion_ms} ms`);
  return ok;
}

async function request(id, route, validate, method = 'GET', body, headers = {}) {
  const started = performance.now();
  try {
    const response = await fetch(`${baseUrl}${route}`, {
      method, headers: { ...(body ? { 'content-type': 'application/json' } : {}), ...headers },
      ...(body ? { body: JSON.stringify(body) } : {}), signal: AbortSignal.timeout(12000),
    });
    const text = await response.text();
    let data;
    try { data = JSON.parse(text); } catch { data = text; }
    const ok = validate(response, data);
    record(id, ok, `HTTP ${response.status}${ok ? '' : `; esperado ${route}`}`, started,
      { http: response.status, ruta: route });
    return { ok, data, response };
  } catch (error) {
    record(id, false, `${route}: ${error.message}`, started, { ruta: route });
    return { ok: false, data: null };
  }
}

async function startServer() {
  const port = await freePort();
  baseUrl = `http://127.0.0.1:${port}`;
  const python = process.env.PYTHON || path.join(ROOT, 'backend', '.venv',
    process.platform === 'win32' ? 'Scripts/python.exe' : 'bin/python');
  if (!fs.existsSync(python)) throw new Error('Falta backend/.venv; ejecuta npm run setup -- --extras dev primero.');
  const env = {
    ...process.env,
    PORT: String(port),
    CASE_STORE: 'local', SESSION_STORE: 'memoria', RAG_BACKEND: 'local',
    RAG_EMBEDDED: 'false', RAG_SERVICE_URL: '',
    GROQ_API_KEYS: '', GROQ_API_KEY: '',
    SUPABASE_URL: '', SUPABASE_PUBLISHABLE_KEY: '', SUPABASE_SECRET_KEY: '',
    LANGSMITH_TRACING: 'false', LANGSMITH_TRACING_V2: 'false',
    LANGCHAIN_TRACING: 'false', LANGCHAIN_TRACING_V2: 'false', HISTORIAL_ALUMNOS: 'false',
    SYNTHETIC_CASE_DATA: 'false', SYNTHETIC_EXAM_DATA: 'false',
  };
  server = spawn(python, ['-m', 'uvicorn', 'server.main:app', '--host', '127.0.0.1', '--port', String(port)], {
    cwd: path.join(ROOT, 'backend'), env, stdio: ['ignore', 'pipe', 'pipe'], windowsHide: true,
  });
  server.stdout.setEncoding('utf8').on('data', chunk => logStream.write(chunk));
  server.stderr.setEncoding('utf8').on('data', chunk => logStream.write(chunk));

  const started = performance.now();
  let lastError = 'servidor todavía no está listo';
  for (let attempt = 0; attempt < 60; attempt += 1) {
    if (server.exitCode !== null) throw new Error(`El backend terminó con código ${server.exitCode}; revisa server.log`);
    try {
      const response = await fetch(`${baseUrl}/api/status`, { signal: AbortSignal.timeout(1000) });
      if (response.ok) {
        record('HM-00', true, `Backend local disponible en ${baseUrl}`, started,
          { http: response.status, ruta: '/api/status' });
        return;
      }
      lastError = `HTTP ${response.status}`;
    } catch (error) { lastError = error.message; }
    await new Promise(resolve => setTimeout(resolve, 500));
  }
  record('HM-00', false, `No inició backend: ${lastError}`, started);
  throw new Error('Tiempo de espera agotado al iniciar backend.');
}

async function main() {
  fs.mkdirSync(OUT, { recursive: true });
  logStream = fs.createWriteStream(path.join(OUT, 'server.log'), { encoding: 'utf8' });
  console.log(`Paciente Virtual Adaptativo · Prueba de humo · ${stamp}`);
  console.log('Perfil aislado: catálogo local, sesiones en memoria, sin llamadas a Groq/Supabase.');

  await startServer();
  const home = await request('HM-01', '/', (r, text) => r.status === 200
    && typeof text === 'string' && text.includes('<title>'));
  const status = await request('HM-02', '/api/status', (r, d) => r.status === 200
    && d.caseConfigured === true && Number(d.availableCases) > 0);
  await request('HM-03', '/api/ai/status', (r, d) => r.status === 200
    && d.session_store === 'memoria' && d.retrieval_mode === 'deterministic-case-fallback');
  await request('HM-04', '/api/voz/estado', (r, d) => r.status === 200 && typeof d.activa === 'boolean');
  const schema = await request('HM-05', '/api/openapi.json', (r, d) => r.status === 200
    && Boolean(d.paths?.['/api/status']) && Boolean(d.paths?.['/api/ai/sessions']));
  const caseResult = await request('HM-06', '/api/caso?caso=CIR-005', (r, d) => r.status === 200
    && d.case_id === 'CIR-005' && !Object.hasOwn(d, 'protected'));

  let session = null;
  if (status.ok && caseResult.ok) {
    const start = await request('HM-07', '/api/ai/sessions', (r, d) => r.status === 200
      && Boolean(d.session_id) && d.case_id === 'CIR-005'
      && typeof d.session_token === 'string' && d.session_token.length === 43,
    'POST', { case_id: 'CIR-005' });
    if (start.ok) session = start.data;
  }
  if (session) {
    await request('HM-08', `/api/ai/sessions/${encodeURIComponent(session.session_id)}`,
      (r, d) => r.status === 200 && d.session_id === session.session_id && d.phase === 'presentacion',
      'GET', undefined, { 'X-Session-Token': session.session_token });
    await request('HM-09', `/api/ai/sessions/${encodeURIComponent(session.session_id)}/message`,
      (r, d) => r.status === 200 && typeof d.response === 'string' && d.response.trim().length > 0
        && typeof d.agent === 'string',
      'POST', { message: '¿Desde cuándo tiene esos síntomas?' },
      { 'X-Session-Token': session.session_token });
  }

  if (home.ok && schema.ok) {
    const started = performance.now();
    try {
      browser = await chromium.launch({ headless: true });
      const page = await browser.newPage({ viewport: { width: 1360, height: 900 } });
      page.on('pageerror', error => jsErrors.push(error.message));
      await page.goto(baseUrl, { waitUntil: 'domcontentloaded', timeout: 15000 });
      await page.locator('body').waitFor({ state: 'visible', timeout: 5000 });
      const title = await page.title();
      await page.screenshot({ path: path.join(OUT, 'portada.png'), fullPage: true });
      const ok = title.toLowerCase().includes('consulta') && jsErrors.length === 0;
      record('HM-10', ok, `Portada visible; título: ${title}; errores JS: ${jsErrors.length}`,
        started, { titulo: title });
    } catch (error) {
      record('HM-10', false, `Navegador Chromium: ${error.message}`, started);
    }
  }

  const failed = checks.filter(c => c.resultado !== 'PASA').length;
  const report = {
    fecha: new Date().toISOString(), base_url: baseUrl,
    perfil: { case_store: 'local', session_store: 'memoria', rag_backend: 'local', llamadas_externas: false },
    pruebas: checks, aprobadas: checks.length - failed, fallidas: failed,
    errores_javascript: jsErrors, codigo_salida: failed ? 1 : 0,
  };
  fs.writeFileSync(path.join(OUT, 'resultado_humo.json'), `${JSON.stringify(report, null, 2)}\n`, 'utf8');
  fs.writeFileSync(path.join(OUT, 'resumen.txt'), [
    `Prueba de humo · ${stamp}`, `Resultado: ${report.aprobadas}/${checks.length} aprobadas`,
    `Backend: ${baseUrl}`, `Perfil: local/memoria; servicios externos desactivados`,
    `Evidencia: ${path.relative(ROOT, OUT)}`,
  ].join('\n') + '\n', 'utf8');
  console.log(`Resumen: ${report.aprobadas}/${checks.length} aprobadas; evidencia en ${path.relative(ROOT, OUT)}`);
  if (failed) process.exitCode = 1;
}

main().catch(error => {
  console.error(`FALLA humo: ${error.message}`);
  process.exitCode = 1;
}).finally(async () => {
  if (browser) await browser.close().catch(() => {});
  if (server && server.exitCode === null) {
    server.kill('SIGTERM');
    await new Promise(resolve => {
      const timeout = setTimeout(() => { server.kill('SIGKILL'); resolve(); }, 3000);
      server.once('exit', () => { clearTimeout(timeout); resolve(); });
    });
  }
  if (logStream) await new Promise(resolve => logStream.end(resolve));
});
