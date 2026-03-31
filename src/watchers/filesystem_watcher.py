"""
File System Watcher - Monitors a drop folder for new files
Creates action files when files are added for processing
"""

import os
import logging
import shutil
import hashlib
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Optional

from .base_watcher import BaseWatcher

# Watchdog imports
try:
    from watchdog.observers import Observer
    from watchdog.events import FileSystemEventHandler, FileCreatedEvent
    WATCHDOG_AVAILABLE = True
except ImportError:
    WATCHDOG_AVAILABLE = False


class DropFolderHandler(FileSystemEventHandler):
    """Handles file system events in the drop folder"""
    
    def __init__(self, watcher_instance):
        self.watcher = watcher_instance
        self.logger = logging.getLogger(self.__class__.__name__)
    
    def on_created(self, event):
        """Handle file creation events"""
        if event.is_directory:
            return
        
        try:
            source_path = Path(event.src_path)
            
            # Ignore hidden files and temp files
            if source_path.name.startswith('.') or source_path.suffix in ['.tmp', '.part', '.crdownload']:
                return
            
            # Wait a moment for file to finish writing
            import time
            time.sleep(0.5)
            
            self.watcher.process_new_file(source_path)
            
        except Exception as e:
            self.logger.error(f'Error processing file event: {e}')


class FileSystemWatcher(BaseWatcher):
    """Watches a drop folder for new files to process"""
    
    def __init__(self, vault_path: str,
                 drop_folder: Optional[str] = None,
                 check_interval: int = 30):
        """
        Initialize File System Watcher
        
        Args:
            vault_path: Path to Obsidian vault
            drop_folder: Path to folder to watch (defaults to vault/Inbox/Drops)
            check_interval: Check interval in seconds
        """
        super().__init__(vault_path, check_interval)
        
        if not WATCHDOG_AVAILABLE:
            self.logger.error('Watchdog not installed. Run: pip install watchdog')
            self.observer = None
            return
        
        # Setup drop folder
        self.drop_folder = Path(drop_folder) if drop_folder else self.vault_path / 'Inbox' / 'Drops'
        self.drop_folder.mkdir(parents=True, exist_ok=True)
        
        # Track file hashes to avoid duplicates
        self.processed_hashes = set()
        self._load_hashes()
        
        # Setup observer
        self.observer = Observer()
        self.event_handler = DropFolderHandler(self)
    
    def _load_hashes(self):
        """Load processed file hashes from state"""
        hash_file = self.vault_path / '.processed_files.json'
        if hash_file.exists():
            try:
                import json
                with open(hash_file, 'r') as f:
                    state = json.load(f)
                    self.processed_hashes = set(state.get('hashes', []))
            except Exception as e:
                self.logger.warning(f'Could not load file hashes: {e}')
    
    def _save_hashes(self):
        """Save processed file hashes to state"""
        hash_file = self.vault_path / '.processed_files.json'
        try:
            import json
            # Keep last 1000 hashes
            hashes_list = list(self.processed_hashes)[-1000:]
            with open(hash_file, 'w') as f:
                json.dump({'hashes': hashes_list}, f)
        except Exception as e:
            self.logger.error(f'Could not save file hashes: {e}')
    
    def _calculate_hash(self, filepath: Path) -> str:
        """Calculate SHA256 hash of file"""
        try:
            sha256_hash = hashlib.sha256()
            with open(filepath, "rb") as f:
                for byte_block in iter(lambda: f.read(4096), b""):
                    sha256_hash.update(byte_block)
            return sha256_hash.hexdigest()
        except Exception as e:
            self.logger.error(f'Error calculating hash: {e}')
            return ""
    
    def process_new_file(self, source_path: Path):
        """Process a newly detected file"""
        try:
            # Calculate hash
            file_hash = self._calculate_hash(source_path)
            
            # Skip if already processed
            if file_hash in self.processed_hashes:
                self.logger.debug(f'File already processed: {source_path.name}')
                return
            
            # Copy file to vault
            dest_path = self.needs_action / f'FILE_{source_path.name}'
            
            # Handle name conflicts
            counter = 1
            while dest_path.exists():
                dest_path = self.needs_action / f'FILE_{source_path.stem}_{counter}{source_path.suffix}'
                counter += 1
            
            shutil.copy2(source_path, dest_path)
            
            # Create metadata file
            self.create_action_file({
                'source': str(source_path),
                'dest': str(dest_path),
                'name': source_path.name,
                'size': source_path.stat().st_size,
                'hash': file_hash
            })
            
            # Mark as processed
            self.processed_hashes.add(file_hash)
            self._save_hashes()
            
        except Exception as e:
            self.logger.error(f'Error processing file {source_path.name}: {e}')
    
    def check_for_updates(self) -> List[Dict]:
        """
        This method is not used in the traditional sense for FileSystemWatcher
        The event handler processes files as they appear
        """
        # Initial scan for existing files
        new_files = []
        
        for file_path in self.drop_folder.iterdir():
            if file_path.is_file() and not file_path.name.startswith('.'):
                file_hash = self._calculate_hash(file_path)
                if file_hash and file_hash not in self.processed_hashes:
                    new_files.append({
                        'source': str(file_path),
                        'name': file_path.name,
                        'size': file_path.stat().st_size,
                        'hash': file_hash
                    })
        
        return new_files
    
    def create_action_file(self, item: Dict) -> Optional[Path]:
        """Create action file for dropped file"""
        try:
            content = f'''---
type: file_drop
original_name: {item['name']}
original_path: {item['source']}
vault_path: {item['dest']}
size: {item['size']}
size_human: {self._format_size(item['size'])}
received: {datetime.now().isoformat()}
file_hash: {item['hash']}
status: pending
---

# File Drop for Processing

## File Information

- **Original Name**: {item['name']}
- **Original Location**: {item['source']}
- **Vault Location**: {item['dest']}
- **Size**: {self._format_size(item['size'])}
- **Received**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

## File Content

*Review the file and add processing instructions below*

---

## Processing Instructions

- [ ] Review file content
- [ ] Determine required action
- [ ] Execute action
- [ ] Move to appropriate folder
- [ ] Archive or delete after processing

## Notes

*Add your notes here*

---
*Created by File System Watcher*
'''
            
            # Create metadata file
            meta_path = self.needs_action / f'META_{item["name"]}.md'
            meta_path.write_text(content, encoding='utf-8')
            
            self.logger.info(f'Created action file for: {item["name"]}')
            return meta_path
            
        except Exception as e:
            self.logger.error(f'Error creating action file: {e}')
            return None
    
    def _format_size(self, size_bytes: int) -> str:
        """Format file size in human-readable format"""
        for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
            if size_bytes < 1024.0:
                return f"{size_bytes:.2f} {unit}"
            size_bytes /= 1024.0
        return f"{size_bytes:.2f} PB"
    
    def run(self):
        """Run the file system watcher with event-based monitoring"""
        if not WATCHDOG_AVAILABLE:
            self.logger.error('Watchdog not available. Cannot start watcher.')
            return
        
        self.logger.info(f'Starting FileSystemWatcher')
        self.logger.info(f'Watching folder: {self.drop_folder}')
        
        try:
            # Schedule observer
            self.observer.schedule(self.event_handler, str(self.drop_folder), recursive=False)
            self.observer.start()
            self.logger.info('Observer started, monitoring for new files...')
            
            # Initial scan
            initial_files = self.check_for_updates()
            for file_info in initial_files:
                self.process_new_file(Path(file_info['source']))
            
            # Keep running
            while True:
                import time
                time.sleep(1)
                
        except KeyboardInterrupt:
            self.logger.info('Watcher stopped by user')
            self.observer.stop()
            self._save_hashes()
        except Exception as e:
            self.logger.error(f'Fatal error: {e}')
            self.observer.stop()
            self._save_hashes()
            raise
        finally:
            self.observer.join()


def main():
    """Run File System Watcher standalone"""
    import argparse
    
    parser = argparse.ArgumentParser(description='File System Watcher for AI Employee')
    parser.add_argument('--vault', required=True, help='Path to Obsidian vault')
    parser.add_argument('--drop-folder', help='Folder to watch for new files')
    parser.add_argument('--interval', type=int, default=30, help='Check interval in seconds')
    
    args = parser.parse_args()
    
    # Setup logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    watcher = FileSystemWatcher(
        vault_path=args.vault,
        drop_folder=args.drop_folder,
        check_interval=args.interval
    )
    
    if WATCHDOG_AVAILABLE:
        watcher.run()
    else:
        print('Watchdog not installed. Run: pip install watchdog')


if __name__ == '__main__':
    main()
