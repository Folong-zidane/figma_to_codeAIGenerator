# Fichier: backend/services/file_service.py (VERSION FLEXIBLE)
import asyncio
import os
import shutil
import logging
from pathlib import Path
from typing import Dict, Any
from datetime import datetime
from backend.config import settings

logger = logging.getLogger(__name__)

class FileService:
    """Gestionnaire sécurisé des opérations sur les fichiers pour le backend."""
    
    def __init__(self, base_path: str = "."):
        # Le base_path n'est plus utilisé pour préfixer, mais comme référence.
        self.base_path = Path(base_path).resolve()
        self.allowed_extensions = settings.ALLOWED_EXTENSIONS
        self.max_file_size = settings.MAX_FILE_SIZE_BYTES
        logger.info(f"FileService initialisé. Racine de référence : {self.base_path}")
    
    def _is_safe_path(self, path: Path) -> bool:
        """Vérifie que le chemin n'est pas dans un dossier système critique."""
        forbidden_roots = ["/etc", "/usr", "/bin", "/sbin", "/boot", "/dev", "/proc", "/sys", "/var"]
        # Pour Windows
        if os.name == 'nt':
            forbidden_roots.extend([os.path.expandvars("%SystemRoot%"), os.path.expandvars("%ProgramFiles%")])
        
        try:
            resolved_path = path.resolve()
            for forbidden in forbidden_roots:
                if str(resolved_path).startswith(forbidden):
                    logger.warning(f"Tentative d'accès à un chemin système non autorisé : {resolved_path}")
                    return False
            return True
        except Exception:
            return False

    async def _handle_path(self, relative_or_absolute_path: str) -> Path:
        """Résout un chemin pour qu'il soit absolu et sécurisé."""
        path = Path(relative_or_absolute_path)
        if not path.is_absolute():
            # Si le chemin est relatif, on le résout par rapport au workspace par défaut
            path = self.base_path / settings.PROJECT_WORKSPACE / path
        
        resolved = path.resolve()
        if not self._is_safe_path(resolved):
            raise PermissionError(f"L'accès au chemin '{resolved}' est interdit pour des raisons de sécurité.")
        return resolved

    async def list_directory(self, dir_path_str: str = ".") -> Dict[str, Any]:
        """Liste le contenu d'un répertoire."""
        try:
            target_path = await self._handle_path(dir_path_str)
            if not target_path.is_dir():
                return {"success": False, "error": "Le chemin n'est pas un répertoire."}

            items = []
            for item in sorted(target_path.iterdir()):
                if item.name.startswith('.'): continue
                items.append({
                    "name": item.name,
                    "path": str(item),
                    "type": "directory" if item.is_dir() else "file",
                    "size": item.stat().st_size if item.is_file() else None,
                    "modified": datetime.fromtimestamp(item.stat().st_mtime).isoformat(),
                    "extension": item.suffix
                })
            return {"success": True, "files": items}
        except (PermissionError, Exception) as e:
            logger.error(f"Erreur de listing de '{dir_path_str}': {e}")
            return {"success": False, "error": str(e)}

    async def read_file(self, file_path_str: str) -> Dict[str, Any]:
        """Lit le contenu d'un fichier."""
        try:
            target_path = await self._handle_path(file_path_str)
            if not target_path.is_file():
                return {"success": False, "error": "Le chemin n'est pas un fichier."}
            
            if target_path.stat().st_size > self.max_file_size:
                return {"success": False, "error": "Fichier trop volumineux"}

            content = target_path.read_text(encoding='utf-8')
            return {"success": True, "path": str(target_path), "content": content}
        except (PermissionError, Exception) as e:
            logger.error(f"Erreur de lecture de '{file_path_str}': {e}")
            return {"success": False, "error": str(e)}

    async def write_file(self, file_path_str: str, content: str) -> Dict[str, Any]:
        """Écrit du contenu dans un fichier, où qu'il soit."""
        try:
            target_path = await self._handle_path(file_path_str)
            
            # Vérification de l'extension uniquement pour l'écriture
            if target_path.suffix.lower() not in self.allowed_extensions:
                return {"success": False, "error": f"Type de fichier non autorisé à l'écriture: {target_path.suffix}"}

            target_path.parent.mkdir(parents=True, exist_ok=True)
            target_path.write_text(content, encoding="utf-8")
            logger.info(f"Fichier écrit avec succès : {target_path}")
            return {"success": True, "path": str(target_path)}
        except (PermissionError, Exception) as e:
            logger.error(f"Erreur d'écriture dans '{file_path_str}': {e}", exc_info=True)
            return {"success": False, "error": str(e)}

    async def create_directory(self, dir_path_str: str) -> Dict[str, Any]:
        """Crée un nouveau répertoire."""
        try:
            target_path = await self._handle_path(dir_path_str)
            
            if target_path.exists():
                if target_path.is_dir():
                    return {"success": True, "path": str(target_path), "message": "Le répertoire existe déjà."}
                else:
                    return {"success": False, "error": "Un fichier avec le même nom existe déjà."}

            target_path.mkdir(parents=True, exist_ok=True)
            logger.info(f"Répertoire créé : {target_path}")
            return {"success": True, "path": str(target_path)}
        except (PermissionError, Exception) as e:
            logger.error(f"Erreur de création de répertoire '{dir_path_str}': {e}")
            return {"success": False, "error": str(e)}

    async def delete_path(self, path_str: str) -> Dict[str, Any]:
        """Supprime un fichier ou un répertoire."""
        try:
            target_path = await self._handle_path(path_str)
            
            # Protection contre la suppression de la racine de référence
            if str(target_path) == str(self.base_path):
                return {"success": False, "error": "Suppression de la racine non autorisée"}

            if not target_path.exists():
                return {"success": False, "error": "Le chemin n'existe pas"}

            if target_path.is_dir():
                shutil.rmtree(target_path)
                logger.info(f"Répertoire supprimé : {target_path}")
            else:
                target_path.unlink()
                logger.info(f"Fichier supprimé : {target_path}")
            
            return {"success": True, "path": str(target_path)}
        except (PermissionError, Exception) as e:
            logger.error(f"Erreur de suppression de '{path_str}': {e}")
            return {"success": False, "error": str(e)}

    # Dans la classe FileService de file_service.py

    async def execute_command(self, command: str, working_directory: str) -> Dict[str, Any]:
        """Exécute une commande système de manière sécurisée dans un répertoire de travail."""
        try:
            work_dir = Path(working_directory).resolve()
            if not work_dir.is_dir():
                return {"success": False, "error": f"Le répertoire de travail n'existe pas: {working_directory}"}
            
            # La sécurité est gérée par le fait que le chemin est résolu et vérifié
            if not self._is_safe_path(work_dir):
                 return {"success": False, "error": f"Le répertoire de travail '{work_dir}' est dans une zone non autorisée."}

            allowed_commands = ['npm', 'yarn', 'pnpm', 'node', 'python', 'python3', 'pip', 'git', 'ls', 'echo', 'cat']
            
            command_parts = command.split()
            if not command_parts or command_parts[0] not in allowed_commands:
                return {"success": False, "error": f"Commande non autorisée: {command_parts[0]}"}
            
            logger.info(f"Exécution de la commande: '{command}' dans '{work_dir}'")
            
            # Utiliser asyncio.create_subprocess_shell pour une exécution asynchrone non-bloquante
            process = await asyncio.create_subprocess_shell(
                command,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                cwd=work_dir
            )
            
            stdout, stderr = await asyncio.wait_for(process.communicate(), timeout=60.0)
            
            return {
                "success": process.returncode == 0,
                "return_code": process.returncode,
                "stdout": stdout.decode('utf-8', errors='ignore'),
                "stderr": stderr.decode('utf-8', errors='ignore')
            }
            
        except asyncio.TimeoutError:
            logger.error(f"Timeout lors de l'exécution de la commande: '{command}'")
            return {"success": False, "error": "La commande a dépassé le délai de 60 secondes."}
        except Exception as e:
            logger.error(f"Erreur lors de l'exécution de '{command}': {e}", exc_info=True)
            return {"success": False, "error": str(e)}

# Instance unique du service pour être partagée dans l'application
file_service = FileService()