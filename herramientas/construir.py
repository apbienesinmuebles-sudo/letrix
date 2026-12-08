#!/usr/bin/env python3
"""Construye index.html a partir de fuente/plantilla.html, contenido/bloques.json y contenido/lecturas.json.

Uso:  python3 herramientas/construir.py

Antes de construir revisa el contenido: campos obligatorios, dificultad 1 a 3,
respuestas repetidas dentro de un bloque y que cada situación (x) use una
respuesta que exista en su bloque. En las lecturas revisa que cada pregunta tenga
una respuesta y tres distractores distintos. Si encuentra un error, no construye nada.
"""
import json
import pathlib
import sys

RAIZ = pathlib.Path(__file__).resolve().parent.parent
CONTENIDO = RAIZ / 'contenido' / 'bloques.json'
LECTURAS = RAIZ / 'contenido' / 'lecturas.json'
PLANTILLA = RAIZ / 'fuente' / 'plantilla.html'
SALIDA = RAIZ / 'index.html'
FASES = {'f3', 'f4', 'f5', 'f6'}
TIPOS = {'it', 'en', 'mat'}
TIPOS_PREGUNTA = {'literal', 'inferencia', 'vocabulario', 'texto'}


def validar(bloques):
    errores = []
    for clave, b in bloques.items():
        for campo in ('lv', 'n', 'e', 'c', 'k', 'campo'):
            if campo not in b:
                errores.append(f'{clave}: falta el campo "{campo}"')
        if b.get('lv') not in FASES:
            errores.append(f'{clave}: fase desconocida {b.get("lv")!r}')
        if b.get('k') not in TIPOS:
            errores.append(f'{clave}: tipo desconocido {b.get("k")!r}')
            continue
        if b['k'] == 'mat':
            for i, c in enumerate(b.get('cards', [])):
                if len(c) != 2 or not all(isinstance(v, str) and v.strip() for v in c):
                    errores.append(f'{clave}: tarjeta {i + 1} mal formada')
            continue
        reactivos = b.get('it', [])
        if len(reactivos) < 12:
            errores.append(f'{clave}: tiene {len(reactivos)} reactivos; se necesitan al menos 12')
        vistos = set()
        for i, r in enumerate(reactivos):
            if len(r) != 3:
                errores.append(f'{clave}: reactivo {i + 1} debe ser [respuesta, pista, dificultad]')
                continue
            resp, pista, dif = r
            if not isinstance(resp, str) or not resp.strip() or not isinstance(pista, str) or not pista.strip():
                errores.append(f'{clave}: reactivo {i + 1} tiene texto vacío')
            if dif not in (1, 2, 3):
                errores.append(f'{clave}: «{resp}» tiene dificultad {dif!r}; usa 1, 2 o 3')
            if resp in vistos:
                errores.append(f'{clave}: la respuesta «{resp}» está repetida')
            vistos.add(resp)
        for d in (1, 2, 3):
            n = sum(1 for r in reactivos if len(r) == 3 and r[2] == d)
            if n < 4:
                errores.append(f'{clave}: solo hay {n} reactivos de dificultad {d}; se recomiendan al menos 4')
        for i, x in enumerate(b.get('x', [])):
            if len(x) != 2:
                errores.append(f'{clave}: situación {i + 1} debe ser [respuesta, situación]')
            elif x[0] not in vistos:
                errores.append(f'{clave}: la situación {i + 1} usa «{x[0]}», que no es respuesta del bloque')
    return errores


def validar_lecturas(lecturas):
    errores, ids = [], set()
    for fase, textos in lecturas.items():
        if fase not in FASES:
            errores.append(f'lecturas: fase desconocida {fase!r}')
            continue
        for t in textos:
            nombre = t.get('id', '?')
            for campo in ('id', 't', 'e', 'tipo', 'txt', 'q'):
                if not t.get(campo):
                    errores.append(f'lectura {nombre}: falta el campo "{campo}"')
            if nombre in ids:
                errores.append(f'lectura {nombre}: el id está repetido')
            ids.add(nombre)
            preguntas = t.get('q', [])
            if len(preguntas) < 5:
                errores.append(f'lectura {nombre}: tiene {len(preguntas)} preguntas; se necesitan al menos 5')
            for i, q in enumerate(preguntas):
                if len(q) != 4 or not isinstance(q[2], list):
                    errores.append(f'lectura {nombre}: la pregunta {i + 1} debe ser [pregunta, respuesta, [3 distractores], tipo]')
                    continue
                preg, resp, dist, tipo = q
                if len(dist) != 3 or len(set(dist)) != 3 or resp in dist:
                    errores.append(f'lectura {nombre}: la pregunta {i + 1} necesita 3 distractores distintos de la respuesta')
                if tipo not in TIPOS_PREGUNTA:
                    errores.append(f'lectura {nombre}: tipo de pregunta desconocido {tipo!r}')
                if not all(isinstance(v, str) and v.strip() for v in [preg, resp, *dist]):
                    errores.append(f'lectura {nombre}: la pregunta {i + 1} tiene texto vacío')
    return errores


def main():
    try:
        bloques = json.loads(CONTENIDO.read_text(encoding='utf-8'))
    except json.JSONDecodeError as e:
        sys.exit(f'contenido/bloques.json no es JSON válido: {e}')
    try:
        lecturas = json.loads(LECTURAS.read_text(encoding='utf-8'))
    except json.JSONDecodeError as e:
        sys.exit(f'contenido/lecturas.json no es JSON válido: {e}')
    errores = validar(bloques) + validar_lecturas(lecturas)
    if errores:
        print('No se construyó index.html. Corrige esto en la carpeta contenido:')
        for e in errores:
            print('  -', e)
        sys.exit(1)
    plantilla = PLANTILLA.read_text(encoding='utf-8')
    for marca in ('__BLOCKS__', '__LECT__'):
        if plantilla.count(marca) != 1:
            sys.exit(f'La plantilla debe contener {marca} una sola vez.')
    js = lambda v: json.dumps(v, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
    SALIDA.write_text(plantilla.replace('__BLOCKS__', js(bloques)).replace('__LECT__', js(lecturas)), encoding='utf-8')
    n_it = sum(len(b.get('it', [])) for b in bloques.values())
    n_x = sum(len(b.get('x', [])) for b in bloques.values())
    n_l = sum(len(v) for v in lecturas.values())
    n_lq = sum(len(t['q']) for v in lecturas.values() for t in v)
    print(f'index.html listo: {len(bloques)} bloques, {n_it} reactivos, {n_x} situaciones, '
          f'{n_l} lecturas con {n_lq} preguntas, {SALIDA.stat().st_size // 1024} KB.')


if __name__ == '__main__':
    main()
