import streamlit as st
from supabase import create_client, Client
import os
from typing import List, Dict, Any, Optional

class DatabaseManager:
    def __init__(self):
        self.supabase = self._initialize_supabase()
    
    def _initialize_supabase(self) -> Client:
        """Inicializar cliente de Supabase"""
        supabase_url = st.secrets.get("SUPABASE_URL", os.getenv("SUPABASE_URL"))
        supabase_key = st.secrets.get("SUPABASE_KEY", os.getenv("SUPABASE_KEY"))
        
        if not supabase_url or not supabase_key:
            st.error("❌ Configura las variables de entorno SUPABASE_URL y SUPABASE_KEY")
            st.stop()
            
        return create_client(supabase_url, supabase_key)
    
    # --- OPERACIONES PRODUCTOS ---
    
    def get_all_productos(self) -> List[Dict]:
        """Obtener todos los productos con información de línea"""
        try:
            response = self.supabase.table("producto")\
                .select("*, linea(descripcion)")\
                .execute()
            return response.data
        except Exception as e:
            st.error(f"Error al obtener productos: {str(e)}")
            return []
    
    def get_producto_by_id(self, codigo: int) -> Optional[Dict]:
        """Obtener producto por ID"""
        try:
            response = self.supabase.table("producto")\
                .select("*, linea(descripcion)")\
                .eq("codigo", codigo)\
                .execute()
            return response.data[0] if response.data else None
        except Exception as e:
            st.error(f"Error al obtener producto: {str(e)}")
            return None
    
    def create_producto(self, producto_data: Dict) -> bool:
        """Crear nuevo producto"""
        try:
            response = self.supabase.table("producto").insert(producto_data).execute()
            return len(response.data) > 0
        except Exception as e:
            st.error(f"Error al crear producto: {str(e)}")
            return False
    
    def update_producto(self, codigo: int, producto_data: Dict) -> bool:
        """Actualizar producto existente"""
        try:
            response = self.supabase.table("producto")\
                .update(producto_data)\
                .eq("codigo", codigo)\
                .execute()
            return len(response.data) > 0
        except Exception as e:
            st.error(f"Error al actualizar producto: {str(e)}")
            return False
    
    def delete_producto(self, codigo: int) -> bool:
        """Eliminar producto"""
        try:
            response = self.supabase.table("producto")\
                .delete()\
                .eq("codigo", codigo)\
                .execute()
            return len(response.data) > 0
        except Exception as e:
            st.error(f"Error al eliminar producto: {str(e)}")
            return False
    
    def get_productos_bajo_stock(self) -> List[Dict]:
        """Obtener productos con stock igual o menor al punto de reorden"""
        try:
            # 1️⃣ Trae todos los productos
            response = self.supabase.table("producto")\
                .select("*, linea(descripcion)")\
                .execute()

            # 2️⃣ Filtra en Python los productos con stock <= reorden
            productos = response.data or []
            productos_bajo = [p for p in productos if p['stock'] <= p['reorden']]

            return productos_bajo

        except Exception as e:
            st.error(f"Error al obtener productos bajo stock: {str(e)}")
            return []

    
    # --- OPERACIONES LÍNEAS ---
    
    def get_all_lineas(self) -> List[Dict]:
        """Obtener todas las líneas"""
        try:
            response = self.supabase.table("linea").select("*").execute()
            return response.data
        except Exception as e:
            st.error(f"Error al obtener líneas: {str(e)}")
            return []
    
    def create_linea(self, descripcion: str) -> bool:
        """Crear nueva línea"""
        try:
            response = self.supabase.table("linea")\
                .insert({"descripcion": descripcion})\
                .execute()
            return len(response.data) > 0
        except Exception as e:
            st.error(f"Error al crear línea: {str(e)}")
            return False
    
    def delete_linea(self, idlinea: int) -> bool:
        """Eliminar línea (solo si no tiene productos)"""
        try:
            # Verificar si hay productos asociados
            productos = self.supabase.table("producto")\
                .select("codigo")\
                .eq("idlinea", idlinea)\
                .execute()
            
            if productos.data:
                return False  # No se puede eliminar si hay productos
            
            response = self.supabase.table("linea")\
                .delete()\
                .eq("idlinea", idlinea)\
                .execute()
            return len(response.data) > 0
        except Exception as e:
            st.error(f"Error al eliminar línea: {str(e)}")
            return False

# Instancia global de la base de datos
db = DatabaseManager()
