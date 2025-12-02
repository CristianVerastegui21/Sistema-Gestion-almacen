-- =====================================================
-- SCRIPTS SQL PARA CONFIGURAR SUPABASE
-- Sistema de Gestión de Almacenes
-- =====================================================

-- 1. CREAR TABLA LINEA
CREATE TABLE IF NOT EXISTS public."LINEA" (
    "idLinea" SERIAL PRIMARY KEY,
    "descripcion" VARCHAR(100) NOT NULL,
    "created_at" TIMESTAMP WITH TIME ZONE DEFAULT timezone('utc'::text, now()) NOT NULL,
    "updated_at" TIMESTAMP WITH TIME ZONE DEFAULT timezone('utc'::text, now()) NOT NULL
);

-- Índice para búsquedas
CREATE INDEX idx_linea_descripcion ON public."LINEA"("descripcion");

-- Comentarios
COMMENT ON TABLE public."LINEA" IS 'Tabla de líneas o categorías de productos';
COMMENT ON COLUMN public."LINEA"."idLinea" IS 'Identificador único de la línea';
COMMENT ON COLUMN public."LINEA"."descripcion" IS 'Nombre de la línea de productos';

-- =====================================================
-- 2. CREAR TABLA PRODUCTO
CREATE TABLE IF NOT EXISTS public."PRODUCTO" (
    "codigo" SERIAL PRIMARY KEY,
    "descripcion" VARCHAR(200) NOT NULL,
    "precio" DECIMAL(10, 2) NOT NULL DEFAULT 0.00,
    "stock" INTEGER NOT NULL DEFAULT 0,
    "reorden" INTEGER NOT NULL DEFAULT 0,
    "idLinea" INTEGER NOT NULL,
    "created_at" TIMESTAMP WITH TIME ZONE DEFAULT timezone('utc'::text, now()) NOT NULL,
    "updated_at" TIMESTAMP WITH TIME ZONE DEFAULT timezone('utc'::text, now()) NOT NULL,
    CONSTRAINT fk_producto_linea FOREIGN KEY ("idLinea") 
        REFERENCES public."LINEA"("idLinea") 
        ON DELETE RESTRICT 
        ON UPDATE CASCADE,
    CONSTRAINT chk_precio_positivo CHECK ("precio" >= 0),
    CONSTRAINT chk_stock_no_negativo CHECK ("stock" >= 0),
    CONSTRAINT chk_reorden_no_negativo CHECK ("reorden" >= 0)
);

-- Índices para mejorar rendimiento
CREATE INDEX idx_producto_descripcion ON public."PRODUCTO"("descripcion");
CREATE INDEX idx_producto_linea ON public."PRODUCTO"("idLinea");
CREATE INDEX idx_producto_stock ON public."PRODUCTO"("stock");
CREATE INDEX idx_producto_stock_bajo ON public."PRODUCTO"("stock") WHERE "stock" <= "reorden";

-- Comentarios
COMMENT ON TABLE public."PRODUCTO" IS 'Tabla principal de productos del inventario';
COMMENT ON COLUMN public."PRODUCTO"."codigo" IS 'Código único del producto (autoincremental)';
COMMENT ON COLUMN public."PRODUCTO"."descripcion" IS 'Descripción del producto';
COMMENT ON COLUMN public."PRODUCTO"."precio" IS 'Precio unitario del producto';
COMMENT ON COLUMN public."PRODUCTO"."stock" IS 'Cantidad disponible en inventario';
COMMENT ON COLUMN public."PRODUCTO"."reorden" IS 'Punto de reorden o stock mínimo';
COMMENT ON COLUMN public."PRODUCTO"."idLinea" IS 'Referencia a la línea del producto';

-- =====================================================
-- 3. CREAR TABLA DE LOG DE ALERTAS (Opcional pero recomendado)
CREATE TABLE IF NOT EXISTS public."ALERTAS_LOG" (
    "id" SERIAL PRIMARY KEY,
    "codigo_producto" INTEGER NOT NULL,
    "descripcion" VARCHAR(200),
    "stock_actual" INTEGER,
    "punto_reorden" INTEGER,
    "fecha_alerta" TIMESTAMP WITH TIME ZONE DEFAULT timezone('utc'::text, now()) NOT NULL,
    "notificaciones_enviadas" TEXT,
    CONSTRAINT fk_alerta_producto FOREIGN KEY ("codigo_producto") 
        REFERENCES public."PRODUCTO"("codigo") 
        ON DELETE CASCADE 
        ON UPDATE CASCADE
);

-- Índice para consultas por fecha
CREATE INDEX idx_alertas_fecha ON public."ALERTAS_LOG"("fecha_alerta" DESC);
CREATE INDEX idx_alertas_producto ON public."ALERTAS_LOG"("codigo_producto");

COMMENT ON TABLE public."ALERTAS_LOG" IS 'Registro histórico de alertas de stock enviadas';

-- =====================================================
-- 4. FUNCIÓN PARA ACTUALIZAR updated_at AUTOMÁTICAMENTE
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = timezone('utc'::text, now());
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Triggers para actualizar updated_at
CREATE TRIGGER update_linea_updated_at 
    BEFORE UPDATE ON public."LINEA"
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_producto_updated_at 
    BEFORE UPDATE ON public."PRODUCTO"
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- =====================================================
-- 5. VISTA PARA PRODUCTOS CON STOCK BAJO
CREATE OR REPLACE VIEW public."PRODUCTOS_BAJO_STOCK" AS
SELECT 
    p."codigo",
    p."descripcion",
    p."precio",
    p."stock",
    p."reorden",
    p."stock" - p."reorden" AS "deficit",
    l."descripcion" AS "linea",
    p."precio" * p."reorden" AS "valor_reorden_sugerido",
    CASE 
        WHEN p."stock" = 0 THEN 'CRÍTICO'
        WHEN p."stock" <= p."reorden" * 0.5 THEN 'URGENTE'
        ELSE 'BAJO'
    END AS "nivel_criticidad"
FROM public."PRODUCTO" p
INNER JOIN public."LINEA" l ON p."idLinea" = l."idLinea"
WHERE p."stock" <= p."reorden"
ORDER BY 
    CASE 
        WHEN p."stock" = 0 THEN 1
        WHEN p."stock" <= p."reorden" * 0.5 THEN 2
        ELSE 3
    END,
    p."stock" ASC;

COMMENT ON VIEW public."PRODUCTOS_BAJO_STOCK" IS 'Vista de productos que necesitan reabastecimiento';

-- =====================================================
-- 6. VISTA PARA ESTADÍSTICAS POR LÍNEA
CREATE OR REPLACE VIEW public."ESTADISTICAS_POR_LINEA" AS
SELECT 
    l."idLinea",
    l."descripcion" AS "linea",
    COUNT(p."codigo") AS "total_productos",
    SUM(p."stock") AS "stock_total",
    SUM(p."precio" * p."stock") AS "valor_inventario",
    AVG(p."precio") AS "precio_promedio",
    COUNT(CASE WHEN p."stock" <= p."reorden" THEN 1 END) AS "productos_bajo_stock",
    COUNT(CASE WHEN p."stock" = 0 THEN 1 END) AS "productos_sin_stock"
FROM public."LINEA" l
LEFT JOIN public."PRODUCTO" p ON l."idLinea" = p."idLinea"
GROUP BY l."idLinea", l."descripcion"
ORDER BY "valor_inventario" DESC NULLS LAST;

COMMENT ON VIEW public."ESTADISTICAS_POR_LINEA" IS 'Estadísticas agregadas por línea de productos';

-- =====================================================
-- 7. FUNCIÓN PARA OBTENER PRODUCTOS PRÓXIMOS A AGOTARSE
CREATE OR REPLACE FUNCTION obtener_productos_proximos_agotarse(porcentaje_umbral INTEGER DEFAULT 20)
RETURNS TABLE (
    codigo INTEGER,
    descripcion VARCHAR,
    stock INTEGER,
    reorden INTEGER,
    porcentaje_disponible NUMERIC,
    linea VARCHAR
) AS $$
BEGIN
    RETURN QUERY
    SELECT 
        p."codigo",
        p."descripcion",
        p."stock",
        p."reorden",
        ROUND((p."stock"::NUMERIC / NULLIF(p."reorden", 0)) * 100, 2) AS porcentaje_disponible,
        l."descripcion" AS linea
    FROM public."PRODUCTO" p
    INNER JOIN public."LINEA" l ON p."idLinea" = l."idLinea"
    WHERE p."stock" > 0 
      AND p."stock" <= p."reorden"
      AND (p."stock"::NUMERIC / NULLIF(p."reorden", 0)) * 100 <= porcentaje_umbral
    ORDER BY porcentaje_disponible ASC;
END;
$$ LANGUAGE plpgsql;

COMMENT ON FUNCTION obtener_productos_proximos_agotarse IS 'Retorna productos que están próximos a agotarse según un porcentaje umbral';

-- =====================================================
-- 8. POLÍTICAS DE SEGURIDAD (Row Level Security - RLS)
-- Habilitar RLS en las tablas
ALTER TABLE public."LINEA" ENABLE ROW LEVEL SECURITY;
ALTER TABLE public."PRODUCTO" ENABLE ROW LEVEL SECURITY;
ALTER TABLE public."ALERTAS_LOG" ENABLE ROW LEVEL SECURITY;

-- Política para permitir todas las operaciones (ajustar según necesidades de seguridad)
-- IMPORTANTE: En producción, debes configurar políticas más restrictivas

-- Permitir lectura a usuarios autenticados
CREATE POLICY "Permitir lectura LINEA" ON public."LINEA"
    FOR SELECT USING (true);

CREATE POLICY "Permitir lectura PRODUCTO" ON public."PRODUCTO"
    FOR SELECT USING (true);

CREATE POLICY "Permitir lectura ALERTAS_LOG" ON public."ALERTAS_LOG"
    FOR SELECT USING (true);

-- Permitir escritura a usuarios autenticados
CREATE POLICY "Permitir inserción LINEA" ON public."LINEA"
    FOR INSERT WITH CHECK (true);

CREATE POLICY "Permitir actualización LINEA" ON public."LINEA"
    FOR UPDATE USING (true);

CREATE POLICY "Permitir eliminación LINEA" ON public."LINEA"
    FOR DELETE USING (true);

CREATE POLICY "Permitir inserción PRODUCTO" ON public."PRODUCTO"
    FOR INSERT WITH CHECK (true);

CREATE POLICY "Permitir actualización PRODUCTO" ON public."PRODUCTO"
    FOR UPDATE USING (true);

CREATE POLICY "Permitir eliminación PRODUCTO" ON public."PRODUCTO"
    FOR DELETE USING (true);

CREATE POLICY "Permitir inserción ALERTAS_LOG" ON public."ALERTAS_LOG"
    FOR INSERT WITH CHECK (true);

-- =====================================================
-- 9. DATOS DE EJEMPLO (Opcional - para pruebas)
-- Insertar líneas de ejemplo
INSERT INTO public."LINEA" ("descripcion") VALUES
    ('Electrónica'),
    ('Alimentos'),
    ('Bebidas'),
    ('Limpieza'),
    ('Papelería')
ON CONFLICT DO NOTHING;

-- Insertar productos de ejemplo
INSERT INTO public."PRODUCTO" ("descripcion", "precio", "stock", "reorden", "idLinea") VALUES
    ('Laptop HP 15"', 899.99, 15, 10, 1),
    ('Mouse Inalámbrico', 25.50, 45, 20, 1),
    ('Arroz Blanco 1kg', 3.50, 8, 15, 2),
    ('Aceite Vegetal 1L', 4.75, 12, 20, 2),
    ('Coca Cola 2L', 2.99, 5, 30, 3),
    ('Agua Mineral 500ml', 0.99, 3, 50, 3),
    ('Detergente Líquido', 8.50, 18, 15, 4),
    ('Papel Higiénico x4', 6.25, 25, 30, 4),
    ('Cuaderno Universitario', 3.75, 60, 40, 5),
    ('Bolígrafo Azul', 0.75, 150, 100, 5)
ON CONFLICT DO NOTHING;

-- =====================================================
-- 10. VERIFICAR LA INSTALACIÓN
-- Ejecutar estas consultas para verificar que todo está correcto

-- Ver todas las líneas
SELECT * FROM public."LINEA";

-- Ver todos los productos con sus líneas
SELECT 
    p."codigo",
    p."descripcion",
    p."precio",
    p."stock",
    p."reorden",
    l."descripcion" AS "linea"
FROM public."PRODUCTO" p
INNER JOIN public."LINEA" l ON p."idLinea" = l."idLinea";

-- Ver productos con stock bajo
SELECT * FROM public."PRODUCTOS_BAJO_STOCK";

-- Ver estadísticas por línea
SELECT * FROM public."ESTADISTICAS_POR_LINEA";

-- Ver productos próximos a agotarse (menos del 50% del punto de reorden)
SELECT * FROM obtener_productos_proximos_agotarse(50);

-- =====================================================
-- NOTAS IMPORTANTES:
-- 1. Ejecuta estos scripts en el SQL Editor de Supabase
-- 2. Las políticas RLS están configuradas de forma permisiva (true)
--    En producción, deberías restringirlas según tus necesidades
-- 3. La tabla ALERTAS_LOG es opcional pero muy recomendada para auditoría
-- 4. Los datos de ejemplo son opcionales, puedes comentarlos si no los necesitas
-- =====================================================