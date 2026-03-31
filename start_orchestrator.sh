#!/bin/bash
# Start the AI Employee Orchestrator
# This script starts the main orchestrator process

set -e

VAULT_PATH="${1:-./AI_Employee_Vault}"

echo "============================================"
echo "  Starting AI Employee Orchestrator"
echo "============================================"
echo ""
echo "Vault: $VAULT_PATH"
echo ""

# Check if vault exists
if [ ! -d "$VAULT_PATH" ]; then
    echo "Error: Vault directory not found: $VAULT_PATH"
    exit 1
fi

# Check for required files
if [ ! -f "$VAULT_PATH/Company_Handbook.md" ]; then
    echo "Warning: Company_Handbook.md not found"
fi

if [ ! -f "$VAULT_PATH/Business_Goals.md" ]; then
    echo "Warning: Business_Goals.md not found"
fi

# Start orchestrator
echo "Starting orchestrator..."
echo "Press Ctrl+C to stop"
echo ""

python3 src/orchestrator.py --vault "$VAULT_PATH"
