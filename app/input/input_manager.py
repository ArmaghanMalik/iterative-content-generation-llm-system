"""
Input Manager - Unified interface for Excel and Google Sheets input
"""
from app.input.excel_reader import read_books_from_excel, create_sample_excel


def import_excel(filepath: str):
    """Import books from Excel file"""
    print("Starting Excel import...\n")
    count = read_books_from_excel(filepath)
    print(f"Excel import completed: {count} books imported\n")
    return count


# # Convenience functions for direct use
# def importfrom_excel(filepath: str):
#     """Import books from Excel file"""
#     return InputManager.import_from_excel(filepath)


def create_template(output_path: str = "sample_books.xlsx"):
    """Create sample Excel template"""
    create_sample_excel(output_path)