#!/usr/bin/env python3
"""
Ralph Wiggum Loop - Keep Claude Code working until task is complete

This implements the "Ralph Wiggum" pattern: a stop hook that intercepts
Claude's exit and feeds the prompt back if the task isn't complete.

Usage:
    python ralph_loop.py "Your task description" --vault /path/to/vault
"""

import os
import sys
import subprocess
import argparse
import time
from pathlib import Path
from datetime import datetime
from typing import Optional, List


class RalphLoop:
    """Ralph Wiggum loop for autonomous task completion"""
    
    def __init__(self, 
                 vault_path: str,
                 prompt: str,
                 max_iterations: int = 10,
                 completion_marker: str = "TASK_COMPLETE",
                 state_file: Optional[str] = None):
        """
        Initialize Ralph Loop
        
        Args:
            vault_path: Path to Obsidian vault
            prompt: Initial prompt for Claude
            max_iterations: Maximum number of iterations before giving up
            completion_marker: String that indicates task completion
            state_file: File to track state (defaults to vault/.ralph_state.json)
        """
        self.vault_path = Path(vault_path)
        self.prompt = prompt
        self.max_iterations = max_iterations
        self.completion_marker = completion_marker
        self.state_file = Path(state_file) if state_file else self.vault_path / '.ralph_state.json'
        
        # State tracking
        self.current_iteration = 0
        self.task_complete = False
        self.last_output = ""
        
        # Setup directories
        self.state_dir = self.vault_path / '.ralph_state'
        self.state_dir.mkdir(parents=True, exist_ok=True)
        
        # Conversation history
        self.history_file = self.state_dir / 'conversation_history.md'
        self.output_file = self.state_dir / f'run_{datetime.now().strftime("%Y%m%d_%H%M%S")}.md'
    
    def load_state(self):
        """Load state from file"""
        import json
        if self.state_file.exists():
            try:
                with open(self.state_file, 'r') as f:
                    state = json.load(f)
                    self.current_iteration = state.get('iteration', 0)
                    self.task_complete = state.get('complete', False)
            except Exception as e:
                print(f"Warning: Could not load state: {e}")
    
    def save_state(self):
        """Save state to file"""
        import json
        state = {
            'iteration': self.current_iteration,
            'complete': self.task_complete,
            'prompt': self.prompt,
            'last_updated': datetime.now().isoformat()
        }
        try:
            with open(self.state_file, 'w') as f:
                json.dump(state, f, indent=2)
        except Exception as e:
            print(f"Warning: Could not save state: {e}")
    
    def check_completion(self, output: str) -> bool:
        """
        Check if task is complete based on output
        
        Strategies:
        1. Look for completion marker in output
        2. Check if task file moved to /Done folder
        3. Check for specific completion files
        """
        # Strategy 1: Check for completion marker
        if self.completion_marker in output:
            print(f"✓ Found completion marker: {self.completion_marker}")
            return True
        
        # Strategy 2: Check for completion files in vault
        done_folder = self.vault_path / 'Done'
        if done_folder.exists():
            # Check if any new files were moved to Done
            recent_files = [f for f in done_folder.iterdir() 
                          if (datetime.now().timestamp() - f.stat().st_mtime) < 300]
            if recent_files:
                print(f"✓ Found {len(recent_files)} recently completed files")
                return True
        
        # Strategy 3: Check for explicit completion file
        completion_file = self.vault_path / '.task_complete'
        if completion_file.exists():
            print("✓ Found completion file")
            return True
        
        return False
    
    def build_prompt(self) -> str:
        """Build the prompt for Claude based on current state"""
        if self.current_iteration == 0:
            # First iteration - use original prompt
            return f"""You are an autonomous AI employee working on a task. 
Your goal is to complete the following task completely and thoroughly:

{self.prompt}

IMPORTANT:
- Work through the task step by step
- Create plans in the /Plans folder if needed
- Move completed items to /Done folder
- When the task is FULLY complete, output: {self.completion_marker}
- If you need more information, check the Company_Handbook.md and Business_Goals.md
- Do not stop working until the task is complete or you hit a blocker

Start working on this task now."""
        else:
            # Subsequent iterations - include previous output
            return f"""You are continuing to work on this task:

{self.prompt}

Previous attempt output:
{self.last_output[-2000:]}  # Last 2000 chars

The task is not yet complete. Continue working on it.
Review what was done and determine what still needs to be done.

Remember: When FULLY complete, output: {self.completion_marker}

Continue working now."""
    
    def run_claude(self, prompt: str) -> str:
        """Run Claude Code with the given prompt"""
        cmd = [
            'claude',
            '--prompt', prompt
        ]
        
        # Add vault context
        if (self.vault_path / 'Company_Handbook.md').exists():
            cmd.extend(['--file', str(self.vault_path / 'Company_Handbook.md')])
        if (self.vault_path / 'Business_Goals.md').exists():
            cmd.extend(['--file', str(self.vault_path / 'Business_Goals.md')])
        
        try:
            print(f"\n{'='*60}")
            print(f"Iteration {self.current_iteration + 1}/{self.max_iterations}")
            print(f"{'='*60}\n")
            
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=600  # 10 minute timeout per iteration
            )
            
            output = result.stdout
            if result.stderr:
                print(f"stderr: {result.stderr}")
            
            return output
            
        except subprocess.TimeoutExpired:
            return "ERROR: Claude Code timed out after 10 minutes"
        except FileNotFoundError:
            return "ERROR: Claude Code not found. Please install it: npm install -g @anthropic/claude-code"
        except Exception as e:
            return f"ERROR: {str(e)}"
    
    def log_output(self, output: str):
        """Log output to file"""
        with open(self.output_file, 'a') as f:
            f.write(f"\n\n## Iteration {self.current_iteration}\n")
            f.write(f"*{datetime.now().isoformat()}*\n\n")
            f.write(output)
            f.write("\n\n---\n")
    
    def run(self):
        """Run the Ralph Loop"""
        print(f"\n{'='*60}")
        print("RALPH WIGGUM AUTONOMOUS LOOP")
        print(f"{'='*60}")
        print(f"Vault: {self.vault_path}")
        print(f"Task: {self.prompt[:100]}...")
        print(f"Max iterations: {self.max_iterations}")
        print(f"Completion marker: {self.completion_marker}")
        print(f"{'='*60}\n")
        
        # Load previous state
        self.load_state()
        
        # Main loop
        while not self.task_complete and self.current_iteration < self.max_iterations:
            # Build prompt
            prompt = self.build_prompt()
            
            # Run Claude
            output = self.run_claude(prompt)
            self.last_output = output
            
            # Log output
            self.log_output(output)
            
            # Print output (first 500 chars)
            print("\nClaude's response:")
            print(output[:500] + "..." if len(output) > 500 else output)
            
            # Check completion
            self.task_complete = self.check_completion(output)
            
            if not self.task_complete:
                self.current_iteration += 1
                self.save_state()
                
                print("\n⚠ Task not complete. Continuing...")
                time.sleep(2)  # Brief pause before next iteration
            else:
                print("\n✓ Task complete!")
        
        # Final status
        if self.task_complete:
            print(f"\n{'='*60}")
            print("✓ TASK COMPLETED SUCCESSFULLY")
            print(f"{'='*60}")
            print(f"Total iterations: {self.current_iteration + 1}")
            print(f"Output logged to: {self.output_file}")
        else:
            print(f"\n{'='*60}")
            print("⚠ MAX ITERATIONS REACHED")
            print(f"{'='*60}")
            print(f"Task may not be fully complete.")
            print(f"Review output at: {self.output_file}")
        
        # Cleanup
        self.save_state()
        
        return self.task_complete


def main():
    parser = argparse.ArgumentParser(
        description='Ralph Wiggum Loop - Keep Claude working until task is complete'
    )
    parser.add_argument('prompt', help='Task description/prompt for Claude')
    parser.add_argument('--vault', required=True, help='Path to Obsidian vault')
    parser.add_argument('--max-iterations', type=int, default=10, 
                       help='Maximum number of iterations')
    parser.add_argument('--completion-marker', default='TASK_COMPLETE',
                       help='String that indicates task completion')
    parser.add_argument('--state-file', help='Custom state file path')
    
    args = parser.parse_args()
    
    loop = RalphLoop(
        vault_path=args.vault,
        prompt=args.prompt,
        max_iterations=args.max_iterations,
        completion_marker=args.completion_marker,
        state_file=args.state_file
    )
    
    success = loop.run()
    sys.exit(0 if success else 1)


if __name__ == '__main__':
    main()
