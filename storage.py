# storage.py
# Text File Storage Manager - Save emails as plain text files

import os
import base64
from datetime import datetime

from config import (
    EMAILS_DIR,
    ATTACHMENTS_DIR,
    LAST_SYNC_FILE,
    EMAIL_INDEX_FILE
)


class TextFileStorage:
    """Manages storage of emails as plain text files."""
    
    def __init__(self):
        """Initialize storage directories and load existing index."""
        # Create directories
        os.makedirs(EMAILS_DIR, exist_ok=True)
        os.makedirs(ATTACHMENTS_DIR, exist_ok=True)
        
        # Ensure parent directory for sync file exists
        os.makedirs(os.path.dirname(LAST_SYNC_FILE), exist_ok=True)
        
        # Load existing email IDs
        self.collected_ids = self._load_index()
        print(f"[STORAGE] Initialized. Found {len(self.collected_ids)} existing emails.")
    
    def _load_index(self):
        """Load set of already collected email IDs from index file."""
        if os.path.exists(EMAIL_INDEX_FILE):
            with open(EMAIL_INDEX_FILE, 'r') as f:
                return set(line.strip() for line in f if line.strip())
        return set()
    
    def _save_to_index(self, email_id):
        """Append email ID to index file."""
        with open(EMAIL_INDEX_FILE, 'a') as f:
            f.write(f"{email_id}\n")
        self.collected_ids.add(email_id)
    
    def is_collected(self, email_id):
        """Check if email has already been collected."""
        return email_id in self.collected_ids
    
    def get_last_sync_time(self):
        """
        Get the last sync timestamp.
        
        Returns:
            Date string in YYYY/MM/DD format, or None if never synced
        """
        if os.path.exists(LAST_SYNC_FILE):
            with open(LAST_SYNC_FILE, 'r') as f:
                content = f.read().strip()
                if content:
                    return content
        return None
    
    def update_last_sync_time(self):
        """Update last sync time to now."""
        now = datetime.now().strftime('%Y/%m/%d')
        with open(LAST_SYNC_FILE, 'w') as f:
            f.write(now)
        print(f"[STORAGE] Updated last sync time to: {now}")
    
    def _get_email_filepath(self, email_id, date_str=None):
        """
        Generate filepath for an email.
        
        Organizes by month: gmail_data/emails/2025-01/email_abc123.txt
        """
        # Try to extract month from date
        if date_str:
            try:
                # Try parsing common formats
                for fmt in ['%Y-%m-%d %H:%M:%S', '%Y-%m-%d', '%a, %d %b %Y']:
                    try:
                        dt = datetime.strptime(date_str[:20], fmt)
                        month_folder = dt.strftime('%Y-%m')
                        break
                    except:
                        continue
                else:
                    month_folder = datetime.now().strftime('%Y-%m')
            except:
                month_folder = datetime.now().strftime('%Y-%m')
        else:
            month_folder = datetime.now().strftime('%Y-%m')
        
        # Create month directory
        month_dir = os.path.join(EMAILS_DIR, month_folder)
        os.makedirs(month_dir, exist_ok=True)
        
        # Use short ID for filename
        short_id = email_id[:12]
        filename = f"email_{short_id}.txt"
        
        return os.path.join(month_dir, filename)
    
    def save_email(self, email_id, text_content, date_str=None):
        """
        Save email content as a text file.
        
        Args:
            email_id: Gmail message ID
            text_content: Formatted text content
            date_str: Date string for folder organization
        
        Returns:
            Path to saved file, or None if error
        """
        if self.is_collected(email_id):
            print(f"[STORAGE] Skipping duplicate: {email_id[:8]}...")
            return None
        
        filepath = self._get_email_filepath(email_id, date_str)
        
        try:
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(text_content)
            
            # Add to index
            self._save_to_index(email_id)
            
            print(f"[STORAGE] Saved: {filepath}")
            return filepath
        
        except Exception as e:
            print(f"[ERROR] Failed to save email {email_id}: {e}")
            return None
    
    def save_attachment(self, email_id, filename, data):
        """
        Save attachment to disk.
        
        Args:
            email_id: Gmail message ID (for unique naming)
            filename: Original filename
            data: Base64 encoded data from Gmail API
        
        Returns:
            Path to saved file, or None if error
        """
        # Create safe filename
        safe_filename = "".join(c for c in filename if c.isalnum() or c in '._- ')
        safe_filename = safe_filename.strip()
        if not safe_filename:
            safe_filename = "attachment"
        
        # Add email ID prefix to ensure uniqueness
        final_filename = f"{email_id[:8]}_{safe_filename}"
        filepath = os.path.join(ATTACHMENTS_DIR, final_filename)
        
        # Handle duplicate filenames
        counter = 1
        base, ext = os.path.splitext(filepath)
        while os.path.exists(filepath):
            filepath = f"{base}_{counter}{ext}"
            counter += 1
        
        try:
            # Decode and save
            file_data = base64.urlsafe_b64decode(data)
            
            with open(filepath, 'wb') as f:
                f.write(file_data)
            
            print(f"[STORAGE] Saved attachment: {filepath}")
            return filepath
        
        except Exception as e:
            print(f"[ERROR] Failed to save attachment {filename}: {e}")
            return None
    
    def get_stats(self):
        """Get statistics about stored emails."""
        # Count emails in all month folders
        email_count = 0
        for root, dirs, files in os.walk(EMAILS_DIR):
            email_count += len([f for f in files if f.endswith('.txt')])
        
        # Count attachments
        attachment_count = 0
        if os.path.exists(ATTACHMENTS_DIR):
            attachment_count = len(os.listdir(ATTACHMENTS_DIR))
        
        return {
            'total_emails': len(self.collected_ids),
            'email_files': email_count,
            'attachments': attachment_count,
            'last_sync': self.get_last_sync_time()
        }


if __name__ == "__main__":
    # Test storage
    storage = TextFileStorage()
    
    # Print stats
    stats = storage.get_stats()
    print(f"\n--- Storage Stats ---")
    print(f"Total emails tracked: {stats['total_emails']}")
    print(f"Email files: {stats['email_files']}")
    print(f"Attachments: {stats['attachments']}")
    print(f"Last sync: {stats['last_sync']}")
    
    # Test saving
    test_content = """
============================================================
EMAIL ID: test123
============================================================

FROM:    test@example.com
TO:      me@gmail.com
DATE:    2025-01-15 10:30:00
SUBJECT: Test Email

------------------------------------------------------------
BODY:
------------------------------------------------------------

This is a test email body.

============================================================
"""
    
    # Save test email
    result = storage.save_email('test123456789', test_content, '2025-01-15')
    if result:
        print(f"Test email saved to: {result}")
