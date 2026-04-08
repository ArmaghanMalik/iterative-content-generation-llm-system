import time
from app.db.supabase_client import get_books
from app.workflows.outline_stage import process_outline
from app.workflows.chapter_stage import process_chapters
from app.workflows.compile_stage import compile_book




def run_workflow():
    """
    Main workflow that processes all books through their stages.
    """
    print("\n" + "="*50)
    print("Book Generation Workflow Started")
    print("="*50 + "\n")
    
    try:
        books = get_books()
        print(f"Found {len(books)} books\n")
        
        for book in books:
            title = book["title"]
            status = book.get("book_output_status", "paused")
            
            print(f"Processing: {title}")
            print(f"   Status: {status}")
            
            # Skip completed books
            if status == "completed":
                print("   Already completed\n")
                continue
            
            # Stage 1: Outline
            outline_status = book.get("status_outline_notes", "no")
            if not book.get("outline") or outline_status != "no_notes_needed":
                print("   Stage: Outline\n")
                process_outline(book)
                continue
            
            # Stage 2: Chapters
            if status in ["paused", "outline_completed"]:
                print("   Stage: Chapters\n")
                process_chapters(book)
                continue
            
            # Stage 3: Compilation
            if status == "chapters_completed":
                print("   Stage: Compilation\n")
                compile_book(book)
                continue
        
        print("="*50)
        print("Workflow completed")
        print("="*50 + "\n")
        
    except Exception as e:
        print(f"\nError: {str(e)}\n")
        raise

def import_from_excel(filepath):
    """Import books from Excel file"""
    from app.input.input_manager import import_excel

    try:
        count = import_excel(filepath)
        print(f"Successfully imported {count} books from Excel")
        print("Run 'python -m app.main' to start processing\n")
    except Exception as e:
        print(f"Import failed: {str(e)}\n")
        raise

def create_excel_template(output_path="sample_books.xlsx"):
    """Create sample Excel template"""
    from app.input.input_manager import create_template

    try:
        create_template(output_path)
        print("Template created successfully")
        print(f"Edit the file and import with: python -m app.main --import-excel {output_path}\n")
    except Exception as e:
        print(f"Template creation failed: {str(e)}\n")
        raise    


if __name__ == "__main__":
    import sys
    
    args = sys.argv[1:]
    
    if not args:
        # No arguments - run workflow once
        run_workflow()
    elif args[0] == "--import-excel":
        if len(args) < 2:
            print("Error: Missing Excel file path")
            print("Usage: python -m app.main --import-excel <file.xlsx>\n")
        else:
            import_from_excel(args[1])
    elif args[0] == "--create-template":
        output_path = args[1] if len(args) > 1 else "sample_books.xlsx"
        create_excel_template(output_path)   
    else:
        print(f"Unknown option: {args[0]}")
