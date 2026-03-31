# Quick Start Guide - AI Employee Silver Tier

## 1-Minute Setup (If prerequisites are met)

```bash
# Run the setup script
chmod +x setup.sh
./setup.sh

# Start the orchestrator
./start_orchestrator.sh
```

## First Time Configuration (15 minutes)

### 1. Google OAuth Setup (5 min)

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create new project → "AI Employee"
3. Enable Gmail API
4. Credentials → Create Credentials → OAuth 2.0 Client ID
5. Application type: Desktop app
6. Download JSON → Save as `~/.credentials/gmail/credentials.json`

### 2. First Authentication (5 min)

```bash
# Run Gmail watcher to authenticate
python3 src/watchers/gmail_watcher.py --vault ./AI_Employee_Vault

# Browser will open - sign in with Google
# Grant permissions
# Token will be saved automatically
```

### 3. Open Vault in Obsidian (2 min)

1. Download [Obsidian](https://obsidian.md/)
2. Open → "Open folder as vault"
3. Select `AI_Employee_Vault` folder
4. Review Dashboard.md, Company_Handbook.md, Business_Goals.md

### 4. Customize Company Handbook (3 min)

Edit `Company_Handbook.md` with your rules:
- Payment approval thresholds
- Communication guidelines
- Business priorities

## Daily Usage

### Morning Check (2 min)

1. Open Obsidian vault
2. Review Dashboard.md
3. Check `/Needs_Action` folder
4. Review `/Pending_Approval` items

### Throughout the Day

- Drop files in `Inbox/Drops/` for processing
- WhatsApp/Gmail watchers auto-detect messages
- LinkedIn drafts generated automatically

### Evening Review (5 min)

1. Check completed items in `/Done`
2. Approve/reject pending items
3. Review daily briefing (generated at 7 AM)

## Common Tasks

### Generate LinkedIn Content

```bash
# Weekly content (3 posts)
python3 src/linkedin_poster.py --vault ./AI_Employee_Vault --weekly

# Single post
python3 src/linkedin_poster.py --vault ./AI_Employee_Vault --type insight
```

### Process Emails Manually

```bash
# Trigger Claude to process emails
claude --prompt "Process all emails in Needs_Action" \
  --file AI_Employee_Vault/Company_Handbook.md
```

### Check System Status

```bash
# View logs
tail -f AI_Employee_Vault/Logs/orchestrator.log

# Check running processes
ps aux | grep -E "(gmail|whatsapp|filesystem)_watcher"
```

## Silver Tier Features Checklist

- [x] Gmail integration (auto-detect, draft replies)
- [x] WhatsApp integration (urgent message detection)
- [x] File system watcher (drop folder processing)
- [x] LinkedIn auto-posting (draft generation)
- [x] Human-in-the-loop approvals
- [x] Ralph Wiggum autonomous loop
- [x] Daily CEO briefings
- [x] Orchestrator scheduling

## Getting Help

```bash
# View README
cat README.md

# Check troubleshooting section
grep -A 10 "Troubleshooting" README.md

# View component help
python3 src/orchestrator.py --help
python3 src/watchers/gmail_watcher.py --help
```

## Next Steps

1. **Week 1**: Get comfortable with basic workflow
2. **Week 2**: Customize Company_Handbook rules
3. **Week 3**: Add more MCP servers
4. **Week 4**: Consider Gold tier upgrades (Odoo, etc.)

---

**Remember**: Start in DRY_RUN mode for safety!

```bash
export DRY_RUN=true
./start_orchestrator.sh
```
