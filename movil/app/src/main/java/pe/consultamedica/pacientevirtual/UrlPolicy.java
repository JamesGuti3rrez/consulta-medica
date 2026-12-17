package pe.consultamedica.pacientevirtual;

import java.net.URI;
import java.util.Locale;

/**
 * Decide qué direcciones se abren dentro de la app y cuáles en el navegador del teléfono.
 *
 * <p>Solo el sitio del simulador (mismo esquema, host y puerto que la URL base) se queda en el
 * WebView. Cualquier otro sitio, correo o teléfono se entrega a otra aplicación, para que la app no
 * se convierta en un navegador general. Es Java puro para poder probarla sin emulador.
 */
public final class UrlPolicy {

    private UrlPolicy() {
    }

    /** {@code true} si {@code url} pertenece al mismo sitio que {@code base}. */
    public static boolean esInterna(String base, String url) {
        if (url == null || url.isEmpty()) {
            return false;
        }
        String minuscula = url.toLowerCase(Locale.ROOT);
        if (minuscula.startsWith("about:") || minuscula.startsWith("blob:") || minuscula.startsWith("data:")) {
            return true;
        }
        try {
            URI b = new URI(base);
            URI u = new URI(url);
            if (u.getScheme() == null || u.getHost() == null) {
                return false;
            }
            return u.getScheme().equalsIgnoreCase(b.getScheme())
                    && u.getHost().equalsIgnoreCase(b.getHost())
                    && puerto(u) == puerto(b);
        } catch (Exception e) {
            return false;
        }
    }

    /** {@code true} si la dirección se puede abrir en el WebView o en otra app (no {@code javascript:} ni {@code file:}). */
    public static boolean esPermitida(String url) {
        if (url == null) {
            return false;
        }
        String m = url.toLowerCase(Locale.ROOT);
        return m.startsWith("https:") || m.startsWith("http:") || m.startsWith("mailto:") || m.startsWith("tel:")
                || m.startsWith("about:") || m.startsWith("blob:") || m.startsWith("data:");
    }

    private static int puerto(URI u) {
        if (u.getPort() != -1) {
            return u.getPort();
        }
        return "http".equalsIgnoreCase(u.getScheme()) ? 80 : 443;
    }
}
