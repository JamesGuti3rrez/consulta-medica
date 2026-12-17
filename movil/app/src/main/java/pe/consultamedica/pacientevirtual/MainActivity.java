package pe.consultamedica.pacientevirtual;

import android.Manifest;
import android.annotation.SuppressLint;
import android.app.Activity;
import android.content.ActivityNotFoundException;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.graphics.Bitmap;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.view.KeyEvent;
import android.view.View;
import android.webkit.PermissionRequest;
import android.webkit.ValueCallback;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceError;
import android.webkit.WebResourceRequest;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.ProgressBar;
import android.widget.Toast;
import android.window.OnBackInvokedDispatcher;

/**
 * Cliente Android del simulador: un WebView que abre el sitio publicado.
 *
 * <p>La app no contiene el backend, ni claves, ni datos de los casos: todo lo sirve el sitio. Se encarga
 * de lo que el navegador del teléfono haría solo: el permiso del micrófono para la consulta por voz,
 * el selector de archivos del Panel Doctor, el botón Atrás, los enlaces externos y el aviso sin conexión.
 */
public class MainActivity extends Activity {

    /** Solo en la versión de depuración: abre otra URL (las pruebas la usan para el backend local). */
    public static final String EXTRA_URL = "url";

    static final String MARCA_AGENTE = "PacienteVirtualAndroid/" + BuildConfig.VERSION_NAME;

    private static final int PEDIDO_MICROFONO = 1;
    private static final int PEDIDO_ARCHIVO = 2;

    private WebView web;
    private ProgressBar progreso;
    private View carga;
    private View sinConexion;

    private String urlBase;
    private String ultimaUrl;
    private boolean errorEnPagina;

    private PermissionRequest pedidoPendiente;
    private ValueCallback<Uri[]> archivoPendiente;

    @Override
    protected void onCreate(Bundle estado) {
        super.onCreate(estado);
        setContentView(R.layout.activity_main);

        web = findViewById(R.id.web);
        progreso = findViewById(R.id.progreso);
        carga = findViewById(R.id.carga);
        sinConexion = findViewById(R.id.sin_conexion);
        findViewById(R.id.reintentar).setOnClickListener(v -> reintentar());

        urlBase = BuildConfig.BASE_URL;
        String pedida = getIntent().getStringExtra(EXTRA_URL);
        if (BuildConfig.DEBUG && pedida != null && !pedida.isEmpty()) {
            urlBase = pedida;
        }

        configurarWebView();
        registrarAtras();

        if (estado != null && web.restoreState(estado) != null) {
            carga.setVisibility(View.GONE);
        } else {
            cargar(urlBase);
        }
    }

    @SuppressLint("SetJavaScriptEnabled")
    private void configurarWebView() {
        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setMediaPlaybackRequiresUserGesture(false); // la voz del paciente se reproduce sola
        s.setAllowFileAccess(false);
        s.setAllowContentAccess(false);
        s.setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW);
        s.setSupportMultipleWindows(false);
        s.setUserAgentString(s.getUserAgentString() + " " + MARCA_AGENTE);

        web.setWebViewClient(new ClienteWeb());
        web.setWebChromeClient(new ClienteChrome());
        web.setDownloadListener((url, agente, disposicion, tipo, largo) -> abrirFuera(url));
    }

    private void cargar(String url) {
        errorEnPagina = false;
        ultimaUrl = url;
        web.loadUrl(url);
    }

    private void reintentar() {
        sinConexion.setVisibility(View.GONE);
        carga.setVisibility(View.VISIBLE);
        cargar(ultimaUrl != null ? ultimaUrl : urlBase);
    }

    private void abrirFuera(String url) {
        if (!UrlPolicy.esPermitida(url)) {
            return;
        }
        try {
            startActivity(new Intent(Intent.ACTION_VIEW, Uri.parse(url)));
        } catch (ActivityNotFoundException e) {
            Toast.makeText(this, R.string.sin_app_externa, Toast.LENGTH_SHORT).show();
        }
    }

    // ---------------------------------------------------------------- botón Atrás

    private void registrarAtras() {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
            getOnBackInvokedDispatcher().registerOnBackInvokedCallback(
                    OnBackInvokedDispatcher.PRIORITY_DEFAULT, this::atras);
        }
    }

    /** Android 7 a 12: la tecla Atrás llega como evento de teclado. Desde Android 13 la atiende el callback. */
    @Override
    public boolean onKeyDown(int codigo, KeyEvent evento) {
        if (codigo == KeyEvent.KEYCODE_BACK && Build.VERSION.SDK_INT < Build.VERSION_CODES.TIRAMISU) {
            atras();
            return true;
        }
        return super.onKeyDown(codigo, evento);
    }

    /** Atrás retrocede en el historial del sitio; en la primera página cierra la app. */
    void atras() {
        if (web.canGoBack()) {
            web.goBack();
        } else {
            finish();
        }
    }

    // ---------------------------------------------------------------- estado

    @Override
    protected void onSaveInstanceState(Bundle estado) {
        super.onSaveInstanceState(estado);
        web.saveState(estado);
    }

    @Override
    protected void onPause() {
        super.onPause();
        web.onPause();
    }

    @Override
    protected void onResume() {
        super.onResume();
        web.onResume();
    }

    @Override
    protected void onDestroy() {
        if (pedidoPendiente != null) {
            pedidoPendiente.deny();
            pedidoPendiente = null;
        }
        web.destroy();
        super.onDestroy();
    }

    // ---------------------------------------------------------------- permisos y archivos

    @Override
    public void onRequestPermissionsResult(int codigo, String[] permisos, int[] resultados) {
        super.onRequestPermissionsResult(codigo, permisos, resultados);
        if (codigo != PEDIDO_MICROFONO || pedidoPendiente == null) {
            return;
        }
        boolean concedido = resultados.length > 0 && resultados[0] == PackageManager.PERMISSION_GRANTED;
        if (concedido) {
            pedidoPendiente.grant(new String[]{PermissionRequest.RESOURCE_AUDIO_CAPTURE});
        } else {
            pedidoPendiente.deny();
            Toast.makeText(this, R.string.microfono_denegado, Toast.LENGTH_LONG).show();
        }
        pedidoPendiente = null;
    }

    @Override
    protected void onActivityResult(int codigo, int resultado, Intent datos) {
        super.onActivityResult(codigo, resultado, datos);
        if (codigo != PEDIDO_ARCHIVO || archivoPendiente == null) {
            return;
        }
        archivoPendiente.onReceiveValue(WebChromeClient.FileChooserParams.parseResult(resultado, datos));
        archivoPendiente = null;
    }

    // ---------------------------------------------------------------- para las pruebas

    WebView webView() {
        return web;
    }

    String urlBase() {
        return urlBase;
    }

    boolean muestraSinConexion() {
        return sinConexion.getVisibility() == View.VISIBLE;
    }

    boolean muestraCarga() {
        return carga.getVisibility() == View.VISIBLE;
    }

    // ---------------------------------------------------------------- clientes del WebView

    private class ClienteWeb extends WebViewClient {

        @Override
        public boolean shouldOverrideUrlLoading(WebView vista, WebResourceRequest pedido) {
            String url = pedido.getUrl().toString();
            if (UrlPolicy.esInterna(urlBase, url)) {
                return false;
            }
            abrirFuera(url);
            return true;
        }

        @Override
        public void onPageStarted(WebView vista, String url, Bitmap icono) {
            progreso.setVisibility(View.VISIBLE);
        }

        @Override
        public void onPageFinished(WebView vista, String url) {
            progreso.setVisibility(View.GONE);
            if (!errorEnPagina) {
                carga.setVisibility(View.GONE);
                sinConexion.setVisibility(View.GONE);
            }
        }

        @Override
        public void onReceivedError(WebView vista, WebResourceRequest pedido, WebResourceError error) {
            if (pedido.isForMainFrame()) {
                errorEnPagina = true;
                ultimaUrl = pedido.getUrl().toString();
                carga.setVisibility(View.GONE);
                sinConexion.setVisibility(View.VISIBLE);
            }
        }
    }

    private class ClienteChrome extends WebChromeClient {

        @Override
        public void onProgressChanged(WebView vista, int avance) {
            progreso.setProgress(avance);
        }

        @Override
        public void onPermissionRequest(PermissionRequest pedido) {
            boolean pideAudio = false;
            for (String recurso : pedido.getResources()) {
                if (PermissionRequest.RESOURCE_AUDIO_CAPTURE.equals(recurso)) {
                    pideAudio = true;
                }
            }
            // Solo el micrófono y solo para el sitio del simulador; la cámara no se usa.
            if (!pideAudio || !UrlPolicy.esInterna(urlBase, pedido.getOrigin().toString())) {
                pedido.deny();
                return;
            }
            if (checkSelfPermission(Manifest.permission.RECORD_AUDIO) == PackageManager.PERMISSION_GRANTED) {
                pedido.grant(new String[]{PermissionRequest.RESOURCE_AUDIO_CAPTURE});
            } else {
                if (pedidoPendiente != null) {
                    pedidoPendiente.deny();
                }
                pedidoPendiente = pedido;
                requestPermissions(new String[]{Manifest.permission.RECORD_AUDIO}, PEDIDO_MICROFONO);
            }
        }

        @Override
        public boolean onShowFileChooser(WebView vista, ValueCallback<Uri[]> callback, FileChooserParams params) {
            if (archivoPendiente != null) {
                archivoPendiente.onReceiveValue(null);
            }
            archivoPendiente = callback;
            try {
                startActivityForResult(Intent.createChooser(params.createIntent(), getString(R.string.elegir_archivo)),
                        PEDIDO_ARCHIVO);
                return true;
            } catch (ActivityNotFoundException e) {
                archivoPendiente = null;
                return false;
            }
        }
    }
}
