# Fichier: backend/services/decision_log_service.py (NOUVEAU FICHIER)

import logging
import json
from pathlib import Path
from typing import List, Dict, Any
from datetime import datetime

logger = logging.getLogger(__name__)

class DecisionLogService:
    def __init__(self, log_file_path: str = "data/decision_log.jsonl"):
        self.log_file = Path(log_file_path)
        self.log_file.parent.mkdir(parents=True, exist_ok=True)

    def log_decision(self, decision_data: Dict[str, Any]):
        """Ajoute une décision au log au format JSON Lines."""
        try:
            decision_data['timestamp'] = datetime.utcnow().isoformat()
            with open(self.log_file, 'a', encoding='utf-8') as f:
                f.write(json.dumps(decision_data) + '\n')
            logger.info(f"Décision loggée pour la tâche {decision_data.get('task_id')}")
        except Exception as e:
            logger.error(f"Impossible de logger la décision : {e}")

    def get_recent_decisions(self, limit: int = 100) -> List[Dict[str, Any]]:
        """Lit les décisions récentes depuis le log."""
        if not self.log_file.exists():
            return []
        
        try:
            with open(self.log_file, 'r', encoding='utf-8') as f:
                lines = f.readlines()
            
            recent_lines = lines[-limit:]
            decisions = [json.loads(line) for line in recent_lines]
            return decisions
        except Exception as e:
            logger.error(f"Impossible de lire le log des décisions : {e}")
            return []

# Instance unique du service
decision_log_service = DecisionLogService()