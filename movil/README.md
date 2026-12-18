# Cliente Android (WebView)

> [← README principal](../README.md)

App Android del simulador. Es un `WebView` que abre el sitio publicado: la interfaz, la API, los casos y
las claves viven en el servidor, no en la app. Así el teléfono usa siempre la misma versión que la web.

> El código original del cliente quedó en otro equipo y no se recuperó. Esta versión se reconstruyó el
> 17/12/2026 a partir de lo documentado en el manual de despliegue y el informe técnico (WebView, APK de
> depuración, minSdk 24, SDK 36, JDK 17, Gradle 8.13 con Android Gradle Plugin 8.13.2,
> `npm run android:build` y `npm run android:test`). La URL por defecto pasa de Vercel a Render.

## Qué hace la app

| Función | Cómo |
|:--|:--|
| Abre el simulador | Carga la URL fijada al compilar (`BuildConfig.BASE_URL`); por defecto `https://consulta-medica-c51w.onrender.com/` |
| Pantalla de carga | Logo y «Preparando la consulta…» hasta que termina la primera carga, que en Render puede tardar si el servidor estaba inactivo |
| Consulta por voz | Pide el permiso de micrófono de Android y se lo concede a la página solo si es el sitio del simulador; la cámara se rechaza |
| Voz del paciente | El audio se reproduce sin tocar la pantalla (`mediaPlaybackRequiresUserGesture = false`) |
| Importar casos en el Panel Doctor | El `<input type="file">` abre el selector de archivos del teléfono |
| Botón Atrás | Retrocede en el historial del sitio; en la primera página cierra la app. Funciona con el gesto Atrás de Android 13 o superior |
| Enlaces externos | Otro sitio, `mailto:` o `tel:` se abren en la app que corresponda, no dentro del simulador |
| Sin conexión | Aviso «No se pudo abrir el simulador» con el botón «Reintentar» |
| Girar el teléfono | No recarga la página: la consulta sigue donde estaba |

Seguridad del `WebView`: sin acceso a archivos ni a proveedores de contenido, sin contenido mixto, sin
ventanas nuevas y solo HTTPS en la versión de publicación. La versión de depuración permite además HTTP
hacia `127.0.0.1`, `localhost` y `10.0.2.2`, para las pruebas con el backend local. La app no guarda datos
propios y no se respalda en la nube. El agente de usuario lleva la marca `PacienteVirtualAndroid/1.1.0`.

## Estructura

| Ruta | Qué es |
|:--|:--|
| [`app/src/main/java/.../MainActivity.java`](app/src/main/java/pe/consultamedica/pacientevirtual/MainActivity.java) | La actividad con el `WebView` y sus clientes |
| [`app/src/main/java/.../UrlPolicy.java`](app/src/main/java/pe/consultamedica/pacientevirtual/UrlPolicy.java) | Qué direcciones se abren dentro de la app (Java puro) |
| [`app/src/main/res/`](app/src/main/res/) | Pantalla, textos, colores, ícono y configuración de red |
| [`app/src/debug/res/xml/`](app/src/debug/res/xml/) | Configuración de red de la versión de depuración |
| [`app/src/test/`](app/src/test/java/pe/consultamedica/pacientevirtual/UrlPolicyTest.java) | Pruebas unitarias (JVM, sin dispositivo) |
| [`app/src/androidTest/`](app/src/androidTest/java/pe/consultamedica/pacientevirtual/MainActivityTest.java) | Pruebas instrumentadas A-01 a A-08 (teléfono o emulador) |
| [`probar_android.py`](probar_android.py) | Levanta el backend local y corre las pruebas en el dispositivo conectado |
| [`gradle.mjs`](gradle.mjs) | Lo usan los comandos `npm run android:*` |

## Requisitos

- JDK 17 o superior (se probó con JDK 21).
- Android SDK con la plataforma 36 y las build-tools; `local.properties` con `sdk.dir=...` o la variable
  `ANDROID_HOME`. Android Studio crea ambos.
- Para las pruebas en dispositivo: un teléfono con Android 7.0 o superior y la depuración USB activada, o un
  emulador con aceleración por hardware (en Windows, la «Plataforma del hipervisor de Windows» o el driver
  del emulador de Android), y el entorno del backend (`npm install` y `npm run setup`).

## Compilar

Desde la raíz del repositorio:

```powershell
npm run android:build
# o, con otra URL:
cd movil; .\gradlew.bat assembleDebug -PbaseUrl=https://consulta-medica-three.vercel.app/
```

El APK queda en `movil/app/build/outputs/apk/debug/app-debug.apk`. Se instala con
`adb install -r app-debug.apk`, o copiándolo al teléfono y permitiendo instalar apps de origen desconocido.
Es un APK de depuración (firma debug); publicarlo en Google Play queda fuera del alcance del proyecto.

## Pruebas

### Unitarias (sin dispositivo)

```powershell
npm run android:test
```

`UrlPolicyTest`: 6 pruebas de la regla de enlaces (mismo sitio, otros sitios, cambio de esquema o puerto,
correo y teléfono, esquemas peligrosos como `javascript:` y `file:`, direcciones inválidas).

### Instrumentadas (teléfono o emulador)

```powershell
npm run android:test:dispositivo                      # contra el backend local
python movil/probar_android.py --url https://consulta-medica-c51w.onrender.com/   # contra Render
```

El script levanta el backend local (casos locales, sesiones en memoria, sin Groq ni Supabase), lo publica en
el dispositivo con `adb reverse` para que la página se sirva desde `http://127.0.0.1:PUERTO/` (un contexto
seguro, necesario para el micrófono) y guarda el resultado en `movil/resultados/AAAAMMDD/`: JUnit y HTML de
Gradle, la consola, el registro del servidor y `ejecucion.json` (fecha, equipo, modelo y versión de
Android del dispositivo).

| Id | Prueba | Qué comprueba |
|:--|:--|:--|
| A-01 | `a01_abreLaPortada` | La app abre la portada (título y 5 especialidades) y oculta la pantalla de carga |
| A-02 | `a02_configuracionSeguraDelWebView` | JavaScript y almacenamiento activos; sin acceso a archivos ni contenido mixto; audio sin gesto; marca en el agente de usuario |
| A-03 | `a03_eligeEspecialidadYAbreElSimulador` | Llenar el formulario de la portada abre `simulacion.html` dentro de la app |
| A-04 | `a04_atrasVuelveALaPortada` | Atrás vuelve a la portada en lugar de cerrar la app |
| A-05 | `a05_enlaceExternoSeAbreFuera` | Un enlace a otro sitio lanza `ACTION_VIEW` y el `WebView` se queda en el simulador |
| A-06 | `a06_laPaginaObtieneElMicrofono` | Con el permiso concedido, `getUserMedia({audio: true})` devuelve una pista de audio |
| A-07 | `a07_sinConexionMuestraAviso` | Sin servidor se ve el aviso con «Reintentar» |
| A-08 | `a08_girarNoPierdeLaPagina` | Girar a horizontal y volver no recarga la página ni pierde su estado |

## Estado de las pruebas (17/12/2026)

| Prueba | Resultado |
|:--|:--|
| Compilación (`assembleDebug`, `assembleDebugAndroidTest`) | Correcta, sin avisos de Gradle |
| Lint de Android (`lintDebug`) | 0 errores; 2 avisos informativos (hay versiones más nuevas de Android y de Gradle) |
| Unitarias (`UrlPolicyTest`) | 6/6 |
| Instrumentadas A-01 a A-08 | **No ejecutadas** (decisión del equipo, 18/12/2026): el equipo donde se reconstruyó no tiene aceleración por hardware para el emulador y no había un teléfono conectado. Como evidencia de las pruebas móviles se mantienen las del cliente original (8/8 en emulador y uso en un teléfono físico, noviembre de 2026). Quedan listas para correrse con `npm run android:test:dispositivo` |
