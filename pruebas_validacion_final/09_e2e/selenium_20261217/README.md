# Prueba E2E con Selenium y video (17/12/2026)

> Validación final · [← Prueba E2E](../README.md)

## Objetivo

Repetir la prueba end to end, esta vez con Selenium, en una sola corrida limpia contra el backend local y con un video de cada recorrido. Se ejecutan los mismos 28 pasos de los cuatro recorridos de la corrida de Playwright del 27/11 (invitado en escritorio, invitado en celular, alumno con cuenta y doctor con alumno).

El criterio de **R3.4** es ahora más estricto. No alcanza con HTTP 200: el cierre tiene que devolver `registro.guardado == true` con `numero_intento` entero ≥ 1, y la hoja tiene que decir «Diagnóstico registrado: intento N». Es el mismo criterio que pide el caso E5.C2b.

## Contenido

| Ruta | Qué es |
|:--|:--|
| [`codigo/e2e_selenium.py`](codigo/e2e_selenium.py) | Los recorridos R1 a R4. Levanta los backends locales, crea y borra las cuentas temporales y arma los videos. |
| [`codigo/video.py`](codigo/video.py) | Grabación por CDP (`Page.startScreencast`, hasta 10 cuadros por segundo), portadas y armado con ffmpeg (H.264, 1920 × 1080). |
| [`codigo/soporte.py`](codigo/soporte.py) | Código común con la carpeta funcional (copia idéntica de `01_funcional/ejecucion_excel_20261217/codigo/soporte.py`). |
| [`resultados/resultados.json`](resultados/resultados.json), [`resultados.csv`](resultados/resultados.csv) | Una fila por paso: recorrido, paso, esperado, observado, resultado, duración y captura. |
| [`resultados/ejecucion.json`](resultados/ejecucion.json) | Fecha, ejecutor, máquina, commit y estado del árbol de trabajo, versiones de Chrome, ChromeDriver y Selenium, configuración de los backends (sin secretos), limpieza de Supabase y datos de los videos. |
| [`resultados/consola.txt`](resultados/consola.txt) | Salida de consola de la corrida, incluida la limpieza. |
| [`resultados/capturas/`](resultados/capturas/) | Una captura por paso (`R1_paso01.png` …). |
| [`resultados/videos/`](resultados/videos/) | Un MP4 por recorrido y `E2E_completo_20261217.mp4`, que los une con una portada por recorrido (nombre, fecha, URL local y resultado). |
| [`resultados/servidor_*.log`](resultados/), [`consola_navegador/`](resultados/consola_navegador/) | Registro de los backends y consola de Chrome por recorrido. |

## Cómo ejecutarla desde un clon limpio

Requisitos: Python 3.13 con el entorno del backend, Google Chrome (Selenium Manager descarga ChromeDriver) y el `.env` del proyecto con `SUPABASE_URL`, `SUPABASE_PUBLISHABLE_KEY` y `SUPABASE_SECRET_KEY`. La clave secreta crea y borra las cuentas temporales del alumno y el profesor. ffmpeg viene con `imageio-ffmpeg`.

~~~powershell
# desde la raíz del repositorio
python -m venv backend\.venv
backend\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt -r pruebas_validacion_final\requirements-pruebas.txt

backend\.venv\Scripts\python.exe pruebas_validacion_final\09_e2e\selenium_20261217\codigo\e2e_selenium.py --env .env
# opciones: --recorridos 1,3   --sin-video   --salida <carpeta>
~~~

Las variables `PRUEBAS_HEADLESS=1` (Chrome sin ventana) y `PRUEBAS_SIN_GROQ=1` (proveedor local en lugar del modelo) funcionan igual que en la carpeta funcional. Los valores del `.env` se cargan con python-dotenv, no se imprimen, y al final una revisión reemplaza cualquier secreto que haya llegado a los archivos de resultado. En esta corrida no hubo ningún reemplazo.

**Backend.** R1 a R3 usan un `uvicorn server.main:app` local con `CASE_STORE=local`, `SESSION_STORE=memoria`, `RAG_BACKEND=local`, `RAG_EMBEDDED=false` y `LANGSMITH_TRACING=false`. Supabase solo se usa para Auth. R4 usa un segundo backend local igual, pero con `SESSION_STORE=supabase`: las actividades de grupo exigen el almacén de sesiones persistente. La sesión que crea se borra de `sma_sesiones` al terminar.

## Corrida oficial del 17/12/2026

| Dato | Valor |
|:--|:--|
| Fecha y hora | 17/12/2026, de 09:38:36 a 09:41:56 (hora de Lima) |
| Ejecutado por | Rodrigo Nicolás Flores Álvarez |
| Máquina | Windows 10 Pro 10.0.19045 · Intel Core i5-10400 · 23,8 GB de RAM |
| Navegador | Google Chrome 158.0.8127.108 sin ventana · ChromeDriver 158.0.8127.107 · Selenium 4.55.0 · Python 3.13.7 |
| Commit | `6114badda17edc2f5daf3facd9b1927e63b1922f` (`main`), sin cambios en archivos versionados |
| Modelo | **Modelo real**: `openai/gpt-oss-20b` en Groq (`llm_mode: groq-pool`), temperatura 0. 5 turnos del modelo, 0 respuestas 429 y 0 respuestas 503 |
| Cuentas temporales | 3 creadas y 3 borradas (alumno de R3, profesor y alumno de R4), 0 restantes; 1 sesión borrada de `sma_sesiones` |
| Resultado | **28/28 pasos aprobados**, 4/4 recorridos completos |

| Paso | Descripción | Esperado | Observado | Resultado |
|:--|:--|:--|:--|:--|
| R1.1 | Elegir especialidad en la portada (Cirugía general) | Abre simulacion.html?especialidad=cirugia_general | /simulacion.html?especialidad=cirugia_general | PASA |
| R1.2 | Iniciar la simulación: el doctor presenta el caso | Caso de cirugía general y ficha del paciente | CIR-005 cirugia_general; paciente Martín Rojas | PASA |
| R1.3 | Preguntar al paciente por voz | HTTP 200; responde el paciente o el médico asistente | HTTP 200, agente paciente, 2 mensajes nuevos, 2106 ms | PASA |
| R1.4 | Pedir un examen de laboratorio | HTTP 200; responde laboratorio o el médico asistente | HTTP 200, agente laboratorio, 2 mensajes nuevos, 940 ms | PASA |
| R1.5 | Registrar el diagnóstico final con confirmación | HTTP 200; registro {guardado: false, motivo: invitado} | HTTP 200, registro {"guardado": false, "motivo": "invitado"}; hoja: «Como invitado, tu diagnóstico no se registra: inicia sesión para registrar tus intentos. E» | PASA |
| R1.6 | Ver la hoja de evaluación con el puntaje del proceso | Hoja con el diagnóstico propuesto y el puntaje | puntaje del proceso 0.0; diagnóstico «Diagnóstico de la prueba end to end» | PASA |
| R1.7 | «Probar otro caso»: otro paciente de la misma especialidad | Otro paciente de cirugía general | Martín Rojas → Héctor Espinoza (CIR-106) | PASA |
| R1.8 | «Cerrar simulador» vuelve a la portada | Tras cerrar la segunda consulta, vuelve a /index.html | /index.html | PASA |
| R1.9 | Sin errores de JavaScript en todo el recorrido | 0 errores sin capturar en la consola | 0 errores de JavaScript sin capturar | PASA |
| R2.1 | Elegir especialidad en la portada (Pediatría) | Abre simulacion.html?especialidad=pediatria | /simulacion.html?especialidad=pediatria | PASA |
| R2.2 | Iniciar la simulación en el celular | Caso de pediatría y ficha del paciente | PED-101 pediatria; paciente Mateo Sánchez | PASA |
| R2.3 | Preguntar al paciente | HTTP 200 y respuesta en el chat | HTTP 200, agente paciente, 2 mensajes nuevos | PASA |
| R2.4 | Registrar el diagnóstico final | HTTP 200; registro de invitado sin guardar | HTTP 200, registro {"guardado": false, "motivo": "invitado"} | PASA |
| R2.5 | Ver la hoja de evaluación | Hoja con el diagnóstico propuesto y el puntaje | puntaje del proceso 16.67; diagnóstico «Diagnóstico de la prueba end to end» | PASA |
| R2.6 | La página no se desborda a lo ancho | scrollWidth ≤ 392 px | ancho del documento 390 px (ventana 390 px) | PASA |
| R3.1 | Iniciar sesión desde la portada | El menú muestra el nombre del alumno | sesión iniciada: Alumno E2E Selenium | PASA |
| R3.2 | Abrir una consulta de Medicina interna con la sesión iniciada | Caso de medicina interna | MED-103 medicina_interna; paciente Eduardo Soria | PASA |
| R3.3 | Preguntar al paciente | HTTP 200 y respuesta en el chat | HTTP 200, agente paciente, 2 mensajes nuevos | PASA |
| R3.4 | Registrar el diagnóstico final | HTTP 200 y registro.guardado == true con número de intento ≥ 1; la hoja dice «Diagnóstico registrado: intento N» | HTTP 200, registro {"guardado": true, "id": "11684a39-6a53-4053-b483-3ee3adea5f10", "numero_intento": 1}; attempt {"saved": false, "reason": "error"}; hoja: «Diagnóstico registrado: intento 1 de este caso. No se pudo guardar esta consulta. La evaluación sigue siendo válida.» | PASA |
| R3.5 | Ver la hoja de evaluación | Hoja con el diagnóstico propuesto y el puntaje | puntaje del proceso 16.67; diagnóstico «Diagnóstico del alumno E2E» | PASA |
| R3.6 | Cerrar sesión desde el menú del perfil | La portada vuelve al modo invitado | la portada vuelve al modo invitado | PASA |
| R4.1 | El doctor inicia sesión | Redirige al Panel Doctor | redirigido al Panel Doctor | PASA |
| R4.2 | El doctor crea un grupo en el Panel Doctor | El grupo aparece y se puede gestionar | Grupo E2E ae7544 | PASA |
| R4.3 | El doctor añade al alumno registrado | El correo del alumno aparece en el grupo | selenium-e6eb4c5dd2d3@example.com | PASA |
| R4.4 | El doctor asigna el caso MED-008 al grupo | HTTP 201 con el id de la actividad | HTTP 201, actividad 82357128-a525-41e6-bf9d-c4acfe8a4e2b | PASA |
| R4.5 | El alumno inicia sesión y ve la actividad en «Mis grupos» | La actividad aparece con «Resolver caso» | Grupo E2E ae7544 | PASA |
| R4.6 | El alumno resuelve el caso asignado | Consulta, pregunta y cierre con reporte (HTTP 200) | caso MED-008; pregunta HTTP 200 (paciente); cierre HTTP 200, registro {"guardado": false, "motivo": "registro_pendiente"}; hoja: «Tu diagnóstico quedó guardado en esta consulta. Actividad registrada en tu grupo» | PASA |
| R4.7 | El doctor ve la entrega en los resultados del grupo | Fila del alumno «Finalizada» o «Revisión pendiente» y Entregas 1/1 | entregas 1/1; fila del alumno: «Alumno E2E Selenium selenium-e6eb4c5dd2d3@example.com Finalizada Basalioma — 0 min 13 s — 25/100» | PASA |

### Videos

| Archivo | Duración | Tamaño |
|:--|--:|--:|
| [`R1_invitado_escritorio.mp4`](resultados/videos/R1_invitado_escritorio.mp4) | 35,0 s | 1,75 MB |
| [`R2_invitado_celular.mp4`](resultados/videos/R2_invitado_celular.mp4) | 24,5 s | 0,55 MB |
| [`R3_alumno.mp4`](resultados/videos/R3_alumno.mp4) | 31,4 s | 1,14 MB |
| [`R4_doctor_y_alumno.mp4`](resultados/videos/R4_doctor_y_alumno.mp4) | 61,4 s | 1,91 MB |
| [`E2E_completo_20261217.mp4`](resultados/videos/E2E_completo_20261217.mp4) | 168,3 s | 5,43 MB |

Todos están en H.264, 1920 × 1080 y hasta 10 cuadros por segundo. Cada cuadro lleva abajo a la izquierda un rótulo con el paso en curso. En R4, el video alterna entre el navegador del doctor y el del alumno según quién actúa en cada paso. El último une los cuatro recorridos con una portada por recorrido.

### Notas

1. **Modelo real.** Esta corrida reemplaza a la del 16/12/2026, que se hizo con el proveedor local de desarrollo porque la cuota diaria de Groq estaba agotada. Aquella corrida no se publica.
2. **R3.4 (E5.C2b).** En el backend local (`SESSION_STORE=memoria`), el registro del diagnóstico devuelve `guardado: true` con `numero_intento: 1`, y la hoja lo muestra. El mismo cierre devuelve `attempt.saved: false` (`reason: error`): el historial «Mis simulaciones» falla porque en el proyecto de Supabase falta la tabla `public.intentos` (migración 0001; caso 3.4 del Excel).
3. **R4.6.** En el backend de grupos (`SESSION_STORE=supabase`), el cierre devuelve `registro {"guardado": false, "motivo": "registro_pendiente"}`, porque la migración 0007 (`diagnosticos_finales`) no está aplicada en Supabase. La entrega igual llega al doctor (R4.7, Entregas 1/1), porque esa vista se arma con las sesiones del grupo.
4. **Criterio de R4.7.** Se lee la fila del alumno y se exige Entregas 1/1; la palabra «Revisión pendiente» de la tarjeta de resumen no basta.
5. **Chrome sin ventana.** La corrida usa `--headless=new`, que no depende del foco de la ventana. El video sale igual porque se graba por CDP.
