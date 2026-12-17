package pe.consultamedica.pacientevirtual;

import static androidx.test.espresso.intent.Intents.intended;
import static androidx.test.espresso.intent.Intents.intending;
import static androidx.test.espresso.intent.matcher.IntentMatchers.hasAction;
import static androidx.test.espresso.intent.matcher.IntentMatchers.hasData;
import static org.hamcrest.Matchers.allOf;
import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertFalse;
import static org.junit.Assert.assertTrue;

import android.Manifest;
import android.app.Activity;
import android.app.Instrumentation;
import android.content.Intent;
import android.content.pm.ActivityInfo;
import android.os.SystemClock;
import android.webkit.WebSettings;
import android.webkit.WebView;

import androidx.test.core.app.ActivityScenario;
import androidx.test.core.app.ApplicationProvider;
import androidx.test.espresso.intent.Intents;
import androidx.test.ext.junit.runners.AndroidJUnit4;
import androidx.test.platform.app.InstrumentationRegistry;
import androidx.test.rule.GrantPermissionRule;

import org.junit.After;
import org.junit.Before;
import org.junit.Rule;
import org.junit.Test;
import org.junit.runner.RunWith;

import java.util.concurrent.CountDownLatch;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.atomic.AtomicReference;

/**
 * Pruebas en el emulador contra el backend local.
 *
 * <p>La URL del sitio llega como argumento del instrumentador ({@code baseUrl}); el script
 * {@code movil/probar_android.py} levanta el backend y la publica en el emulador con {@code adb reverse},
 * así que la página se sirve desde {@code http://127.0.0.1:PUERTO/} (contexto seguro para el micrófono).
 * Sin argumento, las pruebas usan la URL con la que se compiló la app.
 */
@RunWith(AndroidJUnit4.class)
public class MainActivityTest {

    private static final long ESPERA_MS = 90_000;

    @Rule
    public GrantPermissionRule microfono = GrantPermissionRule.grant(Manifest.permission.RECORD_AUDIO);

    private ActivityScenario<MainActivity> escenario;
    private String base;

    @Before
    public void preparar() {
        String arg = InstrumentationRegistry.getArguments().getString("baseUrl");
        base = (arg == null || arg.isEmpty()) ? BuildConfig.BASE_URL : arg;
        if (!base.endsWith("/")) {
            base += "/";
        }
    }

    @After
    public void cerrar() {
        if (escenario != null) {
            escenario.close();
        }
    }

    // ------------------------------------------------------------------ pruebas

    /** A-01: la app abre la portada del simulador y oculta la pantalla de carga. */
    @Test
    public void a01_abreLaPortada() {
        abrir(base);
        esperarPagina();
        String titulo = js("document.title");
        assertTrue("título: " + titulo, titulo.contains("Consulta"));
        assertEquals("5", js("document.querySelectorAll('input[name=especialidad]').length"));
        assertFalse(enActividad(MainActivity::muestraCarga));
        assertFalse(enActividad(MainActivity::muestraSinConexion));
    }

    /** A-02: el WebView tiene la configuración segura y la marca de la app en el agente de usuario. */
    @Test
    public void a02_configuracionSeguraDelWebView() {
        abrir(base);
        esperarPagina();
        escenario.onActivity(a -> {
            WebSettings s = a.webView().getSettings();
            assertTrue(s.getJavaScriptEnabled());
            assertTrue(s.getDomStorageEnabled());
            assertFalse(s.getAllowFileAccess());
            assertFalse(s.getAllowContentAccess());
            assertFalse(s.getMediaPlaybackRequiresUserGesture());
            assertEquals(WebSettings.MIXED_CONTENT_NEVER_ALLOW, s.getMixedContentMode());
        });
        assertTrue(js("navigator.userAgent").contains("PacienteVirtualAndroid/"));
        assertEquals("\"true\"", js("String(typeof localStorage !== 'undefined')"));
    }

    /** A-03: elegir una especialidad abre el simulador dentro de la app. */
    @Test
    public void a03_eligeEspecialidadYAbreElSimulador() {
        abrir(base);
        esperarPagina();
        elegirEspecialidad();
        esperarUrl("simulacion.html");
        esperarPagina();
        assertTrue(urlActual().startsWith(base));
    }

    /** A-04: el botón Atrás vuelve a la portada en lugar de cerrar la app. */
    @Test
    public void a04_atrasVuelveALaPortada() {
        abrir(base);
        esperarPagina();
        elegirEspecialidad();
        esperarUrl("simulacion.html");
        esperarPagina();
        escenario.onActivity(MainActivity::atras);
        esperar(() -> !urlActual().contains("simulacion.html"), "volver a la portada");
        assertTrue(urlActual().startsWith(base));
        assertFalse(escenario.getState().equals(androidx.lifecycle.Lifecycle.State.DESTROYED));
    }

    /** A-05: un enlace a otro sitio se abre fuera de la app y el WebView se queda en el simulador. */
    @Test
    public void a05_enlaceExternoSeAbreFuera() {
        Intents.init();
        try {
            String externo = "https://www.example.org/";
            intending(hasAction(Intent.ACTION_VIEW))
                    .respondWith(new Instrumentation.ActivityResult(Activity.RESULT_OK, null));
            abrir(base);
            esperarPagina();
            js("(function(){var a=document.createElement('a');a.href='" + externo + "';"
                    + "document.body.appendChild(a);a.click();return 1;})()");
            esperar(() -> {
                try {
                    intended(allOf(hasAction(Intent.ACTION_VIEW), hasData(externo)));
                    return true;
                } catch (AssertionError e) {
                    return false;
                }
            }, "intento ACTION_VIEW hacia el sitio externo");
            assertTrue(urlActual().startsWith(base));
        } finally {
            Intents.release();
        }
    }

    /** A-06: con el permiso concedido, la página obtiene el micrófono (consulta por voz). */
    @Test
    public void a06_laPaginaObtieneElMicrofono() {
        abrir(base);
        esperarPagina();
        js("window.__mic='esperando';navigator.mediaDevices.getUserMedia({audio:true})"
                + ".then(function(s){window.__mic='ok:'+s.getAudioTracks().length;s.getTracks().forEach(function(t){t.stop();});})"
                + ".catch(function(e){window.__mic='error:'+e.name;});1");
        esperar(() -> !js("window.__mic").contains("esperando"), "respuesta de getUserMedia");
        String r = js("window.__mic");
        assertTrue("getUserMedia: " + r, r.contains("ok:1"));
    }

    /** A-07: sin servidor se muestra el aviso «No se pudo abrir el simulador» con «Reintentar». */
    @Test
    public void a07_sinConexionMuestraAviso() {
        abrir("http://127.0.0.1:9/");
        esperar(() -> enActividad(MainActivity::muestraSinConexion), "aviso sin conexión");
        assertFalse(enActividad(MainActivity::muestraCarga));
        escenario.onActivity(a -> assertTrue(a.findViewById(R.id.reintentar).isShown()));
    }

    /** A-08: girar el teléfono no recarga la consulta: la página y su estado siguen ahí. */
    @Test
    public void a08_girarNoPierdeLaPagina() {
        abrir(base);
        esperarPagina();
        elegirEspecialidad();
        esperarUrl("simulacion.html");
        esperarPagina();
        js("window.__marca='sigue';1");
        String antes = urlActual();
        escenario.onActivity(a -> a.setRequestedOrientation(ActivityInfo.SCREEN_ORIENTATION_LANDSCAPE));
        SystemClock.sleep(2_000);
        escenario.onActivity(a -> a.setRequestedOrientation(ActivityInfo.SCREEN_ORIENTATION_PORTRAIT));
        SystemClock.sleep(2_000);
        assertEquals(antes, urlActual());
        assertEquals("\"sigue\"", js("window.__marca"));
    }

    // ------------------------------------------------------------------ ayudas

    /** Llena el formulario de la portada (nombres, apellidos y Pediatría) y lo envía. */
    private void elegirEspecialidad() {
        js("(function(){var r=document.querySelector('input[name=especialidad][value=pediatria]');"
                + "var f=r.form;f.elements.nombres.value='Ana';f.elements.apellidos.value='Prueba';"
                + "r.checked=true;f.requestSubmit();return 1;})()");
    }

    private void abrir(String url) {
        Intent i = new Intent(ApplicationProvider.getApplicationContext(), MainActivity.class)
                .putExtra(MainActivity.EXTRA_URL, url);
        escenario = ActivityScenario.launch(i);
    }

    private void esperarPagina() {
        esperar(() -> "\"complete\"".equals(js("document.readyState")) && !enActividad(MainActivity::muestraCarga),
                "carga completa de la página");
    }

    private void esperarUrl(String fragmento) {
        esperar(() -> urlActual().contains(fragmento), "URL con " + fragmento);
    }

    private String urlActual() {
        AtomicReference<String> url = new AtomicReference<>("");
        escenario.onActivity(a -> url.set(String.valueOf(a.webView().getUrl())));
        return url.get();
    }

    private boolean enActividad(java.util.function.Predicate<MainActivity> condicion) {
        AtomicReference<Boolean> r = new AtomicReference<>(false);
        escenario.onActivity(a -> r.set(condicion.test(a)));
        return r.get();
    }

    /** Evalúa JavaScript en la página y devuelve el resultado como JSON (cadena). */
    private String js(String codigo) {
        CountDownLatch listo = new CountDownLatch(1);
        AtomicReference<String> r = new AtomicReference<>("null");
        escenario.onActivity(a -> {
            WebView w = a.webView();
            w.evaluateJavascript(codigo, valor -> {
                r.set(valor == null ? "null" : valor);
                listo.countDown();
            });
        });
        try {
            listo.await(20, TimeUnit.SECONDS);
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
        }
        return r.get();
    }

    private interface Condicion {
        boolean cumple();
    }

    private void esperar(Condicion c, String que) {
        long limite = SystemClock.uptimeMillis() + ESPERA_MS;
        while (SystemClock.uptimeMillis() < limite) {
            if (c.cumple()) {
                return;
            }
            SystemClock.sleep(300);
        }
        throw new AssertionError("Tiempo agotado esperando: " + que + " (URL: " + urlActual() + ")");
    }
}
