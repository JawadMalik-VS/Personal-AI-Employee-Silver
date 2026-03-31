/**
 * Email MCP Server - Provides email capabilities via Model Context Protocol
 * Supports Gmail API for sending, drafting, and managing emails
 */

import { Server } from '@modelcontextprotocol/sdk/server/index.js';
import { StdioServerTransport } from '@modelcontextprotocol/sdk/server/stdio.js';
import {
  CallToolRequestSchema,
  ListToolsRequestSchema,
} from '@modelcontextprotocol/sdk/types.js';
import { google } from 'googleapis';
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));

// Configuration
const CREDENTIALS_PATH = process.env.GMAIL_CREDENTIALS_PATH || path.join(process.env.HOME, '.credentials/gmail/credentials.json');
const TOKEN_PATH = process.env.GMAIL_TOKEN_PATH || path.join(process.env.HOME, '.credentials/gmail/token.json');
const SCOPES = ['https://www.googleapis.com/auth/gmail.send', 'https://www.googleapis.com/auth/gmail.compose'];

// Server instance
const server = new Server(
  {
    name: 'email-mcp-server',
    version: '1.0.0',
  },
  {
    capabilities: {
      tools: {},
    },
  }
);

// Tool definitions
const TOOLS = [
  {
    name: 'send_email',
    description: 'Send an email via Gmail API',
    inputSchema: {
      type: 'object',
      properties: {
        to: { type: 'string', description: 'Recipient email address' },
        subject: { type: 'string', description: 'Email subject' },
        body: { type: 'string', description: 'Email body (plain text)' },
        html: { type: 'string', description: 'Email body (HTML, optional)' },
        attachment: { type: 'string', description: 'Path to attachment file (optional)' },
      },
      required: ['to', 'subject', 'body'],
    },
  },
  {
    name: 'create_draft',
    description: 'Create a draft email without sending',
    inputSchema: {
      type: 'object',
      properties: {
        to: { type: 'string', description: 'Recipient email address' },
        subject: { type: 'string', description: 'Email subject' },
        body: { type: 'string', description: 'Email body' },
        html: { type: 'string', description: 'HTML body (optional)' },
      },
      required: ['to', 'subject', 'body'],
    },
  },
  {
    name: 'search_emails',
    description: 'Search for emails in Gmail',
    inputSchema: {
      type: 'object',
      properties: {
        query: { type: 'string', description: 'Gmail search query' },
        maxResults: { type: 'number', description: 'Maximum results to return', default: 10 },
      },
      required: ['query'],
    },
  },
];

// OAuth2 client setup
let oauth2Client = null;

function getOAuth2Client() {
  if (oauth2Client) {
    return oauth2Client;
  }

  const credentials = JSON.parse(fs.readFileSync(CREDENTIALS_PATH, 'utf-8'));
  const { client_secret, client_id, redirect_uris } = credentials.web || credentials.installed;
  
  oauth2Client = new google.auth.OAuth2(client_id, client_secret, redirect_uris[0]);
  
  // Load existing token
  if (fs.existsSync(TOKEN_PATH)) {
    const token = JSON.parse(fs.readFileSync(TOKEN_PATH, 'utf-8'));
    oauth2Client.setCredentials(token);
  }
  
  return oauth2Client;
}

// Save token after authentication
function saveToken(token) {
  const dir = path.dirname(TOKEN_PATH);
  if (!fs.existsSync(dir)) {
    fs.mkdirSync(dir, { recursive: true });
  }
  fs.writeFileSync(TOKEN_PATH, JSON.stringify(token));
  console.error('Token saved to', TOKEN_PATH);
}

// Get authorized Gmail service
async function getGmailService() {
  const auth = getOAuth2Client();
  
  // Check if token needs refresh
  if (!auth.credentials.access_token || auth.isTokenExpiring()) {
    console.error('Token needs refresh. Please re-authenticate.');
    throw new Error('Authentication required. Please run authentication flow.');
  }
  
  return google.gmail({ version: 'v1', auth });
}

// Create email message
function createMessage(to, subject, body, html = null, attachment = null) {
  let str = `To: ${to}\n`;
  str += `Subject: ${subject}\n`;
  str += 'MIME-Version: 1.0\n';
  str += 'Content-Type: multipart/alternative; boundary="boundary"\n\n';
  str += '--boundary\n';
  str += 'Content-Type: text/plain; charset=utf-8\n\n';
  str += body;
  
  if (html) {
    str += '\n--boundary\n';
    str += 'Content-Type: text/html; charset=utf-8\n\n';
    str += html;
  }
  
  str += '\n--boundary--';
  
  const encodedMessage = Buffer.from(str).toString('base64').replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
  return { raw: encodedMessage };
}

// Tool handlers
server.setRequestHandler(ListToolsRequestSchema, async () => {
  return { tools: TOOLS };
});

server.setRequestHandler(CallToolRequestSchema, async (request) => {
  const { name, arguments: args } = request.params;
  
  try {
    switch (name) {
      case 'send_email': {
        const gmail = await getGmailService();
        const message = createMessage(args.to, args.subject, args.body, args.html, args.attachment);
        
        const response = await gmail.users.messages.send({
          userId: 'me',
          requestBody: message,
        });
        
        return {
          content: [
            {
              type: 'text',
              text: `Email sent successfully! Message ID: ${response.data.id}`,
            },
          ],
        };
      }
      
      case 'create_draft': {
        const gmail = await getGmailService();
        const message = createMessage(args.to, args.subject, args.body, args.html);
        
        const response = await gmail.users.drafts.create({
          userId: 'me',
          requestBody: {
            message: message,
          },
        });
        
        return {
          content: [
            {
              type: 'text',
              text: `Draft created successfully! Draft ID: ${response.data.id}`,
            },
          ],
        };
      }
      
      case 'search_emails': {
        const gmail = await getGmailService();
        const response = await gmail.users.messages.list({
          userId: 'me',
          q: args.query,
          maxResults: args.maxResults || 10,
        });
        
        const messages = response.data.messages || [];
        const results = [];
        
        for (const msg of messages.slice(0, 5)) {
          const fullMsg = await gmail.users.messages.get({
            userId: 'me',
            id: msg.id,
          });
          
          const headers = fullMsg.data.payload.headers;
          const subject = headers.find(h => h.name === 'Subject')?.value || 'No Subject';
          const from = headers.find(h => h.name === 'From')?.value || 'Unknown';
          const date = headers.find(h => h.name === 'Date')?.value || 'Unknown';
          
          results.push({
            id: msg.id,
            subject,
            from,
            date,
            snippet: fullMsg.data.snippet,
          });
        }
        
        return {
          content: [
            {
              type: 'text',
              text: `Found ${messages.length} emails:\n\n${results.map(r => 
                `• ${r.subject} (from: ${r.from}, date: ${r.date})`
              ).join('\n')}`,
            },
          ],
        };
      }
      
      default:
        throw new Error(`Unknown tool: ${name}`);
    }
  } catch (error) {
    return {
      content: [
        {
          type: 'text',
          text: `Error: ${error.message}`,
          isError: true,
        },
      ],
    };
  }
});

// Main function
async function main() {
  const transport = new StdioServerTransport();
  await server.connect(transport);
  console.error('Email MCP Server running on stdio');
  
  // Handle uncaught errors
  process.on('uncaughtException', (err) => {
    console.error('Uncaught Exception:', err);
  });
}

main().catch((err) => {
  console.error('Fatal error:', err);
  process.exit(1);
});
