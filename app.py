"""
Aplicación principal Streamlit para Smart-Gym AI Journal.
Permite cargar audio o imágenes, procesarlas con IA y guardar entrenamientos.
"""

import streamlit as st
import traceback
from ai_processor import transcribe_audio, extract_text_from_image, extract_workout_data
from database import save_workout, get_recent_workouts
from utils import validate_audio_file, validate_image_file, parse_json_safely, validate_workout_json

# Configuración de la página
st.set_page_config(
    page_title="Smart-Gym AI Journal",
    page_icon="💪",
    layout="wide",
    initial_sidebar_state="expanded"
)

# CSS personalizado para modo dark y diseño minimalista
st.markdown("""
    <style>
    /* Tema dark personalizado */
    .stApp {
        background-color: #0e1117;
        color: #fafafa;
    }
    
    /* Ocultar elementos innecesarios */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    header {visibility: hidden;}
    
    /* Título minimalista */
    h1 {
        font-size: 2rem;
        font-weight: 600;
        margin-bottom: 0.5rem;
        color: #fafafa;
    }
    
    /* Subtítulos más pequeños */
    h2 {
        font-size: 1.3rem;
        font-weight: 500;
        margin-top: 1rem;
        margin-bottom: 0.5rem;
    }
    
    h3 {
        font-size: 1.1rem;
        font-weight: 500;
    }
    
    /* Espaciado reducido */
    .element-container {
        margin-bottom: 0.5rem;
    }
    
    /* Imágenes más pequeñas */
    .stImage img {
        max-width: 200px;
        max-height: 150px;
        border-radius: 8px;
        margin: 0.5rem 0;
    }
    
    /* Text areas más compactos */
    .stTextArea textarea {
        font-size: 0.9rem;
        padding: 0.5rem;
    }
    
    /* Botones más compactos */
    .stButton button {
        padding: 0.4rem 1rem;
        font-size: 0.9rem;
    }
    
    /* Formularios más compactos */
    .stForm {
        border: 1px solid #262730;
        border-radius: 8px;
        padding: 1rem;
        background-color: #1e1e1e;
    }
    
    /* Expanders más compactos */
    .streamlit-expanderHeader {
        font-size: 0.95rem;
        padding: 0.5rem;
    }
    
    /* Tablas más compactas */
    .dataframe {
        font-size: 0.85rem;
    }
    
    /* Reducir padding general */
    .block-container {
        padding-top: 1rem;
        padding-bottom: 0.3rem;
        max-width: 98%;
    }
    
    /* Inputs más compactos */
    .stNumberInput, .stTextInput {
        margin-bottom: 0.2rem;
    }
    
    /* Reducir altura de inputs */
    .stNumberInput > div > div > input,
    .stTextInput > div > div > input {
        padding: 0.25rem 0.4rem;
        font-size: 0.85rem;
        height: 2rem;
    }
    
    /* Captions más pequeños */
    .stCaption {
        font-size: 0.7rem;
        margin-top: 0.05rem;
        margin-bottom: 0.2rem;
    }
    
    /* Ocultar separadores innecesarios */
    hr {
        margin: 0.3rem 0;
        border-color: #262730;
    }
    
    /* Reducir espacio entre elementos de formulario */
    .stForm > div {
        padding: 0.5rem;
    }
    
    /* Mensajes de éxito/error más compactos */
    .stSuccess, .stError, .stInfo, .stWarning {
        padding: 0.4rem 0.6rem;
        margin-bottom: 0.3rem;
        font-size: 0.9rem;
    }
    
    /* Reducir espacio en columnas */
    [data-testid="column"] {
        padding: 0.2rem;
    }
    
    /* Scrollbar personalizado para modo dark */
    ::-webkit-scrollbar {
        width: 8px;
        height: 8px;
    }
    ::-webkit-scrollbar-track {
        background: #1e1e1e;
    }
    ::-webkit-scrollbar-thumb {
        background: #444;
        border-radius: 4px;
    }
    ::-webkit-scrollbar-thumb:hover {
        background: #555;
    }
    </style>
""", unsafe_allow_html=True)

# Título principal minimalista
st.markdown("<h1>💪 Smart-Gym AI Journal</h1>", unsafe_allow_html=True)
st.caption("Carga un audio o imagen y la IA extraerá los datos automáticamente")

# Inicializar variables de sesión
if "workout_data" not in st.session_state:
    st.session_state.workout_data = None
if "processed_text" not in st.session_state:
    st.session_state.processed_text = None
if "processing_error" not in st.session_state:
    st.session_state.processing_error = None


def reset_session():
    """Resetea los datos de sesión."""
    st.session_state.workout_data = None
    st.session_state.processed_text = None
    st.session_state.processing_error = None


def process_audio_file(audio_file):
    """Procesa un archivo de audio."""
    try:
        validate_audio_file(audio_file)
        with st.spinner("Transcribiendo audio..."):
            text = transcribe_audio(audio_file)
            st.session_state.processed_text = text
            return text
    except Exception as e:
        st.session_state.processing_error = str(e)
        raise


def process_image_file(image_file):
    """Procesa un archivo de imagen."""
    try:
        validate_image_file(image_file)
        with st.spinner("Extrayendo texto de la imagen..."):
            text = extract_text_from_image(image_file)
            st.session_state.processed_text = text
            return text
    except Exception as e:
        st.session_state.processing_error = str(e)
        raise


def extract_data_from_text(text):
    """Extrae datos estructurados del texto usando Gemini."""
    try:
        with st.spinner("Extrayendo datos de entrenamiento con IA..."):
            workout_data = extract_workout_data(text)
            # Validar el formato (soporta ambos formatos: nuevo y antiguo)
            validate_workout_json(workout_data)
            st.session_state.workout_data = workout_data
            return workout_data
    except Exception as e:
        st.session_state.processing_error = str(e)
        raise


# Sidebar para carga de archivos
with st.sidebar:
    st.markdown("### 📤 Cargar Archivo")
    
    # Botón para cargar audio
    audio_file = st.file_uploader(
        "🎤 Cargar Audio",
        type=["wav", "mp3", "m4a", "ogg", "flac"],
        help="Sube un archivo de audio con tu entrenamiento"
    )
    if audio_file:
        st.success(f"✅ {audio_file.name}")
    
    # Separador
    st.markdown("---")
    
    # Botón para cargar imagen
    image_file = st.file_uploader(
        "🖼️ Cargar Imagen",
        type=["jpg", "jpeg", "png", "bmp", "gif"],
        help="Sube una imagen con texto de tu entrenamiento"
    )
    if image_file:
        st.success(f"✅ {image_file.name}")
    
    # Separador
    st.markdown("---")
    
    # Botón para resetear
    if st.button("🔄 Limpiar Todo", use_container_width=True, type="secondary"):
        reset_session()
        st.rerun()
    
    # Información adicional
    st.markdown("---")
    st.caption("💡 Tip: Puedes cargar audio o imagen con información de tu entrenamiento")

# Área principal de procesamiento - Layout optimizado
col1, col2 = st.columns([2.5, 1])

with col1:
    # Procesar audio si se cargó
    if audio_file is not None:
        try:
            text = process_audio_file(audio_file)
            st.success("✅ Audio transcrito")
            
            # Extraer datos si hay texto
            if text:
                workout_data = extract_data_from_text(text)
                st.success("✅ Datos extraídos")
        except Exception as e:
            st.error(f"❌ Error: {str(e)}")
    
    # Procesar imagen si se cargó
    elif image_file is not None:
        try:
            # Mostrar imagen pequeña solo si no se ha procesado aún
            if not st.session_state.workout_data:
                col_img1, col_img2, col_img3 = st.columns([1, 2, 1])
                with col_img2:
                    st.image(image_file, caption=None, width=200)
            
            text = process_image_file(image_file)
            st.success("✅ Texto extraído")
            
            # Extraer datos si hay texto
            if text:
                workout_data = extract_data_from_text(text)
                st.success("✅ Datos extraídos")
        except Exception as e:
            st.error(f"❌ Error: {str(e)}")
    
    # Mostrar datos extraídos para confirmación - Diseño compacto
    if st.session_state.workout_data:
        st.markdown("---")
        workout = st.session_state.workout_data
        
        # Verificar si es el nuevo formato (múltiples ejercicios) o el antiguo (un ejercicio)
        if "ejercicios" in workout and isinstance(workout["ejercicios"], list):
            # Nuevo formato: múltiples ejercicios
            col_header1, col_header2 = st.columns([3, 1])
            with col_header1:
                st.markdown(f"### ✅ {len(workout['ejercicios'])} ejercicios")
            with col_header2:
                # Comentarios de sesión (compacto)
                comentarios_sesion = st.text_input(
                    "💬 Comentarios",
                    value=workout.get("comentarios_sesion", "") or "",
                    placeholder="Opcional",
                    label_visibility="collapsed"
                )
            
            # Agrupar ejercicios por grupo muscular
            ejercicios_por_grupo = {}
            for ejercicio in workout["ejercicios"]:
                grupo = ejercicio.get("grupo_muscular", "General")
                if grupo not in ejercicios_por_grupo:
                    ejercicios_por_grupo[grupo] = []
                ejercicios_por_grupo[grupo].append(ejercicio)
            
            # Formulario editable compacto - Tabla estilo horizontal
            with st.form("confirm_workout", border=False):
                ejercicios_editados = []
                
                # Encabezados de columna (solo una vez)
                col_h1, col_h2, col_h3, col_h4, col_h5 = st.columns([3, 1.2, 1, 1, 2])
                with col_h1:
                    st.caption("**Ejercicio**")
                with col_h2:
                    st.caption("**Peso (kg)**")
                with col_h3:
                    st.caption("**Series**")
                with col_h4:
                    st.caption("**Reps**")
                with col_h5:
                    st.caption("**Comentarios**")
                
                for grupo_muscular, ejercicios_grupo in sorted(ejercicios_por_grupo.items()):
                    st.markdown(f"**{grupo_muscular}**")
                    
                    # Mostrar ejercicios en formato tabla compacta
                    for idx, ejercicio in enumerate(ejercicios_grupo):
                        col_ej, col_peso, col_ser, col_rep, col_com = st.columns([3, 1.2, 1, 1, 2])
                        
                        with col_ej:
                            ejercicio_nombre = st.text_input(
                                "Ejercicio",
                                value=ejercicio.get("ejercicio", ""),
                                key=f"ejercicio_{grupo_muscular}_{idx}",
                                label_visibility="collapsed"
                            )
                        
                        with col_peso:
                            peso = st.number_input(
                                "Peso",
                                value=float(ejercicio.get("peso", 0)),
                                min_value=0.0,
                                step=0.5,
                                key=f"peso_{grupo_muscular}_{idx}",
                                label_visibility="collapsed"
                            )
                        
                        with col_ser:
                            series = st.number_input(
                                "Series",
                                value=int(ejercicio.get("series", 1)),
                                min_value=1,
                                step=1,
                                key=f"series_{grupo_muscular}_{idx}",
                                label_visibility="collapsed"
                            )
                        
                        with col_rep:
                            repeticiones = st.number_input(
                                "Reps",
                                value=int(ejercicio.get("repeticiones", 1)),
                                min_value=1,
                                step=1,
                                key=f"repeticiones_{grupo_muscular}_{idx}",
                                label_visibility="collapsed"
                            )
                        
                        with col_com:
                            comentarios = st.text_input(
                                "Comentarios",
                                value=ejercicio.get("comentarios", "") or "",
                                key=f"comentarios_{grupo_muscular}_{idx}",
                                placeholder="Opcional",
                                label_visibility="collapsed"
                            )
                        
                        ejercicios_editados.append({
                            "grupo_muscular": grupo_muscular,
                            "ejercicio": ejercicio_nombre.strip(),
                            "peso": float(peso),
                            "series": int(series),
                            "repeticiones": int(repeticiones),
                            "comentarios": comentarios.strip() if comentarios.strip() else None,
                            "orden": idx
                        })
                
                # Botones compactos al final
                col_btn1, col_btn2, col_btn3 = st.columns([1, 2, 1])
                with col_btn2:
                    col_confirm, col_cancel = st.columns([3, 1])
                    with col_confirm:
                        confirm_button = st.form_submit_button("💾 Guardar", use_container_width=True, type="primary")
                    with col_cancel:
                        cancel_button = st.form_submit_button("❌", use_container_width=True, type="secondary")
                
                if confirm_button:
                    try:
                        # Filtrar ejercicios que tengan nombre (no vacíos)
                        ejercicios_validos = [
                            ej for ej in ejercicios_editados 
                            if ej.get("ejercicio", "").strip()
                        ]
                        
                        if len(ejercicios_validos) == 0:
                            st.error("❌ Debes tener al menos un ejercicio con nombre para guardar")
                        else:
                            # Preparar datos para guardar
                            workout_to_save = {
                                "comentarios_sesion": comentarios_sesion.strip() if comentarios_sesion.strip() else None,
                                "ejercicios": ejercicios_validos
                            }
                            
                            # Guardar en base de datos
                            saved_session = save_workout(workout_to_save)
                            
                            st.success(
                                f"✅ Sesión de entrenamiento guardada correctamente! "
                                f"ID: {saved_session.get('id', 'N/A')} - "
                                f"{saved_session.get('total_ejercicios', 0)} ejercicios"
                            )
                            
                            # Resetear sesión después de guardar
                            reset_session()
                            st.rerun()
                        
                    except Exception as e:
                        error_msg = str(e)
                        st.error(f"❌ Error al guardar entrenamiento: {error_msg}")
                        # Mostrar detalles adicionales si es un error de validación
                        if "Campo requerido faltante" in error_msg or "ejercicio" in error_msg.lower():
                            st.warning("💡 Sugerencia: Verifica que todos los ejercicios tengan un nombre válido.")
                            with st.expander("🔍 Ver datos que se intentaron guardar"):
                                st.json(ejercicios_editados)
                
                if cancel_button:
                    reset_session()
                    st.rerun()
        else:
            # Formato antiguo: un solo ejercicio (compatibilidad)
            st.warning("⚠️ Formato antiguo detectado. Se guardará como sesión con un ejercicio.")
            
            with st.form("confirm_workout"):
                ejercicio = st.text_input("Ejercicio", value=workout.get("ejercicio", ""))
                peso = st.number_input("Peso (kg)", value=float(workout.get("peso", 0)), min_value=0.0, step=0.5)
                series = st.number_input("Series", value=int(workout.get("series", 0)), min_value=1, step=1)
                repeticiones = st.number_input("Repeticiones", value=int(workout.get("repeticiones", 0)), min_value=1, step=1)
                comentarios = st.text_area("Comentarios", value=workout.get("comentarios", "") or "")
                
                col_confirm, col_cancel = st.columns(2)
                
                with col_confirm:
                    confirm_button = st.form_submit_button("💾 Guardar Entrenamiento", use_container_width=True)
                
                with col_cancel:
                    cancel_button = st.form_submit_button("❌ Cancelar", use_container_width=True)
                
                if confirm_button:
                    try:
                        if not ejercicio.strip():
                            st.error("❌ El nombre del ejercicio no puede estar vacío")
                        else:
                            workout_to_save = {
                                "ejercicio": ejercicio.strip(),
                                "peso": float(peso),
                                "series": int(series),
                                "repeticiones": int(repeticiones),
                                "comentarios": comentarios.strip() if comentarios.strip() else None
                            }
                            
                            validate_workout_json(workout_to_save)
                            saved_workout = save_workout(workout_to_save)
                            
                            st.success(f"✅ Entrenamiento guardado correctamente! ID: {saved_workout.get('id', 'N/A')}")
                            reset_session()
                            st.rerun()
                        
                    except Exception as e:
                        error_msg = str(e)
                        st.error(f"❌ Error al guardar entrenamiento: {error_msg}")
                        if "Campo requerido faltante" in error_msg:
                            st.warning("💡 Verifica que el nombre del ejercicio no esté vacío.")
                
                if cancel_button:
                    reset_session()
                    st.rerun()

with col2:
    st.markdown("### 📊 Últimas Sesiones")
    
    try:
        # Obtener últimas 5 sesiones (reducido para ahorrar espacio)
        recent_sessions = get_recent_workouts(limit=5)
        
        if recent_sessions:
            # Mostrar resumen compacto de sesiones
            for session in recent_sessions:
                fecha = session.get('created_at', 'N/A')[:10] if session.get('created_at') else 'N/A'
                total = session.get('total_ejercicios', 0)
                
                with st.expander(
                    f"{fecha} • {total} ejercicios",
                    expanded=False
                ):
                    if session.get("comentarios_sesion"):
                        st.caption(f"💬 {session['comentarios_sesion']}")
                    
                    # Agrupar ejercicios por grupo muscular
                    ejercicios = session.get("ejercicios", [])
                    if ejercicios:
                        ejercicios_por_grupo = {}
                        for ejercicio in ejercicios:
                            grupo = ejercicio.get("grupo_muscular", "General")
                            if grupo not in ejercicios_por_grupo:
                                ejercicios_por_grupo[grupo] = []
                            ejercicios_por_grupo[grupo].append(ejercicio)
                        
                        for grupo, ejercicios_grupo in sorted(ejercicios_por_grupo.items()):
                            st.markdown(f"**{grupo}**")
                            for ejercicio in ejercicios_grupo:
                                st.caption(
                                    f"{ejercicio.get('ejercicio', 'N/A')} - "
                                    f"{ejercicio.get('peso', 0)}kg × {ejercicio.get('series', 0)}s × "
                                    f"{ejercicio.get('repeticiones', 0)}r"
                                )
        else:
            st.caption("No hay sesiones registradas aún")
            
    except Exception as e:
        st.error(f"❌ Error: {str(e)}")

# Footer minimalista
st.markdown(
    "<div style='text-align: center; color: #666; font-size: 0.8rem; margin-top: 2rem;'>"
    "Smart-Gym AI Journal"
    "</div>",
    unsafe_allow_html=True
)
