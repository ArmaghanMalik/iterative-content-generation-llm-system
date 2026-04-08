from app.db.supabase_client import get_chapters, update_book
from app.notifications.emailer import send_email
from docx import Document
import os

from docx import Document
from app.db.supabase_client import get_chapters, update_book
from app.notifications.emailer import send_email
import os


def compile_book(book):
    """
    Compiles all approved chapters into a final .docx document.
    """
    
    # Check final review status
    status = book.get("final_review_notes_status", "no")
    
    if status == "yes":
        # Editor wants to add final notes - wait for them
        if not book.get("final_review_notes"):
            update_book(book["id"], {"book_output_status": "paused"})
            send_email(
                "⏸ Waiting for Final Review Notes",
                f"Please add final_review_notes for '{book['title']}'.",
                book_id=book["id"]
            )
            return
    
    elif status != "no_notes_needed":
        # Status is "no" or empty - pause and wait
        update_book(book["id"], {"book_output_status": "paused"})
        send_email(
            "⏸ Final Review Required",
            f"Please set final_review_notes_status for '{book['title']}' to 'no_notes_needed' to compile.",
            book_id=book["id"]
        )
        return
    
    # Get all chapters
    try:
        chapters = get_chapters(book["id"])
        
        if not chapters:
            send_email(
                "No Chapters Found",
                f"Cannot compile '{book['title']}' - no chapters exist.",
                book_id=book["id"]
            )
            return
        
        # Create Word document
        doc = Document()
        
        # Add title
        doc.add_heading(book["title"], level=0)
        doc.add_paragraph("")  # Spacing
        
        # Add each chapter
        for chapter in chapters:
            doc.add_heading(
                f"Chapter {chapter['chapter_number']}", 
                level=1
            )
            doc.add_paragraph(chapter["chapter_content"])
            doc.add_page_break()
        
        # Save file
        output_dir = "app/outputs"
        os.makedirs(output_dir, exist_ok=True)
        
        # Create filename from title
        safe_title = "".join(c for c in book["title"] if c.isalnum() or c in (' ', '_')).strip()
        safe_title = safe_title.replace(' ', '_')[:50]
        filepath = f"{output_dir}/{safe_title}.docx"
        
        doc.save(filepath)
        
        # Update status to completed
        update_book(book["id"], {"book_output_status": "completed"})
        
        # Send success notification
        send_email(
            "Book Compiled Successfully!",
            f"'{book['title']}' has been compiled.\n\nFile: {filepath}\nChapters: {len(chapters)}",
            book_id=book["id"]
        )
        
        print(f"Book compiled: {filepath}")
        
    except Exception as e:
        send_email(
            "Compilation Failed",
            f"Error compiling '{book['title']}':\n{str(e)}",
            book_id=book["id"]
        )
        print(f"Error: {e}")
        raise