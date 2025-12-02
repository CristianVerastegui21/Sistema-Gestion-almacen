-- =============================================
-- SCRIPT DE CREACIÓN DE BASE DE DATOS
-- Sistema de Gestión de Almacenes
-- =============================================

-- Eliminar tablas si existen (opcional, solo para desarrollo)
DROP TABLE IF EXISTS REGISTRO_ALERTAS;
DROP TABLE IF EXISTS PRODUCTO;
DROP TABLE IF EXISTS LINEA;

-- =============================================
-- TABLA: LINEA
-- Descripción: Catálogo de líneas de productos
-- =============================================
CREATE TABLE LINEA (
    idLinea SERIAL PRIMARY KEY,
    descripcion VARCHAR(100) NOT NULL,
    fecha_creacion TIMESTAMP DEFAULT NOW(),
    activo BOOLEAN DEFAULT TRUE
);

-- Índice para búsquedas por descripción
CREATE INDEX idx_linea_descripcion ON LINEA(descripcion);

-- =============================================
-- TABLA: PRODUCTO
-- Descripción: Catálogo de productos del almacén
-- =============================================
CREATE TABLE PRODUCTO (
    codigo SERIAL PRIMARY KEY,
    descripcion VARCHAR(255) NOT NULL,
    precio DECIMAL(10, 2) NOT NULL CHECK (precio >= 0),
    stock INTEGER NOT NULL DEFAULT 0 CHECK (stock >= 0),
    reorden INTEGER NOT NULL DEFAULT 0 CHECK (reorden >= 0),
    idLinea INTEGER NOT NULL,
    fecha_creacion TIMESTAMP DEFAULT NOW(),
    fecha_actualizacion TIMESTAMP DEFAULT NOW(),
    activo BOOLEAN DEFAULT TRUE,
    
    CONSTRAINT fk_linea 
        FOREIGN KEY (idLinea) 
        REFERENCES LINEA(idLinea)
        ON DELETE RESTRICT
        ON UPDATE CASCADE
);

-- Índices para optimizar consultas
CREATE INDEX idx_producto_descripcion ON PRODUCTO(descripcion);
CREATE INDEX idx_producto_idLinea ON PRODUCTO(idLinea);
CREATE INDEX idx_producto_stock_reorden ON PRODUCTO(stock, reorden);

-- =============================================
-- TABLA: REGISTRO_ALERTAS (Opcional)
-- Descripción: Registro histórico de alertas enviadas
-- =============================================
CREATE TABLE REGISTRO_ALERTAS (
    id SERIAL PRIMARY KEY,
    codigo_producto INTEGER NOT NULL,
    descripcion VARCHAR(255),
    stock INTEGER,
    reorden INTEGER,
    fecha_alerta TIMESTAMP DEFAULT NOW(),
    canales_enviados TEXT,
    
    CONSTRAINT fk_producto_alerta 
        FOREIGN KEY (codigo_producto) 
        REFERENCES PRODUCTO(codigo)
        ON DELETE CASCADE
);

-- Índice para consultas por fecha
CREATE INDEX idx_alertas_fecha ON REGISTRO_ALERTAS(fecha_alerta DESC);
CREATE INDEX idx_alertas_producto ON REGISTRO_ALERTAS(codigo_producto);

-- =============================================
-- FUNCIÓN: Actualizar fecha de modificación
-- =============================================
CREATE OR REPLACE FUNCTION actualizar_fecha_modificacion()
RETURNS TRIGGER AS $$
BEGIN
    NEW.fecha_actualizacion = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Trigger para actualizar automáticamente la fecha
CREATE TRIGGER trigger_actualizar_fecha_producto
    BEFORE UPDATE ON PRODUCTO
    FOR EACH ROW
    EXECUTE FUNCTION actualizar_fecha_modificacion();

-- =============================================
-- FUNCIÓN: Verificar stock bajo automáticamente
-- (Opcional: Si quieres que Supabase también detecte)
-- =============================================
CREATE OR REPLACE FUNCTION verificar_stock_bajo()
RETURNS TRIGGER AS $$
BEGIN
    -- Si el stock es menor o igual al punto de reorden
    IF NEW.stock <= NEW.reorden THEN
        -- Aquí podrías insertar en una tabla de notificaciones
        -- o llamar a un webhook directamente desde PostgreSQL
        RAISE NOTICE 'Alerta: Producto % con stock bajo: % (mínimo: %)', 
            NEW.descripcion, NEW.stock, NEW.reorden;
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Trigger para verificación automática
CREATE TRIGGER trigger_verificar_stock
    AFTER INSERT OR UPDATE OF stock ON PRODUCTO
    FOR EACH ROW
    EXECUTE FUNCTION verificar_stock_bajo();

-- =============================================
-- VISTA: Productos con stock bajo
-- =============================================
CREATE OR REPLACE VIEW vista_productos_stock_bajo AS
SELECT 
    p.codigo,
    p.descripcion,
    p.precio,
    p.stock,
    p.reorden,
    l.descripcion AS linea,
    (p.reorden - p.stock) AS deficit,
    p.fecha_actualizacion
FROM 
    PRODUCTO p
    INNER JOIN LINEA l ON p.idLinea = l.idLinea
WHERE 
    p.stock <= p.reorden
    AND p.activo = TRUE
ORDER BY 
    (p.reorden - p.stock) DESC;

-- =============================================
-- VISTA: Valor total de inventario por línea
-- =============================================
CREATE OR REPLACE VIEW vista_valor_inventario_linea AS
SELECT 
    l.idLinea,
    l.descripcion AS linea,
    COUNT(p.codigo) AS total_productos,
    SUM(p.stock) AS stock_total,
    SUM(p.precio * p.stock) AS valor_total_inventario,
    AVG(p.precio) AS precio_promedio
FROM 
    LINEA l
    LEFT JOIN PRODUCTO p ON l.idLinea = p.idLinea AND p.activo = TRUE
GROUP BY 
    l.idLinea, l.descripcion
ORDER BY 
    valor_total_inventario DESC;

-- =============================================
-- DATOS DE EJEMPLO (Opcional)
-- =============================================

-- Insertar líneas de productos
INSERT INTO LINEA (descripcion) VALUES 
    ('Electrónica'),
    ('Alimentos'),
    ('Herramientas'),
    ('Oficina'),
    ('Limpieza');

-- Insertar productos de ejemplo
INSERT INTO PRODUCTO (descripcion, precio, stock, reorden, idLinea) VALUES 
    ('Mouse Inalámbrico', 25.50, 15, 10, 1),
    ('Teclado Mecánico', 89.99, 5, 8, 1),
    ('Monitor LED 24"', 199.99, 3, 5, 1),
    ('Arroz Premium 1kg', 2.50, 50, 20, 2),
    ('Aceite Vegetal 1L', 3.75, 12, 15, 2),
    ('Martillo', 15.00, 8, 10, 3),
    ('Destornillador Set', 22.50, 6, 8, 3),
    ('Papel Bond A4 (500 hojas)', 5.50, 25, 15, 4),
    ('Lapiceros Caja x12', 3.20, 8, 12, 4),
    ('Detergente 1L', 4.80, 10, 15, 5);

-- =============================================
-- CONFIGURACIÓN DE SEGURIDAD (RLS - Row Level Security)
-- =============================================

-- Habilitar RLS en las tablas
ALTER TABLE LINEA ENABLE ROW LEVEL SECURITY;
ALTER TABLE PRODUCTO ENABLE ROW LEVEL SECURITY;
ALTER TABLE REGISTRO_ALERTAS ENABLE ROW LEVEL SECURITY;

-- Políticas de acceso (ejemplo básico - ajustar según necesidades)
-- Permitir lectura a todos los usuarios autenticados
CREATE POLICY "Permitir lectura de líneas" ON LINEA
    FOR SELECT
    USING (true);

CREATE POLICY "Permitir lectura de productos" ON PRODUCTO
    FOR SELECT
    USING (true);

-- Permitir escritura solo a usuarios autenticados (ajustar según roles)
CREATE POLICY "Permitir inserción de líneas" ON LINEA
    FOR INSERT
    WITH CHECK (true);

CREATE POLICY "Permitir actualización de líneas" ON LINEA
    FOR UPDATE
    USING (true);

CREATE POLICY "Permitir inserción de productos" ON PRODUCTO
    FOR INSERT
    WITH CHECK (true);

CREATE POLICY "Permitir actualización de productos" ON PRODUCTO
    FOR UPDATE
    USING (true);

CREATE POLICY "Permitir eliminación de productos" ON PRODUCTO
    FOR DELETE
    USING (true);

-- Políticas para registro de alertas
CREATE POLICY "Permitir lectura de alertas" ON REGISTRO_ALERTAS
    FOR SELECT
    USING (true);

CREATE POLICY "Permitir inserción de alertas" ON REGISTRO_ALERTAS
    FOR INSERT
    WITH CHECK (true);

-- =============================================
-- CONSULTAS ÚTILES PARA VERIFICACIÓN
-- =============================================

-- Ver todos los productos con stock bajo
-- SELECT * FROM vista_productos_stock_bajo;

-- Ver valor de inventario por línea
-- SELECT * FROM vista_valor_inventario_linea;

-- Ver últimas alertas generadas
-- SELECT * FROM REGISTRO_ALERTAS ORDER BY fecha_alerta DESC LIMIT 10;

-- Estadísticas generales
-- SELECT 
--     COUNT(*) as total_productos,
--     SUM(stock) as stock_total,
--     SUM(precio * stock) as valor_total,
--     AVG(precio) as precio_promedio
-- FROM PRODUCTO
-- WHERE activo = TRUE;

-- =============================================
-- FIN DEL SCRIPT
-- =============================================
