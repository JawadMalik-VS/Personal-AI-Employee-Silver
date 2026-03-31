# Personal AI Employee - Silver Tier

> **Your life and business on autopilot. Local-first, agent-driven, human-in-the-loop.**

A comprehensive autonomous AI agent system that proactively manages your personal and business affairs 24/7 using Claude Code as the reasoning engine and Obsidian as the knowledge base and dashboard.

## 🎯 Silver Tier Achievements

This implementation meets all **Silver Tier** requirements:

- ✅ Obsidian vault with Dashboard.md, Company_Handbook.md, and Business_Goals.md
- ✅ Gmail Watcher script with OAuth integration
- ✅ WhatsApp Watcher script using Playwright
- ✅ File System Watcher for local file drops
- ✅ Claude Code reasoning loop that creates Plan.md files
- ✅ LinkedIn auto-posting functionality (draft-only, requires approval)
- ✅ Human-in-the-loop approval workflow
- ✅ Basic scheduling via orchestrator
- ✅ All AI functionality implemented as Agent Skills

## 📋 Table of Contents

- [Quick Start](#quick-start)
- [Architecture Overview](#architecture-overview)
- [Installation](#installation)
- [Configuration](#configuration)
- [Usage](#usage)
- [Component Details](#component-details)
- [Security](#security)
- [Troubleshooting](#troubleshooting)
- [Next Steps](#next-steps)

## 🚀 Quick Start

### Prerequisites Check

```bash
# Check Python version (need 3.13+)
python --version

# Check Node.js version (need v24+)
node --version

# Check Claude Code
claude --version
```

### 5-Minute Setup

```bash
# 1. Install Python dependencies
pip install -r requirements.txt

# 2. Install Playwright browsers
playwright install

# 3. Install MCP server dependencies
cd src/mcp_servers/email-mcp
npm install
cd ../../..

# 4. Copy environment template
cp .env.example .env
# Edit .env with your credentials

# 5. Start the orchestrator
python src/orchestrator.py --vault ./AI_Employee_Vault
```

## 🏗️ Architecture Overview

```
┌─────────────────────────────────────────────────────────┐
│                 EXTERNAL SOURCES                        │
│   Gmail  │  WhatsApp  │  File System  │  LinkedIn      │
└─────┬────┴─────┬──────┴───────┬───────┴───────┬────────┘
      │          │              │               │
      ▼          ▼              ▼               ▼
┌─────────────────────────────────────────────────────────┐
│              PERCEPTION LAYER (Watchers)                │
│  GmailWatcher │ WhatsAppWatcher │ FileSystemWatcher     │
└────────────────────────┬────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────┐
│              OBSIDIAN VAULT (Memory/GUI)                │
│  /Needs_Action  │  /Plans  │  /Done  │  Dashboard.md   │
│  /Pending_Approval  │  /Approved  │  Company_Handbook  │
└────────────────────────┬────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────┐
│              REASONING LAYER (Claude Code)              │
│         Read → Think → Plan → Write → Approve           │
└────────────────────────┬────────────────────────────────┘
                         │
              ┌──────────┴──────────┐
              ▼                     ▼
┌─────────────────────┐   ┌─────────────────────┐
│  HUMAN-IN-THE-LOOP  │   │   ACTION LAYER      │
│  Review & Approve   │   │   MCP Servers       │
└─────────────────────┘   │   Email │ LinkedIn  │
                          └─────────────────────┘
```

## 📦 Installation

### Step 1: Install Required Software

#### Python Dependencies

```bash
pip install -r requirements.txt
```

#### Node.js Dependencies (for MCP servers)

```bash
cd src/mcp_servers/email-mcp
npm install
cd ../../..
```

#### Playwright Browsers

```bash
playwright install
```

### Step 2: Verify Claude Code Installation

```bash
# Install Claude Code if not already installed
npm install -g @anthropic/claude-code

# Verify installation
claude --version
```

### Step 3: Setup Obsidian Vault

The vault structure is already created in `./AI_Employee_Vault/`. Open it in Obsidian:

1. Install [Obsidian](https://obsidian.md/) (v1.10.6+)
2. Open Obsidian → "Open folder as vault"
3. Select the `AI_Employee_Vault` folder

### Step 4: Configure Google OAuth (for Gmail)

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project
3. Enable Gmail API
4. Create OAuth 2.0 credentials (Desktop app)
5. Download credentials JSON
6. Save to `~/.credentials/gmail/credentials.json`

### Step 5: Environment Configuration

```bash
# Copy the example environment file
cp .env.example .env

# Edit with your values
nano .env  # or use your preferred editor
```

Required environment variables:
- `GMAIL_CLIENT_ID` - From Google Cloud Console
- `GMAIL_CLIENT_SECRET` - From Google Cloud Console
- `VAULT_PATH` - Absolute path to your vault

## ⚙️ Configuration

### Orchestrator Configuration

Edit `.orchestrator_config.json` in your vault:

```json
{
  "claude_model": "claude-3-5-sonnet-20241022",
  "max_iterations": 10,
  "auto_approve_threshold": 50.0,
  "watchers": {
    "gmail": {"enabled": true, "interval": 120},
    "whatsapp": {"enabled": true, "interval": 60},
    "filesystem": {"enabled": true, "interval": 30}
  },
  "schedules": {
    "daily_briefing": {"time": "07:00", "enabled": true},
    "weekly_audit": {"day": "sunday", "time": "22:00", "enabled": true}
  }
}
```

### MCP Server Configuration

Edit `.claude/mcp.json`:

```json
{
  "mcpServers": {
    "email": {
      "command": "node",
      "args": ["/absolute/path/to/src/mcp_servers/email-mcp/index.js"],
      "env": {
        "GMAIL_CREDENTIALS_PATH": "/path/to/credentials.json"
      }
    }
  }
}
```

## 🎮 Usage

### Starting the System

#### Option 1: Start Full Orchestrator

```bash
python src/orchestrator.py --vault ./AI_Employee_Vault
```

This starts:
- All enabled watchers
- Continuous monitoring of Needs_Action folder
- Scheduled tasks (briefings, audits)
- Approval workflow processing

#### Option 2: Start Individual Watchers

```bash
# Gmail Watcher
python src/watchers/gmail_watcher.py --vault ./AI_Employee_Vault --interval 120

# WhatsApp Watcher
python src/watchers/whatsapp_watcher.py --vault ./AI_Employee_Vault --interval 60

# File System Watcher
python src/watchers/filesystem_watcher.py --vault ./AI_Employee_Vault
```

#### Option 3: Run Ralph Wiggum Loop (Autonomous Tasks)

```bash
# Process all files in Needs_Action autonomously
python scripts/ralph_loop.py "Process all files in Needs_Action folder" \
  --vault ./AI_Employee_Vault \
  --max-iterations 10
```

### Generating LinkedIn Content

```bash
# Create a single post
python src/linkedin_poster.py --vault ./AI_Employee_Vault --type insight

# Generate weekly content (3 posts)
python src/linkedin_poster.py --vault ./AI_Employee_Vault --weekly
```

### Manual Claude Code Integration

```bash
# Open Claude Code in vault context
cd AI_Employee_Vault
claude

# Process Needs_Action folder
claude --prompt "Review and process all files in Needs_Action folder" \
  --file Company_Handbook.md \
  --file Business_Goals.md
```

## 📁 Vault Structure

```
AI_Employee_Vault/
├── Dashboard.md              # Main status dashboard
├── Company_Handbook.md       # Rules of engagement
├── Business_Goals.md         # Q1 2026 objectives
├── Inbox/                    # Incoming items
│   └── Drops/               # File drop location
├── Needs_Action/            # Items requiring action
├── Plans/                   # Action plans
├── Pending_Approval/        # Awaiting human approval
├── Approved/                # Approved actions
├── Rejected/                # Rejected actions
├── Done/                    # Completed items
├── Logs/                    # System logs
├── Briefings/               # CEO briefings
├── Social/                  # Social media content
│   └── LinkedIn/
│       ├── Drafts/
│       ├── Scheduled/
│       └── Published/
└── Accounting/              # Financial records
```

## 🔧 Component Details

### Watchers

Watchers are lightweight Python scripts that monitor external sources:

| Watcher | Purpose | Interval | Approval Required |
|---------|---------|----------|-------------------|
| Gmail | Monitor emails | 2 min | For replies |
| WhatsApp | Monitor messages | 1 min | For replies |
| FileSystem | Monitor drops | 30 sec | For actions |

### Human-in-the-Loop Workflow

1. **Detection**: Watcher creates file in `/Needs_Action`
2. **Processing**: Claude creates plan in `/Plans`
3. **Approval**: For sensitive actions, file created in `/Pending_Approval`
4. **Review**: Human moves file to `/Approved` or `/Rejected`
5. **Action**: MCP server executes approved action
6. **Completion**: File moved to `/Done`

### Approval Thresholds

| Action | Auto-Approve | Require Approval |
|--------|-------------|------------------|
| Email replies | Known contacts | New contacts, bulk |
| Payments | < $50 recurring | All new, > $100 |
| LinkedIn posts | Never | All posts |
| File operations | Create/read | Delete/move outside |

## 🔒 Security

### Credential Management

```bash
# NEVER commit credentials
# Store in ~/.credentials/ directory
# Use environment variables
# Rotate monthly
```

### Dry Run Mode

For safe development:

```bash
export DRY_RUN=true
python src/orchestrator.py --vault ./AI_Employee_Vault
```

### Audit Logging

All actions are logged to:
```
AI_Employee_Vault/Logs/YYYY-MM-DD.json
```

Log entry format:
```json
{
  "timestamp": "2026-01-07T10:30:00Z",
  "action_type": "email_send",
  "actor": "claude_code",
  "target": "client@example.com",
  "approval_status": "approved",
  "approved_by": "human",
  "result": "success"
}
```

## 🐛 Troubleshooting

### Common Issues

#### Claude Code not found

```bash
# Install globally
npm install -g @anthropic/claude-code

# Verify PATH
which claude
```

#### Gmail API authentication fails

```bash
# Check credentials file exists
ls -la ~/.credentials/gmail/credentials.json

# Delete old token and re-authenticate
rm ~/.credentials/gmail/token.json
python src/watchers/gmail_watcher.py --vault ./AI_Employee_Vault
```

#### WhatsApp Watcher not detecting messages

```bash
# Ensure Playwright is installed
playwright install

# Run in non-headless mode for debugging
python src/watchers/whatsapp_watcher.py --vault ./AI_Employee_Vault --no-headless

# Manually scan WhatsApp Web once to establish session
```

#### Watchers keep stopping

Use a process manager:

```bash
# Install PM2
npm install -g pm2

# Start watchers with auto-restart
pm2 start src/watchers/gmail_watcher.py --interpreter python3 --name gmail
pm2 start src/watchers/whatsapp_watcher.py --interpreter python3 --name whatsapp
pm2 start src/orchestrator.py --interpreter python3 --name orchestrator

# Save configuration
pm2 save

# Setup startup
pm2 startup
```

### Getting Help

Check logs:
```bash
tail -f AI_Employee_Vault/Logs/orchestrator.log
```

## 📈 Next Steps

### Gold Tier Upgrades

To advance to Gold Tier:

1. **Odoo Integration**: Set up Odoo Community Edition
2. **Multiple MCP Servers**: Add browser, calendar, payment MCPs
3. **Weekly Business Audit**: Implement full CEO briefing
4. **Error Recovery**: Add graceful degradation
5. **Comprehensive Logging**: 90-day audit trail

### Platinum Tier (Production)

1. **Cloud Deployment**: Deploy to Oracle/AWS VM
2. **Cloud-Local Split**: Cloud for drafts, Local for approvals
3. **Vault Sync**: Git-based synchronization
4. **Always-On**: 24/7 operation with health monitoring
5. **Odoo Cloud**: Self-hosted Odoo on cloud VM

## 📚 Resources

- [Claude Code Documentation](https://agentfactory.panaversity.org/docs/AI-Tool-Landscape/claude-code-features-and-workflows)
- [Obsidian Help](https://help.obsidian.md/)
- [MCP Quickstart](https://modelcontextprotocol.io/quickstart)
- [Gmail API Setup](https://developers.google.com/gmail/api/quickstart)
- [Playwright Docs](https://playwright.dev/python/docs/intro)

##  Contributing

This is a hackathon project. Feel free to:
- Fork and enhance
- Add new watchers
- Improve MCP servers
- Share your templates

## 📄 License

MIT License - See LICENSE file for details

---

**Built for the Personal AI Employee Hackathon 2026**

*Your Digital FTE working 24/7*
