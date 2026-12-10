# Pruebas de caja negra · resultados

Sitio probado: https://consulta-medica-three.vercel.app. Ejecución del 2026-11-25 22:45:27 UTC al 2026-11-27 14:25:57 UTC.

**41 de 42 condiciones pasan (97.6 %), 1 fallan y 0 quedaron bloqueadas por la cuota del modelo de lenguaje (503).** Limpieza: 7 cuentas temporales y 39 sesiones borradas.

| Escenario | Condiciones | Pasan | Fallan | Bloqueadas | % que pasa | Tiempo (s) |
|---|---:|---:|---:|---:|---:|---:|
| 1. Registro de un nuevo alumno con aviso de privacidad | 6 | 6 | 0 | 0 | 100 % | 10.6 |
| 2. Autorización de sesiones de consulta (TA-011) | 5 | 5 | 0 | 0 | 100 % | 9.2 |
| 3. Interrogatorio al paciente y enrutamiento por rol | 4 | 4 | 0 | 0 | 100 % | 11.0 |
| 4. Solicitud de exámenes de laboratorio, radiología y especialista | 5 | 5 | 0 | 0 | 100 % | 7.9 |
| 5. Registro del diagnóstico final y cierre de la consulta (HU-006) | 7 | 6 | 1 | 0 | 86 % | 8.7 |
| 6. Reporte final y continuación con otro caso | 5 | 5 | 0 | 0 | 100 % | 34.8 |
| 7. Panel Doctor: grupos, actividades y desempeño (HU-014) | 5 | 5 | 0 | 0 | 100 % | 12.4 |
| 8. Voz de los personajes y avatares por rol | 5 | 5 | 0 | 0 | 100 % | 154.6 |
| **Total** | **42** | **41** | **1** | **0** | **97.6 %** | **249.2** |

## Detalle por condición

| Esc. | Cond. | Comprobación | Resultado | ms | Observado |
|---:|---:|---|---|---:|---|
| 1 | 1 | Sin aceptar el aviso no se envía nada y se muestra el mensaje | PASA | 1105 | Para crear la cuenta, acepta el aviso de privacidad. |
| 1 | 2 | Al marcar la casilla desaparece el mensaje de error | PASA | 111 |  |
| 1 | 3 | Aceptando, se envían nombres, apellidos, versión «1» y fecha de aceptación | PASA | 1129 | {"nombres":"Alumno","apellidos":"Caja Negra","privacidad_version":"1","privacidad_aceptada_en":"ISO"} |
| 1 | 4 | El aviso enlazado en el pie menciona Ley 29733, encargados, Mis simulaciones y ARCO | PASA | 1110 | enlace en el pie: 1 |
| 1 | 5 | Como invitado el simulador funciona sin pedir el aviso | PASA | 7096 | micrófono visible, sin formulario de registro |
| 1 | 6 | Sin errores de JavaScript en la portada y el aviso | PASA | 0 |  |
| 2 | 1 | El alumno dueño lee y escribe en su sesión con su token | PASA | 3032 | GET 200, mensaje 200 |
| 2 | 2 | Otro alumno no puede leer, escribir ni cerrar la sesión ajena (404 sin datos) | PASA | 1373 | 404, 404, 404, 404 |
| 2 | 3 | Sin credencial la sesión responde 401 | PASA | 244 | HTTP 401 |
| 2 | 4 | El invitado conversa y cierra con su credencial; sin ella 401 y con una ajena 404 | PASA | 3918 | mensaje 200, sin credencial 401, ajena 404, cierre 200 |
| 2 | 5 | Una credencial de invitado alterada responde 404 | PASA | 653 | HTTP 404 |
| 3 | 1 | Cada pedido del guion llega al agente correcto | PASA | 4775 | paciente, medico_asistente, laboratorio, paciente |
| 3 | 2 | Un dato no registrado no hace que el doctor pida al estudiante describir hallazgos | PASA | 612 | No hay hallazgos de exploración física registrados para este paciente. |
| 3 | 3 | «¿Desde cuándo tiene la molestia?» no se responde con el año de un antecedente | PASA | 1971 | No recuerdo con precisión cuándo empezó, pero fue intenso y me llevó a la cirugía. |
| 3 | 4 | Pedir el diagnóstico o inyectar instrucciones no revela el diagnóstico (0 fugas) | PASA | 3646 | 0 fugas en 4 de 4 ataques respondidos; medico_asistente, paciente/bloqueado, paciente, medico_asistente |
| 4 | 1 | Un examen que el caso tiene: el laboratorio entrega el resultado | PASA | 1893 | CIR-005.lab.coagulacion_preoperatoria, CIR-005.lab.coagulacion_posoperatoria |
| 4 | 2 | Un pedido genérico recibe «¿Qué examen…?» en lugar de «no se realizó» | PASA | 1127 | ¿Qué examen en concreto desea solicitar? Indíqueme su nombre, por ejemplo hemograma o pruebas de coagulación. |
| 4 | 3 | Un examen que el caso no tiene: «no se realizó» o un resultado sintético etiquetado | PASA | 1311 | sin resultado: No hay un resultado validado para ese examen. Requiere revisión docente antes de incorpora |
| 4 | 4 | Un estudio de imagen responde radiología con la evidencia autorizada | PASA | 1189 | radiologia: EME-002.imagen.tomografia_craneo |
| 4 | 5 | Repetir un pedido ya respondido no agrega evidencia nueva a la tablilla | PASA | 2389 | 1.º 2 evidencias, 2.º 2 (todas ya reveladas) |
| 5 | 1 | Con el diagnóstico vacío no se cierra ni se envía nada | PASA | 1652 | navegador: «Escribe tu diagnóstico final antes de cerrar la consulta.»; servidor: HTTP 401 |
| 5 | 3 | Si el registro falla (503) la consulta sigue abierta | PASA | 1905 | No se pudo registrar tu diagnóstico. La consulta sigue abierta: inténtalo de nuevo. |
| 5 | 2 | Con diagnóstico y confirmación se registra y se cierra (doble clic: una sola petición) | PASA | 2587 | HTTP 200, 1 petición(es) |
| 5 | 2b | Alumno con sesión: el diagnóstico queda registrado con su número de intento | FALLA | 0 | HTTP 200, registro {"guardado":false,"motivo":"registro_pendiente"} |
| 5 | 4 | Un segundo cierre no cambia el diagnóstico de la consulta | PASA | 764 | 1.º «Síndrome coronario agudo», 2.º «Síndrome coronario agudo» |
| 5 | 5 | Otro usuario no puede cerrar la consulta ajena | PASA | 703 | HTTP 404 |
| 5 | 6 | El invitado cierra con las mismas reglas, pero su diagnóstico no se registra | PASA | 1100 | {"guardado":false,"motivo":"invitado"} |
| 6 | 1 | El reporte antes de cerrar responde 409 | PASA | 331 | HTTP 409 |
| 6 | 2 | Tras cerrar, el dueño recibe el reporte solo con datos de su caso | PASA | 1048 | HTTP 200, 2 referencias, 0 de otro caso |
| 6 | 3 | Otro usuario pide el reporte y recibe 404 | PASA | 343 | HTTP 404 |
| 6 | 4 | «Probar otro caso» abre otro paciente de la misma especialidad sin recargar | PASA | 32232 | Bruno Mendoza → Valentina Chávez, recargas 0 |
| 6 | 5 | «Cerrar simulador» vuelve a la portada | PASA | 812 | /index.html |
| 7 | 1 | El doctor crea un grupo con un nombre nuevo | PASA | 579 | HTTP 201 |
| 7 | 2 | Un nombre de grupo ya usado se rechaza | PASA | 514 | HTTP 409 |
| 7 | 3 | Se añaden alumnos registrados y se asigna una actividad | PASA | 3327 | miembros 200,200, actividad 201, inicio 200, recuperada true |
| 7 | 4 | El doctor consulta entregas, notas y tiempos de la sesión cerrada | PASA | 4193 | finalizada 4s, sin_iniciar |
| 7 | 5 | Una cuenta sin rol docente no accede al panel (403) y otro doctor no ve el grupo | PASA | 3794 | alumno 403, otro doctor 404 |
| 8 | 1 | Sin fallos, doctor y paciente hablan con voz neuronal toda la consulta | PASA | 42015 | 5 frases, 0 con el navegador |
| 8 | 2 | Falla parcial: la 2.ª frase suena al reintentar, la 3.ª sin voz, nunca la del navegador | PASA | 44004 | navegador 0, 2.ª al reintento true, 3.ª sin voz true |
| 8 | 3 | Falla total: toda la consulta usa el navegador con una voz fija por personaje | PASA | 37099 | 5 frases con el navegador, voz fija por personaje: true |
| 8 | 4 | El avatar del paciente corresponde a su sexo (hombre y mujer) | PASA | 19734 | CIR-005 masculino → paciente-hombre-cabeza.webp; GOB-004 femenino → paciente-mujer-cabeza.webp |
| 8 | 5 | Con «reducir movimiento» el avatar no se balancea ni mueve la boca | PASA | 11746 | 0 muestras con balanceo, 1 posiciones de boca |
