# fetcher.py
# Gmail API Fetcher - List and fetch emails with date filtering

from datetime import datetime, timedelta
from config import MONTHS_TO_FETCH, MAX_EMAILS_PER_RUN


def get_date_query(months_back=None, after_date=None):
    """
    Generate Gmail date query string.
    
    Args:
        months_back: Number of months to go back from today
        after_date: Specific date string (YYYY/MM/DD) to fetch after
    
    Returns:
        Gmail query string like "after:2024/11/15"
    """
    if after_date:
        return f"after:{after_date}"
    
    if months_back:
        date = datetime.now() - timedelta(days=months_back * 30)
        return f"after:{date.strftime('%Y/%m/%d')}"
    
    return ""


def list_messages(service, user_id='me', query='', max_results=None):
    """
    List message IDs from Gmail with pagination.
    
    Args:
        service: Gmail API service object
        user_id: User's email or 'me' for authenticated user
        query: Gmail search query (e.g., 'after:2024/01/01')
        max_results: Maximum number of messages to fetch (None for all)
    
    Returns:
        List of message dictionaries with 'id' and 'threadId'
    """
    if max_results is None:
        max_results = MAX_EMAILS_PER_RUN or 10000  # High default
    
    messages = []
    
    try:
        print(f"[FETCH] Listing messages with query: '{query}'")
        
        # Initial request
        request = service.users().messages().list(
            userId=user_id,
            q=query,
            maxResults=min(max_results, 500)  # API limit is 500 per page
        )
        
        while request is not None and len(messages) < max_results:
            response = request.execute()
            
            if 'messages' in response:
                messages.extend(response['messages'])
                print(f"[FETCH] Retrieved {len(messages)} message IDs so far...")
            
            # Check if we have enough
            if len(messages) >= max_results:
                break
            
            # Get next page if available
            request = service.users().messages().list_next(request, response)
        
        # Trim to max_results
        messages = messages[:max_results]
        print(f"[FETCH] Total messages found: {len(messages)}")
        return messages
    
    except Exception as e:
        print(f"[ERROR] Error listing messages: {e}")
        return []


def get_message(service, msg_id, user_id='me'):
    """
    Get full message content by ID.
    
    Args:
        service: Gmail API service object
        msg_id: Message ID
        user_id: User's email or 'me'
    
    Returns:
        Full message object or None if error
    """
    try:
        message = service.users().messages().get(
            userId=user_id,
            id=msg_id,
            format='full'  # Get full message with payload
        ).execute()
        return message
    
    except Exception as e:
        print(f"[ERROR] Error getting message {msg_id}: {e}")
        return None


def get_attachment(service, msg_id, attachment_id, user_id='me'):
    """
    Download an attachment by ID.
    
    Args:
        service: Gmail API service object
        msg_id: Message ID
        attachment_id: Attachment ID
        user_id: User's email or 'me'
    
    Returns:
        Attachment data (base64 encoded) or None if error
    """
    try:
        attachment = service.users().messages().attachments().get(
            userId=user_id,
            messageId=msg_id,
            id=attachment_id
        ).execute()
        return attachment.get('data')
    
    except Exception as e:
        print(f"[ERROR] Error getting attachment {attachment_id}: {e}")
        return None


def fetch_emails_since(service, since_date=None, months_back=None, max_results=None):
    """
    Fetch emails since a specific date or months back.
    
    Args:
        service: Gmail API service object
        since_date: Fetch emails after this date (YYYY/MM/DD format)
        months_back: Alternatively, fetch emails from X months ago
        max_results: Maximum emails to fetch
    
    Returns:
        List of message info dicts
    """
    if since_date:
        query = get_date_query(after_date=since_date)
    elif months_back:
        query = get_date_query(months_back=months_back)
    else:
        query = get_date_query(months_back=MONTHS_TO_FETCH)
    
    return list_messages(service, query=query, max_results=max_results)


if __name__ == "__main__":
    # Test fetching
    from auth import get_gmail_service
    
    service = get_gmail_service()
    
    # Test: List emails from last 1 month
    print("\n--- Testing: Fetch last 1 month ---")
    messages = fetch_emails_since(service, months_back=1, max_results=5)
    
    if messages:
        print(f"\nFound {len(messages)} messages")
        
        # Get first message details
        msg = get_message(service, messages[0]['id'])
        if msg:
            print(f"First message snippet: {msg.get('snippet', '')[:100]}...")
