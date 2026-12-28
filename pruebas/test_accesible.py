"""Accesible: todo se puede hacer con el teclado y un lector de pantalla se entera."""
from playwright.sync_api import expect


def test_una_tarea_se_marca_con_el_teclado(notas):
    notas.escribir("[] pan")
    notas.tecla("Control+Enter")
    assert notas.editor.locator("li[data-hecho=si]").count() == 1


def test_el_lector_de_pantalla_sabe_que_la_hoja_es_para_escribir(notas):
    assert notas.pagina.get_by_role("textbox", name="Nota", exact=True).count() == 1


def test_el_lector_de_pantalla_oye_la_opcion_elegida_del_menu(notas):
    notas.escribir("/")
    notas.pagina.locator("#menu-bloques .opcion").first.wait_for()
    notas.tecla("ArrowDown")
    anunciada = notas.editor.get_attribute("aria-activedescendant")
    assert anunciada, "el editor no dice cuál opción está elegida"
    assert notas.pagina.locator(f"#{anunciada}").get_attribute("aria-selected") == "true"


def test_escape_cierra_el_panel_y_devuelve_el_foco(notas):
    notas.pagina.locator("#btn-notas").click()
    notas.tecla("Escape")
    assert notas.pagina.locator("#panel-notas").is_hidden()
    assert notas.pagina.evaluate("document.activeElement.id") == "btn-notas"

ENFOCADO = "document.activeElement.getAttribute('aria-label') || document.activeElement.id"


def test_se_puede_salir_de_la_hoja_con_el_teclado(notas):
    notas.escribir("hola")
    notas.tecla("Escape", "Shift+Tab")
    assert notas.pagina.evaluate("document.activeElement.id") == "btn-ajustes"
    assert notas.texto().strip() == "hola"


def test_tab_con_texto_elegido_lleva_al_formato_y_no_lo_borra(notas):
    notas.escribir("hola mundo")
    notas.tecla("Control+a")
    expect(notas.pagina.locator("#burbuja")).to_be_visible()
    notas.tecla("Tab")
    assert notas.texto().strip() == "hola mundo"
    assert notas.pagina.evaluate(ENFOCADO) == "Negrita"
    notas.tecla("Enter")
    assert notas.editor.locator("b").inner_text() == "hola mundo"
    notas.tecla("Escape")
    expect(notas.editor).to_be_focused()


def test_el_lector_de_pantalla_distingue_una_tarea_hecha(notas):
    notas.escribir("[] pan")
    notas.tecla("Enter")
    notas.escribir("leche")
    notas.editor.locator("li").first.click(position={"x": 8, "y": 12})
    cdp = notas.pagina.context.new_cdp_session(notas.pagina)
    arbol = cdp.send("Accessibility.getFullAXTree")["nodes"]
    dicho = " ".join(str(nodo.get("name", {}).get("value", "")) for nodo in arbol if not nodo.get("ignored"))
    assert "Hecha:" in dicho
    assert "Pendiente:" in dicho


def test_con_contraste_alto_se_ve_la_opcion_elegida(notas):
    notas.pagina.emulate_media(forced_colors="active")
    notas.escribir("/")
    elegida = notas.pagina.locator('#menu-bloques [aria-selected="true"]')
    expect(elegida).to_have_css("outline-style", "solid")
    expect(notas.pagina.locator("#menu-bloques")).to_have_css("border-top-style", "solid")


def test_nueva_nota_cabe_con_la_pagina_ampliada(notas):
    for i in range(4):
        notas.nueva(f"Nota {i}", f"texto {i}")
    notas.pagina.set_viewport_size({"width": 683, "height": 312})  # un portátil al 200 %
    notas.pagina.locator("#btn-notas").click()
    caja = notas.pagina.locator("#nueva-nota").bounding_box()
    assert caja["y"] + caja["height"] <= 312


def test_cancelar_o_eliminar_no_pierde_el_foco(notas):
    notas.nueva("Una", "primera")
    notas.nueva("Otra", "segunda")
    notas.pagina.locator("#btn-notas").click()
    notas.pagina.get_by_role("button", name="Eliminar Una").click()
    notas.pagina.get_by_role("button", name="Cancelar").click()
    assert notas.pagina.evaluate(ENFOCADO) == "Eliminar Una"
    notas.pagina.get_by_role("button", name="Eliminar Una").click()
    notas.pagina.locator(".confirmar").get_by_role("button", name="Eliminar", exact=True).click()
    expect(notas.pagina.locator("#buscar")).to_be_focused()
    expect(notas.pagina.locator("#aviso")).to_have_text("Eliminada: Una")


def test_alt_enter_abre_el_enlace(notas):
    notas.pagina.context.route("**/ejemplo.com/**", lambda ruta: ruta.abort())
    notas.pegar('ver <a href="https://ejemplo.com/">sitio</a>', "ver sitio")
    notas.tecla("ArrowLeft")
    with notas.pagina.context.expect_page():
        notas.tecla("Alt+Enter")
