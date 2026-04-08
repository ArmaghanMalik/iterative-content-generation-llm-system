from supabase import create_client
from app.config import SUPABASE_URL, SUPABASE_KEY

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

def get_books():
    return supabase.table("books").select("*").execute().data

def update_book(book_id, data: dict):
    supabase.table("books").update(data).eq("id",book_id).execute()

def insert_chapter(data: dict):
    supabase.table("chapters").insert(data).execute()

def get_chapters(book_id):
    return supabase.table("chapters").select("*").eq("book_id",book_id).order("chapter_number").execute().data