// Reporter de node:test en texto plano (sin símbolos Unicode), para consolas cuya fuente no tiene ✔ ni ℹ.
// Uso: node --test --test-reporter=./pruebas/_herramientas/reporter_consola.mjs <archivos>
export default async function* reporter(source) {
  let pass = 0, fail = 0, skip = 0;
  const t0 = Date.now();
  for await (const ev of source) {
    if (ev.type === 'test:pass' && ev.data.details?.type !== 'suite') {
      const ms = ev.data.details.duration_ms.toFixed(2);
      if (ev.data.skip || ev.data.todo) { skip += 1; yield `omitida  ${ev.data.name}\n`; }
      else { pass += 1; yield `ok       ${ev.data.name} (${ms} ms)\n`; }
    } else if (ev.type === 'test:fail' && ev.data.details?.type !== 'suite') {
      fail += 1;
      yield `FALLA    ${ev.data.name}\n         ${String(ev.data.details.error?.cause ?? ev.data.details.error).split('\n')[0]}\n`;
    }
  }
  yield `\npruebas ${pass + fail + skip} | aprobadas ${pass} | fallidas ${fail} | omitidas ${skip} | ${Date.now() - t0} ms\n`;
}
