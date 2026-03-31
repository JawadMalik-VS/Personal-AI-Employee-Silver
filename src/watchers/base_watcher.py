"""
Base Watcher Class - Template for all watcher implementations
All watchers follow this pattern for consistency
"""

import time
import logging
from pathlib import Path
from abc import ABC, abstractmethod
from datetime import datetime
from typing import List, Any, Optional


class BaseWatcher(ABC):
    """Abstract base class for all watcher implementations"""
    
    def __init__(self, vault_path: str, check_interval: int = 60):
        """
        Initialize the watcher
        
        Args:
            vault_path: Path to the Obsidian vault
            check_interval: How often to check for updates (seconds)
        """
        self.vault_path = Path(vault_path)
        self.needs_action = self.vault_path / 'Needs_Action'
        self.inbox = self.vault_path / 'Inbox'
        self.logs_dir = self.vault_path / 'Logs'
        self.check_interval = check_interval
        
        # Ensure directories exist
        self.needs_action.mkdir(parents=True, exist_ok=True)
        self.inbox.mkdir(parents=True, exist_ok=True)
        self.logs_dir.mkdir(parents=True, exist_ok=True)
        
        # Setup logging
        self.logger = logging.getLogger(self.__class__.__name__)
        self.logger.setLevel(logging.INFO)
        
        # Track processed items to avoid duplicates
        self.processed_ids = set()
        
        # Load processed IDs from state file if exists
        self._load_state()
    
    def _load_state(self):
        """Load processed IDs from state file"""
        state_file = self.vault_path / f'.state_{self.__class__.__name__}.json'
        if state_file.exists():
            try:
                import json
                with open(state_file, 'r') as f:
                    state = json.load(f)
                    self.processed_ids = set(state.get('processed_ids', []))
                self.logger.info(f'Loaded {len(self.processed_ids)} processed IDs from state')
            except Exception as e:
                self.logger.warning(f'Could not load state: {e}')
    
    def _save_state(self):
        """Save processed IDs to state file"""
        state_file = self.vault_path / f'.state_{self.__class__.__name__}.json'
        try:
            import json
            # Only keep last 1000 IDs to prevent file from growing too large
            ids_list = list(self.processed_ids)[-1000:]
            with open(state_file, 'w') as f:
                json.dump({'processed_ids': ids_list}, f)
        except Exception as e:
            self.logger.error(f'Could not save state: {e}')
    
    @abstractmethod
    def check_for_updates(self) -> List[Any]:
        """
        Check for new updates/items to process
        
        Returns:
            List of new items to process
        """
        pass
    
    @abstractmethod
    def create_action_file(self, item: Any) -> Optional[Path]:
        """
        Create a .md action file in Needs_Action folder
        
        Args:
            item: The item to create an action file for
            
        Returns:
            Path to created file or None if failed
        """
        pass
    
    def _generate_filename(self, prefix: str, identifier: str) -> str:
        """Generate a safe filename"""
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        # Sanitize identifier
        safe_id = ''.join(c if c.isalnum() or c in '-_' else '_' 
                         for c in identifier)[:50]
        return f'{prefix}_{safe_id}_{timestamp}.md'
    
    def run(self):
        """Main run loop for the watcher"""
        self.logger.info(f'Starting {self.__class__.__name__}')
        self.logger.info(f'Vault path: {self.vault_path}')
        self.logger.info(f'Check interval: {self.check_interval}s')
        
        try:
            while True:
                try:
                    items = self.check_for_updates()
                    self.logger.info(f'Found {len(items)} new items')
                    
                    for item in items:
                        try:
                            filepath = self.create_action_file(item)
                            if filepath:
                                self.logger.info(f'Created action file: {filepath.name}')
                        except Exception as e:
                            self.logger.error(f'Error creating action file: {e}')
                    
                    # Save state periodically
                    self._save_state()
                    
                except Exception as e:
                    self.logger.error(f'Error in check cycle: {e}')
                
                time.sleep(self.check_interval)
                
        except KeyboardInterrupt:
            self.logger.info('Watcher stopped by user')
            self._save_state()
        except Exception as e:
            self.logger.error(f'Fatal error: {e}')
            self._save_state()
            raise
