# Fichier: backend/services/diff_service.py (NOUVEAU FICHIER)

import difflib
import logging
from typing import List

logger = logging.getLogger(__name__)

class DiffService:
    """
    Génère des diffs textuels entre deux versions de contenu.
    Utilise le format "unified diff" qui est standard et facile à parser.
    """
    def generate_diff(self, old_content: str, new_content: str, file_name: str) -> str:
        """
        Crée une chaîne de caractères représentant les différences.
        
        Args:
            old_content: Le contenu original du fichier.
            new_content: Le nouveau contenu proposé.
            file_name: Le nom du fichier, utilisé pour l'en-tête du diff.
            
        Returns:
            Une chaîne de caractères formatée en "unified diff".
        """
        logger.info(f"Génération du diff pour le fichier '{file_name}'")
        
        # S'assurer que le contenu est une liste de lignes
        old_lines = old_content.splitlines(keepends=True)
        new_lines = new_content.splitlines(keepends=True)
        
        diff = difflib.unified_diff(
            old_lines,
            new_lines,
            fromfile=f'a/{file_name}',
            tofile=f'b/{file_name}',
            lineterm='\n'
        )
        
        return "".join(diff)

# Instance unique du service pour être partagée
diff_service = DiffService()