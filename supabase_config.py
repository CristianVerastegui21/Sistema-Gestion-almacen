from supabase import create_client, Client

SUPABASE_URL = "https://jullhqdsrimnsutymukk.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Imp1bGxocWRzcmltbnN1dHltdWtrIiwicm9sZSI6InNlcnZpY2Vfcm9sZSIsImlhdCI6MTc2MTI1NTEwMywiZXhwIjoyMDc2ODMxMTAzfQ.i7Bjze8RFzjz7JtzIMd33utRESOKYblyptyfnkVUXLg"

supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)

def get_productos():
    return supabase.table("producto").select("*").execute().data

def get_lineas():
    return supabase.table("linea").select("*").execute().data

def add_producto(data):
    return supabase.table("producto").insert(data).execute()

def update_producto(codigo, data):
    return supabase.table("producto").update(data).eq("codigo", codigo).execute()

def delete_producto(codigo):
    return supabase.table("producto").delete().eq("codigo", codigo).execute()
