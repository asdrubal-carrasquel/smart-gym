"""
Módulo para operaciones de base de datos con Supabase.
"""

import os
from typing import Dict, Any, List, Optional
from supabase import create_client, Client
from dotenv import load_dotenv

# Cargar variables de entorno
load_dotenv()

# Variables de entorno para Supabase
SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")

# Cliente Supabase (se inicializa con init_supabase)
_supabase_client: Optional[Client] = None


def init_supabase() -> Client:
    """
    Inicializa y retorna el cliente de Supabase desde variables de entorno.
    
    Returns:
        Client: Cliente de Supabase configurado
        
    Raises:
        ValueError: Si SUPABASE_URL o SUPABASE_KEY no están configurados
        Exception: Si hay error al crear el cliente
    """
    global _supabase_client
    
    if not SUPABASE_URL:
        raise ValueError("SUPABASE_URL no está configurado en las variables de entorno")
    
    if not SUPABASE_KEY:
        raise ValueError("SUPABASE_KEY no está configurado en las variables de entorno")
    
    try:
        if _supabase_client is None:
            _supabase_client = create_client(SUPABASE_URL, SUPABASE_KEY)
        return _supabase_client
    except Exception as e:
        raise Exception(f"Error al inicializar cliente de Supabase: {str(e)}") from e


def _validate_workout_data(workout_data: Dict[str, Any]) -> None:
    """
    Valida los datos de entrenamiento antes de insertar.
    
    Args:
        workout_data: Diccionario con los datos de entrenamiento
        
    Raises:
        ValueError: Si los datos no son válidos
    """
    required_fields = ["ejercicio", "peso", "series", "repeticiones"]
    
    for field in required_fields:
        if field not in workout_data:
            raise ValueError(f"Campo requerido faltante: {field}")
    
    # Validar tipos
    if not isinstance(workout_data["ejercicio"], str) or not workout_data["ejercicio"].strip():
        raise ValueError("El campo 'ejercicio' debe ser un string no vacío")
    
    try:
        peso = float(workout_data["peso"])
        if peso < 0:
            raise ValueError("El campo 'peso' debe ser un número positivo")
    except (ValueError, TypeError):
        raise ValueError("El campo 'peso' debe ser un número válido")
    
    try:
        series = int(workout_data["series"])
        if series <= 0:
            raise ValueError("El campo 'series' debe ser un entero positivo")
    except (ValueError, TypeError):
        raise ValueError("El campo 'series' debe ser un entero válido")
    
    try:
        repeticiones = int(workout_data["repeticiones"])
        if repeticiones <= 0:
            raise ValueError("El campo 'repeticiones' debe ser un entero positivo")
    except (ValueError, TypeError):
        raise ValueError("El campo 'repeticiones' debe ser un entero válido")
    
    # Comentarios es opcional, pero si está presente debe ser string
    if "comentarios" in workout_data and workout_data["comentarios"] is not None:
        if not isinstance(workout_data["comentarios"], str):
            raise ValueError("El campo 'comentarios' debe ser un string o None")


def save_workout_session(workout_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Guarda una sesión de entrenamiento con múltiples ejercicios organizados por grupos musculares.
    
    Args:
        workout_data: Diccionario con los datos de la sesión:
            - comentarios_sesion (str, optional): Comentarios generales de la sesión
            - ejercicios (List[Dict]): Lista de ejercicios, cada uno con:
                - grupo_muscular (str): Grupo muscular
                - ejercicio (str): Nombre del ejercicio
                - peso (float): Peso utilizado
                - series (int): Número de series
                - repeticiones (int): Número de repeticiones
                - comentarios (str, optional): Comentarios del ejercicio
                - orden (int, optional): Orden dentro del grupo muscular
            
    Returns:
        Dict[str, Any]: Sesión insertada con id, created_at y total_ejercicios
        
    Raises:
        ValueError: Si los datos no son válidos
        Exception: Si hay error al insertar en Supabase
    """
    # Validar estructura
    if "ejercicios" not in workout_data:
        raise ValueError("El campo 'ejercicios' es requerido")
    
    if not isinstance(workout_data["ejercicios"], list) or len(workout_data["ejercicios"]) == 0:
        raise ValueError("El campo 'ejercicios' debe ser una lista no vacía")
    
    # Inicializar cliente si no está inicializado
    supabase = init_supabase()
    
    try:
        # 1. Crear la sesión de entrenamiento
        sesion_data = {
            "total_ejercicios": len(workout_data["ejercicios"]),
            "comentarios_sesion": None
        }
        
        if "comentarios_sesion" in workout_data and workout_data["comentarios_sesion"]:
            comentarios = str(workout_data["comentarios_sesion"]).strip()
            if comentarios:
                sesion_data["comentarios_sesion"] = comentarios
        
        sesion_response = supabase.table("sesiones_entrenamiento").insert(sesion_data).execute()
        
        if not sesion_response.data or len(sesion_response.data) == 0:
            raise Exception("No se pudo crear la sesión de entrenamiento")
        
        sesion_id = sesion_response.data[0]["id"]
        
        # 2. Insertar todos los ejercicios
        ejercicios_data = []
        for idx, ejercicio in enumerate(workout_data["ejercicios"]):
            # Validar que el ejercicio tenga nombre
            ejercicio_nombre = str(ejercicio.get("ejercicio", "")).strip()
            if not ejercicio_nombre:
                continue  # Saltar ejercicios sin nombre
            
            ejercicio_insert = {
                "sesion_id": sesion_id,
                "grupo_muscular": str(ejercicio.get("grupo_muscular", "General")).strip(),
                "ejercicio": ejercicio_nombre,
                "peso": float(ejercicio.get("peso", 0)),
                "series": int(ejercicio.get("series", 1)),
                "repeticiones": int(ejercicio.get("repeticiones", 1)),
                "orden": int(ejercicio.get("orden", idx)),
                "comentarios": None
            }
            
            if "comentarios" in ejercicio and ejercicio["comentarios"]:
                comentarios = str(ejercicio["comentarios"]).strip()
                if comentarios:
                    ejercicio_insert["comentarios"] = comentarios
            
            ejercicios_data.append(ejercicio_insert)
        
        # Validar que haya al menos un ejercicio válido
        if len(ejercicios_data) == 0:
            # Si no hay ejercicios válidos, eliminar la sesión creada
            supabase.table("sesiones_entrenamiento").delete().eq("id", sesion_id).execute()
            raise ValueError("No se encontraron ejercicios válidos para guardar")
        
        # Insertar todos los ejercicios en una sola operación
        ejercicios_response = supabase.table("ejercicios").insert(ejercicios_data).execute()
        
        if not ejercicios_response.data:
            # Si falla, eliminar la sesión creada
            supabase.table("sesiones_entrenamiento").delete().eq("id", sesion_id).execute()
            raise Exception("No se pudieron insertar los ejercicios")
        
        # 3. Retornar la sesión con los ejercicios
        sesion_completa = sesion_response.data[0]
        sesion_completa["ejercicios"] = ejercicios_response.data
        
        return sesion_completa
        
    except Exception as e:
        raise Exception(f"Error al guardar sesión de entrenamiento en Supabase: {str(e)}") from e


def save_workout(workout_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Función de compatibilidad: Guarda un registro de entrenamiento.
    Si workout_data tiene 'ejercicios' (lista), usa save_workout_session.
    Si tiene 'ejercicio' (singular), crea una sesión con un solo ejercicio.
    
    Args:
        workout_data: Diccionario con los datos de entrenamiento
        
    Returns:
        Dict[str, Any]: Sesión o ejercicio insertado
        
    Raises:
        ValueError: Si los datos no son válidos
        Exception: Si hay error al insertar en Supabase
    """
    # Si tiene 'ejercicios' (nuevo formato), usar save_workout_session
    if "ejercicios" in workout_data:
        return save_workout_session(workout_data)
    
    # Si tiene 'ejercicio' (formato antiguo), convertir a nuevo formato
    if "ejercicio" in workout_data:
        ejercicio_nombre = workout_data.get("ejercicio", "")
        if not ejercicio_nombre or not str(ejercicio_nombre).strip():
            raise ValueError("El campo 'ejercicio' no puede estar vacío")
        
        ejercicio_data = {
            "comentarios_sesion": None,
            "ejercicios": [{
                "grupo_muscular": "General",
                "ejercicio": str(ejercicio_nombre).strip(),
                "peso": workout_data.get("peso", 0),
                "series": workout_data.get("series", 1),
                "repeticiones": workout_data.get("repeticiones", 1),
                "comentarios": workout_data.get("comentarios", None),
                "orden": 0
            }]
        }
        return save_workout_session(ejercicio_data)
    
    raise ValueError("El formato de datos no es válido. Debe contener 'ejercicios' (lista) o 'ejercicio' (string)")


def get_recent_workouts(limit: int = 10) -> List[Dict[str, Any]]:
    """
    Obtiene las últimas N sesiones de entrenamiento con sus ejercicios.
    
    Args:
        limit: Número máximo de sesiones a obtener (por defecto 10)
        
    Returns:
        List[Dict[str, Any]]: Lista de sesiones con sus ejercicios
        
    Raises:
        ValueError: Si limit no es un entero positivo
        Exception: Si hay error al consultar Supabase
    """
    if not isinstance(limit, int) or limit <= 0:
        raise ValueError("El parámetro 'limit' debe ser un entero positivo")
    
    # Inicializar cliente si no está inicializado
    supabase = init_supabase()
    
    try:
        # Consultar las últimas sesiones ordenadas por created_at descendente
        sesiones_response = supabase.table("sesiones_entrenamiento")\
            .select("*")\
            .order("created_at", desc=True)\
            .limit(limit)\
            .execute()
        
        if not sesiones_response.data:
            return []
        
        # Para cada sesión, obtener sus ejercicios
        sesiones_completas = []
        for sesion in sesiones_response.data:
            ejercicios_response = supabase.table("ejercicios")\
                .select("*")\
                .eq("sesion_id", sesion["id"])\
                .order("grupo_muscular", desc=False)\
                .order("orden", desc=False)\
                .execute()
            
            sesion_completa = sesion.copy()
            sesion_completa["ejercicios"] = ejercicios_response.data if ejercicios_response.data else []
            sesiones_completas.append(sesion_completa)
        
        return sesiones_completas
        
    except Exception as e:
        raise Exception(f"Error al obtener entrenamientos recientes de Supabase: {str(e)}") from e
