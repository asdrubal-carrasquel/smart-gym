-- Esquema de Base de Datos para Smart-Gym AI Journal
-- Soporta múltiples ejercicios organizados por grupos musculares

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
    orden INTEGER DEFAULT 0,  -- Orden dentro del grupo muscular
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Índices para mejorar el rendimiento de consultas
CREATE INDEX idx_ejercicios_sesion_id ON ejercicios(sesion_id);
CREATE INDEX idx_ejercicios_grupo_muscular ON ejercicios(grupo_muscular);
CREATE INDEX idx_sesiones_fecha ON sesiones_entrenamiento(fecha_entrenamiento);
CREATE INDEX idx_sesiones_created_at ON sesiones_entrenamiento(created_at DESC);

-- Opcional: Habilitar Row Level Security (RLS)
ALTER TABLE sesiones_entrenamiento ENABLE ROW LEVEL SECURITY;
ALTER TABLE ejercicios ENABLE ROW LEVEL SECURITY;

-- Crear políticas para permitir todas las operaciones (ajusta según tus necesidades)
CREATE POLICY "Allow all operations on sesiones" ON sesiones_entrenamiento
    FOR ALL
    USING (true)
    WITH CHECK (true);

CREATE POLICY "Allow all operations on ejercicios" ON ejercicios
    FOR ALL
    USING (true)
    WITH CHECK (true);

-- Vista para obtener sesiones con resumen de ejercicios
CREATE OR REPLACE VIEW sesiones_con_resumen AS
SELECT 
    s.id,
    s.created_at,
    s.fecha_entrenamiento,
    s.comentarios_sesion,
    s.total_ejercicios,
    COUNT(DISTINCT e.grupo_muscular) as grupos_musculares,
    json_agg(
        json_build_object(
            'grupo_muscular', e.grupo_muscular,
            'ejercicio', e.ejercicio,
            'peso', e.peso,
            'series', e.series,
            'repeticiones', e.repeticiones,
            'comentarios', e.comentarios
        ) ORDER BY e.grupo_muscular, e.orden
    ) as ejercicios
FROM sesiones_entrenamiento s
LEFT JOIN ejercicios e ON s.id = e.sesion_id
GROUP BY s.id, s.created_at, s.fecha_entrenamiento, s.comentarios_sesion, s.total_ejercicios;
