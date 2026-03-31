#!/usr/bin/env python3
"""
Demo Script - Showcase AI Employee Silver Tier Features
Run this to demonstrate all Silver Tier capabilities
"""

import os
import sys
import time
from pathlib import Path
from datetime import datetime

# ANSI colors
class Colors:
    HEADER = '\033[95m'
    OKBLUE = '\033[94m'
    OKCYAN = '\033[96m'
    OKGREEN = '\033[92m'
    WARNING = '\033[93m'
    FAIL = '\033[91m'
    ENDC = '\033[0m'
    BOLD = '\033[1m'

def print_header(text):
    print(f"\n{Colors.HEADER}{Colors.BOLD}{'='*60}{Colors.ENDC}")
    print(f"{Colors.HEADER}{Colors.BOLD}{text.center(60)}{Colors.ENDC}")
    print(f"{Colors.HEADER}{Colors.BOLD}{'='*60}{Colors.ENDC}\n")

def print_success(text):
    print(f"{Colors.OKGREEN}✓ {text}{Colors.ENDC}")

def print_info(text):
    print(f"{Colors.OKCYAN}ℹ {text}{Colors.ENDC}")

def print_warning(text):
    print(f"{Colors.WARNING}⚠ {text}{Colors.ENDC}")

def demo_vault_structure(vault_path):
    """Demonstrate vault structure"""
    print_header("VAULT STRUCTURE")
    
    dirs = ['Inbox', 'Needs_Action', 'Done', 'Plans', 'Pending_Approval', 
            'Approved', 'Rejected', 'Logs', 'Briefings', 'Social/LinkedIn']
    
    for dir_name in dirs:
        dir_path = Path(vault_path) / dir_name
        if dir_path.exists():
            files = list(dir_path.iterdir())
            print_success(f"/{dir_name}/ ({len(files)} files)")
        else:
            print_warning(f"/{dir_name}/ (missing)")
    
    print("\nKey Files:")
    key_files = ['Dashboard.md', 'Company_Handbook.md', 'Business_Goals.md']
    for file in key_files:
        file_path = Path(vault_path) / file
        if file_path.exists():
            print_success(f"{file}")
        else:
            print_warning(f"{file} (missing)")

def demo_watchers():
    """Demonstrate watcher capabilities"""
    print_header("WATCHER CAPABILITIES")
    
    watchers = [
        {
            'name': 'Gmail Watcher',
            'script': 'src/watchers/gmail_watcher.py',
            'purpose': 'Monitor Gmail for new messages',
            'interval': '120 seconds'
        },
        {
            'name': 'WhatsApp Watcher',
            'script': 'src/watchers/whatsapp_watcher.py',
            'purpose': 'Monitor WhatsApp Web for urgent messages',
            'interval': '60 seconds'
        },
        {
            'name': 'File System Watcher',
            'script': 'src/watchers/filesystem_watcher.py',
            'purpose': 'Monitor drop folder for new files',
            'interval': '30 seconds'
        }
    ]
    
    for watcher in watchers:
        print(f"{Colors.BOLD}{watcher['name']}{Colors.ENDC}")
        print(f"  Purpose: {watcher['purpose']}")
        print(f"  Interval: {watcher['interval']}")
        
        script_path = Path(watcher['script'])
        if script_path.exists():
            print_success(f"Script exists: {watcher['script']}")
        else:
            print_warning(f"Script missing: {watcher['script']}")
        print()

def demo_linkedin_poster(vault_path):
    """Demonstrate LinkedIn auto-posting"""
    print_header("LINKEDIN AUTO-POSTING")
    
    # Add src to path
    import sys
    sys.path.insert(0, str(Path(__file__).parent.parent))
    
    from src.linkedin_poster import LinkedInAutoPoster
    
    poster = LinkedInAutoPoster(vault_path)
    
    print_info("Generating sample LinkedIn posts...")
    
    post_types = ['insight', 'achievement', 'tip']
    for post_type in post_types:
        draft = poster.create_draft(post_type=post_type)
        if draft:
            print_success(f"Created {post_type} draft: {draft.name}")
    
    print(f"\nDrafts saved to: {poster.drafts_dir}")

def demo_approval_workflow(vault_path):
    """Demonstrate human-in-the-loop workflow"""
    print_header("HUMAN-IN-THE-LOOP WORKFLOW")
    
    workflow = [
        ("1. Detection", "Watcher creates file in /Needs_Action"),
        ("2. Processing", "Claude reads and creates plan in /Plans"),
        ("3. Approval", "Sensitive actions → /Pending_Approval"),
        ("4. Review", "Human moves to /Approved or /Rejected"),
        ("5. Action", "MCP server executes approved action"),
        ("6. Completion", "File moved to /Done folder")
    ]
    
    for step, description in workflow:
        print(f"  {Colors.BOLD}{step}{Colors.ENDC}: {description}")
    
    print("\nApproval Thresholds:")
    thresholds = [
        ("Email replies", "Known contacts", "New contacts, bulk"),
        ("Payments", "< $50 recurring", "All new, > $100"),
        ("LinkedIn posts", "Never auto", "All require approval"),
    ]
    
    print(f"  {'Action':<20} {'Auto':<20} {'Require Approval'}")
    print(f"  {'-'*20} {'-'*20} {'-'*20}")
    for action, auto, require in thresholds:
        print(f"  {action:<20} {auto:<20} {require}")

def demo_ralph_loop():
    """Demonstrate Ralph Wiggum autonomous loop"""
    print_header("RALPH WIGGUM AUTONOMOUS LOOP")
    
    print_info("The Ralph Wiggum pattern keeps Claude working until task is complete")
    print()
    print("How it works:")
    print("  1. Orchestrator creates state file with prompt")
    print("  2. Claude works on task")
    print("  3. Claude tries to exit")
    print("  4. Stop hook checks: Is task file in /Done?")
    print("  5. YES → Allow exit (complete)")
    print("  6. NO → Block exit, re-inject prompt (loop continues)")
    print()
    print("Usage:")
    print("  python scripts/ralph_loop.py \"Your task\" --vault ./AI_Employee_Vault")
    print()
    print_success("Enables autonomous multi-step task completion")

def demo_orchestrator(vault_path):
    """Demonstrate orchestrator capabilities"""
    print_header("ORCHESTRATOR CAPABILITIES")
    
    print_info("The orchestrator is the master process that coordinates everything")
    print()
    
    features = [
        "Manages all watcher processes",
        "Triggers Claude Code for processing",
        "Handles approval workflow",
        "Runs scheduled tasks (briefings, audits)",
        "Updates Dashboard.md",
        "Logs all actions"
    ]
    
    for feature in features:
        print_success(feature)
    
    print("\nScheduled Tasks:")
    schedules = [
        ("Daily Briefing", "7:00 AM", "Generate CEO briefing"),
        ("Weekly Audit", "Sunday 10:00 PM", "Full business review"),
    ]
    
    for task, time, desc in schedules:
        print(f"  {task:<20} {time:<20} {desc}")

def create_demo_file(vault_path):
    """Create a demo file to show file drop processing"""
    print_header("CREATING DEMO FILE")
    
    drops_dir = Path(vault_path) / 'Inbox' / 'Drops'
    drops_dir.mkdir(parents=True, exist_ok=True)
    
    demo_file = drops_dir / 'demo_document.txt'
    demo_file.write_text("""This is a demo document for AI Employee processing.

The AI should:
1. Read this document
2. Understand the content
3. Create appropriate action items
4. Move to proper folder when complete

This demonstrates the file drop workflow.
""")
    
    print_success(f"Created demo file: {demo_file}")
    print_info("File System Watcher will detect this file")
    print_info("An action file will be created in /Needs_Action")

def main():
    """Run the demo"""
    vault_path = Path("./AI_Employee_Vault")
    
    if not vault_path.exists():
        print(f"{Colors.FAIL}Error: Vault not found at {vault_path}{Colors.ENDC}")
        print("Run setup script first: ./setup.sh")
        sys.exit(1)
    
    print_header("AI EMPLOYEE SILVER TIER DEMO")
    print(f"Vault: {vault_path.absolute()}")
    print(f"Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    # Run demos
    demo_vault_structure(vault_path)
    demo_watchers()
    demo_linkedin_poster(vault_path)
    demo_approval_workflow(vault_path)
    demo_ralph_loop()
    demo_orchestrator(vault_path)
    create_demo_file(vault_path)
    
    print_header("DEMO COMPLETE")
    
    print(f"""
{Colors.BOLD}Next Steps:{Colors.ENDC}

1. Review the vault structure in Obsidian
2. Start the orchestrator: ./start_orchestrator.sh
3. Watch the demo file get processed
4. Check /Needs_Action for new action items
5. Review generated LinkedIn drafts

{Colors.BOLD}Silver Tier Features Demonstrated:{Colors.ENDC}
✓ Obsidian vault with Dashboard, Handbook, Goals
✓ Gmail Watcher (OAuth integration)
✓ WhatsApp Watcher (Playwright automation)
✓ File System Watcher (watchdog)
✓ LinkedIn Auto-Posting (draft generation)
✓ Human-in-the-Loop Approval Workflow
✓ Ralph Wiggum Autonomous Loop
✓ Orchestrator Scheduling

{Colors.OKGREEN}Ready to start your AI Employee!{Colors.ENDC}
""")

if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        print(f"\n{Colors.WARNING}Demo interrupted{Colors.ENDC}")
        sys.exit(0)
    except Exception as e:
        print(f"\n{Colors.FAIL}Error: {e}{Colors.ENDC}")
        sys.exit(1)
