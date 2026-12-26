#!/usr/bin/env python3
# Dos unidades en el mismo bus y unidades ausentes, en VICE (true drive).
#
# Unidad 8 y unidad 9 corren las dos dos.bin; la 9 se distingue por los puentes
# de seleccion de unidad (VIA1 PB5/PB6), que dos.bin lee al arrancar. Comprueba:
#   - SAVE, LOAD y LOAD"$" en cada unidad, sin que la otra conteste;
#   - OPEN a la unidad 10 (ausente) da ?DEVICE NOT PRESENT;
#   - con solo la unidad 8: OPEN, LOAD y SAVE a la 9 dan ?DEVICE NOT PRESENT
#     enseguida (antes, con el KERNAL original, LOAD se quedaba esperando).
#
# Por defecto el C64 lleva las ROMs libres de Pascuals-BASIC; con C64_ROMS=<carpeta>
# usa las originales de esa carpeta, solo como periferico opaco (ver vice_c64.py).
import os, sys, shutil

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from vice_c64 import C64, c1541

ROOT = os.path.dirname(HERE)
PORT = int(os.environ.get('C64_PORT_BASE', '6620'))
WORK = os.environ.get('C64_WORK', '/tmp/dos1541_unidades')

oks = []


def check(nombre, cond, s):
    oks.append(bool(cond))
    print('[%s] %s %s' % ('OK' if cond else 'FALLO', nombre, s), flush=True)


def orden(c, o, espera=60):
    """Limpia la pantalla, teclea una orden y espera al READY. siguiente. Si el
    C64 se ha quedado colgado (no lee el teclado), lo dice y no teclea mas."""
    if getattr(c, 'colgado', False):
        return ['(C64 colgado)']
    try:
        c.type('PRINTCHR$(147)\n')
        c.run(1)
        antes = c.screen()
        c.type(o + '\n')
    except RuntimeError:
        c.colgado = True
        return ['(C64 colgado)']
    s = []
    for _ in range(espera):
        c.run(1)
        s = [r for r in c.screen() if r.strip()]
        if s and s[-1].startswith('READY.') and c.screen() != antes:
            break
    return s[-6:]


def sin_error(s):
    return not any('ERROR' in r for r in s)


def dnp(s):
    return any('DEVICE NOT PRESENT' in r for r in s)


def main():
    shutil.rmtree(WORK, ignore_errors=True)
    os.makedirs(WORK)
    d8, d9 = os.path.join(WORK, 'd8.d64'), os.path.join(WORK, 'd9.d64')
    c1541(d8, '-format', 'ocho,08', 'd64', d8)
    c1541(d9, '-format', 'nueve,09', 'd64', d9)

    # --- dos unidades ---
    c = C64(WORK, d8, port=PORT,
            mas=['-drive9type', '1541', '-drive9truedrive', '-9', d9])
    try:
        c.type('10 PRINT"HOLA"\n')
        check('SAVE en la 9', sin_error(orden(c, 'SAVE"P9",9')), '')
        check('SAVE en la 8', sin_error(orden(c, 'SAVE"P8",8')), '')
        orden(c, 'NEW')
        check('LOAD de la 9', sin_error(orden(c, 'LOAD"P9",9')), '')
        s = orden(c, 'LIST')
        check('el programa de la 9 es el grabado',
              any(r.startswith('10 PRINT"HOLA"') for r in s), s)
        s = orden(c, 'LOAD"P9",8')
        check('la 8 no tiene P9', any('FILE NOT FOUND' in r for r in s), s)
        check('LOAD de la 8', sin_error(orden(c, 'LOAD"P8",8')), '')
        s = orden(c, 'OPEN1,10,15,"I"')
        check('OPEN a la 10 (ausente)', dnp(s), s)
        orden(c, 'CLOSE1')
        for u, titulo, fich in ((9, 'NUEVE', 'P9'), (8, 'OCHO', 'P8')):
            orden(c, 'LOAD"$",%d' % u)
            s = orden(c, 'LIST')
            j = ' '.join(s)
            check('directorio de la %d' % u,
                  '"%s' % titulo in j and '"%s"' % fich in j and 'BLOCKS FREE' in j, s)
    finally:
        c.close()

    # --- solo la unidad 8: la 9 no existe ---
    c = C64(WORK, d8, port=PORT + 1)
    try:
        for o in ('OPEN1,9,15,"I"', 'LOAD"X",9', 'SAVE"X",9'):
            s = orden(c, o, espera=20)
            check('%s con la 9 ausente' % o, dnp(s), s)
            orden(c, 'CLOSE1')
        s = orden(c, 'LOAD"P8",8')
        check('la 8 sigue respondiendo despues', sin_error(s), s)
    finally:
        c.close()

    print('RESULTADO: %s  dos unidades y unidades ausentes (%d de %d)' %
          ('OK' if all(oks) else 'FALLO', sum(oks), len(oks)))
    sys.exit(0 if all(oks) else 1)


if __name__ == '__main__':
    main()
