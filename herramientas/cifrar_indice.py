#!/usr/bin/env python3
"""
Lista de apps de la portada, cifrada con una clave (la portada la pide para enseñarla).

  python3 herramientas/cifrar_indice.py sacar  CLAVE   → escribe herramientas/apps.json (no se sube: .gitignore)
  python3 herramientas/cifrar_indice.py meter  CLAVE   → cifra apps.json y lo mete en index.html
  python3 herramientas/cifrar_indice.py cambiar VIEJA NUEVA → la misma lista con otra clave

La clave NUNCA se guarda en el repo. Cifrado: PBKDF2-SHA256 (310 000 vueltas) + AES-GCM, el mismo que usa
la portada con WebCrypto. Necesita: pip install cryptography
"""
import base64, json, os, re, sys
from pathlib import Path
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.primitives import hashes

RAIZ = Path(__file__).resolve().parent.parent
INDEX = RAIZ / 'index.html'
APPS = RAIZ / 'herramientas' / 'apps.json'
VUELTAS = 310_000
PATRON = re.compile(r'(const CIFRADO = )(\{.*?\});', re.S)

b64 = lambda b: base64.b64encode(b).decode()

def llave(clave, sal):
    return PBKDF2HMAC(hashes.SHA256(), 32, sal, VUELTAS).derive(clave.encode())

def leer_cifrado():
    m = PATRON.search(INDEX.read_text(encoding='utf-8'))
    if not m: sys.exit('No encuentro «const CIFRADO = {…};» en index.html')
    return json.loads(m.group(2))

def descifrar(clave):
    c = leer_cifrado()
    try:
        datos = AESGCM(llave(clave, base64.b64decode(c['sal']))).decrypt(base64.b64decode(c['iv']), base64.b64decode(c['datos']), None)
    except Exception:
        sys.exit('Clave incorrecta.')
    return json.loads(datos)

def cifrar(apps, clave):
    sal, iv = os.urandom(16), os.urandom(12)
    datos = AESGCM(llave(clave, sal)).encrypt(iv, json.dumps(apps, ensure_ascii=False).encode(), None)
    nuevo = json.dumps({'sal': b64(sal), 'iv': b64(iv), 'vueltas': VUELTAS, 'datos': b64(datos)})
    html = INDEX.read_text(encoding='utf-8')
    INDEX.write_text(PATRON.sub(lambda m: m.group(1) + nuevo + ';', html, count=1), encoding='utf-8')
    print(f'index.html actualizado: {len(apps)} apps cifradas.')

if __name__ == '__main__':
    orden = sys.argv[1:2] or ['']
    if orden[0] == 'sacar' and len(sys.argv) == 3:
        APPS.write_text(json.dumps(descifrar(sys.argv[2]), ensure_ascii=False, indent=1), encoding='utf-8')
        print(f'Lista en {APPS.relative_to(RAIZ)} (no la subas: está en .gitignore).')
    elif orden[0] == 'meter' and len(sys.argv) == 3:
        cifrar(json.loads(APPS.read_text(encoding='utf-8')), sys.argv[2])
    elif orden[0] == 'cambiar' and len(sys.argv) == 4:
        cifrar(descifrar(sys.argv[2]), sys.argv[3])
    else:
        print(__doc__)
