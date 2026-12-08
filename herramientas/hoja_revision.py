#!/usr/bin/env python3
"""Genera la hoja de revisión docente (Excel) con todo el contenido de Letrix.

Uso: python3 herramientas/hoja_revision.py [muestras.json] [salida.xlsx]

muestras.json es opcional: una lista de [fase, escalón, ejercicio, respuesta, explicación]
con ejemplos de los ejercicios de matemáticas generados por el juego.
"""
import json
import pathlib
import sys

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.worksheet.table import Table, TableStyleInfo

RAIZ = pathlib.Path(__file__).resolve().parent.parent
B = json.loads((RAIZ / 'contenido' / 'bloques.json').read_text(encoding='utf-8'))
LECT = json.loads((RAIZ / 'contenido' / 'lecturas.json').read_text(encoding='utf-8'))
MUESTRAS = json.loads(pathlib.Path(sys.argv[1]).read_text(encoding='utf-8')) if len(sys.argv) > 1 else []
SALIDA = pathlib.Path(sys.argv[2]) if len(sys.argv) > 2 else RAIZ / 'Letrix revision docente.xlsx'

FASE = {'f3': 'Fase 3 (1° y 2°)', 'f4': 'Fase 4 (3° y 4°)', 'f5': 'Fase 5 (5° y 6°)', 'f6': 'Fase 6 (secundaria)'}
DIF = {1: 'Básica', 2: 'Intermedia', 3: 'Avanzada'}
TIPO = {'literal': 'Literal', 'inferencia': 'Inferencia', 'vocabulario': 'Vocabulario', 'texto': 'Tipo de texto'}
GRIS = PatternFill('solid', fgColor='F3F3F3')
WRAP = Alignment(wrap_text=True, vertical='top')
TOP = Alignment(vertical='top')

wb = Workbook()
guia = wb.active
guia.title = 'Cómo revisar'
LINEAS = [
    ('Hoja de revisión docente de Letrix', 'titulo'),
    ('Versión 5.3 · diciembre de 2026', ''),
    ('', ''),
    ('Para qué sirve: que una maestra o un maestro de cada fase revise el contenido antes de usar Letrix con su grupo.', ''),
    ('', ''),
    ('Cómo usarla', 'negrita'),
    ('1. Filtra la columna Fase y revisa solo la tuya.', ''),
    ('2. En la columna «¿Es correcto?» elige Sí, No o Revisar.', ''),
    ('3. Si algo está mal, escribe en «Corrección sugerida» cómo debería quedar, y tu nombre o iniciales en «Revisó».', ''),
    ('4. Al terminar, comparte esta hoja con quien mantiene Letrix o descárgala como archivo de Excel.', ''),
    ('', ''),
    ('Qué hay en cada pestaña', 'negrita'),
]
n_it = sum(len(b.get('it', [])) for b in B.values())
n_x = sum(len(b.get('x', [])) for b in B.values())
n_l = sum(len(v) for v in LECT.values())
n_lq = sum(len(t['q']) for v in LECT.values() for t in v)
n_c = sum(len(b.get('cards', [])) for b in B.values() if b['k'] == 'mat')
LINEAS += [
    (f'Reactivos: {n_it:,} respuestas con su pista o significado (Lenguajes, Ciencias, Ética, Lo humano e Inglés).', ''),
    (f'Situaciones: {n_x} preguntas de aplicación que piden usar lo aprendido.', ''),
    (f'Lecturas: {n_l} textos originales. Preguntas de lectura: sus {n_lq} preguntas de comprensión.', ''),
    (f'Tarjetas de matemáticas: las {n_c} explicaciones de la sección Aprende.', ''),
    (f'Muestras de matemáticas: {len(MUESTRAS)} ejemplos de los ejercicios que el juego crea en cada uno de sus 10 escalones.', ''),
    ('', ''),
    ('Las matemáticas no tienen una lista fija de preguntas: el juego crea números nuevos en cada partida. '
     'En las muestras, revisa que el tipo de ejercicio corresponda al grado.', ''),
]
for i, (t, est) in enumerate(LINEAS, start=1):
    c = guia.cell(row=i, column=1, value=t or None)
    c.alignment = WRAP
    if est == 'titulo':
        c.font = Font(bold=True, size=16)
    elif est == 'negrita':
        c.font = Font(bold=True)
guia.column_dimensions['A'].width = 110


def hoja(nombre, columnas, filas, anchos, envolver, desplegable):
    ws = wb.create_sheet(nombre)
    ws.append(columnas)
    for f in filas:
        ws.append(f)
    n = len(filas) + 1
    for j, w in enumerate(anchos, start=1):
        ws.column_dimensions[ws.cell(row=1, column=j).column_letter].width = w
    for c in ws[1]:
        c.fill = GRIS
        c.font = Font(bold=True)
    for fila in ws.iter_rows(min_row=2, max_row=n):
        for c in fila:
            c.alignment = WRAP if c.column in envolver else TOP
    ultima = ws.cell(row=1, column=len(columnas)).column_letter
    tabla = Table(displayName=''.join(ch for ch in nombre.title() if ch.isalnum()) or 'Tabla', ref=f'A1:{ultima}{n}')
    tabla.tableStyleInfo = TableStyleInfo(name='TableStyleLight1', showRowStripes=False)
    ws.add_table(tabla)
    col = ws.cell(row=1, column=desplegable).column_letter
    dv = DataValidation(type='list', formula1='"Sí,No,Revisar"', allow_blank=True)
    dv.add(f'{col}2:{col}{n}')
    ws.add_data_validation(dv)
    ws.freeze_panes = 'A2'
    return ws


filas = []
for k, b in B.items():
    if b['k'] == 'mat':
        continue
    for r in b['it']:
        filas.append([FASE[b['lv']], b['n'], r[0], r[1], None, None, None, DIF[r[2]], b['campo']])
hoja('Reactivos', ['Fase', 'Bloque', 'Respuesta', 'Pista o significado', '¿Es correcto?', 'Corrección sugerida', 'Revisó', 'Dificultad', 'Campo formativo'],
     filas, [18, 16, 24, 60, 13, 40, 12, 12, 30], {4, 6}, 5)

filas = [[FASE[b['lv']], b['n'], x[1], x[0], None, None, None] for b in B.values() for x in b.get('x', [])]
hoja('Situaciones', ['Fase', 'Bloque', 'Situación', 'Respuesta esperada', '¿Es correcta?', 'Corrección sugerida', 'Revisó'],
     filas, [18, 16, 64, 24, 13, 40, 12], {3, 6}, 5)

filas = [[FASE[lv], t['t'], t['tipo'], t['txt'], None, None, None] for lv, v in LECT.items() for t in v]
hoja('Lecturas', ['Fase', 'Lectura', 'Tipo de texto', 'Texto', '¿Es adecuado?', 'Comentarios', 'Revisó'],
     filas, [18, 26, 18, 90, 13, 40, 12], {2, 4, 6}, 5)

filas = [[FASE[lv], t['t'], q[0], q[1], ' / '.join(q[2]), TIPO[q[3]], None, None, None] for lv, v in LECT.items() for t in v for q in t['q']]
hoja('Preguntas de lectura', ['Fase', 'Lectura', 'Pregunta', 'Respuesta correcta', 'Distractores', 'Tipo de pregunta', '¿Es correcta?', 'Corrección sugerida', 'Revisó'],
     filas, [18, 24, 44, 34, 44, 15, 13, 36, 12], {2, 3, 4, 5, 8}, 7)

filas = [[FASE[b['lv']], c[0], c[1], None, None, None] for b in B.values() if b['k'] == 'mat' for c in b.get('cards', [])]
hoja('Tarjetas de matemáticas', ['Fase', 'Concepto', 'Explicación', '¿Es correcta?', 'Corrección sugerida', 'Revisó'],
     filas, [18, 26, 70, 13, 40, 12], {3, 5}, 4)

if MUESTRAS:
    filas = [[FASE[m[0]], m[1], m[2], m[3], m[4], None, None, None] for m in MUESTRAS]
    hoja('Muestras de matemáticas', ['Fase', 'Escalón', 'Ejercicio de ejemplo', 'Respuesta', 'Explicación que ve el alumno', '¿Corresponde al grado?', 'Comentarios', 'Revisó'],
         filas, [18, 9, 60, 18, 44, 15, 36, 12], {3, 5, 7}, 6)

wb.save(SALIDA)
print('Hoja guardada en', SALIDA)
print({ws.title: ws.max_row - 1 for ws in wb.worksheets})
