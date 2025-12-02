-- Tabla LINEA
CREATE TABLE IF NOT EXISTS linea (
    idLinea SERIAL PRIMARY KEY,
    descripcion VARCHAR(255) NOT NULL UNIQUE
);

-- Tabla PRODUCTO
CREATE TABLE IF NOT EXISTS producto (
    codigo SERIAL PRIMARY KEY,
    descripcion VARCHAR(255) NOT NULL,
    precio DECIMAL(10,2) NOT NULL CHECK (precio >= 0),
    stock INTEGER NOT NULL CHECK (stock >= 0),
    reorden INTEGER NOT NULL CHECK (reorden >= 0),
    idLinea INTEGER REFERENCES linea(idLinea) ON DELETE SET NULL,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

-- Índices para mejor performance
CREATE INDEX IF NOT EXISTS idx_producto_stock ON producto(stock);
CREATE INDEX IF NOT EXISTS idx_producto_reorden ON producto(reorden);
CREATE INDEX IF NOT EXISTS idx_producto_linea ON producto(idLinea);

-- Trigger para updated_at
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ language 'plpgsql';

CREATE TRIGGER update_producto_updated_at 
    BEFORE UPDATE ON producto 
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
