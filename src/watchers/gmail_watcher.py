"""
Gmail Watcher - Monitors Gmail for new important/unread messages
Creates action files in Needs_Action folder for Claude to process
"""

import os
import logging
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Optional

from .base_watcher import BaseWatcher

# Google API imports (install: pip install google-api-python-client google-auth-httplib2 google-auth-oauthlib)
try:
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow
    from googleapiclient.discovery import build
    from googleapiclient.errors import HttpError
    GOOGLE_LIBS_AVAILABLE = True
except ImportError:
    GOOGLE_LIBS_AVAILABLE = False


class GmailWatcher(BaseWatcher):
    """Watches Gmail for new important messages"""
    
    # Scopes required for Gmail API
    SCOPES = ['https://www.googleapis.com/auth/gmail.readonly']
    
    def __init__(self, vault_path: str, 
                 credentials_path: Optional[str] = None,
                 token_path: Optional[str] = None,
                 check_interval: int = 120):
        """
        Initialize Gmail Watcher
        
        Args:
            vault_path: Path to Obsidian vault
            credentials_path: Path to Google OAuth credentials JSON
            token_path: Path to store OAuth token
            check_interval: Check interval in seconds
        """
        super().__init__(vault_path, check_interval)
        
        if not GOOGLE_LIBS_AVAILABLE:
            self.logger.error('Google API libraries not installed. Run: pip install google-api-python-client google-auth-httplib2 google-auth-oauthlib')
            self.service = None
            return
        
        # Default paths
        self.credentials_path = credentials_path or os.path.expanduser('~/.credentials/gmail/credentials.json')
        self.token_path = token_path or os.path.expanduser('~/.credentials/gmail/token.json')
        
        # Initialize service
        self.service = self._authenticate()
        
        # Priority keywords for flagging important emails
        self.priority_keywords = ['urgent', 'asap', 'invoice', 'payment', 'important', 'deadline']
    
    def _authenticate(self) -> Optional:
        """Authenticate with Gmail API"""
        try:
            creds = None
            
            # Load existing token
            if os.path.exists(self.token_path):
                creds = Credentials.from_authorized_user_file(self.token_path, self.SCOPES)
            
            # Refresh or get new credentials
            if not creds or not creds.valid:
                if creds and creds.expired and creds.refresh_token:
                    creds.refresh(Request())
                else:
                    if not os.path.exists(self.credentials_path):
                        self.logger.error(f'Credentials file not found: {self.credentials_path}')
                        self.logger.info('Please download OAuth credentials from Google Cloud Console')
                        return None
                    
                    flow = InstalledAppFlow.from_client_secrets_file(
                        self.credentials_path, self.SCOPES)
                    creds = flow.run_local_server(port=0)
                
                # Save token for future use
                os.makedirs(os.path.dirname(self.token_path), exist_ok=True)
                with open(self.token_path, 'w') as token:
                    token.write(creds.to_json())
            
            # Build and return service
            service = build('gmail', 'v1', credentials=creds)
            self.logger.info('Successfully authenticated with Gmail API')
            return service
            
        except Exception as e:
            self.logger.error(f'Authentication failed: {e}')
            return None
    
    def check_for_updates(self) -> List[Dict]:
        """Check for new unread important emails"""
        if not self.service:
            return []
        
        try:
            # Search for unread messages
            results = self.service.users().messages().list(
                userId='me',
                q='is:unread',
                maxResults=10
            ).execute()
            
            messages = results.get('messages', [])
            new_messages = []
            
            for msg in messages:
                if msg['id'] not in self.processed_ids:
                    new_messages.append(msg)
                    self.processed_ids.add(msg['id'])
            
            return new_messages
            
        except HttpError as error:
            self.logger.error(f'Gmail API error: {error}')
            return []
        except Exception as e:
            self.logger.error(f'Error checking Gmail: {e}')
            return []
    
    def create_action_file(self, message: Dict) -> Optional[Path]:
        """Create action file for Gmail message"""
        try:
            # Get full message details
            msg = self.service.users().messages().get(
                userId='me',
                id=message['id'],
                format='full'
            ).execute()
            
            # Extract headers
            headers = msg.get('payload', {}).get('headers', [])
            header_dict = {h['name']: h['value'] for h in headers}
            
            from_addr = header_dict.get('From', 'Unknown')
            subject = header_dict.get('Subject', 'No Subject')
            date = header_dict.get('Date', '')
            to_addr = header_dict.get('To', '')
            
            # Get body
            body = self._extract_body(msg)
            
            # Determine priority
            priority = 'high' if any(kw in (subject + body).lower() 
                                    for kw in self.priority_keywords) else 'normal'
            
            # Create action file content
            content = f'''---
type: email
from: {from_addr}
to: {to_addr}
subject: {subject}
received: {datetime.now().isoformat()}
message_date: {date}
priority: {priority}
status: pending
message_id: {message['id']}
---

# Email: {subject}

## Sender
{from_addr}

## Recipient
{to_addr}

## Received
{date}

## Email Content

{body}

---

## Suggested Actions

- [ ] Reply to sender
- [ ] Forward to relevant party
- [ ] Archive after processing
- [ ] Add to calendar if event

## Notes

*Add your notes here*

---
*Created by Gmail Watcher*
'''
            
            # Generate filename
            safe_subject = ''.join(c if c.isalnum() or c in '-_' else '_' 
                                  for c in subject)[:50]
            filename = f'EMAIL_{safe_subject}_{message["id"]}.md'
            filepath = self.needs_action / filename
            
            # Write file
            filepath.write_text(content, encoding='utf-8')
            
            self.logger.info(f'Created action file for email from {from_addr}')
            return filepath
            
        except Exception as e:
            self.logger.error(f'Error creating action file: {e}')
            return None
    
    def _extract_body(self, msg: Dict) -> str:
        """Extract email body from message payload"""
        try:
            payload = msg.get('payload', {})
            parts = payload.get('parts', [])
            
            if parts:
                # Multipart message
                for part in parts:
                    if part['mimeType'] == 'text/plain':
                        body_data = part.get('body', {}).get('data', '')
                        if body_data:
                            import base64
                            return base64.urlsafe_b64decode(body_data).decode('utf-8')
            else:
                # Simple message
                body_data = payload.get('body', {}).get('data', '')
                if body_data:
                    import base64
                    return base64.urlsafe_b64decode(body_data).decode('utf-8')
            
            return msg.get('snippet', '[No body content]')
            
        except Exception as e:
            self.logger.error(f'Error extracting body: {e}')
            return '[Could not extract body]'


def main():
    """Run Gmail Watcher standalone"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Gmail Watcher for AI Employee')
    parser.add_argument('--vault', required=True, help='Path to Obsidian vault')
    parser.add_argument('--credentials', help='Path to Google OAuth credentials')
    parser.add_argument('--interval', type=int, default=120, help='Check interval in seconds')
    
    args = parser.parse_args()
    
    # Setup logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    watcher = GmailWatcher(
        vault_path=args.vault,
        credentials_path=args.credentials,
        check_interval=args.interval
    )
    
    if watcher.service:
        watcher.run()
    else:
        print('Gmail Watcher could not start. Check credentials.')


if __name__ == '__main__':
    main()
