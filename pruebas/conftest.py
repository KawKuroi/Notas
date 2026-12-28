"""Lo común de las pruebas: un navegador para todas y una página limpia para cada una.

En Windows usan el Edge que ya está instalado. En otro sistema, el Chromium de Playwright.
Con la variable NAVEGADOR se elige otro canal, por ejemplo `chrome`.
"""
import functools
import http.server
import os
import pathlib
import threading

import pytest
from playwright.sync_api import expect, sync_playwright

RAIZ = pathlib.Path(__file__).resolve().parent.parent

# Con el equipo cargado, el disco del navegador puede tardar varios segundos en responder.
ESPERA = 20_000
expect.set_options(timeout=ESPERA)

LEER_BASE = """() => new Promise((ok, mal) => {
  const pedido = indexedDB.open('notas');
  pedido.onerror = () => mal(pedido.error);
  pedido.onsuccess = () => {
    const db = pedido.result;
    const todas = db.transaction('notas').objectStore('notas').getAll();
    todas.onsuccess = () => { db.close(); ok(todas.result); };
    todas.onerror = () => mal(todas.error);
  };
})"""


class Notas:
    """La página abierta, con lo que hacen las pruebas: escribir, pegar y mirar lo guardado."""

    def __init__(self, pagina, direccion):
        self.pagina = pagina
        self.direccion = direccion
        self.editor = pagina.locator("#editor")

    def abrir(self):
        self.pagina.goto(self.direccion)
        expect(self.editor).to_be_focused()
        return self

    def recargar(self):
        self.pagina.reload()
        expect(self.editor).to_be_focused()

    def escribir(self, texto):
        self.pagina.keyboard.type(texto)

    def tecla(self, *teclas):
        for tecla in teclas:
            self.pagina.keyboard.press(tecla)

    def html(self):
        return self.editor.evaluate("e => e.innerHTML.replace(/\\u200b/g, '')")

    def texto(self):
        return self.editor.inner_text().replace("\u200b", "").replace("\u00a0", " ")

    def guardadas(self):
        return self.pagina.evaluate(LEER_BASE)

    def esperar_guardado(self, texto):
        """Espera a que `texto` esté en la base del navegador, no solo en la pantalla."""
        for _ in range(60):
            if any(texto in nota["html"] for nota in self.guardadas()):
                return
            self.pagina.wait_for_timeout(50)
        raise AssertionError(f"No se guardó: {texto!r}")

    def pegar(self, html, texto=""):
        self.editor.evaluate(
            """(e, [html, texto]) => {
              const datos = new DataTransfer();
              datos.setData('text/html', html);
              datos.setData('text/plain', texto);
              e.dispatchEvent(new ClipboardEvent('paste', { clipboardData: datos, bubbles: true, cancelable: true }));
            }""",
            [html, texto],
        )

    def nueva(self, nombre, texto):
        """Crea una nota desde el panel y escribe en ella."""
        self.pagina.locator("#btn-notas").click()
        self.pagina.locator("#nueva-nota").click()
        expect(self.pagina.locator("#lista-notas input")).to_be_focused()
        self.escribir(nombre)
        self.tecla("Enter")
        expect(self.editor).to_be_focused()
        self.escribir(texto)
        self.esperar_guardado(texto)

    def eliminar(self, nombre):
        self.pagina.locator("#btn-notas").click()
        self.pagina.get_by_role("button", name=f"Eliminar {nombre}", exact=True).click()
        self.pagina.locator(".confirmar").get_by_role("button", name="Eliminar", exact=True).click()

    def soltar(self, html, texto):
        """Arrastra algo desde fuera y lo suelta en la hoja, como lo hace el navegador."""
        caja = self.editor.bounding_box()
        punto = {"x": caja["x"] + 80, "y": caja["y"] + 60}
        datos = {
            "items": [
                {"mimeType": "text/plain", "data": texto},
                {"mimeType": "text/html", "data": html},
            ],
            "dragOperationsMask": 1,
        }
        cdp = self.pagina.context.new_cdp_session(self.pagina)
        for tipo in ("dragEnter", "dragOver", "drop"):
            cdp.send("Input.dispatchDragEvent", {"type": tipo, "data": datos, **punto})
        cdp.detach()


class Servidor:
    """Un servidor local que anota lo que le piden."""

    def __init__(self, carpeta):
        self.pedidos = []
        pedidos = self.pedidos

        class Manejador(http.server.SimpleHTTPRequestHandler):
            def log_request(self, *_):
                pedidos.append(self.path)

            def log_message(self, *_):
                pass

        self.http = http.server.ThreadingHTTPServer(
            ("127.0.0.1", 0), functools.partial(Manejador, directory=str(carpeta))
        )
        self.direccion = f"http://127.0.0.1:{self.http.server_port}"
        threading.Thread(target=self.http.serve_forever, daemon=True).start()


@pytest.fixture(scope="session")
def navegador():
    canal = os.environ.get("NAVEGADOR") or ("msedge" if os.name == "nt" else None)
    with sync_playwright() as p:
        abierto = p.chromium.launch(channel=canal)
        yield abierto
        abierto.close()


@pytest.fixture(scope="session")
def sitio():
    servidor = Servidor(RAIZ)
    yield servidor
    servidor.http.shutdown()


@pytest.fixture
def de_fuera(tmp_path):
    """Otro sitio cualquiera de internet: no debería recibir nada."""
    servidor = Servidor(tmp_path)
    yield servidor
    servidor.http.shutdown()


@pytest.fixture
def contexto(navegador):
    nuevo = navegador.new_context(viewport={"width": 1280, "height": 800}, locale="es-CO")
    nuevo.set_default_timeout(ESPERA)
    yield nuevo
    nuevo.close()


@pytest.fixture
def abrir(contexto, sitio):
    """Abre otra pestaña con la página, en el mismo navegador."""
    return lambda: Notas(contexto.new_page(), f"{sitio.direccion}/index.html").abrir()


@pytest.fixture
def notas(abrir):
    abierta = abrir()
    errores = []
    abierta.pagina.on("pageerror", lambda e: errores.append(str(e)))
    yield abierta
    assert not errores, f"La página lanzó errores: {errores}"
