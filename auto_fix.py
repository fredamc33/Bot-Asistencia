import os
import json
import ast
import time
import urllib.request
import urllib.error

def reparar_codigo():
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        print("Error: No se encontró GEMINI_API_KEY.")
        return

    archivo_objetivo = "asistencia.py"

    if not os.path.exists("error.log") or not os.path.exists(archivo_objetivo):
        print(f"Faltan archivos necesarios (error.log o {archivo_objetivo}).")
        return

    with open("error.log", "r", encoding="utf-8") as f:
        log_error = f.read()[-4000:]

    with open(archivo_objetivo, "r", encoding="utf-8") as f:
        codigo_actual = f.read()

    # Salvaguarda: no modificar el código si es un fallo puro de red o DNS
    if "ERR_NAME_NOT_RESOLVED" in log_error or "ERR_INTERNET_DISCONNECTED" in log_error:
        print("Fallo de red puro detectado. No se modificará el código.")
        return

    prompt = f"""Eres un ingeniero experto en Python y Selenium en GitHub Actions (Ubuntu Linux).
El siguiente script de automatización de asistencia (`{archivo_objetivo}`) falló tras 7 intentos.
Analiza el log de error y devuelve ÚNICAMENTE el código Python completo y corregido para `{archivo_objetivo}`.

Reglas estrictas:
- NO incluyas explicaciones, ni saludos, ni bloques markdown (nada de ```python).
- Mantén intactas las variables de entorno (`ASISTENCIA_USER`, `ASISTENCIA_PASSWORD`), horarios, feriados y validaciones.
- Asegúrate de que la sintaxis sea 100% válida en Python 3.10+.

--- LOG DEL ERROR ---
{log_error}

--- CÓDIGO ACTUAL ({archivo_objetivo}) ---
{codigo_actual}
"""

    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.1}
    }

    modelos = [
        "gemini-3.8-flash",
        "gemini-3.8-flash-lite",
        "gemini-flash-latest"
    ]

    dominio = ".".join(["generativelanguage", "googleapis", "com"])
    host = f"https://{dominio}/v1beta/models"
    nuevo_codigo = None

    for modelo in modelos:
        print(f"Consultando modelo: {modelo}...")
        url = f"{host}/{modelo}:generateContent?key={api_key}"
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST"
        )

        try:
            with urllib.request.urlopen(req, timeout=60) as response:
                resultado = json.loads(response.read().decode("utf-8"))
                nuevo_codigo = resultado["candidates"][0]["content"]["parts"][0]["text"].strip()
                print(f"Respuesta recibida correctamente desde {modelo}.")
                break
        except urllib.error.HTTPError as he:
            detalle = he.read().decode("utf-8")
            print(f"Modelo {modelo} devolvió HTTP {he.code}: {detalle}")
            print("Probando siguiente modelo de respaldo en 3 segundos...")
            time.sleep(3)
            continue
        except Exception as e:
            print(f"Error de conexión con {modelo}: {e}")
            time.sleep(3)
            continue

    if not nuevo_codigo:
        print("No se pudo obtener respuesta de ninguno de los modelos disponibles.")
        return

    if nuevo_codigo.startswith("```python"):
        nuevo_codigo = nuevo_codigo[9:]
    if nuevo_codigo.startswith("```"):
        nuevo_codigo = nuevo_codigo[3:]
    if nuevo_codigo.endswith("```"):
        nuevo_codigo = nuevo_codigo[:-3]
    nuevo_codigo = nuevo_codigo.strip()

    try:
        ast.parse(nuevo_codigo)
        with open(archivo_objetivo, "w", encoding="utf-8") as f:
            f.write(nuevo_codigo + "\n")
        print("¡Código actualizado y validado sintácticamente con éxito!")
    except SyntaxError as se:
        print(f"Gemini devolvió código con error de sintaxis, se aborta el cambio: {se}")

if __name__ == "__main__":
    reparar_codigo()
