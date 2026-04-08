from app.config import HUGGINGFACE_API_KEY
from app.db.supabase_client import update_book
from app.notifications.emailer import send_email
from app.utils.hf_utils import query_hf


def generate_outline(book):
    """Generate outline from title and notes"""
    if not book.get("notes_on_outline_before"):
        update_book(book["id"],{"book_output_status": "paused"})
        send_email(" Outline blocked", "Missing notes_on_outline_before. Please add notes to proceed.",book_id=book["id"])
        return
    
    prompt = f"""
You are a professional book editor.

Title: {book['title']}
Editor Notes Before Outline:
{book['notes_on_outline_before']}

Generate a detailed, structured book outline with 2-3 chapters. Format each chapter as:

Chapter [number]: [Title]
- Key point 1
- Key point 2
- Key point 3

Begin the outline now:
"""
    
    try:
        outline = query_hf(prompt)

        if not outline or len(outline.strip()) < 50:
            raise Exception(f"Generated outline is too short or empty")
        

        update_book(book["id"], {
            "outline": outline,
            "book_output_status": "paused"
        })

        send_email(
            "Outline Ready For Review", 
            f"Outline for '{book['title']}' has been generated. \n\nPlease review and set status_outline_notes to:\n- 'yes' if you want to add notes\n- 'no_notes_needed' to proceed to chapters",
            book_id=book["id"]
        )

    except Exception as e:
        raise Exception(f"Error Generating outline for '{book['title']}': {e}")
    
#When is this called????? Remember************
def regenerate_outline(book):
    """Regenerate outline with editor feedback"""

    if not book.get("notes_on_outline_after"):
        update_book(book["id"], {"book_output_status": "paused"})
        send_email(
            "Waiting for Outline Notes",
            f"Waiting for notes_on_outline_after for '{book['title']}'",
            book_id=book["id"]
            )
        return
    
    prompt = f"""You are a professional book editor revising a book outline.

Title: {book['title']}
Previous Outline: {book['outline']}

Editor Revision Notes:
{book['notes_on_outline_after']}

Create an improved outline that incorporates the editor's feedback. Use the same format:

Chapter [number]: [Title]
- Key point 1
- Key point 2
- Key point 3

Begin the revised outline now:
"""
    try:
        new_outline = query_hf(prompt)

        if not new_outline or len(new_outline) < 50:
            raise Exception("Generated outline is too short")
        
        update_book(book["id"], {
            "outline": new_outline,
            "status_outline_notes": "no",
            "notes_on_outline_after": None,
            "book_output_status": "paused"
        })

        send_email("Outline Revised",f"Outline Revised for {book['title']}. \n\nPlease review again.", book_id=book["id"])

    except Exception as e:
        raise Exception(f"Outline Regeneration Failed: {e}")
    
def process_outline(book):
    """
    Orchestrate outline stage with gating logic.
    """

    #Case 1: No outline exists
    if not book.get("outline"):
        generate_outline(book)
        return
    
    #Case 2: Outline Exists, check review status
    status = book.get("status_outline_notes", "no")
    if status == "yes":
        #Editor wants to add revision notes
        if not book.get("notes_on_outline_after"):
            #Wait for notes
            update_book(book["id"], {"book_output_status": "paused"})
            send_email(
                "⏸Waiting for Outline Revision Notes",
                f"Waiting for notes_on_outline_after for '{book['title']}'.\n\nPlease add your revision notes.",
                book_id=book["id"]
            )
            return
        else:
            #Notes exist so regenerate outline
            regenerate_outline(book)
            return
    elif status == "no_notes_needed":
        #Outline approved so proceed to chapter stage
        update_book(book["id"], {"book_output_status": "outline_completed"})
        print(f"Outline Approved for {book['title']}")
        return
    else: # status is no/empty
        #wait for editor to review and set status
        update_book(book["id"], {"book_output_status": "paused"})
        send_email(
            "Outline Review Pending",
            f"Please review the outline for '{book['title']}' and set status_outline_notes to:\n- 'yes' (to add revision notes)\n- 'no_notes_needed' (to proceed)",
            book_id=book["id"]
        )
        return




