#!/usr/bin/env python3
"""Construye index.html a partir de fuente/plantilla.html y contenido/bloques.json.

Uso:  python3 herramientas/construir.py

Antes de construir revisa el contenido: campos obligatorios, dificultad 1 a 3,
respuestas repetidas dentro de un bloque y que cada situación (x) use una
respuesta que exista en su bloque. Si encuentra un error, no construye nada.
"""
import json
import pathlib
import sys

RAIZ = pathlib.Path(__file__).resolve().parent.parent
CONTENIDO = RAIZ / 'contenido' / 'bloques.json'
PLANTILLA = RAIZ / 'fuente' / 'plantilla.html'
SALIDA = RAIZ / 'index.html'
FASES = {'f3', 'f4', 'f5', 'f6'}
TIPOS = {'it', 'en', 'mat'}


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


def main():
    try:
        bloques = json.loads(CONTENIDO.read_text(encoding='utf-8'))
    except json.JSONDecodeError as e:
        sys.exit(f'contenido/bloques.json no es JSON válido: {e}')
    errores = validar(bloques)
    if errores:
        print('No se construyó index.html. Corrige esto en contenido/bloques.json:')
        for e in errores:
            print('  -', e)
        sys.exit(1)
    plantilla = PLANTILLA.read_text(encoding='utf-8')
    if plantilla.count('__BLOCKS__') != 1:
        sys.exit('La plantilla debe contener __BLOCKS__ una sola vez.')
    datos = json.dumps(bloques, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
    SALIDA.write_text(plantilla.replace('__BLOCKS__', datos), encoding='utf-8')
    n_it = sum(len(b.get('it', [])) for b in bloques.values())
    n_x = sum(len(b.get('x', [])) for b in bloques.values())
    print(f'index.html listo: {len(bloques)} bloques, {n_it} reactivos, {n_x} situaciones, '
          f'{SALIDA.stat().st_size // 1024} KB.')


if __name__ == '__main__':
    main()
