import os
import json
import ast
import urllib.request
import urllib.error

def reparar_codigo():
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        print("Error: No se encontró GEMINI_API_KEY.")
        return

    if not os.path.exists("error.log") or not os.path.exists("asistencia.py"):
        print("Faltan archivos necesarios (error.log o asistencia.py).")
        return

    with open("error.log", "r", encoding="utf-8") as f:
        log_error = f.read()[-4000:]  # Últimos 4000 caracteres del log

    with open("asistencia.py", "r", encoding="utf-8") as f:
        codigo_actual = f.read()

    # Salvaguarda: si es solo caída de internet/DNS sin error de Selenium/Chrome, no tocar el código
    if "ERR_NAME_NOT_RESOLVED" in log_error or "ERR_INTERNET_DISCONNECTED" in log_error:
        print("Fallo de red puro detectado. No se modificará el código.")
        return

    prompt = f"""Eres un ingeniero experto en Python y Selenium en GitHub Actions (Ubuntu Linux).
El siguiente script de automatización de asistencia (`asistencia.py`) falló tras 7 intentos.
Analiza el log de error y devuelve ÚNICAMENTE el código Python completo y corregido para `asistencia.py`.

Reglas estrictas:
- NO incluyas explicaciones, ni saludos, ni bloques markdown (nada de ```python).
- Mantén intactas las variables de entorno (`ASISTENCIA_USER`, `ASISTENCIA_PASSWORD`), horarios, feriados y validaciones.
- Asegúrate de que la sintaxis sea 100% válida en Python 3.10+.

--- LOG DEL ERROR ---
{log_error}

--- CÓDIGO ACTUAL (asistencia.py) ---
{codigo_actual}
"""

    url = f"[https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key=](https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key=){api_key}"
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.1}
    }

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

        # Limpiar posibles etiquetas markdown si el modelo las incluyera
        if nuevo_codigo.startswith("```python"):
            nuevo_codigo = nuevo_codigo[9:]
        if nuevo_codigo.startswith("```"):
            nuevo_codigo = nuevo_codigo[3:]
        if nuevo_codigo.endswith("```"):
            nuevo_codigo = nuevo_codigo[:-3]
        nuevo_codigo = nuevo_codigo.strip()

        # Validación de sintaxis antes de sobrescribir
        ast.parse(nuevo_codigo)

        with open("asistencia.py", "w", encoding="utf-8") as f:
            f.write(nuevo_codigo + "\n")

        print("¡Código actualizado y validado sintácticamente con éxito!")

    except SyntaxError as se:
        print(f"Gemini devolvió código con error de sintaxis, se aborta el cambio: {se}")
    except Exception as e:
        print(f"Error al consultar la API de Gemini: {e}")

if __name__ == "__main__":
    reparar_codigo()
