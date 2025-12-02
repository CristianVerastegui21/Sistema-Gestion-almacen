from fpdf import FPDF
import pandas as pd
from datetime import datetime
from utils.database import db

class PDFReportGenerator(FPDF):
    def __init__(self):
        super().__init__()
        self.set_auto_page_break(auto=True, margin=15)
    
    def header(self):
        # Logo y título
        self.set_font('Arial', 'B', 16)
        self.cell(0, 10, 'Reporte de Inventario - Sistema de Almacenes', 0, 1, 'C')
        self.set_font('Arial', 'I', 10)
        self.cell(0, 10, f'Generado el: {datetime.now().strftime("%d/%m/%Y %H:%M")}', 0, 1, 'C')
        self.ln(5)
    
    def footer(self):
        self.set_y(-15)
        self.set_font('Arial', 'I', 8)
        self.cell(0, 10, f'Página {self.page_no()}', 0, 0, 'C')
    
    def chapter_title(self, title):
        self.set_font('Arial', 'B', 12)
        self.cell(0, 10, title, 0, 1, 'L')
        self.ln(2)
    
    def generate_inventory_report(self, report_type="completo"):
        """Generar reporte de inventario"""
        self.add_page()
        
        if report_type == "completo":
            self._generate_full_report()
        elif report_type == "critico":
            self._generate_critical_report()
        elif report_type == "estadisticas":
            self._generate_stats_report()
    
    def _generate_full_report(self):
        """Generar reporte completo de inventario"""
        productos = db.get_all_productos()
        
        self.chapter_title('INVENTARIO COMPLETO')
        
        # Tabla de productos
        self.set_font('Arial', 'B', 10)
        headers = ['Código', 'Descripción', 'Precio', 'Stock', 'Reorden', 'Línea']
        col_widths = [20, 70, 25, 20, 25, 30]
        
        for i, header in enumerate(headers):
            self.cell(col_widths[i], 10, header, 1, 0, 'C')
        self.ln()
        
        self.set_font('Arial', '', 8)
        for producto in productos:
            # Resaltar productos con stock crítico
            if producto['stock'] <= producto['reorden']:
                self.set_fill_color(255, 200, 200)  # Fondo rojo claro
            else:
                self.set_fill_color(255, 255, 255)  # Fondo blanco
            
            self.cell(col_widths[0], 8, str(producto['codigo']), 1, 0, 'C', True)
            self.cell(col_widths[1], 8, producto['descripcion'][:40], 1, 0, 'L', True)
            self.cell(col_widths[2], 8, f"${producto['precio']:.2f}", 1, 0, 'R', True)
            self.cell(col_widths[3], 8, str(producto['stock']), 1, 0, 'C', True)
            self.cell(col_widths[4], 8, str(producto['reorden']), 1, 0, 'C', True)
            self.cell(col_widths[5], 8, producto['linea']['descripcion'], 1, 0, 'L', True)
            self.ln()
    
    def _generate_critical_report(self):
        """Generar reporte de productos con stock crítico"""
        productos_criticos = db.get_productos_bajo_stock()
        
        self.chapter_title('PRODUCTOS CON STOCK CRÍTICO')
        
        if not productos_criticos:
            self.set_font('Arial', 'I', 10)
            self.cell(0, 10, 'No hay productos con stock crítico', 0, 1, 'C')
            return
        
        self.set_font('Arial', 'B', 10)
        headers = ['Código', 'Descripción', 'Stock Actual', 'Punto Reorden', 'Déficit']
        col_widths = [20, 80, 25, 30, 25]
        
        for i, header in enumerate(headers):
            self.cell(col_widths[i], 10, header, 1, 0, 'C')
        self.ln()
        
        self.set_font('Arial', '', 8)
        for producto in productos_criticos:
            deficit = producto['reorden'] - producto['stock']
            self.set_fill_color(255, 200, 200)  # Fondo rojo claro
            
            self.cell(col_widths[0], 8, str(producto['codigo']), 1, 0, 'C', True)
            self.cell(col_widths[1], 8, producto['descripcion'][:45], 1, 0, 'L', True)
            self.cell(col_widths[2], 8, str(producto['stock']), 1, 0, 'C', True)
            self.cell(col_widths[3], 8, str(producto['reorden']), 1, 0, 'C', True)
            self.cell(col_widths[4], 8, str(deficit), 1, 0, 'C', True)
            self.ln()
    
    def _generate_stats_report(self):
        """Generar reporte de estadísticas"""
        productos = db.get_all_productos()
        df = pd.DataFrame(productos)
        
        self.chapter_title('ESTADÍSTICAS DEL INVENTARIO')
        
        if df.empty:
            self.set_font('Arial', 'I', 10)
            self.cell(0, 10, 'No hay datos para generar estadísticas', 0, 1, 'C')
            return
        
        # Estadísticas básicas
        self.set_font('Arial', 'B', 10)
        self.cell(0, 8, 'Resumen General:', 0, 1, 'L')
        self.set_font('Arial', '', 9)
        
        total_productos = len(df)
        valor_total = (df['precio'] * df['stock']).sum()
        productos_criticos = len(df[df['stock'] <= df['reorden']])
        stock_promedio = df['stock'].mean()
        
        stats = [
            f"Total de productos: {total_productos}",
            f"Valor total del inventario: ${valor_total:,.2f}",
            f"Productos con stock crítico: {productos_criticos}",
            f"Stock promedio por producto: {stock_promedio:.1f}",
            f"Producto con mayor stock: {df.loc[df['stock'].idxmax(), 'descripcion']} ({df['stock'].max()} unidades)",
            f"Producto con menor stock: {df.loc[df['stock'].idxmin(), 'descripcion']} ({df['stock'].min()} unidades)"
        ]
        
        for stat in stats:
            self.cell(0, 6, stat, 0, 1, 'L')
        
        self.ln(5)
        
        # Estadísticas por línea
        self.set_font('Arial', 'B', 10)
        self.cell(0, 8, 'Estadísticas por Línea:', 0, 1, 'L')
        
        if 'linea' in df.columns and df['linea'].notna().any():
            lineas_stats = df.groupby(df['linea'].apply(lambda x: x['descripcion'] if x else 'Sin línea')).agg({
                'codigo': 'count',
                'stock': 'sum',
                'precio': lambda x: (x * df.loc[x.index, 'stock']).sum()
            }).round(2)
            
            self.set_font('Arial', 'B', 9)
            headers = ['Línea', 'Cant. Prod.', 'Total Stock', 'Valor Total']
            col_widths = [50, 30, 35, 45]
            
            for i, header in enumerate(headers):
                self.cell(col_widths[i], 8, header, 1, 0, 'C')
            self.ln()
            
            self.set_font('Arial', '', 8)
            for linea, row in lineas_stats.iterrows():
                self.cell(col_widths[0], 8, str(linea)[:25], 1, 0, 'L')
                self.cell(col_widths[1], 8, str(row['codigo']), 1, 0, 'C')
                self.cell(col_widths[2], 8, str(int(row['stock'])), 1, 0, 'C')
                self.cell(col_widths[3], 8, f"${row['precio']:,.2f}", 1, 0, 'R')
                self.ln()

# ✅ FUNCIÓN CORREGIDA
def generate_pdf_report(report_type: str) -> bytes:
    """Generar reporte PDF y retornar como bytes"""
    pdf = PDFReportGenerator()
    pdf.generate_inventory_report(report_type)
    output = pdf.output(dest='S')

    # Asegurar que sea tipo bytes (Streamlit no acepta bytearray)
    if isinstance(output, bytearray):
        return bytes(output)
    elif isinstance(output, str):
        return output.encode('latin1')
    else:
        return output


