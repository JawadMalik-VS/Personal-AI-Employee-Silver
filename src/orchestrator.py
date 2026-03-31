"""
Orchestrator - Master process that manages watchers and triggers Claude Code
Handles scheduling, folder monitoring, and process coordination
"""

import os
import sys
import json
import logging
import subprocess
import signal
import time
import shutil
from pathlib import Path
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from dataclasses import dataclass
import threading

# Add src to path
sys.path.insert(0, str(Path(__file__).parent))


@dataclass
class TaskConfig:
    """Configuration for a task"""
    name: str
    schedule: Optional[str] = None  # Cron-like schedule or interval
    enabled: bool = True
    command: Optional[str] = None
    description: str = ""


class Orchestrator:
    """Main orchestrator for AI Employee system"""
    
    def __init__(self, vault_path: str, config_path: Optional[str] = None):
        """
        Initialize Orchestrator
        
        Args:
            vault_path: Path to Obsidian vault
            config_path: Path to configuration file
        """
        self.vault_path = Path(vault_path)
        self.config_path = config_path or self.vault_path / '.orchestrator_config.json'
        
        # Ensure directories exist
        self.dirs = {
            'inbox': self.vault_path / 'Inbox',
            'needs_action': self.vault_path / 'Needs_Action',
            'done': self.vault_path / 'Done',
            'plans': self.vault_path / 'Plans',
            'pending_approval': self.vault_path / 'Pending_Approval',
            'approved': self.vault_path / 'Approved',
            'rejected': self.vault_path / 'Rejected',
            'logs': self.vault_path / 'Logs',
            'briefings': self.vault_path / 'Briefings',
            'in_progress': self.vault_path / 'In_Progress',
        }
        
        for dir_path in self.dirs.values():
            dir_path.mkdir(parents=True, exist_ok=True)
        
        # Setup logging
        self._setup_logging()
        
        # Load configuration
        self.config = self._load_config()
        
        # Process tracking
        self.watcher_processes: Dict[str, subprocess.Popen] = {}
        self.running = False
        
        # Claude Code settings
        self.claude_model = self.config.get('claude_model', 'claude-3-5-sonnet-20241022')
        self.max_iterations = self.config.get('max_iterations', 10)
        
        # Approval workflow
        self.auto_approve_threshold = self.config.get('auto_approve_threshold', 50.0)
        
        self.logger.info(f'Orchestrator initialized for vault: {self.vault_path}')
    
    def _setup_logging(self):
        """Setup logging configuration"""
        log_file = self.vault_path / 'Logs' / f'orchestrator_{datetime.now().strftime("%Y%m%d")}.log'
        log_file.parent.mkdir(parents=True, exist_ok=True)
        
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(log_file),
                logging.StreamHandler()
            ]
        )
        self.logger = logging.getLogger('Orchestrator')
    
    def _load_config(self) -> Dict:
        """Load configuration from file"""
        if self.config_path.exists():
            try:
                with open(self.config_path, 'r') as f:
                    return json.load(f)
            except Exception as e:
                self.logger.warning(f'Could not load config: {e}')
        
        # Default configuration
        return {
            'claude_model': 'claude-3-5-sonnet-20241022',
            'max_iterations': 10,
            'auto_approve_threshold': 50.0,
            'watchers': {
                'gmail': {'enabled': False, 'interval': 120},
                'whatsapp': {'enabled': False, 'interval': 60},
                'filesystem': {'enabled': True, 'interval': 30},
            },
            'schedules': {
                'daily_briefing': {'time': '07:00', 'enabled': True},
                'weekly_audit': {'day': 'sunday', 'time': '22:00', 'enabled': True},
            }
        }
    
    def _save_config(self):
        """Save configuration to file"""
        try:
            with open(self.config_path, 'w') as f:
                json.dump(self.config, f, indent=2)
        except Exception as e:
            self.logger.error(f'Could not save config: {e}')
    
    def start_watcher(self, watcher_name: str):
        """Start a watcher process"""
        if watcher_name not in self.config['watchers']:
            self.logger.error(f'Unknown watcher: {watcher_name}')
            return
        
        watcher_config = self.config['watchers'][watcher_name]
        if not watcher_config.get('enabled', False):
            self.logger.info(f'Watcher {watcher_name} is disabled in config')
            return
        
        # Map watcher names to script files
        watcher_scripts = {
            'gmail': 'gmail_watcher.py',
            'whatsapp': 'whatsapp_watcher.py',
            'filesystem': 'filesystem_watcher.py',
        }
        
        script = watcher_scripts.get(watcher_name)
        if not script:
            self.logger.error(f'No script found for watcher: {watcher_name}')
            return

        script_path = Path(__file__).parent / 'watchers' / script

        if not script_path.exists():
            self.logger.error(f'Watcher script not found: {script_path}')
            return
        
        # Start watcher process
        cmd = [
            sys.executable,
            str(script_path),
            '--vault', str(self.vault_path),
            '--interval', str(watcher_config.get('interval', 60))
        ]
        
        try:
            proc = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True
            )
            self.watcher_processes[watcher_name] = proc
            self.logger.info(f'Started watcher: {watcher_name} (PID: {proc.pid})')
        except Exception as e:
            self.logger.error(f'Failed to start watcher {watcher_name}: {e}')
    
    def stop_watcher(self, watcher_name: str):
        """Stop a watcher process"""
        if watcher_name in self.watcher_processes:
            proc = self.watcher_processes[watcher_name]
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
            del self.watcher_processes[watcher_name]
            self.logger.info(f'Stopped watcher: {watcher_name}')
    
    def stop_all_watchers(self):
        """Stop all running watchers"""
        for watcher_name in list(self.watcher_processes.keys()):
            self.stop_watcher(watcher_name)
        self.logger.info('All watchers stopped')
    
    def check_needs_action(self) -> List[Path]:
        """Check for files in Needs_Action folder"""
        needs_action_dir = self.dirs['needs_action']
        files = [f for f in needs_action_dir.iterdir() if f.suffix == '.md']
        return files
    
    def check_pending_approvals(self) -> List[Path]:
        """Check for pending approval files"""
        pending_dir = self.dirs['pending_approval']
        files = [f for f in pending_dir.iterdir() if f.suffix == '.md']
        return files
    
    def trigger_claude(self, prompt: str, context_files: Optional[List[Path]] = None) -> str:
        """
        Trigger Claude Code with a prompt
        
        Args:
            prompt: The prompt to send to Claude
            context_files: Optional list of files to include as context
            
        Returns:
            Claude's response
        """
        # Build command
        cmd = ['claude']
        
        # Add context files
        if context_files:
            for file_path in context_files:
                if file_path.exists():
                    cmd.extend(['--file', str(file_path)])
        
        # Add prompt
        cmd.extend(['--prompt', prompt])
        
        try:
            self.logger.info(f'Triggering Claude Code with prompt: {prompt[:100]}...')
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=300  # 5 minute timeout
            )
            
            if result.returncode == 0:
                self.logger.info('Claude Code completed successfully')
                return result.stdout
            else:
                self.logger.error(f'Claude Code failed: {result.stderr}')
                return f"Error: {result.stderr}"
                
        except subprocess.TimeoutExpired:
            self.logger.error('Claude Code timed out')
            return "Error: Timeout"
        except Exception as e:
            self.logger.error(f'Error triggering Claude Code: {e}')
            return f"Error: {str(e)}"
    
    def process_needs_action_folder(self):
        """Process all files in Needs_Action folder using Claude"""
        files = self.check_needs_action()
        
        if not files:
            self.logger.debug('No files in Needs_Action folder')
            return
        
        self.logger.info(f'Processing {len(files)} files from Needs_Action')
        
        # Create a summary prompt
        file_list = '\n'.join([f'- {f.name}' for f in files])
        
        prompt = f'''You are processing files from the Needs_Action folder of the AI Employee system.

Files to process:
{file_list}

For each file:
1. Read and understand the content
2. Determine the required action based on the Company_Handbook.md rules
3. Create a plan in the Plans folder if complex action is needed
4. Execute simple actions directly (like moving files, creating summaries)
5. For actions requiring approval, create a file in Pending_Approval folder
6. Move processed files to the Done folder

Remember the rules from Company_Handbook.md:
- Flag payments over $500 for human approval
- Always be polite in communications
- Log all actions taken
- When in doubt, ask for clarification

Start by reading the Company_Handbook.md and then process each file systematically.'''
        
        # Add context files
        context_files = files + [
            self.vault_path / 'Company_Handbook.md',
            self.vault_path / 'Business_Goals.md'
        ]
        
        # Trigger Claude
        response = self.trigger_claude(prompt, context_files)
        
        self.logger.info(f'Claude response: {response[:200]}...')
    
    def process_approved_files(self):
        """Process files that have been approved by human"""
        approved_dir = self.dirs['approved']
        files = [f for f in approved_dir.iterdir() if f.suffix == '.md']
        
        if not files:
            return
        
        self.logger.info(f'Processing {len(files)} approved files')
        
        for file_path in files:
            try:
                content = file_path.read_text()
                
                # Parse the approval file to determine action
                # This is a simplified version - in production, you'd parse YAML frontmatter
                if 'send_email' in content.lower():
                    self._execute_email_action(file_path, content)
                elif 'payment' in content.lower():
                    self._execute_payment_action(file_path, content)
                else:
                    self.logger.info(f'Unknown action type in: {file_path.name}')
                
                # Move to Done after processing
                dest = self.dirs['done'] / file_path.name
                shutil.move(str(file_path), str(dest))
                self.logger.info(f'Moved approved file to Done: {file_path.name}')
                
            except Exception as e:
                self.logger.error(f'Error processing approved file {file_path.name}: {e}')
    
    def _execute_email_action(self, file_path: Path, content: str):
        """Execute email sending action"""
        # Parse email details from content
        # In production, use proper YAML parsing
        self.logger.info(f'Executing email action: {file_path.name}')
        
        # For Silver tier, we'll create a draft file instead of sending
        # This is safer and demonstrates the workflow
        draft_file = self.vault_path / 'Drafts' / f'DRAFT_{file_path.name}'
        draft_file.parent.mkdir(parents=True, exist_ok=True)
        
        draft_content = f'''---
type: email_draft
created: {datetime.now().isoformat()}
status: ready_to_send
---

# Email Draft

*This email is ready to send. Use an MCP server or email client to send it.*

{content}

---
*Created by AI Employee Orchestrator*
'''
        draft_file.write_text(draft_content)
        self.logger.info(f'Created email draft: {draft_file.name}')
    
    def _execute_payment_action(self, file_path: Path, content: str):
        """Execute payment action"""
        self.logger.info(f'Executing payment action: {file_path.name}')
        # In Silver tier, just log the payment action
        # Gold tier would integrate with actual payment systems
    
    def generate_daily_briefing(self):
        """Generate daily CEO briefing"""
        self.logger.info('Generating daily briefing...')
        
        prompt = '''Generate a Monday Morning CEO Briefing based on:

1. Review the Business_Goals.md for targets
2. Check the Done folder for completed tasks this week
3. Review any accounting/transaction files
4. Check for bottlenecks or delayed tasks
5. Identify cost optimization opportunities

Create a comprehensive briefing in the Briefings folder with:
- Revenue summary
- Completed tasks
- Bottlenecks identified
- Proactive suggestions
- Upcoming deadlines

Use the format from the template in the documentation.'''
        
        context_files = [
            self.vault_path / 'Business_Goals.md',
            self.vault_path / 'Company_Handbook.md',
        ]
        
        # Add recent done files
        done_files = list(self.dirs['done'].iterdir())[-10:]  # Last 10 files
        context_files.extend(done_files)
        
        response = self.trigger_claude(prompt, context_files)
        self.logger.info(f'Briefing generated: {response[:200]}...')
    
    def update_dashboard(self):
        """Update the Dashboard.md with current status"""
        dashboard_path = self.vault_path / 'Dashboard.md'
        
        # Count items in various folders
        needs_action_count = len(self.check_needs_action())
        pending_approval_count = len(self.check_pending_approvals())
        done_count = len(list(self.dirs['done'].iterdir()))
        
        # Get recent activity
        recent_files = sorted(
            self.dirs['done'].iterdir(),
            key=lambda x: x.stat().st_mtime,
            reverse=True
        )[:5]
        
        recent_activity = '\n'.join([
            f"- [{f.stat().st_mtime_datetime.strftime('%Y-%m-%d %H:%M')}] {f.name}"
            for f in recent_files
        ]) if recent_files else '*No recent activity*'
        
        # Update dashboard
        dashboard_content = f'''---
last_updated: {datetime.now().isoformat()}
status: active
---

# AI Employee Dashboard

## Real-Time Summary

### Pending Items
- **Needs Action**: {needs_action_count} items
- **Awaiting Approval**: {pending_approval_count} items
- **Completed Today**: {done_count} items

### System Status
- **Watchers Running**: {len(self.watcher_processes)}
- **Last Update**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

## Recent Activity
{recent_activity}

## Quick Actions
- [[Company_Handbook]] - View engagement rules
- [[Business_Goals]] - Review objectives
- /Plans/ - View active plans
- /Pending_Approval/ - Review approvals needed

---
*Last updated by AI Employee v0.1*
'''
        
        dashboard_path.write_text(dashboard_content)
        self.logger.info('Dashboard updated')
    
    def run_scheduled_tasks(self):
        """Run scheduled tasks based on configuration"""
        schedules = self.config.get('schedules', {})
        
        now = datetime.now()
        
        # Check daily briefing
        if schedules.get('daily_briefing', {}).get('enabled', False):
            briefing_time = schedules['daily_briefing'].get('time', '07:00')
            if now.strftime('%H:%M') == briefing_time:
                self.generate_daily_briefing()
        
        # Check weekly audit
        if schedules.get('weekly_audit', {}).get('enabled', False):
            audit_day = schedules['weekly_audit'].get('day', 'sunday')
            audit_time = schedules['weekly_audit'].get('time', '22:00')
            if now.strftime('%A').lower() == audit_day and now.strftime('%H:%M') == audit_time:
                self.generate_daily_briefing()  # Use briefing as weekly audit
    
    def run(self, continuous: bool = True):
        """
        Run the orchestrator
        
        Args:
            continuous: If True, run continuously. If False, run once and exit.
        """
        self.logger.info('Starting Orchestrator')
        self.running = True
        
        # Start enabled watchers
        for watcher_name, config in self.config.get('watchers', {}).items():
            if config.get('enabled', False):
                self.start_watcher(watcher_name)
        
        # Setup signal handlers
        def signal_handler(sig, frame):
            self.logger.info('Received shutdown signal')
            self.running = False
            self.stop_all_watchers()
            sys.exit(0)
        
        signal.signal(signal.SIGINT, signal_handler)
        signal.signal(signal.SIGTERM, signal_handler)
        
        # Main loop
        last_scheduled_check = datetime.now()
        last_dashboard_update = datetime.now()
        
        try:
            while self.running:
                # Process Needs_Action folder
                self.process_needs_action_folder()
                
                # Process approved files
                self.process_approved_files()
                
                # Update dashboard every 5 minutes
                if (datetime.now() - last_dashboard_update).total_seconds() > 300:
                    self.update_dashboard()
                    last_dashboard_update = datetime.now()
                
                # Check scheduled tasks every minute
                if (datetime.now() - last_scheduled_check).total_seconds() > 60:
                    self.run_scheduled_tasks()
                    last_scheduled_check = datetime.now()
                
                if not continuous:
                    break
                
                time.sleep(10)  # Wait before next cycle
                
        except Exception as e:
            self.logger.error(f'Orchestrator error: {e}')
            raise
        finally:
            self.stop_all_watchers()
            self.logger.info('Orchestrator stopped')


def main():
    """Run Orchestrator standalone"""
    import argparse
    
    parser = argparse.ArgumentParser(description='AI Employee Orchestrator')
    parser.add_argument('--vault', required=True, help='Path to Obsidian vault')
    parser.add_argument('--config', help='Path to configuration file')
    parser.add_argument('--once', action='store_true', help='Run once and exit')
    parser.add_argument('--start-watchers', nargs='+', help='Start specific watchers')
    
    args = parser.parse_args()
    
    orchestrator = Orchestrator(vault_path=args.vault, config_path=args.config)
    
    if args.start_watchers:
        for watcher in args.start_watchers:
            orchestrator.start_watcher(watcher)
    
    orchestrator.run(continuous=not args.once)


if __name__ == '__main__':
    main()
