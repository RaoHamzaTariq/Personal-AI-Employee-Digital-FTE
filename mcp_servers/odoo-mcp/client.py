import os
import json
import time
import logging
import requests
from typing import Any, Dict, List, Optional
from dataclasses import dataclass
from datetime import datetime

logger = logging.getLogger(__name__)

class OdooClient:
    """
    Odoo JSON-RPC client with retry logic and connection pooling.
    """
    def __init__(self, url: str, db: str, username: str, api_key: str):
        self.url = f"{url}/jsonrpc"
        self.db = db
        self.username = username
        self.api_key = api_key
        self.uid = None
        self.session = requests.Session()
        
    def _call(self, service: str, method: str, *args) -> Any:
        """Internal JSON-RPC caller."""
        payload = {
            "jsonrpc": "2.0",
            "method": "call",
            "params": {
                "service": service,
                "method": method,
                "args": args,
            },
            "id": int(time.time()),
        }
        
        retries = 3
        backoff = 1.0
        
        for attempt in range(retries):
            try:
                response = self.session.post(self.url, json=payload, timeout=10)
                response.raise_for_status()
                result = response.json()
                
                if "error" in result:
                    logger.error(f"Odoo Error: {result['error']}")
                    raise Exception(f"Odoo RPC Error: {result['error']}")
                
                return result.get("result")
                
            except (requests.RequestException, Exception) as e:
                if attempt == retries - 1:
                    logger.error(f"Failed to call Odoo after {retries} attempts: {e}")
                    raise
                logger.warning(f"Odoo call failed (attempt {attempt+1}), retrying in {backoff}s...")
                time.sleep(backoff)
                backoff *= 2

    def authenticate(self):
        """Authenticate with Odoo and get UID."""
        if self.uid:
            return self.uid
            
        logger.info(f"Authenticating with Odoo as {self.username}...")
        self.uid = self._call("common", "authenticate", self.db, self.username, self.api_key, {})
        if not self.uid:
            raise Exception("Odoo Authentication failed - check credentials.")
        return self.uid

    def execute(self, model: str, method: str, *args, **kwargs) -> Any:
        """Execute a model method via object service."""
        uid = self.authenticate()
        return self._call("object", "execute_kw", self.db, uid, self.api_key, model, method, args, kwargs)

    def search_read(self, model: str, domain: List[Any], fields: List[str] = None, limit: int = 80) -> List[Dict[str, Any]]:
        """Convenience method for search and read."""
        return self.execute(model, "search_read", domain, fields=fields, limit=limit)

    def create(self, model: str, values: Dict[str, Any]) -> int:
        """Convenience method for record creation."""
        return self.execute(model, "create", [values])

    def write(self, model: str, ids: List[int], values: Dict[str, Any]) -> bool:
        """Convenience method for record update."""
        return self.execute(model, "write", ids, values)
