import urllib.request
import json
import sys
import time
import threading
import os
import re
import zipfile

URL = os.environ.get("URL", "")
KEY = os.environ.get("KEY", "")
MODEL = os.environ.get("MODEL", "")

url = f"{URL.rstrip('/')}/v1/chat/completions"
headers = {
    "Content-Type": "application/json",
    "Authorization": f"Bearer {KEY}"
}

ARCHIVO_MEMORIA = "historial_papiweb.json"
SYSTEM_PROMPT = {
    "role": "system",
    "content": (
        "Eres Copilot de Papiweb Desarrollos Informáticos. "
        "Cuando el usuario te pida crear archivos o un proyecto, entrega el código completo "
        "indicando siempre la ruta exacta justo antes de cada bloque de código usando el formato: "
        "ARCHIVO: ruta/del/archivo.ext seguido del bloque ```lenguaje ... ```."
    )
}

def cargar_historial():
    if os.path.exists(ARCHIVO_MEMORIA):
        try:
            with open(ARCHIVO_MEMORIA, "r", encoding="utf-8") as f:
                data = json.load(f)
                if data:
                    return data
        except Exception:
            pass
    return [SYSTEM_PROMPT]

def guardar_historial(hist):
    with open(ARCHIVO_MEMORIA, "w", encoding="utf-8") as f:
        json.dump(hist, f, ensure_ascii=False, indent=2)

historial = cargar_historial()

print("\033[1;36m" + "="*54)
print("  ⚡ PAPIWEB AI COPILOT | Terminal CLI + Memoria ⚡")
print(f"  Modelo: {MODEL}")
print("="*54 + "\033[0m")
if len(historial) > 1:
    print(f"\033[1;33m[i] Memoria recuperada ({len(historial)-1} mensajes previos).\033[0m")
print("Comandos útiles:")
print("  \033[1;32m/guardar\033[0m   -> Crea en disco los archivos de la última respuesta")
print("  \033[1;32m/descargar\033[0m -> Comprime una carpeta en .zip y genera link de descarga")
print("  \033[1;32m/limpiar\033[0m   -> Borra la memoria e inicia chat nuevo")
print("  \033[1;32msalir\033[0m      -> Termina el programa\n")

cargando = False

def animacion_pensando():
    frames = ["⠋", "⠙", "⠹", "⠸", "⠼", "⠴", "⠦", "⠧", "⠇", "⠏"]
    i = 0
    while cargando:
        sys.stdout.write(f"\r\033[1;33m{frames[i % len(frames)]} Papiweb pensando...\033[0m")
        sys.stdout.flush()
        time.sleep(0.08)
        i += 1
    sys.stdout.write("\r" + " " * 35 + "\r")
    sys.stdout.flush()

def escribir_tipo_copilot(texto):
    sys.stdout.write("\033[1;32mCopilot:\033[0m ")
    for letra in texto:
        sys.stdout.write(letra)
        sys.stdout.flush()
        time.sleep(0.004)
    print("\n")

def extraer_y_guardar_archivos(texto):
    patron = re.compile(r"ARCHIVO:\s*([^\n\r`]+)\s*\n+```[^\n]*\n(.*?)```", re.DOTALL)
    coincidencias = patron.findall(texto)
    if not coincidencias:
        print("\033[1;31m[!] No se detectaron bloques con formato 'ARCHIVO: ruta/archivo'.\033[0m")
        print("    Pídele al bot: 'Genera los archivos usando el formato ARCHIVO: ruta/nombre'.\n")
        return
    for ruta, contenido in coincidencias:
        ruta = ruta.strip().strip("*`")
        carpeta = os.path.dirname(ruta)
        if carpeta:
            os.makedirs(carpeta, exist_ok=True)
        with open(ruta, "w", encoding="utf-8") as f:
            f.write(contenido)
        print(f"\033[1;32m[+] Archivo creado en disco:\033[0m {ruta}")
    print()

def comprimir_y_subir():
    carpeta = input("\033[1;36mNombre de la carpeta a descargar (ej. papiweb-aprende-a-sumar):\033[0m ").strip()
    if not os.path.exists(carpeta):
        print(f"\033[1;31m[!] No existe la carpeta '{carpeta}'.\033[0m\n")
        return
    zip_name = f"{carpeta.rstrip('/')}.zip"
    with zipfile.ZipFile(zip_name, "w", zipfile.ZIP_DEFLATED) as zf:
        for root, _, files in os.walk(carpeta):
            for file in files:
                ruta_completa = os.path.join(root, file)
                zf.write(ruta_completa, os.path.relpath(ruta_completa, os.path.dirname(carpeta.rstrip('/'))))
    print(f"\033[1;32m[+] ZIP creado:\033[0m {zip_name}. Subiendo para descarga...")
    os.system(f"curl -T {zip_name} https://bashupload.com")
    print("\n")

while True:
    try:
        pregunta = input("\033[1;34mTú:\033[0m ")
    except (KeyboardInterrupt, EOFError):
        print("\n¡Hasta luego!")
        break

    cmd = pregunta.strip().lower()
    if cmd in ["salir", "exit", "quit"]:
        print("¡Hasta luego!")
        break
    if not pregunta.strip():
        continue
    if cmd == "/limpiar":
        historial = [SYSTEM_PROMPT]
        guardar_historial(historial)
        print("\033[1;33m[i] Memoria borrada.\033[0m\n")
        continue
    if cmd == "/guardar":
        if len(historial) > 1 and historial[-1]["role"] == "assistant":
            extraer_y_guardar_archivos(historial[-1]["content"])
        else:
            print("\033[1;31m[!] Aún no hay respuestas del asistente para guardar.\033[0m\n")
        continue
    if cmd == "/descargar":
        comprimir_y_subir()
        continue

    historial.append({"role": "user", "content": pregunta})
    data = {"model": MODEL, "messages": historial}

    cargando = True
    hilo = threading.Thread(target=animacion_pensando)
    hilo.start()

    try:
        req = urllib.request.Request(url, data=json.dumps(data).encode("utf-8"), headers=headers)
        with urllib.request.urlopen(req) as res:
            respuesta = json.loads(res.read().decode("utf-8"))["choices"][0]["message"]["content"]
    except Exception as e:
        cargando = False
        hilo.join()
        print(f"\033[1;31mError:\033[0m {e}\n")
        continue

    cargando = False
    hilo.join()

    escribir_tipo_copilot(respuesta)
    historial.append({"role": "assistant", "content": respuesta})
    guardar_historial(historial)
