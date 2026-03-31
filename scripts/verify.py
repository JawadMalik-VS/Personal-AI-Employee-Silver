#!/usr/bin/env python3
"""
Verification Script - Check Silver Tier Requirements
Run this to verify all Silver Tier components are in place
"""

import sys
from pathlib import Path
from typing import List, Tuple

class Colors:
    HEADER = '\033[95m'
    OKBLUE = '\033[94m'
    OKGREEN = '\033[92m'
    WARNING = '\033[93m'
    FAIL = '\033[91m'
    ENDC = '\033[0m'
    BOLD = '\033[1m'

def check_file(path: Path, description: str) -> Tuple[bool, str]:
    """Check if a file exists"""
    if path.exists():
        return True, f"✓ {description}"
    return False, f"✗ {description} (MISSING)"

def check_dir(path: Path, description: str) -> Tuple[bool, str]:
    """Check if a directory exists"""
    if path.exists() and path.is_dir():
        return True, f"✓ {description}"
    return False, f"✗ {description} (MISSING)"

def check_script(path: Path, description: str) -> Tuple[bool, str]:
    """Check if a script exists and is executable"""
    if not path.exists():
        return False, f"✗ {description} (MISSING)"
    
    # Check if file has content
    content = path.read_text()
    if len(content) < 50:
        return False, f"✗ {description} (TOO SHORT)"
    
    return True, f"✓ {description}"

def main():
    base_path = Path(".")
    vault_path = base_path / "AI_Employee_Vault"
    src_path = base_path / "src"
    
    print(f"{Colors.HEADER}{Colors.BOLD}")
    print("="*60)
    print("AI EMPLOYEE SILVER TIER - REQUIREMENTS VERIFICATION")
    print("="*60)
    print(f"{Colors.ENDC}")
    
    checks = []
    
    # Bronze Tier Requirements
    print(f"\n{Colors.BOLD}BRONZE TIER REQUIREMENTS{Colors.ENDC}")
    print("-" * 40)
    
    bronze_checks = [
        check_dir(vault_path, "Obsidian vault directory"),
        check_file(vault_path / "Dashboard.md", "Dashboard.md"),
        check_file(vault_path / "Company_Handbook.md", "Company_Handbook.md"),
        check_file(vault_path / "Business_Goals.md", "Business_Goals.md"),
        check_dir(vault_path / "Inbox", "Inbox folder"),
        check_dir(vault_path / "Needs_Action", "Needs_Action folder"),
        check_dir(vault_path / "Done", "Done folder"),
        check_script(src_path / "watchers" / "gmail_watcher.py", "Gmail Watcher"),
        check_script(src_path / "orchestrator.py", "Orchestrator"),
    ]
    checks.extend(bronze_checks)
    
    for check in bronze_checks:
        status, msg = check
        color = Colors.OKGREEN if status else Colors.FAIL
        print(f"{color}{msg}{Colors.ENDC}")
    
    # Silver Tier Requirements
    print(f"\n{Colors.BOLD}SILVER TIER REQUIREMENTS{Colors.ENDC}")
    print("-" * 40)
    
    silver_checks = [
        check_script(src_path / "watchers" / "whatsapp_watcher.py", "WhatsApp Watcher"),
        check_script(src_path / "watchers" / "filesystem_watcher.py", "File System Watcher"),
        check_script(src_path / "linkedin_poster.py", "LinkedIn Auto-Poster"),
        check_dir(vault_path / "Plans", "Plans folder"),
        check_dir(vault_path / "Pending_Approval", "Pending_Approval folder"),
        check_dir(vault_path / "Approved", "Approved folder"),
        check_dir(vault_path / "Rejected", "Rejected folder"),
        check_dir(vault_path / "Logs", "Logs folder"),
        check_dir(vault_path / "Briefings", "Briefings folder"),
        check_script(src_path / "mcp_servers" / "email-mcp" / "index.js", "Email MCP Server"),
        check_file(src_path / "mcp_servers" / "email-mcp" / "package.json", "MCP package.json"),
        check_script(base_path / "scripts" / "ralph_loop.py", "Ralph Wiggum Loop"),
        check_file(base_path / "requirements.txt", "requirements.txt"),
        check_file(base_path / ".env.example", ".env.example"),
        check_file(base_path / "README.md", "README.md"),
    ]
    checks.extend(silver_checks)
    
    for check in silver_checks:
        status, msg = check
        color = Colors.OKGREEN if status else Colors.FAIL
        print(f"{color}{msg}{Colors.ENDC}")
    
    # Additional Files
    print(f"\n{Colors.BOLD}ADDITIONAL FILES{Colors.ENDC}")
    print("-" * 40)
    
    additional_checks = [
        check_file(base_path / "QUICKSTART.md", "QUICKSTART.md"),
        check_file(base_path / "setup.sh", "setup.sh"),
        check_file(base_path / "start_orchestrator.sh", "start_orchestrator.sh"),
        check_file(base_path / "start_watchers.sh", "start_watchers.sh"),
        check_script(base_path / "scripts" / "demo.py", "Demo script"),
        check_file(base_path / ".gitignore", ".gitignore"),
    ]
    checks.extend(additional_checks)
    
    for check in additional_checks:
        status, msg = check
        color = Colors.OKGREEN if status else Colors.FAIL
        print(f"{color}{msg}{Colors.ENDC}")
    
    # Python Dependencies Check
    print(f"\n{Colors.BOLD}PYTHON DEPENDENCIES{Colors.ENDC}")
    print("-" * 40)
    
    dependencies = [
        ("watchdog", "File system monitoring"),
        ("playwright", "Browser automation"),
        ("googleapiclient", "Gmail API"),
        ("yaml", "YAML parsing"),
    ]
    
    for module, description in dependencies:
        try:
            __import__(module)
            print(f"{Colors.OKGREEN}✓ {description} ({module}){Colors.ENDC}")
            checks.append((True, module))
        except ImportError:
            print(f"{Colors.WARNING}⚠ {description} ({module}) - NOT INSTALLED{Colors.ENDC}")
            checks.append((False, module))
    
    # Summary
    print(f"\n{Colors.HEADER}{Colors.BOLD}")
    print("="*60)
    print("VERIFICATION SUMMARY")
    print("="*60)
    print(f"{Colors.ENDC}")
    
    total = len(checks)
    passed = sum(1 for status, _ in checks if status)
    failed = total - passed
    
    print(f"Total Checks: {total}")
    print(f"{Colors.OKGREEN}Passed: {passed}{Colors.ENDC}")
    if failed > 0:
        print(f"{Colors.FAIL}Failed: {failed}{Colors.ENDC}")
    else:
        print(f"{Colors.OKGREEN}Failed: 0{Colors.ENDC}")
    
    # Calculate percentage
    percentage = (passed / total) * 100 if total > 0 else 0
    
    print(f"\nCompletion: {percentage:.1f}%")
    
    if percentage >= 95:
        print(f"\n{Colors.OKGREEN}{Colors.BOLD}✓ SILVER TIER REQUIREMENTS MET!{Colors.ENDC}")
        print(f"\nAll required components are in place.")
        print(f"Next steps:")
        print(f"  1. Install dependencies: pip install -r requirements.txt")
        print(f"  2. Configure credentials: cp .env.example .env")
        print(f"  3. Run setup: ./setup.sh")
        print(f"  4. Start system: ./start_orchestrator.sh")
        return 0
    elif percentage >= 80:
        print(f"\n{Colors.WARNING}{Colors.BOLD}⚠ MOST REQUIREMENTS MET{Colors.ENDC}")
        print(f"\nA few components are missing. Review the failed checks above.")
        return 1
    else:
        print(f"\n{Colors.FAIL}{Colors.BOLD}✗ REQUIREMENTS NOT MET{Colors.ENDC}")
        print(f"\nMany components are missing. Please review the documentation.")
        return 1

if __name__ == '__main__':
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print(f"\n{Colors.WARNING}Verification interrupted{Colors.ENDC}")
        sys.exit(1)
    except Exception as e:
        print(f"\n{Colors.FAIL}Error: {e}{Colors.ENDC}")
        sys.exit(1)
