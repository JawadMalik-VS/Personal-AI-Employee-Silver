#!/bin/bash
# Install Python Dependencies and Playwright Browsers

set -e

echo "============================================"
echo "  Installing AI Employee Dependencies"
echo "============================================"
echo ""

# Install Python packages
echo "Installing Python packages..."
pip install -r requirements.txt
echo "✓ Python packages installed"
echo ""

# Install Playwright browsers (chromium and firefox only)
echo "Installing Playwright browsers..."
echo "Note: Installing chromium and firefox only (webkit not supported on all macOS versions)"
python3 -m playwright install chromium firefox
echo "✓ Playwright browsers installed"
echo ""

echo "============================================"
echo "  Installation Complete!"
echo "============================================"
echo ""
echo "Next steps:"
echo "1. Run ./setup.sh to complete setup"
echo "2. Configure your Google OAuth credentials"
echo "3. Start the AI Employee: ./start_orchestrator.sh"
