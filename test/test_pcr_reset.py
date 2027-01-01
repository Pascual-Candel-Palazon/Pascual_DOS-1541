#!/usr/bin/env python3
# ============================================================================
#  test_pcr_reset.py  ::  PCR de la VIA2 programado en el arranque
# ----------------------------------------------------------------------------
#  Tras el reset, la ROM tiene que poner el PCR de la VIA2 ($1C0C) en modo
#  lectura (PCR_READ, $EE: CB2 alto = cabeza en lectura, CA2 alto = SOE) antes
#  de tocar nada mas del disco. El reset de la VIA deja el PCR a 0, y antes la
#  ROM solo lo escribia al grabar un sector (issue #5 de Pascuals-BASIC).
#  Se ejecuta la ROM en py65 desde el vector de reset, con la RAM y los
#  registros de las VIA como memoria plana, y se mira la primera escritura.
# ============================================================================
import os, sys
from py65.devices.mpu6502 import MPU
from py65.memory import ObservableMemory

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VIA2_PCR = 0x1C0C
PCR_READ = 0xEE
PASOS = 400          # el arranque escribe los registros de las VIA al principio


def main():
    rom = open(os.path.join(RAIZ, 'dos.bin'), 'rb').read()
    assert len(rom) == 0x4000, 'dos.bin debe ocupar 16 KB'
    mem = ObservableMemory()
    for i, b in enumerate(rom):
        mem[0xC000 + i] = b
    escrituras = []

    def al_escribir(direccion, valor):
        escrituras.append((direccion, valor))

    mem.subscribe_to_write([VIA2_PCR], al_escribir)
    mpu = MPU(memory=mem)
    mpu.pc = mem[0xFFFC] | (mem[0xFFFD] << 8)
    for _ in range(PASOS):
        mpu.step()
        if escrituras:
            break
    ok = bool(escrituras) and escrituras[0] == (VIA2_PCR, PCR_READ)
    if escrituras:
        print('primera escritura en $1C0C: $%02X' % escrituras[0][1])
    else:
        print('no se escribe $1C0C en los primeros %d pasos' % PASOS)
    print('RESULTADO: %s  PCR de la VIA2 en modo lectura tras el reset'
          % ('OK' if ok else 'FALLO'))
    sys.exit(0 if ok else 1)


if __name__ == '__main__':
    main()
