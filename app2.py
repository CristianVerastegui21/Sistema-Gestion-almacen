import streamlit as st
from supabase import create_client, Client
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet
import io
from datetime import datetime
import plotly.express as px
import plotly.graph_objects as go

# =============================
# CONFIGURACIÓN DE SUPABASE
# =============================
url = "https://tjrdwdtjmbtoihwqpxtr.supabase.co"
key = "tu_api_key_aqui"
supabase: Client = create_client(url, key)

# =============================
# FUNCIONES DE BASE DE DATOS
# =============================

def obtener_lineas():
    try:
        response = supabase.table('linea1').select('*').execute()
        return response.data
    except Exception as e:
        st.error(f"Error al obtener líneas: {str(e)}")
        return []

def obtener_productos():
    try:
        response = supabase.table('producto1').select('*, linea1(descripcion)').execute()
        return response.data
    except Exception as e:
        st.error(f"Error al obtener productos: {str(e)}")
        return []

def crear_linea(descripcion):
    try:
        data = {"descripcion": descripcion}
        response = supabase.table('linea1').insert(data).execute()
        return response.data
    except Exception as e:
        st.error(f"Error al crear línea: {str(e)}")
        return None

def crear_producto(descripcion, precio, stock, reorden, idLinea):
    try:
        data = {
            "descripcion": descripcion,
            "precio": precio,
            "stock": stock,
            "reorden": reorden,
            "idLinea": idLinea
        }
        response = supabase.table('producto1').insert(data).execute()

        if stock <= reorden:
            enviar_alerta_stock(response.data[0])
        return response.data
    except Exception as e:
        st.error(f"Error al crear producto: {str(e)}")
        return None

def actualizar_producto(codigo, descripcion, precio, stock, reorden, idLinea):
    try:
        data = {
            "descripcion": descripcion,
            "precio": precio,
            "stock": stock,
            "reorden": reorden,
            "idLinea": idLinea
        }
        response = supabase.table('producto1').update(data).eq('codigo', codigo).execute()
        if stock <= reorden and response.data:
            producto = response.data[0]
            producto['linea1'] = {'descripcion': obtener_nombre_linea(idLinea)}
            enviar_alerta_stock(producto)
        return response.data
    except Exception as e:
        st.error(f"Error al actualizar producto: {str(e)}")
        return None

def eliminar_producto(codigo):
    try:
        response = supabase.table('producto1').delete().eq('codigo', codigo).execute()
        return response.data
    except Exception as e:
        st.error(f"Error al eliminar producto: {str(e)}")
        return None

def obtener_nombre_linea(idLinea):
    try:
        response = supabase.table('linea1').select('descripcion').eq('idLinea', idLinea).execute()
        if response.data:
            return response.data[0]['descripcion']
        return "N/A"
    except Exception:
        return "N/A"

# =============================
# FUNCIONES AUXILIARES
# =============================

def enviar_alerta_stock(producto):
    st.warning(f"⚠️ El producto '{producto['descripcion']}' está por debajo del nivel de reorden ({producto['reorden']}).")

def generar_reporte_pdf(productos):
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter)
    styles = getSampleStyleSheet()
    elements = []

    elements.append(Paragraph("Reporte de Productos", styles['Title']))
    elements.append(Spacer(1, 12))
    elements.append(Paragraph(f"Fecha: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}", styles['Normal']))
    elements.append(Spacer(1, 12))

    data = [["Código", "Descripción", "Precio", "Stock", "Reorden", "Línea"]]
    for p in productos:
        data.append([
            p.get("codigo", ""),
            p.get("descripcion", ""),
            p.get("precio", ""),
            p.get("stock", ""),
            p.get("reorden", ""),
            p.get("linea1", {}).get("descripcion", "N/A")
        ])

    table = Table(data, repeatRows=1)
    table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.lightblue),
        ('GRID', (0,0), (-1,-1), 1, colors.black),
        ('ALIGN', (0,0), (-1,-1), 'CENTER'),
        ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold')
    ]))

    elements.append(table)
    doc.build(elements)
    buffer.seek(0)
    return buffer

# =============================
# INTERFAZ STREAMLIT
# =============================

st.set_page_config(page_title="📦 Gestión de Almacén", layout="wide")
st.title("📦 Sistema de Gestión de Almacén")

menu = ["Gestión de Líneas", "Gestión de Productos", "Reportes"]
opcion = st.sidebar.selectbox("Selecciona una opción", menu)

# -----------------------------
# GESTIÓN DE LÍNEAS
# -----------------------------
if opcion == "Gestión de Líneas":
    st.header("🧱 Gestión de Líneas")
    descripcion = st.text_input("Descripción de la Línea")
    if st.button("Crear Línea"):
        if descripcion:
            crear_linea(descripcion)
            st.success("✅ Línea creada exitosamente.")
        else:
            st.error("⚠️ Ingrese una descripción.")
    st.subheader("📋 Líneas Registradas")
    lineas = obtener_lineas()
    if lineas:
        st.table(lineas)
    else:
        st.info("No hay líneas registradas.")

# -----------------------------
# GESTIÓN DE PRODUCTOS
# -----------------------------
elif opcion == "Gestión de Productos":
    st.header("📦 Gestión de Productos")

    lineas = obtener_lineas()
    linea_dict = {l['descripcion']: l['idLinea'] for l in lineas}

    descripcion = st.text_input("Descripción")
    precio = st.number_input("Precio", min_value=0.0, step=0.1)
    stock = st.number_input("Stock", min_value=0, step=1)
    reorden = st.number_input("Nivel de Reorden", min_value=0, step=1)
    linea_seleccionada = st.selectbox("Línea", list(linea_dict.keys()))

    if st.button("Registrar Producto"):
        if descripcion and linea_seleccionada:
            crear_producto(descripcion, precio, stock, reorden, linea_dict[linea_seleccionada])
            st.success("✅ Producto registrado correctamente.")
        else:
            st.error("⚠️ Complete todos los campos.")

    st.subheader("📋 Productos Registrados")
    productos = obtener_productos()
    if productos:
        st.dataframe(productos)
    else:
        st.info("No hay productos registrados.")

# -----------------------------
# REPORTES
# -----------------------------
elif opcion == "Reportes":
    st.header("📊 Reportes del Almacén")

    productos = obtener_productos()
    if productos:
        df = {k: [p.get(k) for p in productos] for k in productos[0].keys()}
        st.write("📈 Gráfico de Stock por Producto")

        nombres = [p['descripcion'] for p in productos]
        stocks = [p['stock'] for p in productos]

        fig = go.Figure(data=[go.Bar(x=nombres, y=stocks, marker_color='skyblue')])
        fig.update_layout(title="Stock Actual por Producto", xaxis_title="Producto", yaxis_title="Stock")
        st.plotly_chart(fig, use_container_width=True)

        pdf_buffer = generar_reporte_pdf(productos)
        st.download_button(
            label="📄 Descargar Reporte en PDF",
            data=pdf_buffer,
            file_name="reporte_almacen.pdf",
            mime="application/pdf"
        )
    else:
        st.info("No hay productos para generar reportes.")
