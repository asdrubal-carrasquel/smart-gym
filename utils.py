"""
Módulo de utilidades: validación de archivos y parsing de JSON.
"""

import json
from typing import Dict, Any, Optional
from pathlib import Path


# Extensiones de archivo permitidas
ALLOWED_AUDIO_EXTENSIONS = {".wav", ".mp3", ".m4a", ".ogg", ".flac"}
ALLOWED_IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".gif"}


def validate_audio_file(file) -> bool:
    """
    Valida que el archivo sea un formato de audio soportado.
    
    Args:
        file: Archivo cargado por Streamlit (tiene atributo 'name')
        
    Returns:
        bool: True si el archivo es válido
        
    Raises:
        ValueError: Si el archivo no es un formato de audio válido
    """
    if not hasattr(file, 'name'):
        raise ValueError("El archivo no tiene un nombre válido")
    
    file_extension = Path(file.name).suffix.lower()
    
    if file_extension not in ALLOWED_AUDIO_EXTENSIONS:
        raise ValueError(
            f"Formato de audio no soportado: {file_extension}. "
            f"Formatos permitidos: {', '.join(ALLOWED_AUDIO_EXTENSIONS)}"
        )
    
    return True


def validate_image_file(file) -> bool:
    """
    Valida que el archivo sea un formato de imagen soportado.
    
    Args:
        file: Archivo cargado por Streamlit (tiene atributo 'name')
        
    Returns:
        bool: True si el archivo es válido
        
    Raises:
        ValueError: Si el archivo no es un formato de imagen válido
    """
    if not hasattr(file, 'name'):
        raise ValueError("El archivo no tiene un nombre válido")
    
    file_extension = Path(file.name).suffix.lower()
    
    if file_extension not in ALLOWED_IMAGE_EXTENSIONS:
        raise ValueError(
            f"Formato de imagen no soportado: {file_extension}. "
            f"Formatos permitidos: {', '.join(ALLOWED_IMAGE_EXTENSIONS)}"
        )
    
    return True


def parse_json_safely(json_string: str) -> Optional[Dict[str, Any]]:
    """
    Parsea un string JSON de forma segura, manejando errores.
    
    Args:
        json_string: String que contiene JSON
        
    Returns:
        Dict[str, Any] o None: Diccionario parseado o None si hay error
    """
    if not json_string or not json_string.strip():
        return None
    
    try:
        # Limpiar el string si viene con markdown code blocks
        cleaned = json_string.strip()
        if cleaned.startswith("```json"):
            cleaned = cleaned[7:]
        elif cleaned.startswith("```"):
            cleaned = cleaned[3:]
        if cleaned.endswith("```"):
            cleaned = cleaned[:-3]
        cleaned = cleaned.strip()
        
        return json.loads(cleaned)
    except json.JSONDecodeError:
        return None
    except Exception:
        return None


def validate_workout_json(workout_data: Dict[str, Any]) -> bool:
    """
    Valida que el diccionario tenga la estructura correcta para un entrenamiento.
    Soporta tanto el formato antiguo (un ejercicio) como el nuevo (múltiples ejercicios).
    
    Args:
        workout_data: Diccionario con datos de entrenamiento
        
    Returns:
        bool: True si la estructura es válida
        
    Raises:
        ValueError: Si la estructura no es válida
    """
    # Nuevo formato: múltiples ejercicios
    if "ejercicios" in workout_data:
        if not isinstance(workout_data["ejercicios"], list):
            raise ValueError("El campo 'ejercicios' debe ser una lista")
        
        if len(workout_data["ejercicios"]) == 0:
            raise ValueError("La lista de ejercicios no puede estar vacía")
        
        # Validar cada ejercicio
        for idx, ejercicio in enumerate(workout_data["ejercicios"]):
            if not isinstance(ejercicio, dict):
                raise ValueError(f"El ejercicio en la posición {idx} debe ser un diccionario")
            
            if "ejercicio" not in ejercicio or not ejercicio.get("ejercicio"):
                raise ValueError(f"Campo requerido faltante: ejercicio (en ejercicio posición {idx})")
            
            if not isinstance(ejercicio["ejercicio"], str) or not ejercicio["ejercicio"].strip():
                raise ValueError(f"El campo 'ejercicio' debe ser un string no vacío (en ejercicio posición {idx})")
            
            # Validar tipos opcionales con valores por defecto
            try:
                float(ejercicio.get("peso", 0))
            except (ValueError, TypeError):
                raise ValueError(f"El campo 'peso' debe ser un número válido (en ejercicio posición {idx})")
            
            try:
                int(ejercicio.get("series", 1))
            except (ValueError, TypeError):
                raise ValueError(f"El campo 'series' debe ser un entero válido (en ejercicio posición {idx})")
            
            try:
                int(ejercicio.get("repeticiones", 1))
            except (ValueError, TypeError):
                raise ValueError(f"El campo 'repeticiones' debe ser un entero válido (en ejercicio posición {idx})")
        
        return True
    
    # Formato antiguo: un solo ejercicio
    required_fields = ["ejercicio", "peso", "series", "repeticiones"]
    
    for field in required_fields:
        if field not in workout_data:
            raise ValueError(f"Campo requerido faltante: {field}")
    
    # Validar tipos básicos
    if not isinstance(workout_data["ejercicio"], str):
        raise ValueError("El campo 'ejercicio' debe ser un string")
    
    try:
        float(workout_data["peso"])
    except (ValueError, TypeError):
        raise ValueError("El campo 'peso' debe ser un número válido")
    
    try:
        int(workout_data["series"])
    except (ValueError, TypeError):
        raise ValueError("El campo 'series' debe ser un entero válido")
    
    try:
        int(workout_data["repeticiones"])
    except (ValueError, TypeError):
        raise ValueError("El campo 'repeticiones' debe ser un entero válido")
    
    # Comentarios es opcional
    if "comentarios" in workout_data and workout_data["comentarios"] is not None:
        if not isinstance(workout_data["comentarios"], str):
            raise ValueError("El campo 'comentarios' debe ser un string o None")
    
    return True
