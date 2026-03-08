"""
HamzAI Configuration Manager
Centralized access to all system paths, intervals, and secrets.
"""

import os
from pathlib import Path
from typing import Optional
import json

from dotenv import load_dotenv

# Load .env from project root
load_dotenv(dotenv_path=Path(__file__).parent.parent / ".env")

class Config:
    """
    Core configuration for HamzAI.
    Prioritizes environment variables, then falls back to defaults.
    """
    
    # ── Root & Vault ────────────────────────────────────────────────── #
    PROJECT_ROOT = Path(__file__).parent.parent
    VAULT_PATH = Path(os.getenv("VAULT_PATH", "./AI_Employee_Vault"))
    
    # ── Sub-Vault Paths ──────────────────────────────────────────────── #
    INBOX = VAULT_PATH / "Inbox"
    NEEDS_ACTION = VAULT_PATH / "Needs_Action"
    PLANS = VAULT_PATH / "Plans"
    DONE = VAULT_PATH / "Done"
    LOGS = VAULT_PATH / "Logs"
    CONFIG = VAULT_PATH / "Config"
    PLAYBOOKS = VAULT_PATH / "Playbooks"
    PENDING = VAULT_PATH / "Pending_Approval"
    APPROVED = VAULT_PATH / "Approved"
    
    # ── Gold Tier Paths ──────────────────────────────────────────────── #
    BRIEFINGS = VAULT_PATH / "Briefings"
    ACCOUNTING = VAULT_PATH / "Accounting"
    ODOO_SYNC = VAULT_PATH / "Odoo_Sync"
    IN_PROGRESS = VAULT_PATH / "In_Progress"
    
    # ── Execution Settings ─────────────────────────────────────────── #
    TIER = os.getenv("HAMZ_TIER", "silver")
    CHECK_INTERVAL = int(os.getenv("CHECK_INTERVAL", "60"))
    DRY_RUN = os.getenv("DRY_RUN", "false").lower() == "true"
    LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
    
    # ── Operational Logic ─────────────────────────────────────────── #
    MAX_ITEMS = int(os.getenv("MAX_ITEMS_PER_CYCLE", "10"))
    AUTO_EXECUTE = os.getenv("AUTO_EXECUTE", "false").lower() == "true"
    REQUIRE_APPROVAL = os.getenv("REQUIRE_APPROVAL", "true").lower() == "true"
    ENABLE_CLASSIFICATION = os.getenv("ENABLE_CLASSIFICATION", "true").lower() == "true"
    
    # ── Sentinel Intervals (seconds) ───────────────────────────────── #
    CHECK_INTERVAL_GMAIL = int(os.getenv("CHECK_INTERVAL_GMAIL", "30"))
    CHECK_INTERVAL_WHATSAPP = int(os.getenv("CHECK_INTERVAL_WHATSAPP", "60"))
    CHECK_INTERVAL_LINKEDIN = int(os.getenv("CHECK_INTERVAL_LINKEDIN", "120"))
    CHECK_INTERVAL_FILE = int(os.getenv("CHECK_INTERVAL_FILE", "10"))
    CHECK_INTERVAL_FINANCE = int(os.getenv("CHECK_INTERVAL_FINANCE", "180"))

    # ── MCP Settings ──────────────────────────────────────────────── #
    MCP_EMAIL_HOST = os.getenv("MCP_EMAIL_HOST", "localhost")
    MCP_EMAIL_PORT = int(os.getenv("MCP_EMAIL_PORT", "8080"))
    MCP_LINKEDIN_HOST = os.getenv("MCP_LINKEDIN_HOST", "localhost")
    MCP_LINKEDIN_PORT = int(os.getenv("MCP_LINKEDIN_PORT", "8081"))

    @classmethod
    def ensure_vault_structure(cls):
        """Verify and create the required vault directories."""
        dirs = [
            cls.INBOX,
            cls.NEEDS_ACTION,
            cls.NEEDS_ACTION / "Personal",
            cls.NEEDS_ACTION / "Business",
            cls.NEEDS_ACTION / "General",
            cls.NEEDS_ACTION / "Strategic",
            cls.NEEDS_ACTION / "Finance",
            cls.PLANS,
            cls.DONE,
            cls.LOGS,
            cls.CONFIG,
            cls.PLAYBOOKS,
            cls.PENDING,
            cls.PENDING / "Email",
            cls.PENDING / "LinkedIn",
            cls.PENDING / "WhatsApp",
            cls.PENDING / "Facebook",
            cls.PENDING / "X",
            cls.PENDING / "Invoice",
            cls.PENDING / "Finance",
            cls.APPROVED,
            cls.APPROVED / "Email",
            cls.APPROVED / "LinkedIn",
            cls.APPROVED / "WhatsApp",
            cls.APPROVED / "Facebook",
            cls.APPROVED / "X",
            cls.APPROVED / "Invoice",
            cls.APPROVED / "Finance",
            cls.BRIEFINGS,
            cls.ACCOUNTING,
            cls.ACCOUNTING / "Invoices",
            cls.ODOO_SYNC,
            cls.IN_PROGRESS,
            cls.IN_PROGRESS / "Local",
            cls.IN_PROGRESS / "Cloud",
            cls.IN_PROGRESS / "Ralph"
        ]
        for d in dirs:
            d.mkdir(parents=True, exist_ok=True)
