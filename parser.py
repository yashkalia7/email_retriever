# parser.py
# Email Parser - Parse Gmail messages and format for text files

import base64
from datetime import datetime
from email.utils import parsedate_to_datetime

from config import INCLUDE_HTML_BODY


def parse_headers(headers):
    """Extract common headers into a dictionary."""
    header_dict = {}
    
    for header in headers:
        name = header['name'].lower()
        value = header['value']
        
        if name == 'from':
            header_dict['from'] = value
        elif name == 'to':
            header_dict['to'] = value
        elif name == 'cc':
            header_dict['cc'] = value
        elif name == 'subject':
            header_dict['subject'] = value
        elif name == 'date':
            header_dict['date'] = value
            # Try to parse into standard format
            try:
                parsed_date = parsedate_to_datetime(value)
                header_dict['date_parsed'] = parsed_date.strftime('%Y-%m-%d %H:%M:%S')
            except:
                header_dict['date_parsed'] = value
    
    return header_dict


def decode_body(data):
    """Decode base64url encoded body data."""
    if data:
        # Gmail uses URL-safe base64
        decoded = base64.urlsafe_b64decode(data)
        try:
            return decoded.decode('utf-8')
        except UnicodeDecodeError:
            try:
                return decoded.decode('latin-1')
            except:
                return "[Unable to decode body]"
    return ""


def parse_parts(parts, msg_id):
    """
    Recursively parse message parts to extract body and attachments.
    
    Returns:
        dict with 'text', 'html', and 'attachments' keys
    """
    result = {
        'text': '',
        'html': '',
        'attachments': []
    }
    
    for part in parts:
        mime_type = part.get('mimeType', '')
        body = part.get('body', {})
        filename = part.get('filename', '')
        
        # Nested multipart
        if 'parts' in part:
            nested = parse_parts(part['parts'], msg_id)
            result['text'] += nested['text']
            result['html'] += nested['html']
            result['attachments'].extend(nested['attachments'])
        
        # Plain text body
        elif mime_type == 'text/plain' and not filename:
            data = body.get('data', '')
            result['text'] += decode_body(data)
        
        # HTML body
        elif mime_type == 'text/html' and not filename:
            data = body.get('data', '')
            result['html'] += decode_body(data)
        
        # Attachment (has filename or attachmentId)
        elif filename or body.get('attachmentId'):
            attachment_info = {
                'filename': filename or f'attachment_{len(result["attachments"]) + 1}',
                'mime_type': mime_type,
                'size': body.get('size', 0),
                'attachment_id': body.get('attachmentId'),
                'msg_id': msg_id
            }
            result['attachments'].append(attachment_info)
    
    return result


def parse_message(message):
    """
    Parse a full Gmail message object.
    
    Args:
        message: Full message object from Gmail API
    
    Returns:
        Parsed email dictionary
    """
    msg_id = message['id']
    thread_id = message['threadId']
    payload = message.get('payload', {})
    
    # Parse headers
    headers = parse_headers(payload.get('headers', []))
    
    # Initialize result
    parsed = {
        'id': msg_id,
        'thread_id': thread_id,
        'from': headers.get('from', ''),
        'to': headers.get('to', ''),
        'cc': headers.get('cc', ''),
        'subject': headers.get('subject', '(No Subject)'),
        'date': headers.get('date', ''),
        'date_parsed': headers.get('date_parsed', ''),
        'snippet': message.get('snippet', ''),
        'body_text': '',
        'body_html': '',
        'attachments': [],
        'labels': message.get('labelIds', [])
    }
    
    # Parse body based on structure
    mime_type = payload.get('mimeType', '')
    
    if 'parts' in payload:
        # Multipart message
        content = parse_parts(payload['parts'], msg_id)
        parsed['body_text'] = content['text']
        parsed['body_html'] = content['html']
        parsed['attachments'] = content['attachments']
    
    elif mime_type == 'text/plain':
        # Simple text message
        data = payload.get('body', {}).get('data', '')
        parsed['body_text'] = decode_body(data)
    
    elif mime_type == 'text/html':
        # Simple HTML message
        data = payload.get('body', {}).get('data', '')
        parsed['body_html'] = decode_body(data)
    
    return parsed


def format_email_as_text(parsed_email, attachment_paths=None):
    """
    Format a parsed email as a readable text string.
    
    Args:
        parsed_email: Dictionary from parse_message()
        attachment_paths: Dict mapping attachment filenames to local paths
    
    Returns:
        Formatted text string
    """
    attachment_paths = attachment_paths or {}
    
    lines = []
    
    # Header
    lines.append("=" * 60)
    lines.append(f"EMAIL ID: {parsed_email['id']}")
    lines.append("=" * 60)
    lines.append("")
    
    # Metadata
    lines.append(f"FROM:    {parsed_email['from']}")
    lines.append(f"TO:      {parsed_email['to']}")
    
    if parsed_email['cc']:
        lines.append(f"CC:      {parsed_email['cc']}")
    
    lines.append(f"DATE:    {parsed_email['date_parsed'] or parsed_email['date']}")
    lines.append(f"SUBJECT: {parsed_email['subject']}")
    lines.append(f"LABELS:  {', '.join(parsed_email['labels'])}")
    lines.append("")
    
    # Body
    lines.append("-" * 60)
    lines.append("BODY:")
    lines.append("-" * 60)
    lines.append("")
    
    # Prefer plain text, fall back to HTML
    body = parsed_email['body_text'].strip()
    if not body and parsed_email['body_html']:
        if INCLUDE_HTML_BODY:
            body = parsed_email['body_html'].strip()
        else:
            body = "[HTML content - plain text not available]"
    
    if body:
        lines.append(body)
    else:
        lines.append("[No body content]")
    
    lines.append("")
    
    # Attachments
    if parsed_email['attachments']:
        lines.append("-" * 60)
        lines.append("ATTACHMENTS:")
        lines.append("-" * 60)
        
        for att in parsed_email['attachments']:
            filename = att['filename']
            size_kb = att['size'] / 1024 if att['size'] else 0
            local_path = attachment_paths.get(filename, 'Not downloaded')
            
            lines.append(f"  - {filename}")
            lines.append(f"    Type: {att['mime_type']}")
            lines.append(f"    Size: {size_kb:.1f} KB")
            lines.append(f"    Path: {local_path}")
            lines.append("")
    
    # Footer
    lines.append("=" * 60)
    lines.append(f"COLLECTED AT: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    lines.append("=" * 60)
    
    return "\n".join(lines)


if __name__ == "__main__":
    # Test with a real message
    from auth import get_gmail_service
    from fetcher import list_messages, get_message
    
    service = get_gmail_service()
    messages = list_messages(service, max_results=1)
    
    if messages:
        msg = get_message(service, messages[0]['id'])
        parsed = parse_message(msg)
        
        # Format as text
        text_output = format_email_as_text(parsed)
        print(text_output)
