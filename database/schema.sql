-- Datos iniciales para líneas
INSERT INTO linea (descripcion) VALUES 
('Electrónicos'),
('Ropa'),
('Hogar'),
('Deportes'),
('Juguetes')
ON CONFLICT (descripcion) DO NOTHING;

-- Productos de ejemplo
INSERT INTO producto (descripcion, precio, stock, reorden, idLinea) VALUES 
('Laptop HP 15"', 899.99, 15, 5, 1),
('Smartphone Samsung', 599.99, 8, 3, 1),
('Camiseta Algodón', 24.99, 50, 10, 2),
('Silla Oficina', 199.99, 12, 4, 3),
('Balón Fútbol', 29.99, 30, 8, 4)
ON CONFLICT DO NOTHING;
