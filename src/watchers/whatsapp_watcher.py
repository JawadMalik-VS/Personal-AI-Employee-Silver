"""
WhatsApp Watcher - Monitors WhatsApp Web for urgent messages
Uses Playwright for browser automation
NOTE: Be aware of WhatsApp's terms of service when using automation
"""

import os
import logging
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Optional

from .base_watcher import BaseWatcher

# Playwright imports
try:
    from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeout
    PLAYWRIGHT_AVAILABLE = True
except ImportError:
    PLAYWRIGHT_AVAILABLE = False


class WhatsAppWatcher(BaseWatcher):
    """Watches WhatsApp Web for messages containing urgent keywords"""
    
    WHATSAPP_WEB_URL = 'https://web.whatsapp.com'
    
    def __init__(self, vault_path: str,
                 session_path: Optional[str] = None,
                 check_interval: int = 60,
                 headless: bool = True):
        """
        Initialize WhatsApp Watcher
        
        Args:
            vault_path: Path to Obsidian vault
            session_path: Path to store browser session data
            check_interval: Check interval in seconds
            headless: Run browser in headless mode
        """
        super().__init__(vault_path, check_interval)
        
        if not PLAYWRIGHT_AVAILABLE:
            self.logger.error('Playwright not installed. Run: pip install playwright && playwright install')
            return
        
        # Default session path
        self.session_path = session_path or os.path.expanduser('~/.whatsapp_session')
        self.headless = headless
        
        # Keywords that indicate urgent/important messages
        self.urgent_keywords = ['urgent', 'asap', 'invoice', 'payment', 'help', 'emergency', 'deadline']
        
        # Business-related keywords
        self.business_keywords = ['price', 'pricing', 'cost', 'budget', 'project', 'client', 'meeting']
    
    def check_for_updates(self) -> List[Dict]:
        """Check WhatsApp Web for new urgent messages"""
        if not PLAYWRIGHT_AVAILABLE:
            return []
        
        messages = []
        
        try:
            with sync_playwright() as p:
                # Launch browser with persistent context
                browser = p.chromium.launch_persistent_context(
                    self.session_path,
                    headless=self.headless,
                    args=[
                        '--disable-blink-features=AutomationControlled',
                        '--no-sandbox'
                    ]
                )
                
                page = browser.pages[0] if browser.pages else browser.new_page()
                
                # Navigate to WhatsApp Web
                page.goto(self.WHATSAPP_WEB_URL, timeout=60000)
                
                try:
                    # Wait for chat list to load
                    page.wait_for_selector('[data-testid="chat-list"]', timeout=30000)
                    
                    # Find unread chats
                    # Note: WhatsApp Web selectors may change, update as needed
                    unread_chats = page.query_selector_all('[aria-label*="unread"]')
                    
                    for chat in unread_chats:
                        try:
                            # Extract chat info
                            chat_name_elem = chat.query_selector('[dir="auto"]')
                            chat_name = chat_name_elem.inner_text() if chat_name_elem else 'Unknown'
                            
                            # Get last message
                            message_elem = chat.query_selector('span[dir="auto"]')
                            message_text = message_elem.inner_text() if message_elem else ''
                            
                            # Check if message contains urgent keywords
                            text_lower = message_text.lower()
                            
                            is_urgent = any(kw in text_lower for kw in self.urgent_keywords)
                            is_business = any(kw in text_lower for kw in self.business_keywords)
                            
                            if is_urgent or is_business:
                                messages.append({
                                    'chat_name': chat_name,
                                    'message': message_text,
                                    'is_urgent': is_urgent,
                                    'is_business': is_business,
                                    'timestamp': datetime.now().isoformat()
                                })
                            
                        except Exception as e:
                            self.logger.debug(f'Error processing chat: {e}')
                            continue
                    
                except PlaywrightTimeout:
                    self.logger.warning('Timeout waiting for WhatsApp to load')
                finally:
                    browser.close()
                    
        except Exception as e:
            self.logger.error(f'Error checking WhatsApp: {e}')
        
        return messages
    
    def create_action_file(self, item: Dict) -> Optional[Path]:
        """Create action file for WhatsApp message"""
        try:
            priority = 'high' if item['is_urgent'] else 'normal'
            
            # Generate filename
            safe_name = ''.join(c if c.isalnum() or c in '-_' else '_' 
                               for c in item['chat_name'])[:30]
            filename = self._generate_filename(f'WHATSAPP_{safe_name}', item['chat_name'])
            filepath = self.needs_action / filename
            
            content = f'''---
type: whatsapp
from: {item['chat_name']}
received: {item['timestamp']}
priority: {priority}
status: pending
urgency: {"urgent" if item['is_urgent'] else "normal"}
---

# WhatsApp Message

## From
{item['chat_name']}

## Received
{item['timestamp']}

## Message Content

{item['message']}

---

## Classification
- **Urgent**: {"Yes" if item['is_urgent'] else "No"}
- **Business-related**: {"Yes" if item['is_business'] else "No"}

## Suggested Actions

- [ ] Reply to sender
- [ ] Flag for follow-up
- [ ] Add to task list
- [ ] Archive after processing

## Response Draft

*Draft your response here*

---
*Created by WhatsApp Watcher*
'''
            
            filepath.write_text(content, encoding='utf-8')
            
            self.logger.info(f'Created action file for WhatsApp from {item["chat_name"]}')
            return filepath
            
        except Exception as e:
            self.logger.error(f'Error creating action file: {e}')
            return None
    
    def run_headless_scan(self) -> List[Dict]:
        """
        Run a single scan without starting the full watcher loop
        Useful for testing or scheduled runs
        """
        self.logger.info('Running headless WhatsApp scan...')
        messages = self.check_for_updates()
        
        for msg in messages:
            filepath = self.create_action_file(msg)
            if filepath:
                self.logger.info(f'Created: {filepath.name}')
        
        return messages


def main():
    """Run WhatsApp Watcher standalone"""
    import argparse
    
    parser = argparse.ArgumentParser(description='WhatsApp Watcher for AI Employee')
    parser.add_argument('--vault', required=True, help='Path to Obsidian vault')
    parser.add_argument('--session', help='Path to store session data')
    parser.add_argument('--interval', type=int, default=60, help='Check interval in seconds')
    parser.add_argument('--no-headless', action='store_true', help='Run browser with UI')
    parser.add_argument('--scan', action='store_true', help='Run single scan and exit')
    
    args = parser.parse_args()
    
    # Setup logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    watcher = WhatsAppWatcher(
        vault_path=args.vault,
        session_path=args.session,
        check_interval=args.interval,
        headless=not args.no_headless
    )
    
    if args.scan:
        messages = watcher.run_headless_scan()
        print(f'Found {len(messages)} urgent messages')
    else:
        if PLAYWRIGHT_AVAILABLE:
            watcher.run()
        else:
            print('Playwright not installed. Run: pip install playwright && playwright install')


if __name__ == '__main__':
    main()
