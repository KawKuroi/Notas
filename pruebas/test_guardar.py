"""Guardar: que nada de lo escrito se pierda, y encontrarlo después."""
import re

from playwright.sync_api import expect

from conftest import RAIZ, Notas

# El navegador trae un disco privado para cada sitio. Aquí hace de carpeta elegida por la persona.
CARPETA_DE_PRUEBA = "window.showDirectoryPicker = () => navigator.storage.getDirectory()"

LEER_CARPETA = """async () => {
  const raiz = await navigator.storage.getDirectory();
  const hay = {};
  for await (const [nombre, m] of (await raiz.getDirectoryHandle('notas')).entries())
    hay[nombre] = await (await m.getFile()).text();
  return hay;
}"""


def test_lo_escrito_sigue_ahi_al_recargar(notas):
    notas.escribir("comprar pan")
    notas.esperar_guardado("comprar pan")
    notas.recargar()
    assert notas.texto().strip() == "comprar pan"


def test_cerrar_enseguida_no_pierde_la_ultima_palabra(notas):
    notas.escribir("sin esperar")
    notas.recargar()
    assert notas.texto().strip() == "sin esperar"


def test_abierta_con_doble_clic_tambien_guarda(contexto):
    suelta = Notas(contexto.new_page(), (RAIZ / "index.html").as_uri()).abrir()
    suelta.escribir("sin servidor")
    suelta.esperar_guardado("sin servidor")
    suelta.recargar()
    assert suelta.texto().strip() == "sin servidor"


def test_marcar_una_tarea_y_cerrar_enseguida_no_la_pierde(notas):
    notas.escribir("[] pagar la luz")
    notas.esperar_guardado("pagar la luz")
    notas.editor.locator("li").click(position={"x": 8, "y": 12})
    notas.recargar()
    assert notas.editor.locator("li[data-hecho=si]").count() == 1


def test_dos_pestanas_no_se_pisan(abrir):
    primera = abrir()
    primera.escribir("inicio")
    primera.esperar_guardado("inicio")
    segunda = abrir()

    primera.pagina.bring_to_front()
    primera.escribir(" desde la primera")
    primera.esperar_guardado("desde la primera")

    segunda.pagina.bring_to_front()
    segunda.pagina.wait_for_timeout(300)
    segunda.tecla("Control+End")
    segunda.escribir(" y desde la segunda")
    segunda.esperar_guardado("desde la segunda")

    final = segunda.guardadas()[0]["html"].replace("&nbsp;", " ")
    assert "desde la primera" in final
    assert "desde la segunda" in final


def test_si_dos_pestanas_escriben_a_la_vez_quedan_las_dos_versiones(abrir):
    primera = abrir()
    primera.escribir("inicio")
    primera.esperar_guardado("inicio")
    segunda = abrir()
    # Las dos cambian la nota antes de que ninguna alcance a guardar.
    for pestana, texto in ((primera, "version uno"), (segunda, "version dos")):
        pestana.pagina.evaluate(
            "t => { document.execCommand('selectAll'); document.execCommand('insertText', false, t); }", texto
        )
    primera.esperar_guardado("version uno")
    segunda.esperar_guardado("version dos")
    segunda.pagina.wait_for_timeout(300)
    guardado = " ".join(nota["html"] for nota in segunda.guardadas())
    assert "version uno" in guardado
    assert "version dos" in guardado
    assert len(segunda.guardadas()) == 2


def test_una_nota_eliminada_desaparece_de_la_otra_pestana(abrir):
    primera = abrir()
    primera.escribir("para borrar")
    primera.esperar_guardado("para borrar")
    segunda = abrir()
    primera.pagina.locator("#btn-notas").click()
    primera.pagina.get_by_role("button", name="Eliminar").click()
    primera.pagina.locator(".confirmar").get_by_role("button", name="Eliminar").click()
    expect(segunda.editor).not_to_contain_text("para borrar")
    assert primera.guardadas() == []


def test_la_carpeta_de_respaldo_devuelve_las_notas(contexto, abrir):
    contexto.add_init_script(CARPETA_DE_PRUEBA)
    notas = abrir()
    notas.escribir("con respaldo")
    notas.pagina.locator("#btn-carpeta").click()
    expect(notas.pagina.locator("#estado")).to_have_text(re.compile("^Guardado"))
    archivos = notas.pagina.evaluate(LEER_CARPETA)
    assert len(archivos) == 1
    assert "con respaldo" in next(iter(archivos.values()))

    # Se borran los datos del navegador, pero la carpeta sigue.
    notas.pagina.goto("about:blank")
    notas.abrir()
    notas.pagina.evaluate("""() => new Promise((ok) => {
      localStorage.clear();
      const abrir = indexedDB.open('notas');
      abrir.onsuccess = () => {
        const db = abrir.result;
        const t = db.transaction(['notas', 'kv'], 'readwrite');
        t.objectStore('notas').clear();
        t.objectStore('kv').clear();
        t.oncomplete = () => { db.close(); ok(); };
      };
    })""")
    contexto.new_page().goto(notas.direccion)
    otra = Notas(contexto.pages[-1], notas.direccion)
    notas.pagina.close()
    otra.pagina.locator("#btn-carpeta").click()
    expect(otra.editor).to_contain_text("con respaldo")


def test_eliminar_pregunta_antes(notas):
    notas.escribir("importante")
    notas.esperar_guardado("importante")
    notas.pagina.locator("#btn-notas").click()
    notas.pagina.get_by_role("button", name="Eliminar").click()
    assert len(notas.guardadas()) == 1
    notas.pagina.get_by_role("button", name="Cancelar").click()
    assert "importante" in notas.guardadas()[0]["html"]


def test_buscar_no_distingue_tildes(notas):
    notas.escribir("La reunión del miércoles")
    notas.esperar_guardado("miércoles")
    notas.pagina.locator("#btn-notas").click()
    notas.escribir("reunion")
    assert "reunión" in notas.pagina.locator("#lista-notas .detalle").inner_text()


def test_buscar_no_pega_las_palabras_de_dos_lineas(notas):
    notas.escribir("comprar pan")
    notas.tecla("Enter")
    notas.escribir("llamar a Ana")
    notas.esperar_guardado("llamar a Ana")
    notas.pagina.locator("#btn-notas").click()
    notas.escribir("comprar")
    assert "pan llamar" in notas.pagina.locator("#lista-notas .detalle").inner_text()

CARPETA_LENTA = """
  const crear = FileSystemFileHandle.prototype.createWritable;
  FileSystemFileHandle.prototype.createWritable = async function (...a) {
    await new Promise((r) => setTimeout(r, 400));
    return crear.apply(this, a);
  };
"""

# Al reabrir el navegador, la carpeta pide permiso otra vez.
CARPETA_SIN_PERMISO = """
  FileSystemHandle.prototype.queryPermission = async () => 'prompt';
  FileSystemHandle.prototype.requestPermission = async () => 'granted';
"""


def test_cerrar_una_pestana_enseguida_con_otra_abierta_no_pierde_la_frase(abrir):
    primera = abrir()
    primera.escribir("inicio")
    primera.esperar_guardado("inicio")
    segunda = abrir()
    # Se cierra sin que la base alcance a guardar: la frase solo queda en la red de seguridad.
    primera.pagina.evaluate("() => { IDBDatabase.prototype.transaction = () => { throw new Error('ya se fue'); }; }")
    primera.escribir(" ULTIMA FRASE")
    primera.pagina.goto("about:blank")

    segunda.pagina.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
    segunda.escribir("X")
    segunda.esperar_guardado("X")
    segunda.recargar()
    segunda.pagina.wait_for_timeout(300)
    assert "ULTIMA FRASE" in " ".join(nota["html"] for nota in segunda.guardadas()).replace("&nbsp;", " ")


def test_una_pestana_sin_tocar_no_devuelve_la_nota_a_una_version_vieja(contexto, abrir):
    contexto.add_init_script("delete window.BroadcastChannel")  # como si el aviso no llegara
    primera = abrir()
    primera.escribir("inicio")
    primera.esperar_guardado("inicio")
    segunda = abrir()
    primera.escribir(" y lo de hoy")
    primera.esperar_guardado("lo de hoy")
    segunda.pagina.evaluate("""() => {
      Object.defineProperty(document, 'visibilityState', { value: 'hidden', configurable: true });
      document.dispatchEvent(new Event('visibilitychange'));
    }""")
    segunda.pagina.wait_for_timeout(400)
    assert len(primera.guardadas()) == 1
    assert "lo de hoy" in primera.guardadas()[0]["html"]


def test_una_nota_muy_pesada_tampoco_pierde_lo_ultimo(notas):
    notas.pagina.on("dialog", lambda aviso: aviso.accept())
    notas.editor.evaluate(
        "() => document.execCommand('insertHTML', false, `<img src=\"data:image/png;base64,${'A'.repeat(6e6)}\">`)"
    )
    notas.esperar_guardado("AAAA")
    notas.tecla("Control+End")
    notas.escribir("ultimo")
    notas.recargar()
    assert "ultimo" in notas.texto()


def test_una_nota_eliminada_durante_el_respaldo_no_vuelve(contexto, abrir):
    contexto.add_init_script(CARPETA_DE_PRUEBA + ";" + CARPETA_LENTA)
    notas = abrir()
    notas.nueva("Una", "se queda")
    notas.nueva("Otra", "se va")
    notas.pagina.locator("#btn-carpeta").click()
    notas.pagina.wait_for_timeout(200)
    notas.eliminar("Otra")
    notas.pagina.wait_for_timeout(2800)
    assert [nota["nombre"] for nota in notas.guardadas()] == ["Una"]
    assert not any("se va" in archivo for archivo in notas.pagina.evaluate(LEER_CARPETA).values())


def test_dos_pestanas_eliminan_y_ninguna_nota_vuelve_de_la_carpeta(contexto, abrir):
    contexto.add_init_script(CARPETA_DE_PRUEBA + ";" + CARPETA_SIN_PERMISO)
    primera = abrir()
    for nombre in ("Uno", "Dos", "Tres"):
        primera.nueva(nombre, f"texto {nombre}")
    primera.pagina.locator("#btn-carpeta").click()
    expect(primera.pagina.locator("#estado")).to_have_text(re.compile("^Guardado"))
    primera.recargar()
    segunda = abrir()
    primera.eliminar("Uno")
    segunda.eliminar("Dos")
    for pestana in (primera, segunda):
        pestana.pagina.locator("#btn-carpeta").click()
        expect(pestana.pagina.locator("#estado")).to_have_text(re.compile("^Guardado"))
    assert [nota["nombre"] for nota in primera.guardadas()] == ["Tres"]


def test_un_archivo_raro_en_la_carpeta_no_frena_el_respaldo(contexto, abrir):
    contexto.add_init_script(CARPETA_DE_PRUEBA)
    notas = abrir()
    notas.escribir("mi nota")
    notas.pagina.evaluate("""async () => {
      const dir = await (await navigator.storage.getDirectory()).getDirectoryHandle('notas', { create: true });
      const raros = {
        'a.html': '<meta name="nota-id" content="a/b"><main id="notas">rara</main>',
        'b.html': '<meta name="nota-id" content="b1"><main id="notas"><form><input name="tagName">otra</form></main>',
        'c.html': '<meta name="nota-id" content="c1"><main id="notas">una buena</main>',
      };
      for (const [nombre, texto] of Object.entries(raros)) {
        const w = await (await dir.getFileHandle(nombre, { create: true })).createWritable();
        await w.write(texto);
        await w.close();
      }
    }""")
    notas.pagina.locator("#btn-carpeta").click()
    expect(notas.pagina.locator("#estado")).to_have_text(re.compile("^Guardado"))
    assert any("mi nota" in archivo for archivo in notas.pagina.evaluate(LEER_CARPETA).values())
    guardadas = {nota["id"]: nota["html"] for nota in notas.guardadas()}
    assert guardadas.get("c1") == "una buena"
    assert "a/b" not in guardadas


def test_si_no_se_puede_guardar_se_ve_y_se_anuncia(notas):
    notas.pagina.set_viewport_size({"width": 640, "height": 700})  # una ventana normal al 200 %
    notas.pagina.evaluate("""() => {
      const poner = IDBObjectStore.prototype.put;
      IDBObjectStore.prototype.put = function (...a) { const p = poner.apply(this, a); this.transaction.abort(); return p; };
    }""")
    notas.escribir("no cabe")
    expect(notas.pagina.locator("#estado")).to_contain_text("No se pudo guardar")
    expect(notas.pagina.locator("#estado")).to_be_visible()
    expect(notas.pagina.locator("#aviso")).to_contain_text("No se pudo guardar")

BASE_LENTA_AL_LEER = """() => {
  const abrir = IDBDatabase.prototype.transaction;
  IDBDatabase.prototype.transaction = function (almacen, modo, ...resto) {
    const paso = abrir.call(this, almacen, modo, ...resto);
    if (almacen === 'notas' && modo === 'readonly') {
      Object.defineProperty(paso, 'oncomplete', { set(f) { paso.addEventListener('complete', () => setTimeout(f, 2000)); } });
    }
    return paso;
  };
  document.dispatchEvent(new Event('visibilitychange'));
}"""


def test_ponerse_al_dia_no_quita_lo_que_se_guarda_mientras_tanto(notas):
    notas.nueva("Vieja", "la de antes")
    notas.pagina.evaluate(BASE_LENTA_AL_LEER)
    notas.nueva("Nueva", "recien escrita")
    notas.eliminar("Vieja")
    notas.pagina.wait_for_timeout(2300)
    assert "recien escrita" in notas.texto()
    notas.pagina.locator("#btn-notas").click()
    expect(notas.pagina.locator("#lista-notas .nombre")).to_have_text(["Nueva"])

def test_le_pide_al_navegador_que_no_borre_las_notas(contexto, abrir):
    """Si falta espacio, el navegador puede borrar lo que guardan las páginas. Se pide una vez, al guardar."""
    contexto.add_init_script(
        "window.pedidos = 0; navigator.storage.persist = () => { window.pedidos++; return Promise.resolve(true); };"
    )
    notas = abrir()
    assert notas.pagina.evaluate("window.pedidos") == 0
    notas.escribir("primera")
    notas.esperar_guardado("primera")
    notas.escribir(" segunda")
    notas.esperar_guardado("primera segunda")
    assert notas.pagina.evaluate("window.pedidos") == 1


def test_quien_escribe_sin_parar_tambien_queda_guardado(notas):
    notas.pagina.evaluate("window.reloj = setInterval(() => document.execCommand('insertText', false, 'x'), 100)")
    notas.pagina.wait_for_timeout(4500)
    guardadas = notas.guardadas()
    notas.pagina.evaluate("clearInterval(window.reloj)")
    assert any("xxx" in nota["html"] for nota in guardadas)
