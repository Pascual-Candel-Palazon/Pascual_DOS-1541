#!/usr/bin/env python3
# ============================================================================
#  test_pcr_reset.py  ::  VIA2 programada en el arranque y bloque PDOS
# ----------------------------------------------------------------------------
#  Tras el reset, la ROM tiene que poner:
#   - el PCR de la VIA2 ($1C0C) en modo lectura (PCR_READ, $EE: CB2 alto =
#     cabeza en lectura, CA2 alto = SOE). El reset de la VIA deja el PCR a 0,
#     y antes la ROM solo lo escribia al grabar un sector (issue #5 de
#     Pascuals-BASIC);
#   - el ACR de la VIA2 ($1C0B) a $01: latch del puerto A en el flanco de CA1
#     (BYTE READY), con temporizadores y registro de desplazamiento apagados.
#  Ademas dos.bin lleva en $3FE0 ($FFE0) "PDOS", la version AAAA.MM.DD y un 0,
#  y $FF hasta los vectores.
#  Se ejecuta la ROM en py65 desde el vector de reset, con la RAM y los
#  registros de las VIA como memoria plana, y se mira la primera escritura.
# ============================================================================
import os, re, sys
from py65.devices.mpu6502 import MPU
from py65.memory import ObservableMemory

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VIA2_ACR, VIA2_PCR = 0x1C0B, 0x1C0C
PASOS = 400          # el arranque escribe los registros de las VIA al principio


def caso(nombre, cond):
    print(('OK  ' if cond else 'FALLO ') + nombre)
    return cond


def main():
    rom = open(os.path.join(RAIZ, 'dos.bin'), 'rb').read()
    assert len(rom) == 0x4000, 'dos.bin debe ocupar 16 KB'
    mem = ObservableMemory()
    for i, b in enumerate(rom):
        mem[0xC000 + i] = b
    escrituras = {}

    def al_escribir(direccion, valor):
        escrituras.setdefault(direccion, valor)

    mem.subscribe_to_write([VIA2_ACR, VIA2_PCR], al_escribir)
    mpu = MPU(memory=mem)
    mpu.pc = mem[0xFFFC] | (mem[0xFFFD] << 8)
    for _ in range(PASOS):
        mpu.step()
        if len(escrituras) == 2:
            break
    ok = caso('PCR de la VIA2 en modo lectura tras el reset ($EE)',
              escrituras.get(VIA2_PCR) == 0xEE)
    ok &= caso('ACR de la VIA2 con latch del puerto A tras el reset ($01)',
               escrituras.get(VIA2_ACR) == 0x01)

    bloque = rom[0x3FE0:0x3FFA]
    m = re.match(rb'PDOS(\d{4}\.\d{2}\.\d{2})\x00(\xff*)$', bloque)
    ok &= caso('bloque PDOS en $FFE0: %r' % bloque.split(b'\x00')[0], bool(m))
    print('RESULTADO: %s  VIA2 programada en el arranque y bloque PDOS'
          % ('OK' if ok else 'FALLO'))
    sys.exit(0 if ok else 1)


if __name__ == '__main__':
    main()
