

from app.db.supabase_client import get_chapters, insert_chapter, update_book, supabase
from app.notifications.emailer import send_email
from app.utils.hf_utils import query_hf


def generate_chapter(book, chapter_number, chapter_title, previous_summaries):
    """
    Generates a new chapter using outline + previous summaries.
    """
    #Build context from previous chapters
    context = "\n".join(previous_summaries) if previous_summaries else "This is the first chapter"

    print(f"CHapter title in generate chapter:***:{chapter_title}")

    prompt = f"""You are writing Chapter {chapter_number} of a book titled "{book['title']}".

Chapter Title: {chapter_title}

Book Outline: 
{book['outline']}

Previous Chapter Summaries:
{context}

Write a complete, well-structured chapter (150-200 words) that flows naturally from previous chapters.
"""
    
    try:
        chapter_content = query_hf(prompt)

        #Generate summary for the next chapters
        summary_prompt = f"""Summarize the following chapter in 5-7 bullet points:

{chapter_content} 

Summary:"""
        
        chapter_summary = query_hf(summary_prompt)

        #Save to databsae
        insert_chapter({
            "book_id": book["id"],
            "chapter_number": chapter_number,
            "chapter_title": chapter_title,
            "chapter_content": chapter_content,
            "chapter_notes_status": "no",
            "chapter_notes": None,
            "chapter_summary": chapter_summary
        })

        send_email(
            f"Chapter {chapter_number} Ready",
            f"Chapter {chapter_number}: '{chapter_title}' is ready for review.",
            book_id=book["id"]
            )
    except Exception as e:
        raise Exception(f"Chapter {chapter_number} Failed. Error: {e}")
    

def regenerate_chapter_with_notes(book, chapter, previous_summaries):
    """
    Regeneartes an existing chapter using editor notes.
    """
    context = "\n".join(previous_summaries) if previous_summaries else "This is the first chapter."

    prompt = f"""You are revising Chapter {chapter['chapter_title']} of "{book['title']}".

Chapter Title: {chapter['chapter_title']}

Book Outline:
{book['outline']}

Previous Chapter Summaries:
{context}

Original Chapter:
{chapter['chapter_content']}

Editor Notes:
{chapter['chapter_notes']}

Rewrite this chapter incorporating the editor's feedback:
"""
    try:
        new_content = query_hf(prompt)

        #Generate new summary
        summary_prompt = f"""Summarize the following chapter in 5-7 bullet points:

{new_content}

Summary:"""
        
        new_summary = query_hf(summary_prompt)

        #Update database
        supabase.table("chapters").update({
            "chapter_content": new_content,
            "chapter_summary": new_summary,
            "chapter_notes_status": "no"
        }).eq("id", chapter["id"]).execute()

        send_email(
            f"Chapter {chapter['chapter_number']} Revised",
            f"Chapter has been revised. Please review again.",
            book_id=book["id"]
        )
        
    except Exception as e:
        raise Exception(f" Revision Failed: {e}")
    
def process_chapters(book):
    """
    Orchestrates chapter generation with human-in-the-loop gating.
    """
    outline_text = book.get("outline")
    if not outline_text:
        return
    
    #simple parsing: split by newlines and take non-empty lines as chapters
    import re

    chapters_titles = re.findall(r"^Chapter\s+\d+:\s+.+$", outline_text, re.MULTILINE)
    print(f"CHAPTER_TITLES: {chapters_titles}")
    #chapters_titles = [line.strip() for line in outline_text.split("\n") if line.strip()]

    #Get existing chapters
    existing_chapters = get_chapters(book["id"])
    existing_chapters_by_number = {ch["chapter_number"]: ch for ch in existing_chapters}

    #Track summaries of approved chapters
    previous_summaries = []

    for chapter_number, chapters_title in enumerate(chapters_titles, start=1):
        chapter = existing_chapters_by_number.get(chapter_number)

        #Case 1: Chapter does not exist then generate it
        if chapter is None:
            generate_chapter(book, chapter_number, chapters_title,previous_summaries)
            update_book(book["id"], {"book_output_status": "paused"})
            return
        
        #Case 2: Chapter exists but needs notes
        status = chapter.get("chapter_notes_status")

        if status == "yes":
            #Wait for notes to be added
            if not chapter.get("chapter_notes"):
                update_book(book["id"], {"book_output_status": "paused"})
                send_email(
                    f"⏸ Waiting for Chapter {chapter_number} Notes",
                    f"Please add notes for Chapter {chapter_number}.",
                    book_id=book["id"]
                )
                return
            
            # Notes exist → regenerate chapter
            regenerate_chapter_with_notes(book, chapter, previous_summaries)
            update_book(book["id"], {"book_output_status": "paused"})
            return
        
        # CASE 3: Chapter approved → continue to next
        if status == "no_notes_needed":
            previous_summaries.append(chapter["chapter_summary"])
            continue
        
        # CASE 4: Status is "no" or empty → pause
        update_book(book["id"], {"book_output_status": "paused"})
        send_email(
            f"⏸ Chapter {chapter_number} Review Pending",
            f"Please review Chapter {chapter_number} and set chapter_notes_status.",
            book_id=book["id"]
        )
        return
    
    # All chapters processed successfully
    update_book(book["id"], {"book_output_status": "chapters_completed"})
    send_email(
        "All Chapters Complete",
        f"All chapters for '{book['title']}' are complete. Ready for compilation.",
        book_id=book["id"]
    )