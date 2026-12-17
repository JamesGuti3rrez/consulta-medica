package pe.consultamedica.pacientevirtual;

import static org.junit.Assert.assertFalse;
import static org.junit.Assert.assertTrue;

import org.junit.Test;

/** Pruebas unitarias (JVM, sin emulador) de la regla que decide qué se abre dentro de la app. */
public class UrlPolicyTest {

    private static final String BASE = "https://consulta-medica-c51w.onrender.com/";

    @Test
    public void paginasDelMismoSitioSeQuedanEnLaApp() {
        assertTrue(UrlPolicy.esInterna(BASE, "https://consulta-medica-c51w.onrender.com/simulacion.html?especialidad=pediatria"));
        assertTrue(UrlPolicy.esInterna(BASE, "https://CONSULTA-MEDICA-C51W.onrender.com/index.html#top"));
        assertTrue(UrlPolicy.esInterna(BASE, "https://consulta-medica-c51w.onrender.com:443/panel-doctor.html"));
    }

    @Test
    public void otrosSitiosSeAbrenFuera() {
        assertFalse(UrlPolicy.esInterna(BASE, "https://www.google.com/"));
        assertFalse(UrlPolicy.esInterna(BASE, "https://consulta-medica-c51w.onrender.com.evil.example/"));
        assertFalse(UrlPolicy.esInterna(BASE, "https://otro.onrender.com/"));
    }

    @Test
    public void cambiarEsquemaOPuertoEsOtroSitio() {
        assertFalse(UrlPolicy.esInterna(BASE, "http://consulta-medica-c51w.onrender.com/"));
        assertFalse(UrlPolicy.esInterna(BASE, "https://consulta-medica-c51w.onrender.com:8443/"));
        String local = "http://127.0.0.1:3100/";
        assertTrue(UrlPolicy.esInterna(local, "http://127.0.0.1:3100/simulacion.html"));
        assertFalse(UrlPolicy.esInterna(local, "http://127.0.0.1:3200/"));
    }

    @Test
    public void correoYTelefonoNoSonInternos() {
        assertFalse(UrlPolicy.esInterna(BASE, "mailto:soporte@example.com"));
        assertFalse(UrlPolicy.esInterna(BASE, "tel:+51999999999"));
        assertTrue(UrlPolicy.esPermitida("mailto:soporte@example.com"));
        assertTrue(UrlPolicy.esPermitida("tel:+51999999999"));
    }

    @Test
    public void esquemasPeligrososNoSeAbren() {
        assertFalse(UrlPolicy.esPermitida("javascript:alert(1)"));
        assertFalse(UrlPolicy.esPermitida("file:///data/data/pe.consultamedica.pacientevirtual/"));
        assertFalse(UrlPolicy.esPermitida("intent://scan/#Intent;scheme=zxing;end"));
        assertFalse(UrlPolicy.esPermitida(null));
    }

    @Test
    public void direccionesInvalidasNoSonInternas() {
        assertFalse(UrlPolicy.esInterna(BASE, null));
        assertFalse(UrlPolicy.esInterna(BASE, ""));
        assertFalse(UrlPolicy.esInterna(BASE, "no es una url"));
        assertTrue(UrlPolicy.esInterna(BASE, "about:blank"));
    }
}
