"""Escribir: atajos, menú de bloques, tareas y deshacer."""
import pytest
from playwright.sync_api import expect


@pytest.mark.parametrize(
    "atajo, etiqueta",
    [
        ("# ", "h2"),
        ("## ", "h3"),
        ("- ", "ul"),
        ("1. ", "ol"),
        ("[] ", "ul.tareas"),
        ("``` ", "pre"),
        ("> ", "blockquote"),
    ],
)
def test_un_atajo_al_comienzo_de_la_linea_cambia_el_bloque(notas, atajo, etiqueta):
    notas.escribir(atajo + "hola")
    assert "hola" in notas.editor.locator(etiqueta).inner_text()


def test_la_barra_abre_el_menu_y_enter_pone_el_bloque(notas):
    notas.escribir("/tit")
    notas.pagina.locator("#menu-bloques .opcion").first.wait_for()
    notas.tecla("Enter")
    notas.escribir("Compras")
    assert notas.editor.locator("h2").inner_text() == "Compras"
    assert "/" not in notas.texto()


def test_las_comillas_invertidas_dejan_codigo_y_se_sale_de_el(notas):
    notas.escribir("usa `pip` siempre")
    assert notas.editor.locator("code").inner_text() == "pip"
    assert notas.texto().strip() == "usa pip siempre"


def test_enter_en_la_ultima_linea_vacia_sale_del_codigo(notas):
    notas.escribir("``` ")
    notas.escribir("a = 1")
    notas.tecla("Enter", "Enter")
    notas.escribir("ya es texto")
    assert notas.editor.locator("pre").inner_text().strip() == "a = 1"


def test_una_tarea_hecha_baja_al_final(notas):
    notas.escribir("[] pan")
    notas.tecla("Enter")
    notas.escribir("leche")
    notas.editor.locator("li").first.click(position={"x": 8, "y": 12})
    assert notas.editor.locator("li").all_inner_texts() == ["leche", "pan"]
    assert notas.editor.locator("li[data-hecho=si]").inner_text() == "pan"


def test_la_barra_cuenta_las_tareas_hechas(notas):
    avance = notas.pagina.locator("#avance")
    notas.escribir("compras")
    expect(avance).to_be_hidden()
    notas.tecla("Enter")
    notas.escribir("[] pan")
    notas.tecla("Enter")
    notas.escribir("leche")
    expect(avance).to_have_text("0 de 2 tareas")
    notas.editor.locator("li").first.click(position={"x": 8, "y": 12})
    expect(avance).to_have_text("1 de 2 tareas")
    notas.tecla("Control+z")
    expect(avance).to_have_text("0 de 2 tareas")


def test_ctrl_z_deshace_el_separador(notas):
    notas.escribir("antes")
    notas.tecla("Enter")
    notas.escribir("/sep")
    notas.pagina.locator("#menu-bloques .opcion").first.wait_for()
    notas.tecla("Enter")
    assert notas.editor.locator("hr").count() == 1
    notas.tecla("Control+z")
    assert notas.editor.locator("hr").count() == 0
    assert "antes" in notas.texto()


def test_ctrl_z_deshace_una_tarea_marcada_por_error(notas):
    notas.escribir("[] pan")
    notas.tecla("Enter")
    notas.escribir("leche")
    notas.editor.locator("li").first.click(position={"x": 8, "y": 12})
    notas.pagina.wait_for_timeout(500)
    notas.tecla("Control+z")
    assert notas.editor.locator("li[data-hecho=si]").count() == 0
    assert notas.editor.locator("li").all_inner_texts() == ["pan", "leche"]

def test_con_una_sola_tarea_la_cuenta_va_en_singular(notas):
    notas.escribir("[] pan")
    expect(notas.pagina.locator("#avance")).to_have_text("0 de 1 tarea")


def test_los_atajos_funcionan_con_el_teclado_del_telefono(notas):
    """Muchos teclados de Android insertan el espacio sin avisar qué tecla fue."""
    notas.escribir("#")
    notas.pagina.keyboard.insert_text(" ")
    notas.escribir("Compras")
    assert notas.editor.locator("h2").inner_text() == "Compras"


@pytest.mark.parametrize("primera, segunda, clases", [("- uno", "[] dos", ["", "tareas"]), ("[] uno", "- dos", ["tareas", ""])])
def test_una_lista_nueva_no_cambia_la_de_arriba(notas, primera, segunda, clases):
    notas.escribir(primera)
    notas.tecla("Enter", "Enter")
    notas.escribir(segunda)
    listas = notas.editor.locator("ul")
    assert listas.evaluate_all("ls => ls.map((l) => l.className)") == clases
    assert listas.all_inner_texts() == ["uno", "dos"]
    notas.tecla("Enter")
    notas.escribir("tres")
    assert listas.last.locator("li").all_inner_texts() == ["dos", "tres"]


def test_un_toque_que_termina_en_desplazamiento_no_esconde_el_menu_de_formato(notas):
    notas.escribir("hola")
    notas.editor.dispatch_event("pointerdown", {"button": 0, "bubbles": True})
    notas.editor.dispatch_event("pointercancel", {"bubbles": True})
    notas.tecla("Shift+Home")
    expect(notas.pagina.locator("#burbuja")).to_be_visible()
