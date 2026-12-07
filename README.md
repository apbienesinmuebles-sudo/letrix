# Letrix

Juegos educativos para repasar de 1° de primaria a 3° de secundaria, organizados por los campos formativos de los programas sintéticos de la SEP. Sin registro, sin publicidad y sin enviar datos de los alumnos.

**Jugar:** https://apbienesinmuebles-sudo.github.io/letrix/

## Qué incluye

- 28 bloques en 4 fases (Fase 3: 1° y 2°; Fase 4: 3° y 4°; Fase 5: 5° y 6°; Fase 6: secundaria), con 788 reactivos, 156 situaciones de aplicación y ejercicios de matemáticas que se generan al momento (pictogramas, tablas de datos, fracciones con tiras, decimales, medición y más).
- 10 niveles por bloque, del más fácil al más difícil, con 3 vidas por nivel. Al perderlas, el nivel reinicia con preguntas distintas; cada dispositivo recuerda lo que ya salió para no repetirlo.
- Perfiles sin correo, lectura en voz alta, tarjetas «Aprende», «Repasar errores», pantalla de Progreso con reporte para copiar o imprimir, insignias, reto del día, Duelo en el salón y guía de uso.
- App instalable que funciona sin conexión en Android, iPhone, iPad y computadoras.

## Estructura

| Ruta | Qué es |
| --- | --- |
| `index.html` | La app ya construida (no se edita a mano) |
| `contenido/bloques.json` | Todos los reactivos, situaciones y tarjetas |
| `fuente/plantilla.html` | Código de la app; `__BLOCKS__` se reemplaza con el contenido |
| `herramientas/construir.py` | Valida el contenido y genera `index.html` |
| `pruebas/prueba_completa.py` | Prueba automática en un navegador |
| `pruebas/prueba_generadores.py` | Revisa miles de ejercicios de matemáticas y arma todos los niveles de contenido |
| `sw.js`, `manifest.webmanifest`, íconos | Funcionamiento como app instalable y sin conexión |
| `fonts/` | Tipografías Baloo 2 y Nunito con su licencia |

## Cómo editar el contenido

Cada bloque de `contenido/bloques.json` tiene:

- `it`: reactivos con la forma `["Respuesta", "Pista o definición", dificultad]`, donde la dificultad es 1 (básica), 2 (intermedia) o 3 (avanzada). En los bloques de inglés la pista es la traducción.
- `x`: situaciones para aplicar lo aprendido, con la forma `["Respuesta que ya existe en it", "Situación o pregunta"]`.
- `cards`: solo en Matemáticas, tarjetas de conceptos `["Concepto", "Explicación"]`.

Si la pista contiene la respuesta, el juego la oculta automáticamente con `____`.

Después de editar:

```
python3 herramientas/construir.py
```

El script se detiene y explica el problema si falta un campo, hay una respuesta repetida o una situación usa una respuesta que no existe. Antes de publicar, cambia la versión en la primera línea de `sw.js` (por ejemplo `letrix-v6`) para que las apps instaladas se actualicen.

## Pruebas

```
pip install playwright
python3 -m playwright install chromium
python3 pruebas/prueba_completa.py
python3 pruebas/prueba_generadores.py
```

La primera juega 40 niveles completos y revisa bienvenida, preguntas sin repetir, repaso de errores, tarjetas, progreso, ajustes, perfiles, respaldo y juegos libres. La segunda genera 400 ejercicios por cada escalón de matemáticas (4 fases × 10 escalones) y comprueba que la respuesta esté entre las opciones, que no haya opciones repetidas, que los niveles de escribir reciban números enteros y que haya variedad; además arma todos los niveles de todos los bloques de contenido.

## Privacidad

Letrix no pide correo ni contraseña, no tiene servidor propio, analítica ni publicidad. El avance de cada perfil se guarda solo en el navegador del dispositivo; las familias pueden descargar un respaldo desde Ajustes.

## Licencias

Las tipografías Baloo 2 y Nunito se distribuyen bajo la SIL Open Font License 1.1; ver `fonts/`.
