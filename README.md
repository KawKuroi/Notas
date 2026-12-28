<h1 align="center">Notas</h1>

<p align="center">
  Una página web súper sencilla para escribir de todo: ideas, listas, apuntes.<br>
  Se descarga, se abre y listo. Se guarda sola y funciona sin internet.
</p>

<p align="center">
  <a href="https://kawkuroi.github.io/Notas/"><b>Abrir Notas</b></a>
  &nbsp;&nbsp;&nbsp;
  <a href="#descargarla">Descargarla</a>
  &nbsp;&nbsp;&nbsp;
  <a href="#cómo-se-hizo-con-ia">Cómo se hizo con IA</a>
</p>

<p align="center">
  <a href="https://github.com/KawKuroi/Notas/actions/workflows/pruebas.yml"><img alt="Estado de las pruebas" src="https://github.com/KawKuroi/Notas/actions/workflows/pruebas.yml/badge.svg"></a>
  <a href="LICENSE"><img alt="Licencia MIT" src="https://img.shields.io/badge/licencia-MIT-1d1d1f"></a>
</p>

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/oscura.png">
    <img alt="Una nota de viaje con dos tareas hechas y dos por hacer" src="docs/clara.png" width="860">
  </picture>
</p>

Toda la app es un archivo HTML de 0,1 MB. No hay que instalar nada ni crear una cuenta, y no hay botón de guardar.

## Cómo se usa

<p align="center">
  <img alt="Se escribe una barra, se elige Tareas, se anotan tres y al marcar la primera baja al final" src="docs/demo.gif" width="720">
</p>

Con `/` se abre el menú de bloques. También hay atajos, al comienzo de una línea y con un espacio después: `#` para
un título, `-` para una lista, `[]` para una tarea, `>` para una cita. Las imágenes se pegan con Ctrl+V.

### Descargarla

Abre [index.html](index.html), haz clic en **Download raw file** y abre el archivo con Edge o Chrome. Funciona
igual, sin conexión.

### Dónde quedan las notas

En tu navegador y sin cifrar. La app no las envía a ningún lado. Si borras los datos del navegador, se borran
también: para tener una copia, elige una carpeta de respaldo con **Elegir carpeta**.

## Cómo se hizo con IA

La hice con [Claude Code](https://claude.com/claude-code) y un método de 8 pasos. En dos de ellos la IA se detiene
hasta que yo decida: cuando las pruebas ya están escritas y antes de guardar el cambio. Al final, cinco agentes la
revisaron por separado, y cada fallo que encontraron quedó como una prueba. Hoy son 61.

Lo que usa Claude Code está aquí, para que lo puedas copiar:

| Archivo | Para qué sirve |
|---|---|
| [`CLAUDE.md`](CLAUDE.md) | Las reglas del proyecto |
| [`.claude/skills/metodo`](.claude/skills/metodo/SKILL.md) | Los 8 pasos y las dos paradas |
| [`.claude/agents`](.claude/agents) | Los revisores: seguridad, accesibilidad, datos, rendimiento y uso en web |
| [`.claude/hooks`](.claude/hooks/al_cambiar.py) | Ejecuta las pruebas rápidas después de cada cambio |

## Cambiarla a tu gusto

```
git clone https://github.com/KawKuroi/Notas.git
cd Notas
pip install -r pruebas/requirements.txt
claude
```

Pídele el cambio en una frase, por ejemplo: "Muéstrame cuántas tareas llevo". Si la editas a mano, `pytest pruebas`
te dice si algo se rompió (fuera de Windows, ejecuta antes `playwright install chromium`).

## Licencia

[MIT](LICENSE). Puedes usarla, cambiarla y compartirla.
