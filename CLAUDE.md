# Notas

Una aplicación de notas en un solo archivo, `index.html`. Se abre en el navegador, pesa cerca de 0,1 MB
y se guarda sola.

## Reglas

1. Un solo archivo: sin dependencias, sin pasos de construcción y sin pedir nada a internet.
2. La persona nunca tiene que pensar en guardar. Un cambio que pueda perder una nota no entra.
3. Las pruebas van primero y tienen que fallar antes de tocar el código. Están en `pruebas/`.
4. El código se detiene en dos momentos hasta que la persona decida: con las pruebas en rojo y antes del commit.
5. Todo se puede hacer con el teclado y con un lector de pantalla.
6. La página solo ejecuta el código que coincide con la firma de su política de seguridad. El hook la
   renueva con cada cambio; a mano, la prueba `test_la_firma_del_codigo_esta_al_dia` dice cuál es.
7. Nombres, comentarios y textos en español.

## Cómo se trabaja

La skill `metodo` lleva los 8 pasos. Al terminar un cambio grande, los agentes de `.claude/agents/` lo
revisan a la vez, cada uno con una sola pregunta. Un hallazgo se convierte primero en una prueba en rojo.
