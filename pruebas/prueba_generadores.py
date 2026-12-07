#!/usr/bin/env python3
"""Revisa los generadores de matemáticas y los bancos de contenido.

Uso: python3 herramientas/construir.py && python3 pruebas/prueba_generadores.py

Para cada fase y cada uno de los 10 escalones genera cientos de preguntas y
comprueba que la respuesta esté entre las opciones, que no haya opciones
repetidas ni textos con «undefined» o «NaN», que los niveles de escribir
reciban solo respuestas enteras y que haya variedad suficiente. También arma
partidas de todos los bloques de contenido. Termina con código 1 si algo falla.
"""
import asyncio
import pathlib
import sys

from playwright.async_api import async_playwright

RAIZ = pathlib.Path(__file__).resolve().parent.parent
URL = (RAIZ / 'index.html').as_uri()

JS = r'''() => {
 const L = window.__letrix, out = {fallas: [], var: {}, ejemplos: {}};
 for (const lv of ['f3','f4','f5','f6']) for (let t = 1; t <= 10; t++) {
  const pr = new Set();
  for (let i = 0; i < 400; i++) {
   let q;
   try { q = L.mathQ(lv, t, false); } catch (e) { out.fallas.push(`${lv} t${t}: error ${e.message}`); break; }
   const txt = q.prompt + ' ' + q.ex + ' ' + q.opts.join(' ');
   if (!q.opts.includes(q.ans)) out.fallas.push(`${lv} t${t}: respuesta fuera de opciones: ${q.prompt}`);
   if (new Set(q.opts).size !== q.opts.length) out.fallas.push(`${lv} t${t}: opciones repetidas: ${q.prompt} ${q.opts}`);
   if (q.opts.length < 2) out.fallas.push(`${lv} t${t}: menos de 2 opciones: ${q.prompt}`);
   if (/undefined|NaN|null/.test(txt)) out.fallas.push(`${lv} t${t}: texto inválido: ${txt}`);
   pr.add(q.prompt);
   if (i < 2) (out.ejemplos[lv + ' t' + t] = out.ejemplos[lv + ' t' + t] || []).push(q.prompt.replace(/<[^>]+>/g, ' ').replace(/\s+/g, ' ') + ' → ' + q.ans);
  }
  out.var[lv + ' t' + t] = pr.size;
  for (let i = 0; i < 60; i++) { const q = L.mathQ(lv, t, true); if (!q.int || !Number.isInteger(q.num) || String(q.num) !== String(q.num).replace(/[^0-9-]/g, '')) { out.fallas.push(`${lv} t${t}: escribir sin entero: ${q.prompt} → ${q.ans}`); break; } }
 }
 // Bancos de contenido: armar todos los niveles de todos los bloques
 for (const [bid, b] of Object.entries(L.B)) {
  if (b.k === 'mat') continue;
  L.LVL.forEach((cfg, li) => {
   if (cfg.g) return;
   try {
    const qs = L.pickQs(bid, cfg, cfg.n, li + 1);
    if (qs.length !== cfg.n) out.fallas.push(`${bid} nivel ${li + 1}: ${qs.length} de ${cfg.n} preguntas`);
    for (const q of qs) {
     if (q.opts && !q.opts.includes(q.ans)) out.fallas.push(`${bid} nivel ${li + 1}: respuesta fuera de opciones`);
     if (q.opts && new Set(q.opts).size !== q.opts.length) out.fallas.push(`${bid} nivel ${li + 1}: opciones repetidas`);
     if (/undefined|NaN/.test(q.prompt + (q.opts || []).join(''))) out.fallas.push(`${bid} nivel ${li + 1}: texto inválido ${q.prompt}`);
    }
   } catch (e) { out.fallas.push(`${bid} nivel ${li + 1}: error ${e.message}`); }
  });
 }
 return out;
}'''


async def main():
    async with async_playwright() as p:
        br = await p.chromium.launch()
        pg = await br.new_page()
        errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto(URL)
        await pg.wait_for_timeout(500)
        # crear perfil para que existan P y G
        await pg.evaluate("""() => { localStorage.clear(); }""")
        await pg.reload()
        await pg.wait_for_timeout(400)
        await pg.fill('#wName', 'Prueba')
        await pg.click('#wNext')
        await pg.click('.gbtn[data-lv="f4"]')
        await pg.click('#wNext')
        await pg.click('#wGo')
        await pg.wait_for_timeout(300)
        res = await pg.evaluate(JS)
        await br.close()
    pobres = {k: v for k, v in res['var'].items() if v < 25}
    for k, v in res['ejemplos'].items():
        print(f'{k:7} variedad {res["var"][k]:3} | ' + ' || '.join(v)[:230])
    print()
    print('Fallas:', len(res['fallas']))
    for f in res['fallas'][:40]:
        print('  ', f)
    print('Escalones con poca variedad (<25 de 400):', pobres or 'ninguno')
    print('Errores de página:', errs or 'ninguno')
    ok = not res['fallas'] and not errs and not pobres
    print('Resultado:', 'TODO BIEN' if ok else 'HAY PROBLEMAS')
    sys.exit(0 if ok else 1)

asyncio.run(main())
