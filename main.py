# main.py
# Gmail Collector - Main Pipeline with Polling Support

import argparse
from datetime import datetime

from config import (
    MONTHS_TO_FETCH,
    MAX_EMAILS_PER_RUN,
    DOWNLOAD_ATTACHMENTS
)
from auth import get_gmail_service
from fetcher import (
    fetch_emails_since,
    get_message,
    get_attachment,
    get_date_query
)
from parser import parse_message, format_email_as_text
from storage import TextFileStorage


def collect_emails(service, storage, months_back=None, since_date=None, max_emails=None):
    """
    Collect emails and save as text files.
    
    Args:
        service: Gmail API service
        storage: TextFileStorage instance
        months_back: Fetch emails from X months ago
        since_date: Fetch emails after this date (YYYY/MM/DD)
        max_emails: Maximum emails to fetch
    
    Returns:
        Number of new emails collected
    """
    max_emails = max_emails or MAX_EMAILS_PER_RUN
    
    # Determine what to fetch
    if since_date:
        print(f"\n[COLLECT] Fetching emails since: {since_date}")
        messages = fetch_emails_since(service, since_date=since_date, max_results=max_emails)
    elif months_back:
        print(f"\n[COLLECT] Fetching emails from last {months_back} month(s)")
        messages = fetch_emails_since(service, months_back=months_back, max_results=max_emails)
    else:
        print(f"\n[COLLECT] Fetching emails from last {MONTHS_TO_FETCH} month(s) (default)")
        messages = fetch_emails_since(service, months_back=MONTHS_TO_FETCH, max_results=max_emails)
    
    if not messages:
        print("[COLLECT] No messages found!")
        return 0
    
    print(f"[COLLECT] Found {len(messages)} messages to process")
    
    # Process each message
    new_count = 0
    skipped_count = 0
    
    for i, msg_info in enumerate(messages, 1):
        msg_id = msg_info['id']
        
        # Skip if already collected
        if storage.is_collected(msg_id):
            skipped_count += 1
            continue
        
        print(f"\n[{i}/{len(messages)}] Processing: {msg_id[:12]}...")
        
        # Fetch full message
        full_message = get_message(service, msg_id)
        if not full_message:
            print(f"  [SKIP] Could not fetch message")
            continue
        
        # Parse message
        parsed = parse_message(full_message)
        print(f"  Subject: {parsed['subject'][:50]}...")
        
        # Track attachment paths
        attachment_paths = {}
        
        # Download attachments if enabled
        if DOWNLOAD_ATTACHMENTS and parsed['attachments']:
            print(f"  [ATTACHMENTS] Downloading {len(parsed['attachments'])} file(s)...")
            
            for att in parsed['attachments']:
                if att.get('attachment_id'):
                    # Fetch attachment data
                    att_data = get_attachment(service, msg_id, att['attachment_id'])
                    
                    if att_data:
                        # Save to disk
                        filepath = storage.save_attachment(
                            msg_id,
                            att['filename'],
                            att_data
                        )
                        if filepath:
                            attachment_paths[att['filename']] = filepath
        
        # Format as text
        text_content = format_email_as_text(parsed, attachment_paths)
        
        # Save email
        saved_path = storage.save_email(
            msg_id,
            text_content,
            parsed.get('date_parsed')
        )
        
        if saved_path:
            new_count += 1
    
    print(f"\n[COLLECT] Completed!")
    print(f"  New emails saved: {new_count}")
    print(f"  Skipped (already collected): {skipped_count}")
    
    return new_count


def run_polling():
    """
    Run the polling-based collection.
    
    - First run: Fetch historical emails (last X months)
    - Subsequent runs: Fetch only new emails since last sync
    """
    print("=" * 60)
    print("GMAIL COLLECTOR - Polling Mode")
    print("=" * 60)
    
    # Initialize
    print("\n[1/4] Authenticating...")
    service = get_gmail_service()
    
    print("\n[2/4] Initializing storage...")
    storage = TextFileStorage()
    
    # Check last sync time
    last_sync = storage.get_last_sync_time()
    
    if last_sync:
        # Subsequent run - fetch only new emails
        print(f"\n[3/4] Last sync: {last_sync}")
        print("       Fetching new emails since last sync...")
        new_count = collect_emails(service, storage, since_date=last_sync)
    else:
        # First run - fetch historical
        print(f"\n[3/4] First run detected!")
        print(f"       Fetching emails from last {MONTHS_TO_FETCH} month(s)...")
        new_count = collect_emails(service, storage, months_back=MONTHS_TO_FETCH)
    
    # Update sync time
    print("\n[4/4] Updating sync timestamp...")
    storage.update_last_sync_time()
    
    # Summary
    stats = storage.get_stats()
    print("\n" + "=" * 60)
    print("COLLECTION SUMMARY")
    print("=" * 60)
    print(f"  New emails this run:  {new_count}")
    print(f"  Total emails stored:  {stats['total_emails']}")
    print(f"  Total attachments:    {stats['attachments']}")
    print(f"  Last sync:            {stats['last_sync']}")
    print("=" * 60)
    
    return new_count


def run_historical(months):
    """
    Run historical collection for a specific number of months.
    Ignores last sync time.
    """
    print("=" * 60)
    print(f"GMAIL COLLECTOR - Historical Mode ({months} months)")
    print("=" * 60)
    
    # Initialize
    print("\n[1/3] Authenticating...")
    service = get_gmail_service()
    
    print("\n[2/3] Initializing storage...")
    storage = TextFileStorage()
    
    # Fetch historical
    print(f"\n[3/3] Fetching emails from last {months} month(s)...")
    new_count = collect_emails(service, storage, months_back=months)
    
    # Update sync time
    storage.update_last_sync_time()
    
    # Summary
    stats = storage.get_stats()
    print("\n" + "=" * 60)
    print("COLLECTION SUMMARY")
    print("=" * 60)
    print(f"  New emails this run:  {new_count}")
    print(f"  Total emails stored:  {stats['total_emails']}")
    print(f"  Total attachments:    {stats['attachments']}")
    print("=" * 60)
    
    return new_count


def main():
    parser = argparse.ArgumentParser(
        description='Gmail Collector - Collect emails to text files',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python main.py                    # Normal polling (first run: historical, then incremental)
  python main.py --months 1         # Fetch last 1 month only
  python main.py --months 3         # Fetch last 3 months only
  python main.py --max 100          # Limit to 100 emails
  python main.py --stats            # Show storage statistics
        """
    )
    
    parser.add_argument(
        '--months', '-m',
        type=int,
        help='Fetch emails from last N months (ignores last sync)'
    )
    
    parser.add_argument(
        '--max', '-n',
        type=int,
        help='Maximum number of emails to fetch'
    )
    
    parser.add_argument(
        '--stats', '-s',
        action='store_true',
        help='Show storage statistics and exit'
    )
    
    parser.add_argument(
        '--reset-sync',
        action='store_true',
        help='Reset last sync time (next run will fetch historical)'
    )
    
    args = parser.parse_args()
    
    # Update max if provided
    if args.max:
        global MAX_EMAILS_PER_RUN
        MAX_EMAILS_PER_RUN = args.max
    
    # Stats only
    if args.stats:
        storage = TextFileStorage()
        stats = storage.get_stats()
        print("\n--- Gmail Collector Statistics ---")
        print(f"Total emails tracked:  {stats['total_emails']}")
        print(f"Email files:           {stats['email_files']}")
        print(f"Attachments:           {stats['attachments']}")
        print(f"Last sync:             {stats['last_sync'] or 'Never'}")
        return
    
    # Reset sync
    if args.reset_sync:
        import os
        from config import LAST_SYNC_FILE
        if os.path.exists(LAST_SYNC_FILE):
            os.remove(LAST_SYNC_FILE)
            print("Last sync time reset. Next run will fetch historical emails.")
        else:
            print("No sync file found.")
        return
    
    # Historical mode (specific months)
    if args.months:
        run_historical(args.months)
    else:
        # Normal polling mode
        run_polling()


if __name__ == "__main__":
    main()
