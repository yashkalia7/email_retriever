# config.py
# Configuration settings for Gmail Collector

import os

# ============================================
# FETCH SETTINGS
# ============================================

# How many months of historical emails to fetch on first run
MONTHS_TO_FETCH = 2

# Maximum emails to fetch per run (set to None for unlimited)
MAX_EMAILS_PER_RUN = 500

# ============================================
# STORAGE SETTINGS
# ============================================

# Base directory for all data
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Directory to store email text files
EMAILS_DIR = os.path.join(BASE_DIR, 'gmail_data', 'emails')

# Directory to store attachments
ATTACHMENTS_DIR = os.path.join(BASE_DIR, 'gmail_data', 'attachments')

# File to track last sync time
LAST_SYNC_FILE = os.path.join(BASE_DIR, 'gmail_data', 'last_sync.txt')

# File to track all collected email IDs (prevents duplicates)
EMAIL_INDEX_FILE = os.path.join(BASE_DIR, 'gmail_data', 'email_index.txt')

# ============================================
# CONTENT SETTINGS
# ============================================

# Include HTML body in text files (True/False)
INCLUDE_HTML_BODY = False

# Download attachments (True/False)
DOWNLOAD_ATTACHMENTS = True

# ============================================
# API SETTINGS
# ============================================

# Gmail API scopes
SCOPES = ['https://www.googleapis.com/auth/gmail.readonly']

# Credentials file path
CREDENTIALS_FILE = os.path.join(BASE_DIR, 'credentials.json')

# Token file path
TOKEN_FILE = os.path.join(BASE_DIR, 'token.json')
