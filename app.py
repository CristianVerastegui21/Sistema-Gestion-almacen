import streamlit as st
import pandas as pd
import requests
from fpdf import FPDF
from supabase_config import *

st.set_page_config(page_title="Gestión de Almacén", layout="wide")

st.title("📦 Sistema de Gestión de Almacén")

menu = st.sidebar.selectbox("Menú", ["Mantenedor", "Reportes", "Estadísticas"])

# =======================
# MANTENEDOR DE PRODUCTOS
# =======================
if menu == "Mantenedor":
    st.header("🧾 Mantenedor de Productos")

    productos = pd.DataFrame(get_productos())
    lineas = pd.DataFrame(get_lineas())

    col1, col2 = st.columns(2)
    with col1:
        st.subheader("Agregar / Editar Producto")
        descripcion = st.text_input("Descripción")
        precio = st.number_input("Precio", min_value=0.0)
        stock = st.number_input("Stock", min_value=0)
        reorden = st.number_input("Punto de Reorden", min_value=0)
        idlinea = st.selectbox("línea", lineas["idlinea"].tolist())
        modo = st.radio("Acción", ["Agregar", "Actualizar", "Eliminar"])

        codigo = st.number_input("Código (para actualizar/eliminar)", min_value=0, value=0)

        if st.button("Ejecutar acción"):
            data = {
                    "descripcion": descripcion,
                    "precio": precio,
                    "stock": stock,
                    "reorden": reorden,
                    "idlinea": idlinea
                }


            if modo == "Agregar":
                add_producto(data)
                st.success("Producto agregado correctamente ✅")

            elif modo == "Actualizar":
                update_producto(codigo, data)
                st.success("Producto actualizado correctamente 🔄")

            elif modo == "Eliminar":
                delete_producto(codigo)
                st.warning("Producto eliminado 🗑️")

    with col2:
        st.subheader("📋 Lista de Productos")
        st.dataframe(productos)

        if st.button("🔔 Verificar stock bajo"):
            alertas = productos[productos["stock"] <= productos["reorden"]]
            if len(alertas) > 0:
                st.warning("Productos con stock bajo:")
                st.dataframe(alertas)
                # Llamada al flujo n8n para enviar alerta
                requests.post("http://localhost:5678/webhook/stock_alerta", json=alertas.to_dict(orient="records"))
            else:
                st.info("No hay productos con stock bajo ✅")

# ================
# REPORTES EN PDF
# ================
elif menu == "Reportes":
    st.header("📑 Generar Reporte PDF de Productos")
    productos = pd.DataFrame(get_productos())

    if st.button("Generar PDF"):
        pdf = FPDF()
        pdf.add_page()
        pdf.set_font("Arial", "B", 16)
        pdf.cell(0, 10, "Reporte de Productos", ln=True, align="C")
        pdf.set_font("Arial", "", 12)

        for _, row in productos.iterrows():
            pdf.cell(0, 10, f"{row['codigo']} - {row['descripcion']} | Stock: {row['stock']}", ln=True)

        pdf.output("reporte_productos.pdf")
        with open("reporte_productos.pdf", "rb") as f:
            st.download_button("Descargar PDF", f, file_name="reporte_productos.pdf")

# ========================
# ESTADÍSTICAS DESCRIPTIVAS
# ========================
elif menu == "Estadísticas":
    st.header("📊 Estadísticas de Productos")
    productos = pd.DataFrame(get_productos())

    st.metric("Cantidad total de productos", len(productos))
    st.metric("Stock total", productos["stock"].sum())
    st.metric("Promedio de precios", round(productos["precio"].mean(), 2))

    st.bar_chart(productos.set_index("descripcion")["stock"])
