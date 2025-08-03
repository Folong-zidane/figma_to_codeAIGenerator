# Fichier: backend/services/context_manager.py

from dataclasses import dataclass, field
import re
from typing import Dict, Optional, Any
from pathlib import Path
import logging
from backend.config import settings

logger = logging.getLogger(__name__)

@dataclass
class ProjectContext:
    """Représente l'état complet d'une requête de travail sur un projet."""
    request_id: str
    project_id: str
    project_path: str
    full_prompt: str
    project_structure: Dict[str, Any] = field(default_factory=dict)
    figma_url: Optional[str] = None
    assets_path: Optional[str] = None
    components_path: Optional[str] = None
    screens_path: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "project_id": self.project_id,
            "project_path": self.project_path,
            "full_prompt": self.full_prompt,
            "project_structure": self.project_structure,
            "figma_url": self.figma_url,
            "paths": {
                "assets": self.assets_path,
                "components": self.components_path,
                "screens": self.screens_path
            }
        }

class ContextManager:
    def __init__(self):
        self._contexts: Dict[str, ProjectContext] = {}

    def create_context_from_prompt(self, request_id: str, description: str, default_project_id: str) -> ProjectContext:
        """Crée et initialise un contexte à partir d'un prompt utilisateur."""
        
        # 1. D'abord extraire l'URL Figma pour ne pas la confondre avec un chemin
        figma_match = re.search(r"https?://(?:www\.)?figma\.com/(?:file|design)/\S+", description)
        figma_url = figma_match.group(0).strip() if figma_match else None
        
        # 2. Retirer l'URL Figma du texte pour éviter qu'elle soit capturée comme chemin
        description_without_figma = description
        if figma_url:
            description_without_figma = description.replace(figma_url, "")
        
        # 3. Chercher un chemin de répertoire spécifique dans le prompt
        # Recherche des patterns comme "dans le repertoire 'projet/livreur'"
        dir_patterns = [
            r"dans le r[eé]pertoire\s+['\"]([^'\"]+)['\"]",
            r"dans le dossier\s+['\"]([^'\"]+)['\"]",
            r"dans\s+['\"]([^'\"]+)['\"]",
            r"repertoire\s+['\"]([^'\"]+)['\"]",
            r"dossier\s+['\"]([^'\"]+)['\"]"
        ]
        
        # Initialiser avec des valeurs par défaut
        project_path_str = str(Path(settings.PROJECT_WORKSPACE) / default_project_id)
        project_id = default_project_id
        
        # Chercher un chemin spécifique dans le prompt
        for pattern in dir_patterns:
            dir_match = re.search(pattern, description_without_figma, re.IGNORECASE)
            if dir_match:
                relative_path = dir_match.group(1).strip()
                # Construire le chemin complet en utilisant PROJECT_WORKSPACE
                project_path_str = str(Path(settings.PROJECT_WORKSPACE) / relative_path)
                project_id = Path(relative_path).name
                logger.info(f"Chemin de projet explicite détecté : {project_path_str}")
                break
        else:
            # Si aucun chemin spécifique n'est trouvé, chercher un chemin système
            # Regex pour les chemins système (mais en excluant les URLs)
            path_match = re.search(
                r"(?<!https:)(?<!http:)((?:[a-zA-Z]:[\\/]|(?:^|[\s])(?:/|\./|~/))[\w\-./\\]+)",
                description_without_figma
            )
            
            if path_match:
                detected_path = path_match.group(1).strip().rstrip('/')
                project_path_str = detected_path
                project_id = Path(detected_path).name
                logger.info(f"Chemin de projet système détecté : {project_path_str}")
            else:
                logger.info(f"Aucun chemin détecté. Utilisation du projet par défaut : {project_path_str}")

        # 5. Créer le contexte avec les bonnes informations
        context = ProjectContext(
            request_id=request_id,
            project_id=project_id,
            project_path=project_path_str,
            full_prompt=description,
            figma_url=figma_url
        )
        
        # 6. Analyser la structure du projet
        self._analyze_project_structure(context)
        
        # 7. Sauvegarder le contexte
        self._contexts[request_id] = context
        logger.info(f"Contexte [{request_id}] créé: {context.to_dict()}")
        return context

    def get_context(self, request_id: str) -> Optional[ProjectContext]:
        return self._contexts.get(request_id)

    def _analyze_project_structure(self, context: ProjectContext):
        """Détecte les dossiers communs et met à jour le contexte."""
        project_path = Path(context.project_path)
        
        # S'assurer que le répertoire du projet existe
        project_path.mkdir(parents=True, exist_ok=True)
        
        structure = {}
        
        # Définir les chemins possibles pour chaque type de ressource
        common_paths = {
            "components": ["src/components", "components"],
            "screens": ["src/app", "src/screens", "app", "screens", "pages"],
            "assets": ["assets", "public/assets", "src/assets"]
        }
        
        for path_type, possible_paths in common_paths.items():
            # Chercher si un des chemins existe déjà
            found_path = None
            for p in possible_paths:
                if (project_path / p).is_dir():
                    found_path = p
                    break
            
            # Utiliser le chemin trouvé ou créer le chemin par défaut
            if found_path:
                full_path = str(project_path / found_path)
            else:
                # Utiliser le premier chemin de la liste comme défaut
                default_path = possible_paths[0]
                full_path = str(project_path / default_path)
                # Créer le répertoire s'il n'existe pas
                Path(full_path).mkdir(parents=True, exist_ok=True)
            
            # Mettre à jour le contexte
            setattr(context, f"{path_type}_path", full_path)
            structure[path_type] = full_path
        
        context.project_structure = structure
        logger.info(f"Structure de projet analysée pour {context.project_id}: {structure}")

# Instance globale à importer dans l'orchestrateur
context_manager = ContextManager()