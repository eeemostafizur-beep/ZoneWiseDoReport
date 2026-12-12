# Automated Email-to-Dashboard Pipeline Deployment Guide

## Overview

This solution automates the complete pipeline:
1. **Email Monitor** (Python) → Monitors Outlook for zone-wise sales report emails
2. **Supabase** (PostgreSQL) → Stores processed data
3. **Vercel Web App** (Next.js) → Serves interactive dashboard

---

## Prerequisites

- Microsoft 365 / Outlook Exchange account with admin access
- Azure Portal access for App Registration
- Supabase account (free tier works)
- Vercel account (free tier works)
- GitHub account (for Vercel deployment)

---

## Step 1: Azure App Registration (Microsoft Graph API)

### 1.1 Create App Registration
1. Go to [Azure Portal](https://portal.azure.com) → **Microsoft Entra ID** → **App registrations** → **New registration**
2. Name: `Zone Sales Email Monitor`
3. Supported account types: **Accounts in this organizational directory only**
4. Click **Register**

### 1.2 Configure API Permissions
1. In the app → **API permissions** → **Add a permission** → **Microsoft Graph** → **Application permissions**
2. Add these permissions:
   - `Mail.Read` (read emails from any mailbox)
   - `Mail.ReadWrite` (if you need to mark as read)
3. Click **Add permissions**
4. **Grant admin consent** for your organization (requires admin)

### 1.3 Create Client Secret
1. **Certificates & secrets** → **New client secret**
2. Description: `Email Monitor Secret`
3. Expiry: Choose appropriate (e.g., 24 months)
4. **Copy the Value immediately** - you won't see it again!

### 1.4 Note Required Values
- **Directory (tenant) ID** → `GRAPH_TENANT_ID`
- **Application (client) ID** → `GRAPH_CLIENT_ID`
- **Client Secret Value** → `GRAPH_CLIENT_SECRET`
- **Target mailbox email** → `GRAPH_USER_EMAIL` (the colleague's email who sends reports)

---

## Step 2: Supabase Setup

### 2.1 Create Project
1. Go to [Supabase](https://supabase.com) → **New Project**
2. Choose organization, name project `zone-sales-dashboard`
3. Set database password (save it!)
4. Wait for provisioning (~2 minutes)

### 2.2 Run Database Schema
1. Go to **SQL Editor** in Supabase dashboard
2. Copy contents of `supabase_schema.sql` and run it
3. Verify tables created: `sales_reports`, `zone_sales`, `item_sales`, `daily_trends`, `item_whitelist`

### 2.3 Get API Keys
1. **Settings** → **API**
2. Copy:
   - **Project URL** → `SUPABASE_URL`
   - **anon public** key → `SUPABASE_ANON_KEY`
   - **service_role** key → `SUPABASE_SERVICE_ROLE_KEY` (for email monitor)

### 2.4 Seed Whitelist (Optional)
Run this in SQL Editor to add your water purifier/filter items:
```sql
INSERT INTO item_whitelist (item_id, item_name, category) VALUES
('652323', 'Your Item Name', 'Water Purifier'),
('652375', 'Safe Way Water Strainer 24L Classic', 'Drinkit-Pure'),
('880152', 'Drinkit Pure RO+UV', 'Drinkit-Pure'),
('914598', 'Prominent Filter Stand', 'Prominent'),
('87209', 'Water Jar Pure', 'Drinkit-Pure')
ON CONFLICT (item_id) DO NOTHING;
```

---

## Step 3: Configure Email Monitor

### 3.1 Set Environment Variables
```bash
cd "D:\RFL Office Documents\Office 2026\OP\DO Report"
cp .env.example .env
```

Edit `.env` with your values:
```env
GRAPH_TENANT_ID=your-tenant-id-guid
GRAPH_CLIENT_ID=your-client-id-guid
GRAPH_CLIENT_SECRET=your-client-secret
GRAPH_USER_EMAIL=colleague@company.com
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_ANON_KEY=your-anon-key
SUPABASE_SERVICE_ROLE_KEY=your-service-role-key
SENDER_EMAIL_FILTER=colleague@company.com
POLL_INTERVAL_MINUTES=15
```

### 3.2 Test Email Monitor
```bash
# Test connections
python email_monitor.py --test

# Run once manually
python email_monitor.py --once

# Run as daemon (for production)
python email_monitor.py --daemon
```

### 3.3 Set Up as Scheduled Task (Windows)
```powershell
# Create scheduled task to run every 15 minutes
$action = New-ScheduledTaskAction -Execute "python" -Argument "email_monitor.py --once" -WorkingDirectory "D:\RFL Office Documents\Office 2026\OP\DO Report"
$trigger = New-ScheduledTaskTrigger -Once -At (Get-Date) -RepetitionInterval (New-TimeSpan -Minutes 15) -RepetitionDuration ([TimeSpan]::MaxValue)
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -DontStopOnIdleEnd
Register-ScheduledTask -TaskName "ZoneSalesEmailMonitor" -Action $action -Trigger $trigger -Settings $settings -User "SYSTEM" -RunLevel Highest -Force
```

---

## Step 4: Deploy Vercel Web App

### 4.1 Push to GitHub
```bash
cd "D:\RFL Office Documents\Office 2026\OP\DO Report\vercel_app"
git init
git add .
git commit -m "Initial commit: Zone Sales Dashboard"
# Create repo on GitHub, then:
git remote add origin https://github.com/yourusername/zone-sales-dashboard.git
git push -u origin main
```

### 4.2 Deploy to Vercel
1. Go to [Vercel](https://vercel.com) → **Add New Project**
2. Import your GitHub repository
3. Framework Preset: **Next.js** (auto-detected)
4. Add Environment Variables:
   - `NEXT_PUBLIC_SUPABASE_URL` = your Supabase URL
   - `NEXT_PUBLIC_SUPABASE_ANON_KEY` = your Supabase anon key
5. Click **Deploy**

### 4.3 Custom Domain (Optional)
- In Vercel project → **Settings** → **Domains**
- Add your custom domain

---

## Step 5: Verify End-to-End Flow

### 5.1 Send Test Email
Ask your colleague to send a test email with:
- Subject containing: "zone wise", "do report", or "sales report"
- Excel attachment (.xlsx) with "Details" sheet

### 5.2 Check Processing
```bash
# Check logs
tail -f email_monitor.log

# Check Supabase
# Go to Supabase → Table Editor → sales_reports
```

### 5.3 View Dashboard
- Visit your Vercel URL
- Select the latest report from dropdown
- Explore all tabs: Overview, Zones, Items, Trends, etc.

---

## Architecture Diagram

```
┌─────────────────┐     ┌──────────────────┐     ┌─────────────────┐
│   Outlook       │     │  Email Monitor   │     │    Supabase     │
│   (Exchange)    │────▶│  (Python/Graph)  │────▶│  (PostgreSQL)   │
└─────────────────┘     └──────────────────┘     └────────┬────────┘
                                                          │
                                                          ▼
                                                 ┌─────────────────┐
                                                 │   Vercel App    │
                                                 │   (Next.js)     │
                                                 └─────────────────┘
```

---

## Troubleshooting

### Email Monitor Issues

| Issue | Solution |
|-------|----------|
| `AADSTS700016` | App not found - check tenant ID and client ID |
| `AADSTS7000215` | Invalid client secret - regenerate secret |
| `Mail.Read` permission error | Grant admin consent in Azure Portal |
| No emails found | Check subject keywords, sender filter, lookback hours |
| Attachment download fails | Verify file extension (.xlsx/.xls), check Graph API permissions |

### Supabase Issues

| Issue | Solution |
|-------|----------|
| RLS policy blocks insert | Use service_role key for email monitor |
| Duplicate key error | File already processed (check file_hash) |
| View returns no data | Run `REFRESH MATERIALIZED VIEW` if using materialized views |

### Vercel Issues

| Issue | Solution |
|-------|----------|
| Build fails | Check Node.js version (18+), run `npm install` locally first |
| Environment variables not working | Must prefix with `NEXT_PUBLIC_` for client-side access |
| CORS errors | Supabase handles CORS automatically for anon key |

---

## Maintenance

### Update Whitelist
```sql
-- Add new item
INSERT INTO item_whitelist (item_id, item_name, category)
VALUES ('NEW_ITEM_ID', 'Item Name', 'Category')
ON CONFLICT (item_id) DO UPDATE SET item_name = EXCLUDED.item_name;

-- Deactivate item
UPDATE item_whitelist SET is_active = false WHERE item_id = 'ITEM_ID';
```

### Monitor Email Monitor
```bash
# Check scheduled task
Get-ScheduledTask -TaskName "ZoneSalesEmailMonitor"

# View logs
Get-EventLog -LogName Application -Source "ZoneSalesEmailMonitor" -Newest 20
```

### Rotate Secrets
1. Azure: Create new client secret → Update `.env` → Restart monitor
2. Supabase: Regenerate keys in Settings → API → Update both `.env` files

---

## File Structure

```
DO Report/
├── email_monitor.py          # Main email monitoring script
├── .env                      # Environment variables (create from .env.example)
├── .env.example              # Template for environment variables
├── config.json               # Item codes whitelist (for generate_report.py)
├── generate_report.py        # Flexible report generator (standalone)
├── create_dashboard.py       # HTML dashboard generator (standalone)
├── supabase_schema.sql       # Database schema
├── DEPLOYMENT_GUIDE.md       # This file
└── vercel_app/               # Next.js web application
    ├── package.json
    ├── tsconfig.json
    ├── next.config.js
    ├── tailwind.config.js
    ├── postcss.config.js
    ├── .env.example
    └── src/
        ├── app/
        │   ├── globals.css
        │   ├── layout.tsx
        │   └── page.tsx
        └── lib/
            └── supabase.ts
```

---

## Support

For issues:
1. Check `email_monitor.log` for email monitor errors
2. Check Vercel deployment logs for web app errors
3. Check Supabase logs (Dashboard → Logs) for database errors
4. Verify all environment variables are correctly set