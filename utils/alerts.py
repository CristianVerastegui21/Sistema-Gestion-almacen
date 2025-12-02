import streamlit as st
from utils.database import db

def check_stock_alerts():
    """Verificar y mostrar alertas de stock bajo"""
    productos_bajo_stock = db.get_productos_bajo_stock()
    
    if productos_bajo_stock:
        st.warning("🚨 **ALERTAS DE STOCK BAJO**")
        
        for producto in productos_bajo_stock:
            st.error(
                f"**{producto['descripcion']}** - "
                f"Stock: {producto['stock']} | "
                f"Reorden: {producto['reorden']} | "
                f"Déficit: {producto['reorden'] - producto['stock']}"
            )

def get_alert_data_for_n8n() -> dict:
    """Obtener datos de alertas para enviar a n8n"""
    productos_bajo_stock = db.get_productos_bajo_stock()
    
    return {
        "timestamp": st.session_state.get('last_alert_check'),
        "total_alerts": len(productos_bajo_stock),
        "products": [
            {
                "codigo": p['codigo'],
                "descripcion": p['descripcion'],
                "stock_actual": p['stock'],
                "punto_reorden": p['reorden'],
                "linea": p['linea']['descripcion'] if p['linea'] else "Sin línea"
            }
            for p in productos_bajo_stock
        ]
    }
