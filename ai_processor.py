"""
Módulo para procesamiento de IA usando Hugging Face Inference API y Google Gemini.
"""

import os
import json
import base64
import requests
import google.generativeai as genai
from typing import Dict, Any, Optional
from dotenv import load_dotenv
from PIL import Image
import io
import time

# Intentar importar pytesseract (opcional, para fallback local)
try:
    import pytesseract
    TESSERACT_AVAILABLE = True
    
    # Intentar configurar la ruta de Tesseract si no está en PATH (Windows común)
    # Esto es útil si Tesseract está instalado pero no está en el PATH
    if os.name == 'nt':  # Windows
        # Rutas comunes donde Tesseract puede estar instalado en Windows
        common_paths = [
            r"C:\Program Files\Tesseract-OCR\tesseract.exe",
            r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
            r"C:\Users\{}\AppData\Local\Programs\Tesseract-OCR\tesseract.exe".format(os.getenv('USERNAME', '')),
        ]
        
        # Verificar si tesseract está en PATH, si no, intentar rutas comunes
        try:
            pytesseract.get_tesseract_version()
        except Exception:
            # Si no está en PATH, intentar configurar manualmente
            for path in common_paths:
                if os.path.exists(path):
                    pytesseract.pytesseract.tesseract_cmd = path
                    break
except ImportError:
    TESSERACT_AVAILABLE = False

# Cargar variables de entorno
load_dotenv()

# Configuración de APIs
HF_API_BASE = "https://api-inference.huggingface.co/models"
HF_TOKEN = os.getenv("HF_TOKEN")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

# Configurar Gemini
if GEMINI_API_KEY:
    genai.configure(api_key=GEMINI_API_KEY)


def transcribe_audio(audio_file) -> str:
    """
    Transcribe audio usando Hugging Face Whisper API.
    
    Args:
        audio_file: Archivo de audio (WAV/MP3) cargado por Streamlit
        
    Returns:
        str: Texto transcrito del audio
        
    Raises:
        ValueError: Si no hay token de HF configurado
        requests.RequestException: Si hay error en la llamada a la API
    """
    if not HF_TOKEN:
        raise ValueError("HF_TOKEN no está configurado en las variables de entorno")
    
    model = "openai/whisper-large-v3"
    api_url = f"{HF_API_BASE}/{model}"
    
    headers = {"Authorization": f"Bearer {HF_TOKEN}"}
    
    try:
        # Leer el archivo de audio
        audio_bytes = audio_file.read()
        
        # Realizar la petición a la API
        response = requests.post(
            api_url,
            headers=headers,
            data=audio_bytes,
            timeout=30
        )
        response.raise_for_status()
        
        result = response.json()
        
        # Extraer el texto transcrito
        if isinstance(result, dict) and "text" in result:
            return result["text"]
        elif isinstance(result, str):
            return result
        else:
            raise ValueError(f"Respuesta inesperada de la API: {result}")
            
    except requests.exceptions.RequestException as e:
        raise requests.exceptions.RequestException(
            f"Error al transcribir audio: {str(e)}"
        ) from e
    except Exception as e:
        raise Exception(f"Error inesperado al transcribir audio: {str(e)}") from e


def extract_text_from_image(image_file) -> str:
    """
    Extrae texto de una imagen usando Hugging Face API o Tesseract OCR local como fallback.
    Intenta con varios modelos de Hugging Face en orden de preferencia.
    Si todos fallan, usa Tesseract OCR local si está disponible.
    
    Args:
        image_file: Archivo de imagen (JPG/PNG) cargado por Streamlit
        
    Returns:
        str: Texto extraído de la imagen
        
    Raises:
        ValueError: Si no hay token de HF configurado (solo si Tesseract no está disponible)
        requests.RequestException: Si hay error en la llamada a la API y Tesseract falla
    """
    if not HF_TOKEN:
        raise ValueError("HF_TOKEN no está configurado en las variables de entorno")
    
    # Lista de modelos a probar en orden de preferencia
    # Nota: Muchos modelos OCR específicos no están disponibles en la API gratuita (410 Gone)
    # Usamos Vision Language Models (VLM) que pueden leer texto de imágenes
    # Estos modelos usan "image-text-to-text" y suelen estar más disponibles
    models = [
        "Qwen/Qwen2-VL-2B-Instruct",  # Modelo VLM compacto que puede leer texto
        "Qwen/Qwen2-VL-7B-Instruct",  # Versión más grande del modelo Qwen
        "llava-hf/llava-1.5-7b-hf",  # Modelo LLaVA que puede leer texto de imágenes
        "Salesforce/blip-image-captioning-base",  # Modelo BLIP (puede describir texto en imágenes)
    ]
    
    headers = {"Authorization": f"Bearer {HF_TOKEN}"}
    
    # Leer el archivo de imagen una sola vez
    image_bytes = image_file.read()
    
    # Intentar con cada modelo hasta que uno funcione
    last_error = None
    for model in models:
        api_url = f"{HF_API_BASE}/{model}"
        
        try:
            # Los modelos VLM (Vision Language Models) requieren un prompt en formato JSON
            # Intentar primero con formato JSON que incluye la imagen en base64 y un prompt
            import base64
            image_base64 = base64.b64encode(image_bytes).decode('utf-8')
            
            # Prompt para que el modelo extraiga el texto de la imagen
            prompt = "Extrae todo el texto que veas en esta imagen. Transcribe exactamente todo el texto visible, incluyendo números, palabras y cualquier información escrita."
            
            # Intentar con formato image-text-to-text (para modelos VLM)
            json_payload = {
                "inputs": {
                    "image": image_base64,
                    "prompt": prompt
                }
            }
            headers_json = {**headers, "Content-Type": "application/json"}
            response = requests.post(
                api_url,
                headers=headers_json,
                json=json_payload,
                timeout=30
            )
            
            # Si falla, intentar con formato más simple (solo imagen)
            if response.status_code in [400, 422, 415]:
                # Intentar con formato binario directo
                response = requests.post(
                    api_url,
                    headers=headers,
                    data=image_bytes,
                    timeout=30
                )
            
            # Si aún falla, intentar con formato JSON simple
            if response.status_code in [400, 422, 415]:
                json_payload_simple = {"inputs": image_base64}
                headers_json = {**headers, "Content-Type": "application/json"}
                response = requests.post(
                    api_url,
                    headers=headers_json,
                    json=json_payload_simple,
                    timeout=30
                )
            
            # Si el modelo no está disponible (410 Gone), intentar con el siguiente
            if response.status_code == 410:
                last_error = f"Modelo {model} ya no está disponible (410 Gone)"
                continue
            
            response.raise_for_status()
            
            result = response.json()
            
            # Verificar si el modelo está cargando (puede tardar la primera vez)
            if isinstance(result, dict) and "error" in result:
                error_msg = result.get("error", "")
                if "loading" in error_msg.lower() or "model is currently loading" in error_msg.lower():
                    # Esperar un poco y reintentar
                    import time
                    time.sleep(5)
                    response = requests.post(
                        api_url,
                        headers=headers,
                        data=image_bytes,
                        timeout=60
                    )
                    response.raise_for_status()
                    result = response.json()
            
            # Extraer el texto - diferentes modelos devuelven el texto en diferentes formatos
            # Los modelos VLM pueden devolver texto generado en respuesta al prompt
            extracted_text = None
            
            if isinstance(result, dict):
                # Modelos VLM pueden devolver en "generated_text" o "text"
                if "generated_text" in result:
                    extracted_text = result["generated_text"]
                elif "text" in result:
                    extracted_text = result["text"]
                elif "output" in result:
                    # Algunos modelos devuelven el texto en "output"
                    if isinstance(result["output"], str):
                        extracted_text = result["output"]
                    elif isinstance(result["output"], dict) and "text" in result["output"]:
                        extracted_text = result["output"]["text"]
                elif "result" in result:
                    # Algunos modelos usan "result"
                    if isinstance(result["result"], str):
                        extracted_text = result["result"]
                elif "answer" in result:
                    # Algunos modelos VLM usan "answer"
                    extracted_text = result["answer"]
                elif len(result) == 1:
                    # Si solo hay una clave, usar su valor
                    first_value = list(result.values())[0]
                    if isinstance(first_value, str):
                        extracted_text = first_value
                    elif isinstance(first_value, list) and len(first_value) > 0:
                        # Algunos modelos devuelven una lista dentro del dict
                        if isinstance(first_value[0], str):
                            extracted_text = " ".join(first_value)
                        elif isinstance(first_value[0], dict) and "generated_text" in first_value[0]:
                            extracted_text = " ".join([item.get("generated_text", "") for item in first_value if isinstance(item, dict)])
            elif isinstance(result, str):
                extracted_text = result
            elif isinstance(result, list) and len(result) > 0:
                # Algunos modelos devuelven una lista directamente
                if isinstance(result[0], dict):
                    # Si es lista de dicts, extraer texto de cada uno
                    texts = []
                    for item in result:
                        if isinstance(item, dict):
                            if "generated_text" in item:
                                texts.append(item["generated_text"])
                            elif "text" in item:
                                texts.append(item["text"])
                    if texts:
                        extracted_text = " ".join(texts)
                elif isinstance(result[0], str):
                    extracted_text = " ".join(result)
            
            if extracted_text:
                return extracted_text
            else:
                # Si no se puede extraer texto, intentar con el siguiente modelo
                last_error = f"Respuesta inesperada de la API con modelo {model}: {result}"
                continue
                
        except requests.exceptions.HTTPError as e:
            # Si es un error 410 (Gone) o 404 (Not Found), intentar con el siguiente modelo
            if e.response.status_code in [410, 404]:
                last_error = f"Modelo {model} no disponible: {str(e)}"
                continue
            # Para otros errores HTTP, intentar con el siguiente modelo también
            last_error = f"Error HTTP con modelo {model}: {str(e)}"
            continue
        except requests.exceptions.RequestException as e:
            # Para errores de conexión, intentar con el siguiente modelo
            last_error = f"Error de conexión con modelo {model}: {str(e)}"
            continue
    
    # Si todos los modelos de Hugging Face fallaron, intentar con Tesseract OCR local como fallback
    if TESSERACT_AVAILABLE:
        try:
            # Resetear el archivo para leerlo de nuevo
            image_file.seek(0)
            # Abrir la imagen con PIL
            image = Image.open(io.BytesIO(image_file.read()))
            
            # Intentar extraer texto usando Tesseract OCR
            # Primero intentar con español e inglés
            try:
                text = pytesseract.image_to_string(image, lang='spa+eng')
            except Exception:
                # Si falla con idiomas específicos, intentar sin especificar idioma
                text = pytesseract.image_to_string(image)
            
            if text and text.strip():
                return text.strip()
            else:
                raise ValueError("Tesseract no pudo extraer texto de la imagen (texto vacío)")
                
        except Exception as tesseract_error:
            # Capturar cualquier error relacionado con Tesseract
            error_str = str(tesseract_error).lower()
            is_path_error = (
                "tesseract is not installed" in error_str or
                "not in your path" in error_str or
                "tesseract not found" in error_str or
                isinstance(tesseract_error, FileNotFoundError) or
                ("tesseract" in error_str and "path" in error_str)
            )
            
            if is_path_error:
                # Tesseract no está instalado o no está en el PATH
                error_message = (
                    f"❌ Error: Todos los modelos de Hugging Face fallaron y Tesseract OCR no está disponible.\n\n"
                    f"Último error de Hugging Face: {last_error}\n"
                    f"Error de Tesseract: {str(tesseract_error)}\n\n"
                    "📋 **Solución: Instalar y configurar Tesseract OCR**\n\n"
                    "**Windows:**\n"
                    "1. Descarga desde: https://github.com/UB-Mannheim/tesseract/wiki\n"
                    "2. Instala Tesseract (por defecto en `C:\\Program Files\\Tesseract-OCR`)\n"
                    "3. **Agregar al PATH desde PowerShell (como Administrador):**\n"
                    "   ```powershell\n"
                    "   $tesseractPath = \"C:\\Program Files\\Tesseract-OCR\"\n"
                    "   [Environment]::SetEnvironmentVariable(\"Path\", $env:Path + \";$tesseractPath\", \"User\")\n"
                    "   ```\n"
                    "4. **Cierra y reabre tu terminal/IDE** (¡IMPORTANTE!)\n"
                    "5. Verifica: `tesseract --version`\n\n"
                    "**Si Tesseract ya está instalado pero no funciona:**\n"
                    "- Verifica que esté en el PATH: `echo $env:Path` (PowerShell)\n"
                    "- Busca la carpeta de Tesseract y agrega esa ruta al PATH\n\n"
                    "**Linux:**\n"
                    "```bash\nsudo apt-get install tesseract-ocr tesseract-ocr-spa\n```\n\n"
                    "**Mac:**\n"
                    "```bash\nbrew install tesseract tesseract-lang\n```\n\n"
                    "💡 **Alternativa inmediata:** Usa un archivo de audio en lugar de imagen. "
                    "La transcripción de audio funciona de manera más confiable."
                )
                raise requests.exceptions.RequestException(error_message)
            else:
                # Si Tesseract también falla por otra razón
                error_message = (
                    f"❌ Error: Todos los modelos de Hugging Face fallaron.\n"
                    f"Tesseract OCR local también falló: {str(tesseract_error)}\n\n"
                    f"Último error de Hugging Face: {last_error}\n\n"
                    "💡 **Solución recomendada:** Usa un archivo de audio en lugar de imagen. "
                    "La transcripción de audio con Whisper funciona de manera más confiable.\n\n"
                    "Si necesitas usar imágenes, verifica:\n"
                    "1. Que Tesseract esté correctamente instalado y en el PATH\n"
                    "2. Que la imagen contenga texto legible y esté en buen formato"
                )
                raise requests.exceptions.RequestException(error_message)
    else:
        # Si pytesseract no está instalado como paquete Python
        error_message = (
            f"❌ Error: Todos los modelos de Hugging Face fallaron (error 410 - no disponibles).\n"
            f"Último error: {last_error}\n\n"
            "📦 **Instala Tesseract OCR para usar como fallback:**\n\n"
            "1. Instala el paquete Python (ya está en requirements.txt):\n"
            "   ```bash\n   pip install pytesseract\n   ```\n\n"
            "2. Instala Tesseract OCR en tu sistema:\n\n"
            "   **Windows:** Descarga desde https://github.com/UB-Mannheim/tesseract/wiki\n"
            "   **Linux:** `sudo apt-get install tesseract-ocr tesseract-ocr-spa`\n"
            "   **Mac:** `brew install tesseract tesseract-lang`\n\n"
            "💡 **Alternativa inmediata:** Usa un archivo de audio en lugar de imagen. "
            "La transcripción de audio funciona de manera más confiable."
        )
        raise requests.exceptions.RequestException(error_message)


def extract_workout_data(text: str) -> Dict[str, Any]:
    """
    Extrae datos estructurados de entrenamiento usando Gemini API.
    Soporta múltiples ejercicios organizados por grupos musculares.
    Intenta con varios modelos en orden de preferencia.
    
    Args:
        text: Texto del que extraer los datos de entrenamiento
        
    Returns:
        Dict[str, Any]: Diccionario con la estructura:
            - comentarios_sesion (str, opcional): Comentarios generales de la sesión
            - ejercicios (List[Dict]): Lista de ejercicios, cada uno con:
                - grupo_muscular (str): Grupo muscular (ej: "Hombro", "Pecho", "Piernas")
                - ejercicio (str): Nombre del ejercicio
                - peso (float): Peso en kilogramos
                - series (int): Número de series
                - repeticiones (int): Número de repeticiones
                - comentarios (str, opcional): Comentarios del ejercicio
            
    Raises:
        ValueError: Si no hay API key de Gemini configurado
        Exception: Si hay error al procesar con Gemini
    """
    if not GEMINI_API_KEY:
        raise ValueError("GEMINI_API_KEY no está configurado en las variables de entorno")
    
    system_prompt = (
        "Eres un asistente que extrae datos de entrenamiento de texto. "
        "Analiza el texto y extrae TODOS los ejercicios organizados por grupos musculares.\n\n"
        "Devuelve ÚNICAMENTE un JSON válido con la siguiente estructura:\n"
        "{\n"
        "  \"comentarios_sesion\": \"comentarios generales de la sesión o null\",\n"
        "  \"ejercicios\": [\n"
        "    {\n"
        "      \"grupo_muscular\": \"nombre del grupo muscular (ej: Hombro, Pecho, Piernas, Biceps)\",\n"
        "      \"ejercicio\": \"nombre del ejercicio\",\n"
        "      \"peso\": 0.0,  // peso en kilogramos (usa 0 si no se especifica)\n"
        "      \"series\": 1,  // número de series (usa 1 si no se especifica)\n"
        "      \"repeticiones\": 1,  // número de repeticiones por serie (usa 1 si no se especifica)\n"
        "      \"comentarios\": \"comentarios del ejercicio o null\"\n"
        "    }\n"
        "  ]\n"
        "}\n\n"
        "REGLAS IMPORTANTES:\n"
        "1. Extrae TODOS los ejercicios mencionados en el texto\n"
        "2. Organiza los ejercicios por grupo muscular según el texto\n"
        "3. Si un ejercicio tiene múltiples series con diferentes pesos/repeticiones, crea una entrada por cada serie o usa el promedio\n"
        "4. Si el formato es 'peso x repeticiones' (ej: 80x8), interpreta como peso=80, repeticiones=8, series=1\n"
        "5. Si solo hay un número (ej: 50), intenta inferir si es peso o repeticiones según el contexto\n"
        "6. El campo 'grupo_muscular' debe ser claro y consistente (usa mayúscula inicial)\n"
        "7. Si no hay grupo muscular explícito, intenta inferirlo del nombre del ejercicio\n\n"
        "IMPORTANTE: Devuelve SOLO el JSON, sin markdown, sin código, sin explicaciones.\n\n"
        "Ejemplo de formato correcto:\n"
        "Si el texto tiene 'Hombro: Maquina press hombro 50x8, 54x8, 59x4', devuelve:\n"
        "{\"comentarios_sesion\": null, \"ejercicios\": [{\"grupo_muscular\": \"Hombro\", \"ejercicio\": \"Maquina press hombro\", \"peso\": 54.0, \"series\": 3, \"repeticiones\": 6, \"comentarios\": null}]}"
    )
    
    # Lista de modelos a probar en orden de preferencia
    models_to_try = [
        'gemini-2.0-flash',      # Modelo estable y rápido
        'gemini-2.5-flash',      # Versión más reciente
        'gemini-1.5-flash',      # Fallback por si acaso está disponible
        'gemini-pro',            # Modelo alternativo
    ]
    
    last_error = None
    for model_name in models_to_try:
        try:
            # Configurar el modelo
            model = genai.GenerativeModel(model_name)
            
            # Crear el prompt completo
            prompt = f"{system_prompt}\n\nTexto a procesar:\n{text}"
            
            # Generar respuesta
            response = model.generate_content(prompt)
            
            # Extraer el texto de la respuesta
            response_text = response.text.strip()
            
            # Limpiar el texto si viene con markdown code blocks
            if response_text.startswith("```json"):
                response_text = response_text[7:]
            elif response_text.startswith("```"):
                response_text = response_text[3:]
            if response_text.endswith("```"):
                response_text = response_text[:-3]
            response_text = response_text.strip()
            
            # Parsear JSON
            try:
                workout_data = json.loads(response_text)
            except json.JSONDecodeError as json_err:
                # Si falla el parsing, intentar extraer JSON del texto
                import re
                # Buscar JSON completo (puede estar en múltiples líneas)
                json_match = re.search(r'\{.*\}', response_text, re.DOTALL)
                if json_match:
                    try:
                        workout_data = json.loads(json_match.group(0))
                    except:
                        raise ValueError(f"Error al parsear JSON: {str(json_err)}\nRespuesta recibida: {response_text[:500]}")
                else:
                    raise ValueError(f"Error al parsear JSON: {str(json_err)}\nRespuesta recibida: {response_text[:500]}")
            
            # Validar estructura: debe tener 'ejercicios' como lista
            if "ejercicios" not in workout_data:
                raise ValueError("El JSON generado no contiene la clave 'ejercicios'")
            
            if not isinstance(workout_data["ejercicios"], list):
                raise ValueError("El campo 'ejercicios' debe ser una lista")
            
            if len(workout_data["ejercicios"]) == 0:
                raise ValueError("La lista de ejercicios está vacía")
            
            # Validar y normalizar cada ejercicio
            ejercicios_validados = []
            for idx, ejercicio in enumerate(workout_data["ejercicios"]):
                if not isinstance(ejercicio, dict):
                    continue  # Saltar ejercicios inválidos
                
                # Validar y completar campos requeridos
                ejercicio_validado = {}
                
                # Grupo muscular
                if "grupo_muscular" not in ejercicio or not ejercicio.get("grupo_muscular"):
                    ejercicio_validado["grupo_muscular"] = "General"
                else:
                    ejercicio_validado["grupo_muscular"] = str(ejercicio["grupo_muscular"]).strip()
                
                # Ejercicio (obligatorio)
                ejercicio_nombre = ejercicio.get("ejercicio", "")
                if not ejercicio_nombre or not str(ejercicio_nombre).strip():
                    continue  # Saltar si no tiene nombre de ejercicio
                ejercicio_validado["ejercicio"] = str(ejercicio_nombre).strip()
                
                # Peso
                try:
                    ejercicio_validado["peso"] = float(ejercicio.get("peso", 0))
                    if ejercicio_validado["peso"] < 0:
                        ejercicio_validado["peso"] = 0.0
                except (ValueError, TypeError):
                    ejercicio_validado["peso"] = 0.0
                
                # Series
                try:
                    ejercicio_validado["series"] = int(ejercicio.get("series", 1))
                    if ejercicio_validado["series"] <= 0:
                        ejercicio_validado["series"] = 1
                except (ValueError, TypeError):
                    ejercicio_validado["series"] = 1
                
                # Repeticiones
                try:
                    ejercicio_validado["repeticiones"] = int(ejercicio.get("repeticiones", 1))
                    if ejercicio_validado["repeticiones"] <= 0:
                        ejercicio_validado["repeticiones"] = 1
                except (ValueError, TypeError):
                    ejercicio_validado["repeticiones"] = 1
                
                # Comentarios
                if "comentarios" in ejercicio and ejercicio["comentarios"]:
                    ejercicio_validado["comentarios"] = str(ejercicio["comentarios"]).strip()
                    if not ejercicio_validado["comentarios"]:
                        ejercicio_validado["comentarios"] = None
                else:
                    ejercicio_validado["comentarios"] = None
                
                # Orden (para mantener el orden dentro del grupo)
                ejercicio_validado["orden"] = idx
                
                ejercicios_validados.append(ejercicio_validado)
            
            if len(ejercicios_validados) == 0:
                raise ValueError("No se pudieron validar ejercicios del JSON generado")
            
            # Comentarios de sesión
            resultado = {
                "comentarios_sesion": None,
                "ejercicios": ejercicios_validados
            }
            
            if "comentarios_sesion" in workout_data and workout_data["comentarios_sesion"]:
                resultado["comentarios_sesion"] = str(workout_data["comentarios_sesion"]).strip()
                if not resultado["comentarios_sesion"]:
                    resultado["comentarios_sesion"] = None
            
            return resultado
            
        except Exception as model_error:
            # Si el modelo no está disponible (404), intentar con el siguiente
            error_str = str(model_error).lower()
            if "404" in error_str or "not found" in error_str or "not supported" in error_str:
                last_error = f"Modelo {model_name} no disponible: {str(model_error)}"
                continue
            # Si es un error de cuota (429), intentar con el siguiente modelo o esperar
            elif "429" in error_str or "quota" in error_str or "rate limit" in error_str:
                # Extraer tiempo de espera si está disponible
                wait_time = 0
                if "retry_delay" in error_str or "retry in" in error_str:
                    # Intentar extraer el tiempo de espera del mensaje
                    import re
                    wait_match = re.search(r'retry in ([\d.]+)s', error_str)
                    if wait_match:
                        wait_time = float(wait_match.group(1)) + 1  # Agregar 1 segundo de margen
                
                last_error = f"Cuota excedida para modelo {model_name}: {str(model_error)[:200]}"
                
                # Si es el último modelo y hay tiempo de espera, esperar y reintentar una vez
                if model_name == models_to_try[-1] and wait_time > 0:
                    try:
                        time.sleep(wait_time)
                        # Reintentar una vez más
                        model = genai.GenerativeModel(model_name)
                        prompt = f"{system_prompt}\n\nTexto a procesar:\n{text}"
                        response = model.generate_content(prompt)
                        response_text = response.text.strip()
                        
                        # Limpiar y parsear (mismo código que arriba)
                        if response_text.startswith("```json"):
                            response_text = response_text[7:]
                        elif response_text.startswith("```"):
                            response_text = response_text[3:]
                        if response_text.endswith("```"):
                            response_text = response_text[:-3]
                        response_text = response_text.strip()
                        
                        workout_data = json.loads(response_text)
                        
                        required_keys = ["ejercicio", "peso", "series", "repeticiones"]
                        for key in required_keys:
                            if key not in workout_data:
                                raise ValueError(f"El JSON generado no contiene la clave requerida: {key}")
                        
                        workout_data["ejercicio"] = str(workout_data["ejercicio"])
                        workout_data["peso"] = float(workout_data["peso"])
                        workout_data["series"] = int(workout_data["series"])
                        workout_data["repeticiones"] = int(workout_data["repeticiones"])
                        
                        if "comentarios" not in workout_data:
                            workout_data["comentarios"] = None
                        elif workout_data["comentarios"]:
                            workout_data["comentarios"] = str(workout_data["comentarios"])
                        else:
                            workout_data["comentarios"] = None
                        
                        return workout_data
                    except Exception:
                        # Si el reintento falla, continuar con el siguiente modelo o lanzar error
                        pass
                
                # Intentar con el siguiente modelo
                continue
            # Si es un error de JSON, también intentar con el siguiente modelo
            elif isinstance(model_error, json.JSONDecodeError):
                last_error = f"Error al parsear JSON con modelo {model_name}: {str(model_error)}"
                continue
            # Para otros errores, lanzar directamente
            else:
                raise Exception(f"Error al extraer datos de entrenamiento con modelo {model_name}: {str(model_error)}") from model_error
    
    # Si todos los modelos fallaron
    error_message = (
        f"❌ Error: Se intentaron {len(models_to_try)} modelos de Gemini sin éxito.\n"
        f"Último error: {last_error}\n\n"
    )
    
    # Agregar mensaje específico si el problema es de cuota
    if "quota" in last_error.lower() or "429" in last_error.lower():
        error_message += (
            "📊 **Problema de Cuota de Gemini API:**\n\n"
            "El plan gratuito de Gemini tiene límites de uso. Opciones:\n\n"
            "1. **Esperar unos minutos** y volver a intentar (los límites se resetean periódicamente)\n"
            "2. **Verificar tu cuota** en: https://ai.dev/rate-limit\n"
            "3. **Revisar límites** en: https://ai.google.dev/gemini-api/docs/rate-limits\n"
            "4. **Actualizar tu plan** si necesitas más cuota\n\n"
            "💡 **Nota:** El plan gratuito puede tener límites muy bajos o estar agotado.\n"
        )
    else:
        error_message += "Verifica que tu API key de Gemini sea válida y tenga acceso a los modelos."
    
    raise Exception(error_message)
