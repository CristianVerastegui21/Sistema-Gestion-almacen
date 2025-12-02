import streamlit as st
import pandas as pd
from utils.database import db
from utils.alerts import check_stock_alerts
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime

# Configuración de la página
st.set_page_config(
    page_title="Sistema de Gestión de Almacenes",
    page_icon="📦",
    layout="wide",
    initial_sidebar_state="expanded"
)

# CSS personalizado para responsive design
st.markdown("""
<style>
    .main .block-container {
        padding-top: 2rem;
        padding-bottom: 2rem;
    }
    
    @media (max-width: 768px) {
        .main .block-container {
            padding-top: 1rem;
            padding-bottom: 1rem;
        }
        
        .stButton button {
            width: 100%;
        }
    }
    
    .metric-card {
        background-color: #f0f2f6;
        padding: 1rem;
        border-radius: 0.5rem;
        border-left: 4px solid #ff4b4b;
    }
    
    .alert-box {
        background-color: #fff3cd;
        border: 1px solid #ffeaa7;
        border-radius: 0.5rem;
        padding: 1rem;
        margin: 1rem 0;
    }
</style>
""", unsafe_allow_html=True)

def main():
    # Sidebar con navegación
    with st.sidebar:
        st.title("📦 Sistema de Almacenes")
        st.markdown("---")
        
        # Navegación
        page = st.radio(
            "Navegación",
            ["📊 Dashboard", "📦 Gestión de Productos", "📋 Reportes", "⚙️ Configuración"],
            key="navigation"
        )
        
        st.markdown("---")
        
        # Mostrar alertas en sidebar
        st.subheader("🔔 Alertas Rápidas")
        productos_bajo_stock = db.get_productos_bajo_stock()
        if productos_bajo_stock:
            st.error(f"🚨 {len(productos_bajo_stock)} productos con stock bajo")
            for producto in productos_bajo_stock[:3]:  # Mostrar solo 3
                st.caption(f"• {producto['descripcion']} (Stock: {producto['stock']})")
        else:
            st.success("✅ Stock en niveles normales")
    
    # Navegación entre páginas
    if page == "📊 Dashboard":
        show_dashboard()
    elif page == "📦 Gestión de Productos":
        show_product_management()
    elif page == "📋 Reportes":
        show_reports()
    elif page == "⚙️ Configuración":
        show_configuration()

def show_dashboard():
    st.title("📊 Dashboard de Inventario")
    
    # Obtener datos
    productos = db.get_all_productos()
    df = pd.DataFrame(productos)
    
    if df.empty:
        st.info("No hay productos registrados en el sistema.")
        return
    
    # Métricas principales
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        total_productos = len(df)
        st.metric("Total Productos", total_productos)
    
    with col2:
        valor_total = (df['precio'] * df['stock']).sum()
        st.metric("Valor Total Inventario", f"${valor_total:,.2f}")
    
    with col3:
        productos_criticos = len(df[df['stock'] <= df['reorden']])
        st.metric("Productos Críticos", productos_criticos, delta=-productos_criticos)
    
    with col4:
        stock_promedio = df['stock'].mean()
        st.metric("Stock Promedio", f"{stock_promedio:.1f}")
    
    st.markdown("---")
    
    # Gráficos
    col1, col2 = st.columns(2)
    
    with col1:
        # Stock por línea
        if 'linea' in df.columns and df['linea'].notna().any():
            lineas_data = df.groupby(df['linea'].apply(lambda x: x['descripcion'] if x else 'Sin línea')).agg({
                'stock': 'sum',
                'codigo': 'count'
            }).reset_index()
            
            fig1 = px.bar(
                lineas_data, 
                x='linea', 
                y='stock',
                title="Stock Total por Línea",
                labels={'linea': 'Línea', 'stock': 'Stock Total'}
            )
            st.plotly_chart(fig1, use_container_width=True)
    
    with col2:
        # Productos con stock crítico
        critico_counts = [
            len(df[df['stock'] > df['reorden']]),
            len(df[df['stock'] <= df['reorden']])
        ]
        
        fig2 = px.pie(
            values=critico_counts,
            names=['Stock Normal', 'Stock Crítico'],
            title="Estado del Stock",
            color_discrete_sequence=['green', 'red']
        )
        st.plotly_chart(fig2, use_container_width=True)
    
    # Tabla de productos críticos
    st.subheader("🚨 Productos con Stock Crítico")
    productos_criticos = df[df['stock'] <= df['reorden']]
    
    if not productos_criticos.empty:
        st.dataframe(
            productos_criticos[['codigo', 'descripcion', 'stock', 'reorden']],
            use_container_width=True
        )
    else:
        st.success("No hay productos con stock crítico.")

def show_product_management():
    st.title("📦 Gestión de Productos")
    
    tab1, tab2, tab3, tab4 = st.tabs(["Ver Productos", "Agregar Producto", "Editar Producto", "Eliminar Producto"])
    
    with tab1:
        st.subheader("Lista de Productos")
        productos = db.get_all_productos()
        
        if productos:
            df = pd.DataFrame([
                {
                    'Código': p['codigo'],
                    'Descripción': p['descripcion'],
                    'Precio': f"${p['precio']:.2f}",
                    'Stock': p['stock'],
                    'Reorden': p['reorden'],
                    'Línea': p['linea']['descripcion'] if p['linea'] else 'Sin línea',
                    'Estado': '🔴 Crítico' if p['stock'] <= p['reorden'] else '🟢 Normal'
                }
                for p in productos
            ])
            
            st.dataframe(df, use_container_width=True)
        else:
            st.info("No hay productos registrados.")
    
    with tab2:
        st.subheader("Agregar Nuevo Producto")
        
        with st.form("agregar_producto"):
            col1, col2 = st.columns(2)
            
            with col1:
                descripcion = st.text_input("Descripción*", max_chars=255)
                precio = st.number_input("Precio*", min_value=0.0, step=0.01, format="%.2f")
                stock = st.number_input("Stock*", min_value=0, step=1)
            
            with col2:
                reorden = st.number_input("Punto de Reorden*", min_value=0, step=1)
                lineas = db.get_all_lineas()
                linea_options = {l['descripcion']: l['idlinea'] for l in lineas}
                linea_seleccionada = st.selectbox("Línea", options=list(linea_options.keys()))
                idlinea = linea_options[linea_seleccionada]
            
            if st.form_submit_button("💾 Guardar Producto"):
                if descripcion and precio is not None and stock is not None:
                    producto_data = {
                        'descripcion': descripcion,
                        'precio': float(precio),
                        'stock': stock,
                        'reorden': reorden,
                        'idLinea': idlinea
                    }
                    
                    if db.create_producto(producto_data):
                        st.success("✅ Producto agregado exitosamente!")
                        st.rerun()
                    else:
                        st.error("❌ Error al agregar el producto")
                else:
                    st.warning("⚠️ Complete todos los campos obligatorios (*)")
    
    with tab3:
        st.subheader("Editar Producto Existente")
        
        productos = db.get_all_productos()
        if productos:
            producto_options = {f"{p['codigo']} - {p['descripcion']}": p['codigo'] for p in productos}
            producto_seleccionado = st.selectbox("Seleccionar Producto", options=list(producto_options.keys()))
            codigo = producto_options[producto_seleccionado]
            
            producto = db.get_producto_by_id(codigo)
            if producto:
                with st.form("editar_producto"):
                    col1, col2 = st.columns(2)
                    
                    with col1:
                        nueva_descripcion = st.text_input("Descripción", value=producto['descripcion'])
                        nuevo_precio = st.number_input("Precio", value=float(producto['precio']), step=0.01, format="%.2f")
                        nuevo_stock = st.number_input("Stock", value=producto['stock'], step=1)
                    
                    with col2:
                        nuevo_reorden = st.number_input("Punto de Reorden", value=producto['reorden'], step=1)
                        lineas = db.get_all_lineas()
                        linea_options = {l['descripcion']: l['idlinea'] for l in lineas}
                        linea_actual = producto['linea']['descripcion'] if producto['linea'] else list(linea_options.keys())[0]
                        nueva_linea = st.selectbox("Línea", options=list(linea_options.keys()), index=list(linea_options.keys()).index(linea_actual))
                        nuevo_idlinea = linea_options[nueva_linea]
                    
                    if st.form_submit_button("✏️ Actualizar Producto"):
                        update_data = {
                            'descripcion': nueva_descripcion,
                            'precio': nuevo_precio,
                            'stock': nuevo_stock,
                            'reorden': nuevo_reorden,
                            'idlinea': nuevo_idlinea
                        }
                        
                        if db.update_producto(codigo, update_data):
                            st.success("✅ Producto actualizado exitosamente!")
                            st.rerun()
                        else:
                            st.error("❌ Error al actualizar el producto")
        else:
            st.info("No hay productos para editar.")
    
    with tab4:
        st.subheader("Eliminar Producto")
        
        productos = db.get_all_productos()
        if productos:
            producto_options = {f"{p['codigo']} - {p['descripcion']}": p['codigo'] for p in productos}
            producto_seleccionado = st.selectbox("Seleccionar Producto a Eliminar", options=list(producto_options.keys()), key="delete_select")
            codigo = producto_options[producto_seleccionado]
            
            producto = db.get_producto_by_id(codigo)
            if producto:
                st.warning(f"⚠️ Está a punto de eliminar: **{producto['descripcion']}**")
                st.info(f"Stock actual: {producto['stock']} | Precio: ${producto['precio']:.2f}")
                
                if st.button("🗑️ Eliminar Producto", type="secondary"):
                    if db.delete_producto(codigo):
                        st.success("✅ Producto eliminado exitosamente!")
                        st.rerun()
                    else:
                        st.error("❌ Error al eliminar el producto")
        else:
            st.info("No hay productos para eliminar.")

def show_reports():
    st.title("📋 Reportes y Exportaciones")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("Generar Reportes PDF")
        
        report_type = st.radio(
            "Tipo de Reporte",
            ["Inventario Completo", "Productos Críticos", "Estadísticas"]
        )
        
        if st.button("📄 Generar Reporte PDF"):
            with st.spinner("Generando reporte..."):
                from utils.pdf_generator import generate_pdf_report
                
                report_map = {
                    "Inventario Completo": "completo",
                    "Productos Críticos": "critico", 
                    "Estadísticas": "estadisticas"
                }
                
                pdf_bytes = generate_pdf_report(report_map[report_type])
                
                st.success("✅ Reporte generado exitosamente!")
                
                st.download_button(
                    label="⬇️ Descargar Reporte PDF",
                    data=pdf_bytes,
                    file_name=f"reporte_inventario_{datetime.now().strftime('%Y%m%d_%H%M')}.pdf",
                    mime="application/pdf"
                )
    
    with col2:
        st.subheader("Exportar Datos")
        
        productos = db.get_all_productos()
        if productos:
            df = pd.DataFrame([
                {
                    'Código': p['codigo'],
                    'Descripción': p['descripcion'],
                    'Precio': p['precio'],
                    'Stock': p['stock'],
                    'Reorden': p['reorden'],
                    'Línea': p['linea']['descripcion'] if p['linea'] else 'Sin línea'
                }
                for p in productos
            ])
            
            # Exportar a CSV
            csv = df.to_csv(index=False)
            st.download_button(
                label="📊 Exportar a CSV",
                data=csv,
                file_name=f"inventario_{datetime.now().strftime('%Y%m%d')}.csv",
                mime="text/csv"
            )
            
            # Exportar a Excel
            excel_buffer = pd.ExcelWriter("inventario.xlsx", engine='xlsxwriter')
            df.to_excel(excel_buffer, index=False, sheet_name='Inventario')
            excel_buffer.close()
            
            with open("inventario.xlsx", "rb") as f:
                excel_data = f.read()
            
            st.download_button(
                label="📈 Exportar a Excel",
                data=excel_data,
                file_name=f"inventario_{datetime.now().strftime('%Y%m%d')}.xlsx",
                mime="application/vnd.ms-excel"
            )
        else:
            st.info("No hay datos para exportar.")

def show_configuration():
    st.title("⚙️ Configuración del Sistema")
    
    tab1, tab2 = st.tabs(["Gestión de Líneas", "Configuración del Sistema"])
    
    with tab1:
        st.subheader("Gestión de Líneas de Productos")
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.write("**Agregar Nueva Línea**")
            with st.form("agregar_linea"):
                nueva_linea = st.text_input("Nombre de la Línea*", max_chars=255)
                if st.form_submit_button("➕ Agregar Línea"):
                    if nueva_linea:
                        if db.create_linea(nueva_linea):
                            st.success("✅ Línea agregada exitosamente!")
                            st.rerun()
                        else:
                            st.error("❌ Error al agregar la línea")
                    else:
                        st.warning("⚠️ Ingrese un nombre para la línea")
        
        with col2:
            st.write("**Líneas Existentes**")
            lineas = db.get_all_lineas()
            
            if lineas:
                for linea in lineas:
                    col_a, col_b = st.columns([3, 1])
                    with col_a:
                        st.write(f"• {linea['descripcion']}")
                    with col_b:
                        if st.button("🗑️", key=f"delete_{linea['idlinea']}"):
                            if db.delete_linea(linea['idlinea']):
                                st.success("✅ Línea eliminada exitosamente!")
                                st.rerun()
                            else:
                                st.error("❌ No se puede eliminar: hay productos asociados")
            else:
                st.info("No hay líneas registradas.")
    
    with tab2:
        st.subheader("Configuración del Sistema")
        
        st.info("""
        **Información del Sistema:**
        - Base de Datos: Supabase (PostgreSQL)
        - Frontend: Streamlit
        - Backend: n8n (automatizaciones)
        """)
        
        # Estado de la conexión a la base de datos
        try:
            productos = db.get_all_productos()
            st.success(f"✅ Conexión a la base de datos activa - {len(productos)} productos cargados")
        except Exception as e:
            st.error(f"❌ Error de conexión: {str(e)}")
        
        # Configuración de alertas
        st.subheader("Configuración de Alertas")
        alert_check_frequency = st.select_slider(
            "Frecuencia de verificación de alertas",
            options=['15min', '30min', '1h', '2h', '6h', '12h', '24h'],
            value='1h'
        )
        
        st.button("💾 Guardar Configuración", type="primary")

if __name__ == "__main__":
    main()
