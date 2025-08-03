import threading
from typing import Dict, List, Optional
from collections import deque
from backend.config import settings

class AccountManager:
    """
    Manages API keys for various AI services, supporting round-robin rotation
    and a basic mechanism to handle key failures.
    """
    def __init__(self):
        self.keys: Dict[str, deque[str]] = {
            "google": deque(settings.GOOGLE_API_KEYS),
            "anthropic": deque(settings.ANTHROPIC_API_KEYS),
            "openai": deque(settings.OPENAI_API_KEYS),
        }
        self.locks: Dict[str, threading.Lock] = {
            "google": threading.Lock(),
            "anthropic": threading.Lock(),
            "openai": threading.Lock(),
        }

    def get_key(self, service: str) -> Optional[str]:
        """Gets the next available key for a given service using round-robin."""
        if service not in self.locks:
            return None # Pour les services locaux comme deepseek

        with self.locks[service]:
            key_deque = self.keys.get(service)
            if not key_deque:
                return None
            
            # Rotation
            key = key_deque[0]
            key_deque.rotate(-1)
            
            return key

    def report_failure(self, service: str, key: str):
        """Temporarily removes a failing key from rotation."""
        if service not in self.locks:
            return

        with self.locks[service]:
            key_deque = self.keys.get(service)
            if key in key_deque:
                print(f"⚠️ Temporarily disabling failed key for service '{service}': ...{key[-4:]}")
                key_deque.remove(key)
                # On pourrait ajouter une logique pour le remettre après un certain temps

account_manager = AccountManager()