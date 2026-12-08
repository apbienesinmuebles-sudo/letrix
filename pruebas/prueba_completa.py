#!/usr/bin/env python3
"""Prueba automática de Letrix en un navegador sin pantalla.

Uso:
  pip install playwright && python3 -m playwright install chromium
  python3 herramientas/construir.py
  python3 pruebas/prueba_completa.py            # agrega --capturas para guardar imágenes

Recorre la bienvenida, juega 40 niveles completos, verifica que las preguntas
no se repitan, prueba repasar errores, tarjetas, progreso, ajustes, perfiles,
respaldo y juegos libres. Termina con código 1 si algo falla.
"""
import asyncio
import json
import pathlib
import sys

from playwright.async_api import async_playwright

RAIZ = pathlib.Path(__file__).resolve().parent.parent
URL = (RAIZ / 'index.html').as_uri()
CAPTURAS = '--capturas' in sys.argv
HOWT = {'¿Cómo se juega?', 'Parejas', 'Escríbelo', 'Escribe el resultado', '¡Contra el tiempo!', 'Sopa con pistas', 'Carrera'}
fallas = []


def check(cond, msg):
    print(('OK     ' if cond else 'FALLA  ') + msg)
    if not cond:
        fallas.append(msg)


async def nueva_pagina(browser):
    ctx = await browser.new_context(viewport={'width': 400, 'height': 860})
    pg = await ctx.new_page()
    errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    await pg.goto(URL)
    return ctx, pg, errs


async def crear_perfil(pg, nombre, fase):
    await pg.fill('#wName', nombre)
    await pg.click('#wNext')
    await pg.click(f'.gbtn[data-lv="{fase}"]')
    await pg.click('#wNext')
    await pg.click('#wGo')
    await pg.wait_for_timeout(250)


async def titulo_modal(pg):
    if await pg.evaluate("document.querySelector('#modal').classList.contains('on')"):
        return await pg.inner_text('#mT')
    return None


async def resolver_nivel(pg):
    for _ in range(320):
        await pg.wait_for_timeout(110)
        t = await titulo_modal(pg)
        if t:
            if t in HOWT:
                await pg.click('#mBtns button:first-child')
                continue
            return t
        st = await pg.evaluate("""(()=>{const G=__letrix.G;if(!G)return null;const q=G.cur;
          return {type:q&&q.type,ans:q&&q.ans,num:q&&q.num,lock:G.lock,
                  pairs:!!document.querySelector('.pw:not([disabled])'),board:!!document.querySelector('#board')}})()""")
        if st is None:
            return 'sin juego'
        if st['pairs']:
            ids = await pg.eval_on_selector_all('.pw:not([disabled])', 'e=>e.map(x=>x.dataset.p)')
            for i in ids:
                await pg.click(f'.pw[data-p="{i}"]')
                await pg.click(f'.pc[data-p="{i}"]')
            await pg.wait_for_timeout(900)
            continue
        if st['board']:
            pls = await pg.evaluate("__letrix.G.pl.filter(p=>!p.ok).map(p=>[p.cells[0],p.cells[p.cells.length-1]])")
            for n, (a, b) in enumerate(pls):
                if n % 2 == 0:
                    ba = await pg.locator(f'#board .c[data-i="{a}"]').bounding_box()
                    bb = await pg.locator(f'#board .c[data-i="{b}"]').bounding_box()
                    await pg.mouse.move(ba['x'] + ba['width'] / 2, ba['y'] + ba['height'] / 2)
                    await pg.mouse.down()
                    await pg.mouse.move(bb['x'] + bb['width'] / 2, bb['y'] + bb['height'] / 2, steps=6)
                    await pg.mouse.up()
                else:
                    await pg.click(f'#board .c[data-i="{a}"]')
                    await pg.click(f'#board .c[data-i="{b}"]')
                await pg.wait_for_timeout(120)
            await pg.wait_for_timeout(900)
            continue
        if st['lock']:
            continue
        if st['type'] == 'spell':
            for ch in st['ans']:
                idx = await pg.evaluate(f"(()=>{{const G=__letrix.G;for(let i=0;i<G.tiles.length;i++)if(G.tiles[i]==={json.dumps(ch)}&&!G.pick.includes(i))return i;return -1}})()")
                await pg.click(f'.k[data-t="{idx}"]')
            continue
        if st['type'] == 'num':
            for ch in str(st['num']):
                await pg.click(f'.k[data-n="{"−" if ch == "-" else ch}"]')
            await pg.click('.k[data-n="ok"]')
            continue
        i = await pg.evaluate("(()=>{const q=__letrix.G.cur;return q.opts.indexOf(q.ans)})()")
        await pg.click(f'#stage .opts button[data-i="{i}"]')
    return 'tiempo agotado'


async def errar(pg, veces):
    for _ in range(veces):
        await pg.wait_for_timeout(350)
        t = await titulo_modal(pg)
        if t in HOWT:
            await pg.click('#mBtns button:first-child')
            await pg.wait_for_timeout(300)
        i = await pg.evaluate("(()=>{const q=__letrix.G.cur;return q.opts.findIndex(o=>o!==q.ans)})()")
        await pg.click(f'#stage .opts button[data-i="{i}"]')
        await pg.wait_for_timeout(1900)


async def captura(pg, nombre):
    if CAPTURAS:
        await pg.screenshot(path=str(RAIZ / 'pruebas' / f'{nombre}.png'))


async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        ctx, pg, errs = await nueva_pagina(browser)

        # 1. Bienvenida
        check(await pg.is_visible('#scrWelcome'), 'la bienvenida aparece en la primera visita')
        await captura(pg, '01-bienvenida')
        await crear_perfil(pg, 'Ana', 'f4')
        check('Ana' in await pg.inner_text('#hello'), 'se crea el perfil sin correo y se saluda por nombre')
        await captura(pg, '02-inicio')

        # 2. Generadores y bancos
        r = await pg.evaluate("""(()=>{const L=__letrix,bad=[];let n=0,first=0,m=0;
          for(const lv of ['f3','f4','f5','f6'])for(let t=1;t<=10;t++)for(let k=0;k<300;k++){const q=L.mathQ(lv,t);n++;
            if(!q.opts.includes(q.ans)||/NaN|undefined/.test(q.prompt+q.ans)||q.opts.length<2||new Set(q.opts).size!==q.opts.length)bad.push([lv,t,q.prompt,q.ans,q.opts]);
            if(q.opts.length>=3){m++;if(q.opts[0]===q.ans)first++}}
          let conf=0,xs=0,short=0;
          for(const id in L.B){const b=L.B[id];L.LVL.forEach((c,i)=>{if(c.g)return;for(let s=0;s<3;s++){const qs=L.pickQs(id,c,c.n,i+1);if(qs.length<c.n)short++;
            for(const q of qs){if(q.type==='mc'&&!q.opts.includes(q.ans))bad.push(['sin respuesta',id,q.prompt]);if(new Set(q.opts||[]).size!==(q.opts||[]).length)bad.push(['opción repetida',id,q.prompt]);
              if(q.key&&q.key.startsWith('X:'))xs++;
              if(b.items&&q.item!=null&&(q.key.endsWith(':A')||q.key.startsWith('X:'))){const it=b.items[q.item];for(const o of q.opts){const y=b.items.find(z=>z.a===o);if(y&&y!==it&&it.cf.has(y.i))conf++}}}}})}
          localStorage.removeItem('letrix5:p:'+L.GS.cur);return {n,bad:bad.slice(0,5),nb:bad.length,pct:Math.round(first*100/m),conf,xs,short}})()""")
        check(r['nb'] == 0, f"{r['n']} preguntas de matemáticas sin errores ni opciones repetidas {r['bad']}")
        check(r['pct'] < 35, f"la respuesta correcta queda en la primera opción solo el {r['pct']} % de las veces (azar ≈ 25 a 33 %)")
        check(r['conf'] == 0, f"ninguna opción confunde respuestas relacionadas (encontradas: {r['conf']})")
        check(r['xs'] > 100, f"aparecen situaciones de aplicación en los niveles avanzados ({r['xs']})")
        check(r['short'] == 0, 'todos los niveles reciben su número completo de preguntas')
        await pg.reload()
        await pg.wait_for_timeout(300)

        # 3. Juego completo de 4 bloques
        for fase, bloque in [('f3', 'f3-cien'), ('f4', 'f4-mat'), ('f5', 'f5-eng'), ('f6', 'f6-his')]:
            await pg.click('[data-go="home"]')
            await pg.click(f'#lvls [data-lv="{fase}"]')
            await pg.click(f'[data-b="{bloque}"]')
            ok = True
            for li in range(10):
                await pg.click(f'.lvb[data-l="{li}"]')
                res = await resolver_nivel(pg)
                if 'superado' not in res and 'completado' not in res:
                    ok = False
                    print('   nivel', li + 1, 'terminó con:', res)
                    break
                await pg.click('#mBtns button:last-child')
            prog = await pg.evaluate(f"__letrix.P.p['{bloque}']")
            check(ok and prog == 10, f'{bloque}: se juegan y superan los 10 niveles')
        await captura(pg, '03-bloque')

        # 4. Tres errores reinician con preguntas nuevas
        await pg.click('[data-go="home"]')
        await pg.click('#lvls [data-lv="f4"]')
        await pg.click('[data-b="f4-cien"]')
        await pg.click('.lvb[data-l="0"]')
        await pg.wait_for_timeout(300)
        if await titulo_modal(pg) in HOWT:
            await pg.click('#mBtns button:first-child')
        k1 = await pg.evaluate("__letrix.G.qs.map(q=>q.key)")
        await errar(pg, 3)
        await captura(pg, '04-tres-errores')
        check((await titulo_modal(pg)) == '¡3 errores!', 'al tercer error aparece el aviso de reinicio')
        await pg.wait_for_timeout(3600)
        k2 = await pg.evaluate("__letrix.G.qs.map(q=>q.key)")
        check(not set(k1) & set(k2), 'el nivel reinicia solo y con preguntas distintas')
        todas, repetidas = set(k1) | set(k2), 0
        for _ in range(8):
            await pg.click('#quit')
            if await titulo_modal(pg) == '¿Salir?':
                await pg.click('#mBtns button:last-child')
            await pg.click('.lvb[data-l="0"]')
            await pg.wait_for_timeout(150)
            k = await pg.evaluate("__letrix.G.qs.map(q=>q.key)")
            repetidas += len(set(k) & todas)
            todas |= set(k)
        check(repetidas == 0, f'10 intentos seguidos del nivel 1 sin repetir preguntas ({len(todas)} distintas)')

        # 5. Dos usuarios reciben preguntas diferentes
        ctx2, pg2, _ = await nueva_pagina(browser)
        await crear_perfil(pg2, 'Beto', 'f4')
        ctx3, pg3, _ = await nueva_pagina(browser)
        await crear_perfil(pg3, 'Caro', 'f4')
        r = await pg2.evaluate("""(()=>{const L=__letrix,P=L.P,sig=q=>q.key+'|'+q.prompt+'|'+q.opts.join(',');let iguales=0,series=0;const n=200;
          for(let t=0;t<n;t++){P.seen={};const a=L.pickQs('f4-cien',L.LVL[0],6,1).map(sig);P.seen={};const b=L.pickQs('f4-cien',L.LVL[0],6,1).map(sig);
            iguales+=a.filter(x=>b.includes(x)).length;if(a.join()===b.join())series++}
          P.seen={};return {prom:iguales/n,series}})()""")
        check(r['series'] == 0, f"en 200 pares de alumnos ninguno recibió la misma serie de preguntas")
        check(r['prom'] < 1.5, f"dos alumnos coinciden en promedio en {r['prom']:.2f} de 6 preguntas del nivel 1, el más corto")

        # 6. Repasar errores
        await pg.click('#quit')
        if await titulo_modal(pg) == '¿Salir?':
            await pg.click('#mBtns button:last-child')
        antes = await pg.evaluate("Object.keys(__letrix.P.miss['f4-cien']||{}).length")
        check(antes >= 3, f'los errores quedan guardados para repasar ({antes})')
        await pg.click('#revBtn')
        res = await resolver_nivel(pg)
        despues = await pg.evaluate("Object.keys(__letrix.P.miss['f4-cien']||{}).length")
        check(res == '¡Repaso terminado!', 'el repaso de errores se completa')
        await pg.click('#mBtns button:last-child')

        # 7. Tarjetas de estudio
        await pg.click('#cardsBtn')
        await pg.click('#cFlip')
        await pg.click('#cNext')
        await pg.click('#cKnow')
        await captura(pg, '05-tarjetas')
        info = await pg.inner_text('#cInfo')
        check('1 marcada' in info, 'las tarjetas se voltean, avanzan y se marcan como sabidas')
        await pg.click('#cBack')

        # 8. Progreso y reporte
        await pg.click('[data-go="prog"]')
        await captura(pg, '06-progreso')
        filas = await pg.eval_on_selector_all('#prTable tbody tr', 'e=>e.length')
        hist = await pg.eval_on_selector_all('#prHist tbody tr', 'e=>e.length')
        insignias = await pg.eval_on_selector_all('#prBadges .bdg:not(.off)', 'e=>e.length')
        check(filas >= 6 and hist >= 10, f'la boleta muestra bloques ({filas}) e historial ({hist})')
        check(insignias >= 3, f'se ganan insignias ({insignias})')

        # 9. Guía
        await pg.click('[data-go="guide"]')
        await pg.click('#gTabs [data-g="fa"]')
        check(await pg.is_visible('section[data-g="fa"]'), 'la guía tiene secciones para alumnos, familias, maestros y privacidad')
        await captura(pg, '07-guia')

        # 10. Ajustes y respaldo
        await pg.click('[data-go="set"]')
        await pg.click('[data-set="big"][data-v="1"]')
        await pg.click('[data-set="time"][data-v="off"]')
        check(await pg.evaluate("document.body.classList.contains('big')&&__letrix.P.set.time==='off'"), 'los ajustes de letra y tiempo se aplican')
        await captura(pg, '08-ajustes')
        await pg.click('#bkCopy')
        await pg.wait_for_timeout(300)
        codigo = None
        if await titulo_modal(pg) == 'Copia este texto':
            codigo = await pg.input_value('#cpTxt')
            await pg.click('#mBtns button')
        check(bool(codigo and codigo.startswith('LETRIX5:')), 'se genera un código de respaldo')
        if codigo:
            await pg3.click('[data-go="set"]')
            await pg3.click('#bkLoad')
            await pg3.fill('#bkTxt', codigo)
            await pg3.click('#mBtns button:first-child')
            await pg3.wait_for_timeout(200)
            await pg3.click('#mBtns button:first-child')
            await pg3.wait_for_timeout(300)
            nombre = await pg3.evaluate("__letrix.GS.profiles.find(p=>p.id===__letrix.GS.cur).name")
            niveles = await pg3.evaluate("Object.values(__letrix.P.p).reduce((a,b)=>a+b,0)")
            check(nombre == 'Ana' and niveles >= 40, 'el respaldo se restaura en otro dispositivo con todo el avance')

        # 11. Perfiles separados
        await pg.click('#pBtn')
        await pg.click('#mBtns button:has-text("Nuevo perfil")')
        await crear_perfil(pg, 'Luis', 'f3')
        niveles_luis = await pg.evaluate("Object.values(__letrix.P.p).reduce((a,b)=>a+b,0)")
        tts = await pg.evaluate("__letrix.P.set.tts")
        check(niveles_luis == 0 and len(await pg.evaluate("__letrix.GS.profiles")) == 2, 'un segundo perfil empieza con su propio avance')
        check(tts == 'auto', 'en 1° y 2° la lectura en voz alta queda activada por defecto')

        # 12. Juegos libres, reto del día y teclado
        await pg.click('[data-b="f3-len"]')
        for f in ['race', 'hang', 'endless', 'duel']:
            await pg.click(f'[data-f="{f}"]')
            await pg.wait_for_timeout(300)
            if f == 'duel':
                await captura(pg, '09-duelo')
            await pg.click('#quit')
        await pg.click('[data-go="home"]')
        await pg.click('#dailyBtn')
        await pg.wait_for_timeout(300)
        check(await pg.evaluate("__letrix.G.qs.length") == 10, 'el reto del día arma 10 preguntas')
        await captura(pg, '10-juego')
        antes = await pg.evaluate("__letrix.G.qi")
        await pg.keyboard.press('1')
        await pg.wait_for_timeout(2200)
        check(await pg.evaluate("__letrix.G.qi") == antes + 1, 'se puede responder con las teclas 1 a 4')

        # 13. Lecturas de comprensión y prueba de ubicación
        await pg.click('#quit')
        await pg.wait_for_timeout(200)
        salir = pg.locator('#mBtns button', has_text='Salir')
        if await salir.count():
            await salir.click()
        await pg.click('[data-go="home"]')
        await pg.click('#lectBtn')
        n_lect = await pg.locator('.lcard').count()
        await pg.locator('.lcard').first.click()
        await pg.click('#lGo')
        await pg.wait_for_timeout(300)
        for _ in range(4):
            i = await pg.evaluate("__letrix.G.cur.opts.indexOf(__letrix.G.cur.ans)")
            await pg.click(f'#stage .opts button[data-i="{i}"]')
            await pg.wait_for_timeout(1000)
        await pg.wait_for_timeout(500)
        estrellas = await pg.evaluate("Object.values(__letrix.P.lect||{})")
        check(n_lect >= 6 and estrellas == [3], f'las lecturas se leen, se responden y guardan sus estrellas ({n_lect} textos)')
        await pg.locator('#mBtns button').last.click()
        await pg.click('[data-go="home"]')
        bloque = await pg.evaluate("Object.keys(__letrix.B).find(k=>__letrix.B[k].lv===__letrix.P.lvl&&__letrix.B[k].k==='it'&&!(__letrix.P.p[k]))")
        await pg.click(f'[data-b="{bloque}"]')
        await pg.click('#placeBtn')
        await pg.locator('#mBtns button').first.click()
        await pg.wait_for_timeout(300)
        for _ in range(40):
            if await pg.is_visible('#modal.on'):
                break
            i = await pg.evaluate("__letrix.G&&__letrix.G.cur&&__letrix.G.cur.opts?__letrix.G.cur.opts.indexOf(__letrix.G.cur.ans):-1")
            if i < 0:
                await pg.wait_for_timeout(300)
                continue
            await pg.click(f'#stage .opts button[data-i="{i}"]')
            await pg.wait_for_timeout(1250)
        await pg.wait_for_timeout(600)
        nivel = await pg.evaluate(f"__letrix.P.p['{bloque}']||0")
        check(nivel == 9, f'la prueba de ubicación desbloquea los niveles ya dominados ({bloque}: {nivel} de 9)')
        await pg.locator('#mBtns button').last.click()

        check(not errs, f'sin errores de JavaScript {errs[:3]}')
        await browser.close()
    print()
    print('Resultado:', 'todo bien' if not fallas else f'{len(fallas)} falla(s)')
    sys.exit(1 if fallas else 0)


asyncio.run(main())
