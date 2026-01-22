# Smart-Gym AI Journal

Aplicación web para registrar entrenamientos usando inteligencia artificial. Permite cargar archivos de audio o imágenes con información de entrenamiento, y la IA extrae automáticamente los datos estructurados (ejercicio, peso, series, repeticiones, comentarios).

## 🚀 Características

- **Transcripción de Audio**: Usa Whisper de Hugging Face para transcribir audios de entrenamiento
- **OCR de Imágenes**: Extrae texto de imágenes usando TrOCR de Hugging Face
- **Extracción Inteligente**: Utiliza Google Gemini 1.5 Flash para estructurar los datos
- **Base de Datos**: Almacena los entrenamientos en Supabase
- **Interfaz Intuitiva**: Aplicación Streamlit con confirmación y edición de datos

## 📋 Requisitos Previos

- Python 3.8 o superior
- Cuenta en [Hugging Face](https://huggingface.co/) con token de API
- Cuenta en [Google AI Studio](https://makersuite.google.com/app/apikey) para Gemini API
- Proyecto en [Supabase](https://supabase.com/) con base de datos configurada

## 🛠️ Instalación

### 1. Clonar o descargar el repositorio

```bash
cd smart-gym
```

### 2. Crear entorno virtual (recomendado)

```bash
python -m venv venv
```

**Windows:**
```bash
venv\Scripts\activate
```

**Linux/Mac:**
```bash
source venv/bin/activate
```

### 3. Instalar dependencias

```bash
pip install -r requirements.txt
```

### 4. Instalar Tesseract OCR (Opcional pero recomendado)

Tesseract OCR se usa como fallback cuando los modelos de Hugging Face no están disponibles. Es **altamente recomendado** instalarlo para procesar imágenes.

**Windows:**
1. Descarga el instalador desde: https://github.com/UB-Mannheim/tesseract/wiki
2. Ejecuta el instalador (por defecto se instala en `C:\Program Files\Tesseract-OCR`)
3. **Agregar al PATH desde la terminal (PowerShell como Administrador):**
   ```powershell
   # Verificar la ruta de instalación (ajusta si instalaste en otra ubicación)
   $tesseractPath = "C:\Program Files\Tesseract-OCR"
   
   # Agregar al PATH del usuario actual
   [Environment]::SetEnvironmentVariable("Path", $env:Path + ";$tesseractPath", "User")
   
   # O agregar al PATH del sistema (requiere permisos de administrador)
   [Environment]::SetEnvironmentVariable("Path", $env:Path + ";$tesseractPath", "Machine")
   ```
   
   **Alternativa manual:**
   - Presiona `Win + R`, escribe `sysdm.cpl` y presiona Enter
   - Ve a la pestaña "Opciones avanzadas"
   - Haz clic en "Variables de entorno"
   - En "Variables del sistema", selecciona "Path" y haz clic en "Editar"
   - Haz clic en "Nuevo" y agrega: `C:\Program Files\Tesseract-OCR`
   - Haz clic en "Aceptar" en todas las ventanas

4. **Cerrar y reabrir la terminal** para que los cambios surtan efecto

5. Verifica la instalación ejecutando:
   ```powershell
   tesseract --version
   ```

**Linux:**
```bash
# Instalar Tesseract
sudo apt-get update
sudo apt-get install tesseract-ocr tesseract-ocr-spa

# Verificar instalación (normalmente ya está en PATH)
tesseract --version
```

**Nota:** En Linux, Tesseract generalmente se agrega automáticamente al PATH durante la instalación. Si no funciona, verifica que esté en `/usr/bin/tesseract`:
```bash
which tesseract
```

**Mac:**
```bash
# Instalar Tesseract con Homebrew
brew install tesseract tesseract-lang

# Verificar instalación (Homebrew lo agrega automáticamente al PATH)
tesseract --version
```

**Nota:** Si usas Homebrew, Tesseract se agrega automáticamente al PATH. Si instalaste de otra forma, puedes agregarlo manualmente:
```bash
# Agregar al PATH en ~/.zshrc o ~/.bash_profile
echo 'export PATH="/usr/local/bin:$PATH"' >> ~/.zshrc
source ~/.zshrc
```

**Nota:** Si no instalas Tesseract, la aplicación solo podrá procesar imágenes si los modelos de Hugging Face están disponibles (lo cual puede no ser el caso en el plan gratuito).

## ⚙️ Configuración

### 1. Obtener API Keys

#### Hugging Face Token
1. Ve a [Hugging Face Settings](https://huggingface.co/settings/tokens)
2. Crea un nuevo token con permisos de lectura
3. Copia el token

#### Google Gemini API Key
1. Ve a [Google AI Studio](https://makersuite.google.com/app/apikey)
2. Crea una nueva API key
3. Copia la clave

#### Supabase Credentials
1. Ve a tu proyecto en [Supabase](https://supabase.com/)
2. Ve a Settings > API
3. Copia la **URL** del proyecto
4. Copia la **anon/public key**

### 2. Configurar Base de Datos en Supabase

El sistema ahora soporta múltiples ejercicios organizados por grupos musculares. Ejecuta el script SQL en tu base de datos de Supabase:

**Opción 1: Usar el archivo SQL incluido**

Copia y ejecuta el contenido del archivo `database_schema.sql` en el SQL Editor de Supabase.

**Opción 2: Ejecutar manualmente**

```sql
-- Tabla de sesiones de entrenamiento
CREATE TABLE sesiones_entrenamiento (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    fecha_entrenamiento DATE DEFAULT CURRENT_DATE,
    comentarios_sesion TEXT,
    total_ejercicios INTEGER DEFAULT 0
);

-- Tabla de ejercicios (relacionada con sesiones)
CREATE TABLE ejercicios (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    sesion_id UUID NOT NULL REFERENCES sesiones_entrenamiento(id) ON DELETE CASCADE,
    grupo_muscular TEXT NOT NULL,
    ejercicio TEXT NOT NULL,
    peso NUMERIC NOT NULL DEFAULT 0,
    series INTEGER NOT NULL DEFAULT 1,
    repeticiones INTEGER NOT NULL DEFAULT 1,
    comentarios TEXT,
    orden INTEGER DEFAULT 0,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Índices para mejorar el rendimiento
CREATE INDEX idx_ejercicios_sesion_id ON ejercicios(sesion_id);
CREATE INDEX idx_ejercicios_grupo_muscular ON ejercicios(grupo_muscular);
CREATE INDEX idx_sesiones_fecha ON sesiones_entrenamiento(fecha_entrenamiento);
CREATE INDEX idx_sesiones_created_at ON sesiones_entrenamiento(created_at DESC);

-- Habilitar Row Level Security (RLS)
ALTER TABLE sesiones_entrenamiento ENABLE ROW LEVEL SECURITY;
ALTER TABLE ejercicios ENABLE ROW LEVEL SECURITY;

-- Crear políticas para permitir todas las operaciones
CREATE POLICY "Allow all operations on sesiones" ON sesiones_entrenamiento
    FOR ALL USING (true) WITH CHECK (true);

CREATE POLICY "Allow all operations on ejercicios" ON ejercicios
    FOR ALL USING (true) WITH CHECK (true);
```

**Nota:** Si ya tienes la tabla `entrenamientos` antigua, puedes migrar los datos o mantener ambas tablas. El sistema es compatible con ambos formatos.

### 3. Configurar Variables de Entorno

1. Copia el archivo `.env.example` a `.env`:

```bash
copy .env.example .env
```

**Linux/Mac:**
```bash
cp .env.example .env
```

2. Edita el archivo `.env` y completa las variables:

```env
HF_TOKEN=tu_token_huggingface_aqui
GEMINI_API_KEY=tu_api_key_gemini_aqui
SUPABASE_URL=https://tu-proyecto.supabase.co
SUPABASE_KEY=tu_supabase_anon_key_aqui
```

**Ejemplo:**
```env
HF_TOKEN=hf_xxxxxxxxxxxxxxxxxxxxxxxxxxxxx
GEMINI_API_KEY=AIzaSyxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
SUPABASE_URL=https://abcdefghijklmnop.supabase.co
SUPABASE_KEY=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6ImFiY2RlZmdoaWprbG1ub3AiLCJyb2xlIjoiYW5vbiIsImlhdCI6MTYxNjIzOTAyMiwiZXhwIjoxOTMxODE1MDIyfQ.xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
```

## 🎯 Ejecución

Una vez configuradas todas las variables de entorno, ejecuta la aplicación:

```bash
streamlit run app.py
```

La aplicación se abrirá automáticamente en tu navegador en `http://localhost:8501`

## 📖 Uso

1. **Cargar Archivo**: 
   - Usa el sidebar para cargar un archivo de audio (WAV/MP3) o una imagen (JPG/PNG)
   - El audio será transcrito o el texto será extraído de la imagen

2. **Procesamiento Automático**:
   - La IA procesará el texto y extraerá los datos de entrenamiento
   - Los datos se mostrarán en un formulario editable

3. **Confirmar y Guardar**:
   - Revisa y edita los datos extraídos si es necesario
   - Haz clic en "Guardar Entrenamiento" para almacenarlo en la base de datos

4. **Visualizar Registros**:
   - Los últimos 10 entrenamientos se muestran automáticamente en el panel derecho
   - La tabla se actualiza después de cada guardado

## 📁 Estructura del Proyecto

```
smart-gym/
├── app.py                 # Aplicación principal Streamlit
├── ai_processor.py        # Módulo para procesamiento de IA (HF + Gemini)
├── database.py            # Módulo para operaciones de Supabase
├── utils.py               # Utilidades y helpers
├── requirements.txt       # Dependencias Python
├── .env.example          # Plantilla de variables de entorno
├── .env                  # Variables de entorno (no versionado)
└── README.md             # Este archivo
```

## 🔧 Solución de Problemas

### Error: "HF_TOKEN no está configurado"
- Verifica que el archivo `.env` existe y contiene `HF_TOKEN=tu_token`
- Asegúrate de que el token es válido y tiene permisos de lectura

### Error: "GEMINI_API_KEY no está configurado"
- Verifica que el archivo `.env` contiene `GEMINI_API_KEY=tu_key`
- Confirma que la API key es válida en Google AI Studio

### Error: "SUPABASE_URL no está configurado"
- Verifica que el archivo `.env` contiene `SUPABASE_URL` y `SUPABASE_KEY`
- Confirma que la URL y la key son correctas en tu proyecto de Supabase

### Error al guardar en la base de datos
- Verifica que la tabla `entrenamientos` existe en Supabase
- Confirma que las políticas de RLS permiten la inserción de datos
- Revisa que los tipos de datos coinciden con el esquema de la tabla

### Error al transcribir audio o extraer texto
- Verifica que el formato del archivo es soportado
- Confirma que el token de Hugging Face es válido
- Algunos modelos pueden tardar en cargar la primera vez (cold start)
- **Error 410 (Gone) con modelos OCR**: Muchos modelos OCR no están disponibles en la API gratuita de Hugging Face. La aplicación intentará automáticamente con modelos alternativos y, si todos fallan, usará Tesseract OCR local como fallback (si está instalado)
- **Tesseract OCR como fallback**: Si todos los modelos de Hugging Face fallan, la aplicación intentará usar Tesseract OCR local. Para instalarlo:
  - **Windows**: Descarga el instalador desde [GitHub Tesseract](https://github.com/UB-Mannheim/tesseract/wiki) y agrega Tesseract al PATH
  - **Linux**: `sudo apt-get install tesseract-ocr tesseract-ocr-spa` (o equivalente según tu distribución)
  - **Mac**: `brew install tesseract tesseract-lang`
- **Si todos los modelos OCR fallan**: Como alternativa, puedes usar archivos de audio en lugar de imágenes, ya que la transcripción de audio funciona de manera más confiable

## 📝 Formatos Soportados

- **Audio**: WAV, MP3, M4A, OGG, FLAC
- **Imagen**: JPG, JPEG, PNG, BMP, GIF

## 🧪 Pruebas

Para probar la aplicación:

1. **Con Audio**: Graba un audio diciendo algo como:
   - "Hice press de banca con 80 kilos, 4 series de 8 repeticiones. Me sentí fuerte hoy."

2. **Con Imagen**: Toma una foto de una nota escrita con:
   - "Sentadillas: 100kg x 5 series x 5 reps. Buen día de entrenamiento."

## 📄 Licencia

Este proyecto es de código abierto y está disponible bajo la licencia MIT.

## 🤝 Contribuciones

Las contribuciones son bienvenidas. Por favor, abre un issue o un pull request para cualquier mejora.

## 📧 Soporte

Si encuentras algún problema o tienes preguntas, por favor abre un issue en el repositorio.

---

**Desarrollado con ❤️ usando Streamlit, Hugging Face, Google Gemini y Supabase**
