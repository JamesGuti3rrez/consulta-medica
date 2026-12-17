// Ejecuta el wrapper de Gradle del cliente Android desde la raíz del repositorio:
//   node movil/gradle.mjs assembleDebug
import { spawnSync } from 'node:child_process';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const carpeta = dirname(fileURLToPath(import.meta.url));
const gradlew = join(carpeta, process.platform === 'win32' ? 'gradlew.bat' : 'gradlew');
const r = spawnSync(process.platform === 'win32' ? `"${gradlew}"` : gradlew, process.argv.slice(2),
  { cwd: carpeta, stdio: 'inherit', shell: process.platform === 'win32' });
process.exit(r.status ?? 1);
