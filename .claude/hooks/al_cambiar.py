"""Después de cada cambio a index.html: renueva la firma del código y ejecuta las pruebas rápidas.

Claude Code lo llama solo y le pasa el cambio por la entrada estándar. Si una prueba falla, sale con
código 2, y Claude recibe el error para corregirlo antes de seguir.
"""
import base64
import hashlib
import json
import pathlib
import re
import subprocess
import sys

RAIZ = pathlib.Path(__file__).resolve().parents[2]
PAGINA = RAIZ / "index.html"
RAPIDAS = ["pruebas/test_escribir.py", "pruebas/test_seguridad.py"]


def renovar_firma():
    texto = PAGINA.read_text(encoding="utf-8")
    codigo = re.search(r"<script>(.*?)</script>", texto, re.S).group(1)
    firma = base64.b64encode(hashlib.sha256(codigo.encode("utf-8")).digest()).decode()
    nuevo = re.sub(r"script-src 'sha256-[^']+'", f"script-src 'sha256-{firma}'", texto, count=1)
    if nuevo != texto:
        PAGINA.write_text(nuevo, encoding="utf-8", newline="\n")


def main():
    cambio = json.load(sys.stdin).get("tool_input", {}).get("file_path", "")
    if not cambio or pathlib.Path(cambio).resolve() != PAGINA:
        return 0
    renovar_firma()
    orden = [sys.executable, "-m", "pytest", "-x", "-q", "--tb=short", *RAPIDAS]
    r = subprocess.run(orden, cwd=RAIZ, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode:
        print("Las pruebas fallan con este cambio:\n" + r.stdout[-3000:], file=sys.stderr)
        return 2
    print(r.stdout.strip().splitlines()[-1])
    return 0


if __name__ == "__main__":
    sys.exit(main())
