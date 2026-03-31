#!/bin/bash
# Setup Script for AI Employee - Silver Tier
# Automates the installation and configuration process

set -e  # Exit on error

echo "============================================"
echo "  AI Employee - Silver Tier Setup"
echo "============================================"
echo ""

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Function to print colored messages
print_success() {
    echo -e "${GREEN}✓ $1${NC}"
}

print_error() {
    echo -e "${RED}✗ $1${NC}"
}

print_info() {
    echo -e "${YELLOW}ℹ $1${NC}"
}

# Check Python version
print_info "Checking Python version..."
if command -v python3 &> /dev/null; then
    PYTHON_VERSION=$(python3 --version)
    print_success "Found $PYTHON_VERSION"
else
    print_error "Python 3 not found. Please install Python 3.13 or higher."
    exit 1
fi

# Check Node.js version
print_info "Checking Node.js version..."
if command -v node &> /dev/null; then
    NODE_VERSION=$(node --version)
    print_success "Found $NODE_VERSION"
else
    print_error "Node.js not found. Please install Node.js v24 or higher."
    exit 1
fi

# Check Claude Code
print_info "Checking Claude Code..."
if command -v claude &> /dev/null; then
    CLAUDE_VERSION=$(claude --version 2>&1 || echo "Installed")
    print_success "Found Claude Code: $CLAUDE_VERSION"
else
    print_error "Claude Code not found."
    print_info "Install with: npm install -g @anthropic/claude-code"
    read -p "Continue without Claude Code? (y/n) " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        exit 1
    fi
fi

# Install Python dependencies
print_info "Installing Python dependencies..."
if [ -f "requirements.txt" ]; then
    python3 -m pip install -r requirements.txt
    print_success "Python dependencies installed"
else
    print_error "requirements.txt not found"
    exit 1
fi

# Install Playwright browsers
print_info "Installing Playwright browsers..."
# Only install chromium and firefox (webkit may not be supported on all macOS versions)
python3 -m playwright install chromium firefox
print_success "Playwright browsers installed (chromium, firefox)"
print_info "Note: webkit skipped due to platform compatibility"

# Install Node.js dependencies for MCP servers
print_info "Installing MCP server dependencies..."
if [ -d "src/mcp_servers/email-mcp" ]; then
    cd src/mcp_servers/email-mcp
    npm install
    cd ../../..
    print_success "MCP server dependencies installed"
else
    print_info "MCP server directory not found, skipping..."
fi

# Create .env file
print_info "Setting up environment file..."
if [ -f ".env.example" ]; then
    if [ ! -f ".env" ]; then
        cp .env.example .env
        print_success ".env file created"
        print_info "Please edit .env and add your API credentials"
    else
        print_info ".env already exists, skipping..."
    fi
else
    print_error ".env.example not found"
fi

# Create credentials directory
print_info "Setting up credentials directory..."
mkdir -p ~/.credentials/gmail
print_success "Credentials directory created"

# Setup vault structure
print_info "Verifying vault structure..."
VAULT_DIR="AI_Employee_Vault"
if [ -d "$VAULT_DIR" ]; then
    print_success "Vault directory exists"
    
    # Check required files
    REQUIRED_FILES=("Dashboard.md" "Company_Handbook.md" "Business_Goals.md")
    for file in "${REQUIRED_FILES[@]}"; do
        if [ -f "$VAULT_DIR/$file" ]; then
            print_success "  ✓ $file"
        else
            print_error "  ✗ $file missing"
        fi
    done
    
    # Check required directories
    REQUIRED_DIRS=("Inbox" "Needs_Action" "Done" "Plans" "Pending_Approval" "Approved" "Logs")
    for dir in "${REQUIRED_DIRS[@]}"; do
        if [ -d "$VAULT_DIR/$dir" ]; then
            print_success "  ✓ $dir/"
        else
            print_info "  Creating $dir/"
            mkdir -p "$VAULT_DIR/$dir"
        fi
    done
else
    print_error "Vault directory not found!"
    exit 1
fi

# Make scripts executable
print_info "Making scripts executable..."
chmod +x scripts/*.py 2>/dev/null || true
chmod +x start_*.sh 2>/dev/null || true
print_success "Scripts configured"

# Final instructions
echo ""
echo "============================================"
echo "  Setup Complete!"
echo "============================================"
echo ""
print_info "Next steps:"
echo ""
echo "1. Configure your credentials:"
echo "   - Edit .env file with your API keys"
echo "   - Add Google OAuth credentials to ~/.credentials/gmail/"
echo ""
echo "2. Open the vault in Obsidian:"
echo "   - Install Obsidian: https://obsidian.md/"
echo "   - Open folder: $(pwd)/AI_Employee_Vault"
echo ""
echo "3. Start the AI Employee:"
echo "   ./start_orchestrator.sh"
echo "   or"
echo "   python3 src/orchestrator.py --vault ./AI_Employee_Vault"
echo ""
echo "4. Generate LinkedIn content:"
echo "   python3 src/linkedin_poster.py --vault ./AI_Employee_Vault --weekly"
echo ""
echo "============================================"
echo ""
print_success "Ready to start your AI Employee!"
