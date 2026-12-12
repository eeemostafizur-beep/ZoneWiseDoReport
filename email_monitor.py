#!/usr/bin/env python
"""
Email Monitor for Zone-wise Sales Reports
- Monitors Outlook for emails matching subject keywords
- Downloads Excel attachments
- Processes and uploads to Supabase
- Runs as scheduled task or daemon
"""

import os
import sys
import json
import time
import logging
import hashlib
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Dict, Optional, Tuple

import requests
import pandas as pd
from openpyxl import load_workbook
from supabase import create_client, Client
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# ─── Configuration ───
GRAPH_CONFIG = {
    "tenant_id": os.getenv("GRAPH_TENANT_ID"),
    "client_id": os.getenv("GRAPH_CLIENT_ID"),
    "client_secret": os.getenv("GRAPH_CLIENT_SECRET"),
    "user_email": os.getenv("GRAPH_USER_EMAIL"),  # The mailbox to monitor
}

SUPABASE_CONFIG = {
    "url": os.getenv("SUPABASE_URL"),
    "key": os.getenv("SUPABASE_ANON_KEY"),
}

MONITOR_CONFIG = {
    "subject_keywords": ["zone wise", "zone-wise", "do report", "sales report", "zone sales"],
    "sender_filter": os.getenv("SENDER_EMAIL_FILTER", ""),  # Optional: specific sender
    "attachment_extensions": [".xlsx", ".xls"],
    "processed_emails_file": "processed_emails.json",
    "download_dir": "downloaded_reports",
    "poll_interval_minutes": 15,
    "lookback_hours": 24,
}

# ─── Logging Setup ───
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[
        logging.FileHandler("email_monitor.log"),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)


class GraphAPIClient:
    """Microsoft Graph API client for Outlook access"""

    def __init__(self, config: Dict):
        self.config = config
        self.access_token = None
        self.token_expires = 0

    def get_token(self) -> str:
        """Get OAuth2 access token using client credentials flow"""
        if self.access_token and time.time() < self.token_expires - 60:
            return self.access_token

        url = f"https://login.microsoftonline.com/{self.config['tenant_id']}/oauth2/v2.0/token"
        data = {
            "client_id": self.config["client_id"],
            "client_secret": self.config["client_secret"],
            "scope": "https://graph.microsoft.com/.default",
            "grant_type": "client_credentials"
        }

        response = requests.post(url, data=data)
        response.raise_for_status()
        token_data = response.json()

        self.access_token = token_data["access_token"]
        self.token_expires = time.time() + token_data["expires_in"]
        return self.access_token

    def get_headers(self) -> Dict:
        return {
            "Authorization": f"Bearer {self.get_token()}",
            "Content-Type": "application/json"
        }

    def search_emails(self, lookback_hours: int = 24, sender_filter: str = "") -> List[Dict]:
        """Search for emails matching criteria"""
        # Calculate time filter
        start_time = (datetime.utcnow() - timedelta(hours=lookback_hours)).isoformat() + "Z"

        # Build filter query
        filter_parts = [f"receivedDateTime ge {start_time}"]
        if sender_filter:
            filter_parts.append(f"from/emailAddress/address eq '{sender_filter}'")

        # Add subject keyword filters (OR logic)
        subject_filters = " or ".join([f"contains(subject, '{kw}')" for kw in MONITOR_CONFIG["subject_keywords"]])
        filter_parts.append(f"({subject_filters})")
        filter_parts.append("hasAttachments eq true")

        filter_query = " and ".join(filter_parts)

        url = f"https://graph.microsoft.com/v1.0/users/{self.config['user_email']}/messages"
        params = {
            "$filter": filter_query,
            "$select": "id,subject,from,receivedDateTime,hasAttachments,attachments",
            "$orderby": "receivedDateTime desc",
            "$top": 50
        }

        response = requests.get(url, headers=self.get_headers(), params=params)
        response.raise_for_status()
        return response.json().get("value", [])

    def download_attachment(self, message_id: str, attachment_id: str, save_path: Path) -> bool:
        """Download email attachment"""
        url = f"https://graph.microsoft.com/v1.0/users/{self.config['user_email']}/messages/{message_id}/attachments/{attachment_id}/$value"

        response = requests.get(url, headers=self.get_headers(), stream=True)
        if response.status_code == 200:
            save_path.parent.mkdir(parents=True, exist_ok=True)
            with open(save_path, "wb") as f:
                for chunk in response.iter_content(chunk_size=8192):
                    f.write(chunk)
            logger.info(f"Downloaded attachment to {save_path}")
            return True
        else:
            logger.error(f"Failed to download attachment: {response.status_code}")
            return False


class SupabaseManager:
    """Manage Supabase database operations"""

    def __init__(self, config: Dict):
        self.client: Client = create_client(config["url"], config["key"])
        self._ensure_tables()

    def _ensure_tables(self):
        """Ensure required tables exist (run once via SQL)"""
        # Tables are created via Supabase dashboard or migration
        # This just verifies connection
        try:
            self.client.table("sales_reports").select("id").limit(1).execute()
            logger.info("Supabase connection verified")
        except Exception as e:
            logger.warning(f"Supabase tables may need creation: {e}")

    def upsert_report(self, report_data: Dict) -> Optional[str]:
        """Insert or update a sales report record"""
        try:
            # Check if report already exists (by file_hash)
            existing = self.client.table("sales_reports").select("id").eq("file_hash", report_data["file_hash"]).execute()

            if existing.data:
                # Update existing
                result = self.client.table("sales_reports").update(report_data).eq("file_hash", report_data["file_hash"]).execute()
                logger.info(f"Updated existing report: {report_data['file_hash'][:8]}")
                return result.data[0]["id"]
            else:
                # Insert new
                result = self.client.table("sales_reports").insert(report_data).execute()
                logger.info(f"Inserted new report: {report_data['file_hash'][:8]}")
                return result.data[0]["id"]
        except Exception as e:
            logger.error(f"Failed to upsert report: {e}")
            return None

    def upsert_zone_data(self, report_id: str, zone_data: List[Dict]):
        """Insert zone-wise sales data"""
        try:
            # Delete existing zone data for this report
            self.client.table("zone_sales").delete().eq("report_id", report_id).execute()

            # Insert new zone data
            records = [{"report_id": report_id, **row} for row in zone_data]
            if records:
                self.client.table("zone_sales").insert(records).execute()
                logger.info(f"Inserted {len(records)} zone records")
        except Exception as e:
            logger.error(f"Failed to upsert zone data: {e}")

    def upsert_item_data(self, report_id: str, item_data: List[Dict]):
        """Insert item-wise sales data"""
        try:
            self.client.table("item_sales").delete().eq("report_id", report_id).execute()

            records = [{"report_id": report_id, **row} for row in item_data]
            if records:
                self.client.table("item_sales").insert(records).execute()
                logger.info(f"Inserted {len(records)} item records")
        except Exception as e:
            logger.error(f"Failed to upsert item data: {e}")

    def upsert_daily_trend(self, report_id: str, daily_data: List[Dict]):
        """Insert daily trend data"""
        try:
            self.client.table("daily_trends").delete().eq("report_id", report_id).execute()

            records = [{"report_id": report_id, **row} for row in daily_data]
            if records:
                self.client.table("daily_trends").insert(records).execute()
                logger.info(f"Inserted {len(records)} daily trend records")
        except Exception as e:
            logger.error(f"Failed to upsert daily trend: {e}")


class ReportProcessor:
    """Process Excel reports and extract structured data"""

    def __init__(self):
        self.item_codes_whitelist = self._load_whitelist()

    def _load_whitelist(self) -> set:
        """Load item codes whitelist from config.json"""
        try:
            with open("config.json", "r") as f:
                config = json.load(f)
            return set(str(code) for code in config.get("item_codes_whitelist", []))
        except Exception:
            logger.warning("Could not load config.json, processing all items")
            return set()

    def compute_file_hash(self, filepath: Path) -> str:
        """Compute SHA256 hash of file"""
        hasher = hashlib.sha256()
        with open(filepath, "rb") as f:
            for chunk in iter(lambda: f.read(4096), b""):
                hasher.update(chunk)
        return hasher.hexdigest()

    def extract_report_metadata(self, filepath: Path) -> Dict:
        """Extract metadata from the report"""
        wb = load_workbook(filepath, read_only=True, data_only=True)

        # Try to find date from sheet names or content
        report_date = datetime.now().date()
        for sheet_name in wb.sheetnames:
            ws = wb[sheet_name]
            for row in ws.iter_rows(min_row=1, max_row=min(10, ws.max_row), values_only=True):
                for cell in row:
                    if isinstance(cell, datetime):
                        report_date = cell.date()
                        break

        wb.close()
        return {
            "filename": filepath.name,
            "report_date": report_date.isoformat(),
            "file_hash": self.compute_file_hash(filepath),
            "processed_at": datetime.utcnow().isoformat()
        }

    def process_excel(self, filepath: Path) -> Tuple[Dict, List[Dict], List[Dict], List[Dict]]:
        """Process Excel file and extract all structured data"""
        logger.info(f"Processing {filepath}")

        # Read the Details sheet (transactional data)
        try:
            df = pd.read_excel(filepath, sheet_name="Details")
        except Exception as e:
            logger.error(f"Could not read Details sheet: {e}")
            # Try first sheet
            df = pd.read_excel(filepath, sheet_name=0)

        # Standardize column names
        df.columns = [c.strip().upper().replace(" ", "_") for c in df.columns]

        # Column mapping (from our previous analysis)
        col_map = {
            "SALES_ZONE": ["SALES_ZONE", "ZONE", "SALES_ZONE_NAME"],
            "ITEM_ID": ["ITEM_ID", "ITEMID", "ITEM_CODE", "CODE"],
            "ITEM_NAME": ["ITEM_NAME", "ITEMNAME", "DESCRIPTION", "PRODUCT_NAME"],
            "ITEM_GROUP": ["ITEM_GROUP", "ITEMGROUP", "GROUP"],
            "CATEGORY": ["CATEGORY", "CAT"],
            "SELLING_GROUP": ["SELLING_GROUP", "SELLINGGROUP", "SG"],
            "TOTAL_NET_DO": ["TOTAL_NET_DO", "NET_DO", "DO_QTY", "QUANTITY", "NET_DO_QTY"],
            "DO_DATE": ["DO_DATE", "DATE", "DO_DATE", "TRANSACTION_DATE"],
            "DIST_NAME": ["DIST_NAME", "DISTRIBUTOR_NAME", "DISTRIBUTOR"],
            "DIST_CODE": ["DIST_CODE", "DISTRIBUTOR_CODE", "DIST_ID"],
        }

        # Find actual column names
        actual_cols = {}
        for standard, candidates in col_map.items():
            for c in candidates:
                if c in df.columns:
                    actual_cols[standard] = c
                    break

        logger.info(f"Mapped columns: {actual_cols}")

        # Filter by whitelist if configured
        if self.item_codes_whitelist and "ITEM_ID" in actual_cols:
            original_len = len(df)
            df["ITEM_ID_STR"] = df[actual_cols["ITEM_ID"]].astype(str)
            df = df[df["ITEM_ID_STR"].isin(self.item_codes_whitelist)]
            logger.info(f"Filtered from {original_len} to {len(df)} rows using whitelist")

        # ─── Zone Sales Data ───
        zone_sales = []
        if "SALES_ZONE" in actual_cols and "TOTAL_NET_DO" in actual_cols:
            zone_df = df.groupby(actual_cols["SALES_ZONE"])[actual_cols["TOTAL_NET_DO"]].sum().reset_index()
            zone_df.columns = ["sales_zone", "total_net_do"]
            zone_df["total_net_do"] = zone_df["total_net_do"].round(3)
            zone_sales = zone_df.to_dict("records")

        # ─── Item Sales Data ───
        item_sales = []
        item_cols = ["ITEM_ID", "ITEM_NAME", "ITEM_GROUP", "CATEGORY", "SELLING_GROUP"]
        if all(c in actual_cols for c in ["ITEM_ID", "TOTAL_NET_DO"]):
            item_df = df.groupby([actual_cols[c] for c in item_cols if c in actual_cols])[actual_cols["TOTAL_NET_DO"]].sum().reset_index()
            item_df.columns = [c.lower() for c in item_cols if c in actual_cols] + ["total_net_do"]
            item_df["total_net_do"] = item_df["total_net_do"].round(3)
            item_sales = item_df.to_dict("records")

        # ─── Daily Trend Data ───
        daily_trends = []
        if "DO_DATE" in actual_cols and "TOTAL_NET_DO" in actual_cols:
            df[actual_cols["DO_DATE"]] = pd.to_datetime(df[actual_cols["DO_DATE"]], errors="coerce")
            daily_df = df.groupby(df[actual_cols["DO_DATE"]].dt.date)[actual_cols["TOTAL_NET_DO"]].sum().reset_index()
            daily_df.columns = ["trend_date", "total_net_do"]
            daily_df["total_net_do"] = daily_df["total_net_do"].round(3)
            daily_df["trend_date"] = daily_df["trend_date"].astype(str)
            daily_trends = daily_df.to_dict("records")

        # ─── Report Metadata ───
        metadata = self.extract_report_metadata(filepath)
        metadata.update({
            "total_records": len(df),
            "total_net_do": df[actual_cols.get("TOTAL_NET_DO", "")].sum() if "TOTAL_NET_DO" in actual_cols else 0,
            "unique_zones": df[actual_cols["SALES_ZONE"]].nunique() if "SALES_ZONE" in actual_cols else 0,
            "unique_items": df[actual_cols["ITEM_ID"]].nunique() if "ITEM_ID" in actual_cols else 0,
        })

        return metadata, zone_sales, item_sales, daily_trends


class EmailMonitor:
    """Main email monitoring orchestration"""

    def __init__(self):
        self.graph = GraphAPIClient(GRAPH_CONFIG)
        self.supabase = SupabaseManager(SUPABASE_CONFIG)
        self.processor = ReportProcessor()
        self.processed_emails = self._load_processed_emails()

    def _load_processed_emails(self) -> set:
        """Load set of already processed email IDs"""
        try:
            with open(MONITOR_CONFIG["processed_emails_file"], "r") as f:
                return set(json.load(f))
        except FileNotFoundError:
            return set()

    def _save_processed_emails(self):
        """Save processed email IDs"""
        with open(MONITOR_CONFIG["processed_emails_file"], "w") as f:
            json.dump(list(self.processed_emails), f)

    def run_once(self) -> int:
        """Run one monitoring cycle"""
        logger.info("Starting email monitoring cycle...")

        try:
            emails = self.graph.search_emails(
                lookback_hours=MONITOR_CONFIG["lookback_hours"],
                sender_filter=MONITOR_CONFIG["sender_filter"]
            )

            logger.info(f"Found {len(emails)} matching emails")

            processed_count = 0
            for email in emails:
                email_id = email["id"]

                if email_id in self.processed_emails:
                    continue

                logger.info(f"Processing email: {email['subject']} from {email['from']['emailAddress']['address']}")

                # Download attachments
                attachments = email.get("attachments", [])
                for att in attachments:
                    if any(att["name"].lower().endswith(ext) for ext in MONITOR_CONFIG["attachment_extensions"]):
                        # Create unique filename
                        timestamp = datetime.fromisoformat(email["receivedDateTime"].replace("Z", "+00:00")).strftime("%Y%m%d_%H%M%S")
                        safe_name = f"{timestamp}_{att['name']}"
                        save_path = Path(MONITOR_CONFIG["download_dir"]) / safe_name

                        if self.graph.download_attachment(email_id, att["id"], save_path):
                            # Process the report
                            metadata, zone_sales, item_sales, daily_trends = self.processor.process_excel(save_path)

                            # Add email metadata
                            metadata["email_subject"] = email["subject"]
                            metadata["email_from"] = email["from"]["emailAddress"]["address"]
                            metadata["email_received"] = email["receivedDateTime"]

                            # Upload to Supabase
                            report_id = self.supabase.upsert_report(metadata)
                            if report_id:
                                self.supabase.upsert_zone_data(report_id, zone_sales)
                                self.supabase.upsert_item_data(report_id, item_sales)
                                self.supabase.upsert_daily_trend(report_id, daily_trends)
                                logger.info(f"Successfully processed and uploaded report: {report_id}")

                            processed_count += 1

                # Mark as processed
                self.processed_emails.add(email_id)

            self._save_processed_emails()
            logger.info(f"Cycle complete. Processed {processed_count} new reports.")
            return processed_count

        except Exception as e:
            logger.error(f"Error in monitoring cycle: {e}", exc_info=True)
            return 0

    def run_daemon(self):
        """Run continuous monitoring daemon"""
        logger.info("Starting email monitor daemon...")
        logger.info(f"Poll interval: {MONITOR_CONFIG['poll_interval_minutes']} minutes")

        while True:
            try:
                self.run_once()
            except KeyboardInterrupt:
                logger.info("Shutting down...")
                break
            except Exception as e:
                logger.error(f"Daemon error: {e}", excinfo=True)

            time.sleep(MONITOR_CONFIG["poll_interval_minutes"] * 60)


def main():
    """Main entry point"""
    import argparse

    parser = argparse.ArgumentParser(description="Email Monitor for Zone-wise Sales Reports")
    parser.add_argument("--once", action="store_true", help="Run once and exit")
    parser.add_argument("--daemon", action="store_true", help="Run as continuous daemon")
    parser.add_argument("--test", action="store_true", help="Test connections only")

    args = parser.parse_args()

    # Validate config
    missing = [k for k, v in GRAPH_CONFIG.items() if not v]
    if missing:
        logger.error(f"Missing Graph config: {missing}")
        logger.error("Set environment variables: GRAPH_TENANT_ID, GRAPH_CLIENT_ID, GRAPH_CLIENT_SECRET, GRAPH_USER_EMAIL")
        return 1

    missing = [k for k, v in SUPABASE_CONFIG.items() if not v]
    if missing:
        logger.error(f"Missing Supabase config: {missing}")
        logger.error("Set environment variables: SUPABASE_URL, SUPABASE_ANON_KEY")
        return 1

    monitor = EmailMonitor()

    if args.test:
        logger.info("Testing connections...")
        # Test Graph
        try:
            emails = monitor.graph.search_emails(lookback_hours=1)
            logger.info(f"Graph API OK - found {len(emails)} recent emails")
        except Exception as e:
            logger.error(f"Graph API failed: {e}")
            return 1

        # Test Supabase
        try:
            monitor.supabase.client.table("sales_reports").select("id").limit(1).execute()
            logger.info("Supabase OK")
        except Exception as e:
            logger.error(f"Supabase failed: {e}")
            return 1

        logger.info("All connections OK!")
        return 0

    if args.once:
        return 0 if monitor.run_once() >= 0 else 1

    if args.daemon:
        monitor.run_daemon()
        return 0

    # Default: run once
    return 0 if monitor.run_once() >= 0 else 1


if __name__ == "__main__":
    sys.exit(main())