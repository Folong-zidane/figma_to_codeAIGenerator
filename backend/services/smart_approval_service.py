# Fichier: backend/services/smart_approval_service.py (NOUVEAU FICHIER)

import logging
import re
from enum import Enum
from dataclasses import dataclass
from typing import Dict, List, Callable

logger = logging.getLogger(__name__)

class ApprovalLevel(Enum):
    AUTO_APPROVE = "auto_approve"
    SHOW_DIFF_AND_CONTINUE = "show_diff_and_continue"
    REQUIRE_APPROVAL = "require_approval"

class RiskLevel(Enum):
    LOW = 1
    MEDIUM = 2
    HIGH = 3
    CRITICAL = 4

@dataclass
class ApprovalRule:
    name: str
    condition: Callable[[Dict, Dict], bool]
    approval_level: ApprovalLevel
    risk_level: RiskLevel
    description: str

class SmartApprovalService:
    def __init__(self):
        self.rules = self._initialize_rules()

    def _initialize_rules(self) -> List[ApprovalRule]:
        return [
            # RÈGLES À FAIBLE RISQUE (AUTO_APPROVE)
            ApprovalRule("doc_changes", lambda a, c: self._is_doc_file(c.get("path")), 
                         ApprovalLevel.AUTO_APPROVE, RiskLevel.LOW, "Modification de documentation"),
            ApprovalRule("add_comments", lambda a, c: self._is_adding_comments(c.get("diff")), 
                         ApprovalLevel.AUTO_APPROVE, RiskLevel.LOW, "Ajout de commentaires"),

            # RÈGLES À RISQUE MOYEN (SHOW_DIFF_AND_CONTINUE)
            ApprovalRule("small_code_change", lambda a, c: self._is_small_change(c.get("diff")), 
                         ApprovalLevel.SHOW_DIFF_AND_CONTINUE, RiskLevel.MEDIUM, "Petite modification de code"),

            # RÈGLES À RISQUE ÉLEVÉ (REQUIRE_APPROVAL)
            ApprovalRule("large_change", lambda a, c: not self._is_small_change(c.get("diff")), 
                         ApprovalLevel.REQUIRE_APPROVAL, RiskLevel.HIGH, "Modification de code conséquente"),
            ApprovalRule("dependency_change", lambda a, c: "package.json" in c.get("path", ""),
                         ApprovalLevel.REQUIRE_APPROVAL, RiskLevel.CRITICAL, "Modification des dépendances"),
            ApprovalRule("auth_files", lambda a, c: "auth" in c.get("path", ""),
                         ApprovalLevel.REQUIRE_APPROVAL, RiskLevel.CRITICAL, "Modification de fichiers d'authentification"),
        ]

    def evaluate_action(self, action: Dict, context: Dict) -> Dict:
        applicable_rules = [rule for rule in self.rules if rule.condition(action, context)]

        if not applicable_rules:
            return {"approval_level": ApprovalLevel.REQUIRE_APPROVAL, "risk_level": RiskLevel.HIGH, "reasoning": "Règle par défaut, approbation requise."}
        
        highest_risk_rule = max(applicable_rules, key=lambda r: r.risk_level.value)
        
        return {
            "approval_level": highest_risk_rule.approval_level,
            "risk_level": highest_risk_rule.risk_level,
            "reasoning": highest_risk_rule.description,
        }

    # Fonctions de condition
    def _is_doc_file(self, path: str) -> bool:
        return path and path.lower().endswith(('.md', '.txt', 'readme'))

    def _is_adding_comments(self, diff: str) -> bool:
        if not diff: return False
        added_lines = [line[1:].strip() for line in diff.splitlines() if line.startswith('+') and line[1:].strip()]
        return all(line.startswith(('//', '#', '/*')) for line in added_lines)

    def _is_small_change(self, diff: str) -> bool:
        if not diff: return True
        changes = [line for line in diff.splitlines() if line.startswith(('+', '-')) and not line.startswith(('---', '+++'))]
        return len(changes) <= 10

smart_approval_service = SmartApprovalService()