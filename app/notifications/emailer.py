import smtplib
from email.message import EmailMessage
from app.config import SMTP_HOST,SMTP_PORT,SMTP_USER,SMTP_PASS,EDITOR_EMAIL
from app.db.supabase_client import supabase

def log_notification(book_id, message, status):
    """log notification to database"""
    try:
        supabase.table("notifications_log").insert({
            "book_id": book_id,
            "message": message,
            "status": status
        })
    except Exception as e:
        print(f"Warning: Failed to log notification: {e}")

def send_email(subject, body, book_id=None):
    """Send Email"""
    try:
        msg = EmailMessage()
        msg["From"] = SMTP_USER
        msg["To"] = EDITOR_EMAIL
        msg["Subject"] = subject
        msg.set_content(body)

        with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as server:
            server.starttls()
            server.login(SMTP_USER, SMTP_PASS)
            server.send_message(msg)

        if book_id:
            log_notification(book_id, subject, "sent")
        
        print(f"Email sent: {subject}")
        return True
    except smtplib.SMTPAuthenticationError:
        error_msg = f"SMTP authentication failed for {SMTP_USER}"
        print(f"{error_msg}")
        if book_id:
            log_notification(book_id, f"FAILED: {subject} - {error_msg}", "failed")
        return False
        
    except smtplib.SMTPException as e:
        error_msg = f"SMTP error: {str(e)}"
        print(f"{error_msg}")
        if book_id:
            log_notification(book_id, f"FAILED: {subject} - {error_msg}", "failed")
        return False
        
    except Exception as e:
        error_msg = f"Unexpected error: {str(e)}"
        print(f"{error_msg}")
        if book_id:
            log_notification(book_id, f"FAILED: {subject} - {error_msg}", "failed")
        return False
