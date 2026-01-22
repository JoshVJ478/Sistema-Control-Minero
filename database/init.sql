-- 1. TABLA MAESTRA DE EQUIPOS
CREATE TABLE equipos (
    id_equipo INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    codigo_interno VARCHAR(20) NOT NULL UNIQUE, 
    tipo_equipo VARCHAR(50) NOT NULL,           
    marca_modelo VARCHAR(100),
    estado BOOLEAN DEFAULT TRUE,              
    fecha_registro TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 2. TABLA MAESTRA DE TIPOS DE ACTIVIDAD (EVENTOS)
CREATE TABLE tipos_actividad (
    id_actividad INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    codigo VARCHAR(10) NOT NULL,      
    descripcion VARCHAR(150) NOT NULL,
    categoria_calculo VARCHAR(30) CHECK (categoria_calculo IN ('OPERATIVO', 'PARADA_MANTENIMIENTO', 'DEMORA_OPERATIVA'))
);

-- 3. CABECERA DEL REPORTE DIARIO
CREATE TABLE reporte_cabecera (
    id_reporte BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    id_equipo INT NOT NULL,
    fecha_reporte DATE NOT NULL,
    turno VARCHAR(10) CHECK (turno IN ('DIA', 'NOCHE')),
    id_operador VARCHAR(50),
    observaciones_generales TEXT,
    fecha_creacion TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_equipo_reporte FOREIGN KEY (id_equipo) REFERENCES equipos(id_equipo)
);

-- 4. DETALLE DE EVENTOS (LÍNEA DE TIEMPO)
CREATE TABLE detalle_eventos (
    id_detalle BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    id_reporte BIGINT NOT NULL,
    hora_inicio TIME NOT NULL,
    hora_fin TIME NOT NULL,
    duracion_horas DECIMAL(4,2) NOT NULL,
    id_actividad INT NOT NULL,
    comentario_evento TEXT,
    CONSTRAINT fk_reporte_detalle FOREIGN KEY (id_reporte) REFERENCES reporte_cabecera(id_reporte),
    CONSTRAINT fk_actividad_detalle FOREIGN KEY (id_actividad) REFERENCES tipos_actividad(id_actividad)
);

-- 5. LECTURAS DE HORÓMETROS
CREATE TABLE lecturas_horometros (
    id_lectura BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    id_reporte BIGINT NOT NULL,
    tipo_motor VARCHAR(20) CHECK (tipo_motor IN ('DIESEL', 'PERCUSION', 'ELECTRICO')),
    lectura_inicial DECIMAL(10,2) NOT NULL,
    lectura_final DECIMAL(10,2) NOT NULL,
    horas_acumuladas DECIMAL(10,2) GENERATED ALWAYS AS (lectura_final - lectura_inicial) STORED,
    CONSTRAINT fk_reporte_horometros FOREIGN KEY (id_reporte) REFERENCES reporte_cabecera(id_reporte)
);

-- =============================================
-- DATOS DE PRUEBA (SEED DATA)
-- =============================================

INSERT INTO equipos (codigo_interno, tipo_equipo, marca_modelo) 
VALUES ('JUMBO-01', 'Perforadora Frontal', 'Sandvik DD421');

INSERT INTO tipos_actividad (codigo, descripcion, categoria_calculo) VALUES 
('OP-01', 'Perforación efectiva', 'OPERATIVO'),
('MANT-01', 'Falla Hidráulica (Manguera)', 'PARADA_MANTENIMIENTO'),
('DEM-01', 'Refrigerio / Almuerzo', 'DEMORA_OPERATIVA');