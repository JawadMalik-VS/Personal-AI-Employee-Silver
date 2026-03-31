#!/bin/bash
# Start All Watchers
# Starts Gmail, WhatsApp, and File System watchers

set -e

VAULT_PATH="${1:-./AI_Employee_Vault}"

echo "============================================"
echo "  Starting All Watchers"
echo "============================================"
echo ""
echo "Vault: $VAULT_PATH"
echo ""

# Function to start a watcher in background
start_watcher() {
    local name=$1
    local script=$2
    local interval=$3
    
    echo "Starting $name watcher (interval: ${interval}s)..."
    python3 "$script" --vault "$VAULT_PATH" --interval "$interval" &
    local pid=$!
    echo "  → $name started (PID: $pid)"
    echo $pid > "/tmp/${name}_watcher.pid"
}

# Start watchers
start_watcher "gmail" "src/watchers/gmail_watcher.py" 120
sleep 2

start_watcher "whatsapp" "src/watchers/whatsapp_watcher.py" 60
sleep 2

start_watcher "filesystem" "src/watchers/filesystem_watcher.py" 30

echo ""
echo "============================================"
echo "  All Watchers Started"
echo "============================================"
echo ""
echo "Running watchers:"
echo "  - Gmail Watcher"
echo "  - WhatsApp Watcher"
echo "  - File System Watcher"
echo ""
echo "Press Ctrl+C to stop all watchers"
echo ""

# Wait for all background processes
wait
