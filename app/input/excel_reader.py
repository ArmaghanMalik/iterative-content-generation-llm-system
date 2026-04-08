import pandas as pd
from app.db.supabase_client import supabase
import sys
import os

# Add parent directory to path for imports
# sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))


def read_books_from_excel(filepath: str):
    """
    Read book requests from Excel file and insert into Supabase.
    
    Expected columns:
    - title (required)
    - notes_on_outline_before (required)
    
    Args:
        filepath: Path to Excel file (.xlsx or .xls)
    
    Returns:
        int: Number of books successfully inserted
    """
    try:
        # Read Excel file
        df = pd.read_excel(filepath)
        
        print(f" Reading Excel file: {filepath}")
        print(f" Found {len(df)} rows\n")
        
        # Validate required columns
        required_cols = ["title", "notes_on_outline_before"]
        missing_cols = [col for col in required_cols if col not in df.columns]
        
        if missing_cols:
            raise ValueError(f"Missing required columns: {', '.join(missing_cols)}")
        
        books_inserted = 0
        books_skipped = 0
        
        for idx, row in df.iterrows():
            # Skip empty rows
            if pd.isna(row["title"]) or not str(row["title"]).strip():
                print(f"  Row {idx + 1}: Skipping (empty title)")
                books_skipped += 1
                continue
            
            if pd.isna(row["notes_on_outline_before"]) or not str(row["notes_on_outline_before"]).strip():
                print(f"  Row {idx + 1}: Skipping '{row['title']}' (missing notes_on_outline_before)")
                books_skipped += 1
                continue
            
            try:
                # Prepare book data
                book_data = {
                    "title": str(row["title"]).strip(),
                    "notes_on_outline_before": str(row["notes_on_outline_before"]).strip(),
                    "status_outline_notes": "no",
                    "final_review_notes_status": "no",
                    "book_output_status": "paused"
                }
                
                # Insert into Supabase
                result = supabase.table("books").insert(book_data).execute()
                books_inserted += 1
                print(f" Row {idx + 1}: Inserted '{row['title']}'")
                
            except Exception as e:
                print(f" Row {idx + 1}: Error inserting '{row['title']}': {str(e)}")
                continue
        
        print(f"\n{'='*50}")
        print(f" Import Summary:")
        print(f" Total rows: {len(df)}")
        print(f" Inserted: {books_inserted}")
        print(f" Skipped: {books_skipped}")
        print(f" Failed: {len(df) - books_inserted - books_skipped}")
        print(f"{'='*50}\n")
        
        return books_inserted
        
    except FileNotFoundError:
        print(f"Error: File not found: {filepath}")
        raise
    except Exception as e:
        print(f"Error reading Excel file: {str(e)}")
        raise


def create_sample_excel(output_path: str = "sample_books.xlsx"):
    """
    Create a sample Excel file with the correct format.
    
    Args:
        output_path: Where to save the sample file
    """
    sample_data = {
        "title": [
            "Introduction to Python",
            "Machine Learning Basics",
            "Web Development Guide"
        ],
        "notes_on_outline_before": [
            "Create a beginner-friendly outline with 5 chapters covering basics, data types, functions, and OOP",
            "Focus on supervised learning, unsupervised learning, and neural networks with practical examples",
            "Cover HTML, CSS, JavaScript, and modern frameworks. Include hands-on projects"
        ]
    }
    
    df = pd.DataFrame(sample_data)
    df.to_excel(output_path, index=False)
    print(f" Sample Excel file created: {output_path}")
    print(f" Columns: title, notes_on_outline_before")
    print(f" Sample rows: {len(df)}\n")