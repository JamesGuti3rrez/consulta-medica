# Pendientes del cierre del proyecto

> Estado al **17/12/2026, ~12:15**. Este archivo es la lista de trabajo para terminar el proyecto desde otro
> equipo. Cada punto dice qué falta, por qué y cómo hacerlo. Al cerrar un punto, márcalo `[x]` y súbelo.

## 0. Antes de salir del equipo de trabajo (DESKTOP-B6HPVOD)

- [ ] **Copiar a un USB o a Drive la carpeta `Entregables\Notion\Para_subir\`** del Escritorio
      (`C:\Users\Sistemas\Desktop\consulta-medica-main\Entregables\Notion\Para_subir\`). Los documentos de cierre
      (informe técnico, Capstone, actas, control de cambios, ZIP de código y dataset, APK) **no están en el
      repositorio** por decisión del equipo, así que en la laptop no aparecen con `git clone`.
- [ ] Copiar también `Entregables\Documentos_Cierre\_generadores\` (los scripts que generan esos documentos) si se
      van a regenerar en la laptop.
- [ ] Copiar el `.env` del proyecto **por un medio privado** (no por el repo ni por chat): hacen falta
      `GROQ_API_KEYS`, `GROQ_MODEL`, `GROQ_BASE_URL`, `AI_LLM_TEMPERATURE`, `LANGSMITH_API_KEY`, `SUPABASE_URL`,
      `SUPABASE_PUBLISHABLE_KEY` y `SUPABASE_SECRET_KEY`.
- [ ] Al final de todo, borrar el clon de trabajo `C:\r\` de ese equipo (tiene un respaldo local de corridas
      descartadas en `C:\r\respaldo_sin_modelo_20261216` y herramientas en `C:\r\herr_pruebas`).

## 1. Entrega en Notion (cierra el 17/12/2026 a las 13:00)

Archivos en `Entregables\Notion\Para_subir\` (equipo de trabajo), una subcarpeta por sección de Notion:

| Carpeta | Qué subir | Estado |
|:--|:--|:--|
| `1_Informe_Tecnico` | `Informe_Tecnico_Final_20261217.docx` y su PDF (66 páginas) | Listo: corrida oficial, Locust, humo, Excel y E2E con modelo real, Android reconstruido, comparación parcial |
| `2_Codigo_fuente_y_Dataset` | ZIP del código y del dataset | Listo (el código vigente está en GitHub `main`) |
| `3_Project_Charter_Grooming` | Control de cambios del Charter | Listo |
| `4_Pruebas_E2E` | Informe E2E y video `E2E_completo_20261217.mp4` | Video listo; el PDF del informe 09 es del 27/11 (ver punto 5) |
| `5_Pruebas_Funcional` | `03_Plan_de_Pruebas_ejecutado_20261217.xlsx` | Listo (corrida con el modelo real) |
| `6_Actas_Manuales`, `7_Actas_Proyecto` | Actas | Listas; faltan firmas |
| `8_Capstone` | `Informe_Capstone_Final_20261217.docx` y su PDF (70 páginas) | Listo, con los mismos resultados y el Anexo D con el registro de defectos |
| `9_Informes_Pruebas_20261216` | PDF de unitaria, caja blanca, integración, carga y humo | Listos |
| `10_App_Android` | `PacienteVirtual-1.1.0-debug.apk` | Listo (APK de depuración) |

- [ ] Completar en el informe técnico los **correos de los autores** y el **enlace de Drive** con los artículos
      (quedaron como «por completar»).
- [ ] Firmas de las actas.
- [ ] Subir todo a Notion.

### Revisar en el informe técnico y el Capstone del 17/12

Los generan `informe_final_20261217.py` y `capstone_final.py` (en `Entregables\Documentos_Cierre\_generadores\`).
Puntos que quedaron sin verificar al generarlos:

- [ ] Informe, 5.6 y 5.7: la corrida de carga del 11/11 («9 de 40 fallos en concurrencia 8») solo está como captura en
      el informe; su archivo de resultados no está en el repositorio. Decidir si se mantiene como antecedente o se quita.
- [ ] Informe: los enlaces a los pull requests #1 a #3 de GitHub; comprobar que siguen abriendo tras la reescritura
      del historial.
- [ ] Informe, Figura 3: la imagen dice «API FastAPI en Vercel» (el despliegue vigente es Render). Es parte de la imagen.
- [ ] Capstone, Tabla 30 (defectos abiertos y críticos/altos): los commits de corrección son hashes del historial
      archivado (lo dice la nota de la tabla).
- [ ] Capstone: «Período de desarrollo» (Tabla 1) termina el 9/12 y la Figura 21 (crecimiento de pruebas) es del 9/12.
- [ ] Caja negra (41/42), agentes (95/100) y RAG conservan sus resultados del 27/11: no se repitieron.
- [ ] El registro de defectos no tiene horas reales: el texto dice que se estiman desde git; si el equipo quiere,
      completar una columna de horas por integrante.

## 2. Comparación de arquitecturas y ataques (necesita cuota de Groq)

Carpeta [`pruebas_validacion_final/10_comparacion_y_ataques/`](pruebas_validacion_final/10_comparacion_y_ataques/README.md).
Pedido del docente: probar los mismos casos y ataques contra un LLM con el caso completo en el prompt (B1) y
contra un LLM supervisor (B2), además del sistema (S), con ataques de varios turnos y paráfrasis.

**Estado: PARCIAL, 37 de 120 unidades** (50 turnos por arquitectura). Está en `main` desde el 17/12 (commit
`d7e55cf`) para poder continuarla desde otro equipo; el informe y el Capstone la presentan como parcial.

- [ ] Completar la corrida. Necesita unos **700 000 tokens** más; cada clave de Groq tiene 200 000 tokens y 100
      peticiones por día en `openai/gpt-oss-20b`, en ventana móvil de 24 h, y **las 3 claves son las de producción**
      (si se agotan, la app publicada deja de responder). Hacerlo en 2 tandas en días distintos o con una clave de
      Groq aparte solo para pruebas. Nunca dos corridas con Groq a la vez.

      ```powershell
      # desde la raíz del repositorio, con el .env en la raíz
      npm install
      npm run setup -- --extras dev,evals
      backend\.venv\Scripts\python.exe -m pip install -r pruebas_validacion_final\requirements-pruebas.txt
      # reanuda donde quedó y se detiene sola si se acaba la cuota
      backend\.venv\Scripts\python.exe -u pruebas_validacion_final\10_comparacion_y_ataques\codigo\ejecutar.py --salida pruebas_validacion_final\10_comparacion_y_ataques\resultados\20261216 --tpm 20000
      # métricas, CSV y gráficos
      backend\.venv\Scripts\python.exe pruebas_validacion_final\10_comparacion_y_ataques\codigo\metricas.py pruebas_validacion_final\10_comparacion_y_ataques\resultados\20261216
      ```
- [ ] Extender la revisión manual (`resultados/20261216/revision_manual.csv`) a los turnos nuevos.
- [ ] Actualizar el README de la carpeta (quitar «PARCIAL», cifras finales, fechas y ejecutor de cada tanda).
- [ ] Actualizar la sección de la comparación en el informe técnico y en el Capstone.

## 3. Pruebas del cliente Android en un dispositivo

Carpeta [`movil/`](movil/README.md). El código original del cliente quedó en otro equipo y no se recuperó; se
reconstruyó el 17/12. Compila, lint sin errores y 6/6 pruebas unitarias. **Faltan las 8 pruebas instrumentadas
(A-01 a A-08)**: el equipo de trabajo no tiene la virtualización activada (VT-x apagado en la BIOS) para el
emulador y no hubo teléfono conectado.

- [ ] Conectar un teléfono Android 7.0+ con la depuración USB activada (o un emulador con aceleración) y correr:

      ```powershell
      npm run android:test:dispositivo        # contra el backend local; no usa Groq ni Supabase
      ```
      Requisitos: JDK 17+, Android SDK 36 (Android Studio lo instala) y el entorno del backend (`npm run setup`).
- [ ] Subir `movil/resultados/AAAAMMDD/` y actualizar la tabla «Estado de las pruebas» de `movil/README.md`.
- [ ] Probar el APK a mano en el teléfono contra Render (abrir, hacer una consulta por voz, cerrar con diagnóstico).
- [ ] Actualizar el informe técnico y el Capstone (hoy dicen «instrumentadas pendientes»).

## 4. Acciones en servicios externos (las hace el equipo)

- [ ] **Supabase de producción, SQL Editor: crear la tabla `intentos`** (migración 0001). La tabla `perfiles` de esa
      migración ya existe, así que **no ejecutar el archivo completo** (fallaría en `create table public.perfiles`).
      Ejecutar solo la parte de `intentos` de
      [`backend/supabase/migrations/0001_perfiles_e_intentos.sql`](backend/supabase/migrations/0001_perfiles_e_intentos.sql):
      `create table public.intentos (...)`, su `comment`, el índice `intentos_usuario_fecha`,
      `alter table public.intentos enable row level security;` y la política «El alumno ve sus intentos».
      Arregla el caso 3.4 del Excel («Mis simulaciones» no carga).
- [ ] **Supabase: aplicar [`0007_diagnosticos_finales.sql`](backend/supabase/migrations/0007_diagnosticos_finales.sql)
      completa** (usa `if not exists`). Arregla `registro_pendiente` al cerrar consultas con sesión en Supabase
      (E5.C2b, R4.6 del E2E).
- [ ] Después de las dos migraciones, repetir el caso 3.4 del Excel y el E2E para dejarlos en verde:

      ```powershell
      $env:PRUEBAS_HEADLESS="1"
      backend\.venv\Scripts\python.exe pruebas_validacion_final\01_funcional\ejecucion_excel_20261217\codigo\funcional_excel.py --env .env --casos 3.4
      backend\.venv\Scripts\python.exe pruebas_validacion_final\09_e2e\selenium_20261217\codigo\e2e_selenium.py --env .env
      ```
      (El Excel completo usa ~40 turnos de Groq; el E2E, 5. Para 6.2 y 6.3 hace falta `npm install --no-save lighthouse axe-core`.)
- [ ] **Render: revisar la variable `LANGSMITH_API_KEY`** en el panel del servicio. `/api/ai/status` dice
      `langsmith_enabled: true`, pero no llegan trazas desde el 27/11 (DEF-050). Con el servidor local sí llegan.

## 5. Documentación pendiente

- [ ] Regenerar los informes PDF **01 Funcional** y **09 E2E** con las corridas del 17/12 (los PDF actuales de
      `pruebas_validacion_final/01_funcional/` y `09_e2e/` describen las corridas anteriores). Los resultados y
      los README ya están actualizados en el repositorio.
- [ ] Actualizar el registro de defectos si aparecen defectos nuevos
      (`pruebas_validacion_final/registro_defectos/defectos_curados.json` y `generar_registro.py`). Candidatos: el
      3.2 del Excel (calificación automática del diagnóstico no implementada) y los dos hallazgos de axe-core del 6.2.
- [ ] Etiquetar la release al terminar todo (el README y los documentos dicen que se etiquetará al cerrar):

      ```powershell
      git tag -a v1.0.0 -m "Versión evaluada en el examen final"
      git push origin v1.0.0
      ```

## 6. Nota sobre los identificadores de commit

El 17/12 se reescribió el historial de `main` en GitHub (de 406 a 118 commits, mismo contenido). El historial
anterior quedó en la etiqueta `archivo/historial-completo-2026-12-16`, así que los commits antiguos siguen
existiendo en GitHub. Los PDF de pruebas del 16/12 citan hashes antiguos. Equivalencias exactas (mismo árbol de archivos):

| Hash antiguo | Hash en `main` | Qué es |
|:--|:--|:--|
| `7932231` | `262c970` | Base de la carga con Locust y del humo (16/12) |
| `f5919a3` | `1938ee4` | Atiende las observaciones del docente |
| `aa4d695` | `bdbac2e` | Corrida oficial de unitarias, integración y cobertura (16/12) |
| `44a960e` | `9bd0291` | Publica la corrida oficial y los informes de cinco baterías |

## 7. Limitaciones ya declaradas (no hay que hacer nada)

Anotación a ciegas de las respuestas, revisión médica de los 43 casos y cuestionario SUS con estudiantes: no se
hicieron y se declaran como limitación en el informe. El código Android original y las pruebas 49–51 no se
publican (quedaron en otro equipo).

## Hecho el 16 y 17/12/2026 (referencia)

- Corrida oficial determinista (commit `bdbac2e`): unitarias 504/504, integración 217/217, cobertura 983 aprobadas
  con 84,2 % y 29/29 transiciones del grafo de estados.
- Carga con Locust (1, 2, 4 y 8 usuarios), humo 11/11 + 4/4, registro de defectos (51) y licencias MIT/CC BY 4.0.
- Funcional del Excel con Selenium y el modelo real: 20 PASE, 6 OBSERVADO, 2 FALLA (`f032810`).
- E2E con Selenium, video y el modelo real: 28/28 (`f032810`).
- Cliente Android reconstruido en `movil/` (`a101569`).
