#!/usr/bin/env python3
"""
Gestionnaire d'opérations sur les fichiers pour le système d'agents IA
"""

import os
import shutil
import json
import logging
from pathlib import Path
from typing import Dict, List, Optional, Any, Union
from datetime import datetime
import hashlib
import mimetypes
import subprocess
import tempfile
import zipfile

logger = logging.getLogger(__name__)

class FileOperationsManager:
    """Gestionnaire sécurisé des opérations sur les fichiers"""
    
    def __init__(self, base_path: str = ".", allowed_extensions: Optional[List[str]] = None):
        self.base_path = Path(base_path).resolve()
        self.allowed_extensions = allowed_extensions or [
            '.js', '.jsx', '.ts', '.tsx', '.py', '.html', '.css', '.scss',
            '.json', '.yaml', '.yml', '.md', '.txt', '.sql', '.php',
            '.java', '.kt', '.swift', '.go', '.rs', '.cpp', '.c', '.h',
            '.cs', '.rb', '.vue', '.svelte'
        ]
        
        # Dossiers interdits pour des raisons de sécurité
        self.forbidden_dirs = {
            '/etc', '/usr', '/bin', '/sbin', '/boot', '/dev', '/proc', '/sys',
            'C:\\Windows', 'C:\\Program Files', 'C:\\Program Files (x86)'
        }
        
        # Taille maximale des fichiers (100MB)
        self.max_file_size = 100 * 1024 * 1024
        
        logger.info(f"FileOperationsManager initialisé avec base_path: {self.base_path}")
    
    def _is_safe_path(self, path: Union[str, Path]) -> bool:
        """Vérifie si le chemin est sécurisé"""
        try:
            resolved_path = Path(path).resolve()
            
            # Vérifier que le chemin est dans le répertoire de base
            if not str(resolved_path).startswith(str(self.base_path)):
                logger.warning(f"Chemin non autorisé (hors base): {resolved_path}")
                return False
            
            # Vérifier les dossiers interdits
            for forbidden in self.forbidden_dirs:
                if str(resolved_path).startswith(forbidden):
                    logger.warning(f"Chemin interdit: {resolved_path}")
                    return False
            
            return True
            
        except Exception as e:
            logger.error(f"Erreur lors de la vérification du chemin {path}: {e}")
            return False
    
    def _get_file_info(self, file_path: Path) -> Dict[str, Any]:
        """Récupère les informations d'un fichier"""
        try:
            stat = file_path.stat()
            mime_type, _ = mimetypes.guess_type(str(file_path))
            
            return {
                "name": file_path.name,
                "path": str(file_path),
                "relative_path": str(file_path.relative_to(self.base_path)),
                "type": "directory" if file_path.is_dir() else "file",
                "size": stat.st_size if file_path.is_file() else None,
                "modified": datetime.fromtimestamp(stat.st_mtime).isoformat(),
                "created": datetime.fromtimestamp(stat.st_ctime).isoformat(),
                "extension": file_path.suffix.lower(),
                "mime_type": mime_type,
                "permissions": oct(stat.st_mode)[-3:],
                "is_readable": os.access(file_path, os.R_OK),
                "is_writable": os.access(file_path, os.W_OK),
            }
        except Exception as e:
            logger.error(f"Erreur lors de la récupération des infos de {file_path}: {e}")
            return {}
    
    def list_directory(self, directory_path: str = ".") -> Dict[str, Any]:
        """Liste le contenu d'un répertoire"""
        try:
            dir_path = self.base_path / directory_path
            
            if not self._is_safe_path(dir_path):
                return {"error": "Chemin non autorisé"}
            
            if not dir_path.exists():
                return {"error": "Répertoire inexistant"}
            
            if not dir_path.is_dir():
                return {"error": "Le chemin n'est pas un répertoire"}
            
            items = []
            for item in sorted(dir_path.iterdir()):
                # Ignorer les fichiers cachés et les dossiers système
                if item.name.startswith('.') and item.name not in ['.env', '.gitignore']:
                    continue
                
                item_info = self._get_file_info(item)
                if item_info:
                    items.append(item_info)
            
            return {
                "success": True,
                "path": str(dir_path.relative_to(self.base_path)),
                "items": items,
                "total": len(items)
            }
            
        except Exception as e:
            logger.error(f"Erreur lors du listage de {directory_path}: {e}")
            return {"error": str(e)}
    
    def read_file(self, file_path: str, encoding: str = "utf-8") -> Dict[str, Any]:
        """Lit le contenu d'un fichier"""
        try:
            full_path = self.base_path / file_path
            
            if not self._is_safe_path(full_path):
                return {"error": "Chemin non autorisé"}
            
            if not full_path.exists():
                return {"error": "Fichier inexistant"}
            
            if not full_path.is_file():
                return {"error": "Le chemin n'est pas un fichier"}
            
            # Vérifier la taille du fichier
            if full_path.stat().st_size > self.max_file_size:
                return {"error": "Fichier trop volumineux"}
            
            # Vérifier l'extension
            if full_path.suffix.lower() not in self.allowed_extensions:
                return {"error": f"Extension non autorisée: {full_path.suffix}"}
            
            with open(full_path, 'r', encoding=encoding) as f:
                content = f.read()
            
            file_info = self._get_file_info(full_path)
            
            return {
                "success": True,
                "content": content,
                "file_info": file_info,
                "encoding": encoding,
                "lines": len(content.splitlines()),
                "characters": len(content)
            }
            
        except UnicodeDecodeError:
            return {"error": "Impossible de décoder le fichier avec l'encodage spécifié"}
        except Exception as e:
            logger.error(f"Erreur lors de la lecture de {file_path}: {e}")
            return {"error": str(e)}
    
    def write_file(self, file_path: str, content: str, encoding: str = "utf-8", 
                   create_dirs: bool = True) -> Dict[str, Any]:
        """Écrit du contenu dans un fichier"""
        try:
            full_path = self.base_path / file_path
            
            if not self._is_safe_path(full_path):
                return {"error": "Chemin non autorisé"}
            
            # Vérifier l'extension
            if full_path.suffix.lower() not in self.allowed_extensions:
                return {"error": f"Extension non autorisée: {full_path.suffix}"}
            
            # Créer les répertoires parents si nécessaire
            if create_dirs:
                full_path.parent.mkdir(parents=True, exist_ok=True)
            
            # Sauvegarder l'ancien fichier si il existe
            backup_path = None
            if full_path.exists():
                backup_path = full_path.with_suffix(full_path.suffix + '.backup')
                shutil.copy2(full_path, backup_path)
            
            # Écrire le nouveau contenu
            with open(full_path, 'w', encoding=encoding) as f:
                f.write(content)
            
            file_info = self._get_file_info(full_path)
            
            result = {
                "success": True,
                "file_info": file_info,
                "backup_created": backup_path is not None,
                "lines_written": len(content.splitlines()),
                "characters_written": len(content)
            }
            
            if backup_path:
                result["backup_path"] = str(backup_path.relative_to(self.base_path))
            
            logger.info(f"Fichier écrit avec succès: {file_path}")
            return result
            
        except Exception as e:
            logger.error(f"Erreur lors de l'écriture de {file_path}: {e}")
            return {"error": str(e)}
    
    def create_directory(self, directory_path: str) -> Dict[str, Any]:
        """Crée un répertoire"""
        try:
            full_path = self.base_path / directory_path
            
            if not self._is_safe_path(full_path):
                return {"error": "Chemin non autorisé"}
            
            if full_path.exists():
                return {"error": "Le répertoire existe déjà"}
            
            full_path.mkdir(parents=True, exist_ok=False)
            
            dir_info = self._get_file_info(full_path)
            
            logger.info(f"Répertoire créé: {directory_path}")
            return {
                "success": True,
                "directory_info": dir_info
            }
            
        except Exception as e:
            logger.error(f"Erreur lors de la création du répertoire {directory_path}: {e}")
            return {"error": str(e)}
    
    def delete_file(self, file_path: str, create_backup: bool = True) -> Dict[str, Any]:
        """Supprime un fichier ou répertoire"""
        try:
            full_path = self.base_path / file_path
            
            if not self._is_safe_path(full_path):
                return {"error": "Chemin non autorisé"}
            
            if not full_path.exists():
                return {"error": "Fichier ou répertoire inexistant"}
            
            file_info = self._get_file_info(full_path)
            backup_path = None
            
            # Créer une sauvegarde si demandé
            if create_backup and full_path.is_file():
                backup_dir = self.base_path / ".backups"
                backup_dir.mkdir(exist_ok=True)
                
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                backup_name = f"{full_path.stem}_{timestamp}{full_path.suffix}"
                backup_path = backup_dir / backup_name
                
                shutil.copy2(full_path, backup_path)
            
            # Supprimer le fichier ou répertoire
            if full_path.is_file():
                full_path.unlink()
            else:
                shutil.rmtree(full_path)
            
            result = {
                "success": True,
                "deleted_item": file_info,
                "backup_created": backup_path is not None
            }
            
            if backup_path:
                result["backup_path"] = str(backup_path.relative_to(self.base_path))
            
            logger.info(f"Suppression réussie: {file_path}")
            return result
            
        except Exception as e:
            logger.error(f"Erreur lors de la suppression de {file_path}: {e}")
            return {"error": str(e)}
    
    def move_file(self, source_path: str, destination_path: str) -> Dict[str, Any]:
        """Déplace ou renomme un fichier/répertoire"""
        try:
            source_full = self.base_path / source_path
            dest_full = self.base_path / destination_path
            
            if not self._is_safe_path(source_full) or not self._is_safe_path(dest_full):
                return {"error": "Chemin non autorisé"}
            
            if not source_full.exists():
                return {"error": "Fichier source inexistant"}
            
            if dest_full.exists():
                return {"error": "Le fichier de destination existe déjà"}
            
            # Créer les répertoires parents si nécessaire
            dest_full.parent.mkdir(parents=True, exist_ok=True)
            
            source_info = self._get_file_info(source_full)
            
            # Déplacer le fichier
            shutil.move(str(source_full), str(dest_full))
            
            dest_info = self._get_file_info(dest_full)
            
            logger.info(f"Déplacement réussi: {source_path} -> {destination_path}")
            return {
                "success": True,
                "source_info": source_info,
                "destination_info": dest_info
            }
            
        except Exception as e:
            logger.error(f"Erreur lors du déplacement {source_path} -> {destination_path}: {e}")
            return {"error": str(e)}
    
    def copy_file(self, source_path: str, destination_path: str) -> Dict[str, Any]:
        """Copie un fichier/répertoire"""
        try:
            source_full = self.base_path / source_path
            dest_full = self.base_path / destination_path
            
            if not self._is_safe_path(source_full) or not self._is_safe_path(dest_full):
                return {"error": "Chemin non autorisé"}
            
            if not source_full.exists():
                return {"error": "Fichier source inexistant"}
            
            if dest_full.exists():
                return {"error": "Le fichier de destination existe déjà"}
            
            # Créer les répertoires parents si nécessaire
            dest_full.parent.mkdir(parents=True, exist_ok=True)
            
            source_info = self._get_file_info(source_full)
            
            # Copier le fichier ou répertoire
            if source_full.is_file():
                shutil.copy2(source_full, dest_full)
            else:
                shutil.copytree(source_full, dest_full)
            
            dest_info = self._get_file_info(dest_full)
            
            logger.info(f"Copie réussie: {source_path} -> {destination_path}")
            return {
                "success": True,
                "source_info": source_info,
                "destination_info": dest_info
            }
            
        except Exception as e:
            logger.error(f"Erreur lors de la copie {source_path} -> {destination_path}: {e}")
            return {"error": str(e)}
    
    def search_files(self, pattern: str, directory: str = ".", 
                    include_content: bool = False) -> Dict[str, Any]:
        """Recherche des fichiers par nom ou contenu"""
        try:
            search_dir = self.base_path / directory
            
            if not self._is_safe_path(search_dir):
                return {"error": "Chemin non autorisé"}
            
            if not search_dir.exists() or not search_dir.is_dir():
                return {"error": "Répertoire de recherche invalide"}
            
            results = []
            
            for file_path in search_dir.rglob("*"):
                if not file_path.is_file():
                    continue
                
                # Ignorer les fichiers non autorisés
                if file_path.suffix.lower() not in self.allowed_extensions:
                    continue
                
                match_found = False
                match_type = None
                match_details = {}
                
                # Recherche par nom de fichier
                if pattern.lower() in file_path.name.lower():
                    match_found = True
                    match_type = "filename"
                
                # Recherche dans le contenu si demandé
                if include_content and not match_found:
                    try:
                        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                            content = f.read()
                            if pattern.lower() in content.lower():
                                match_found = True
                                match_type = "content"
                                
                                # Trouver les lignes correspondantes
                                lines = content.splitlines()
                                matching_lines = []
                                for i, line in enumerate(lines, 1):
                                    if pattern.lower() in line.lower():
                                        matching_lines.append({
                                            "line_number": i,
                                            "content": line.strip()
                                        })
                                        if len(matching_lines) >= 5:  # Limiter à 5 résultats
                                            break
                                
                                match_details["matching_lines"] = matching_lines
                    except Exception:
                        continue  # Ignorer les fichiers non lisibles
                
                if match_found:
                    file_info = self._get_file_info(file_path)
                    file_info.update({
                        "match_type": match_type,
                        "match_details": match_details
                    })
                    results.append(file_info)
            
            return {
                "success": True,
                "pattern": pattern,
                "directory": directory,
                "results": results,
                "total_matches": len(results)
            }
            
        except Exception as e:
            logger.error(f"Erreur lors de la recherche '{pattern}' dans {directory}: {e}")
            return {"error": str(e)}
    
    def get_file_stats(self, directory: str = ".") -> Dict[str, Any]:
        """Obtient des statistiques sur les fichiers"""
        try:
            stats_dir = self.base_path / directory
            
            if not self._is_safe_path(stats_dir):
                return {"error": "Chemin non autorisé"}
            
            if not stats_dir.exists() or not stats_dir.is_dir():
                return {"error": "Répertoire invalide"}
            
            stats = {
                "total_files": 0,
                "total_directories": 0,
                "total_size": 0,
                "extensions": {},
                "largest_files": [],
                "recent_files": []
            }
            
            all_files = []
            
            for item in stats_dir.rglob("*"):
                if item.is_file():
                    stats["total_files"] += 1
                    file_size = item.stat().st_size
                    stats["total_size"] += file_size
                    
                    # Statistiques par extension
                    ext = item.suffix.lower() or "no_extension"
                    if ext not in stats["extensions"]:
                        stats["extensions"][ext] = {"count": 0, "size": 0}
                    stats["extensions"][ext]["count"] += 1
                    stats["extensions"][ext]["size"] += file_size
                    
                    # Collecter pour les plus gros et récents
                    file_info = self._get_file_info(item)
                    file_info["size_bytes"] = file_size
                    all_files.append(file_info)
                    
                elif item.is_dir():
                    stats["total_directories"] += 1
            
            # Les 10 plus gros fichiers
            stats["largest_files"] = sorted(
                all_files, 
                key=lambda x: x.get("size_bytes", 0), 
                reverse=True
            )[:10]
            
            # Les 10 fichiers les plus récents
            stats["recent_files"] = sorted(
                all_files,
                key=lambda x: x.get("modified", ""),
                reverse=True
            )[:10]
            
            return {
                "success": True,
                "directory": directory,
                "stats": stats
            }
            
        except Exception as e:
            logger.error(f"Erreur lors du calcul des statistiques pour {directory}: {e}")
            return {"error": str(e)}
    
    def create_archive(self, source_path: str, archive_name: str) -> Dict[str, Any]:
        """Crée une archive ZIP d'un fichier ou répertoire"""
        try:
            source_full = self.base_path / source_path
            archive_full = self.base_path / archive_name
            
            if not self._is_safe_path(source_full) or not self._is_safe_path(archive_full):
                return {"error": "Chemin non autorisé"}
            
            if not source_full.exists():
                return {"error": "Source inexistante"}
            
            if not archive_name.endswith('.zip'):
                archive_full = archive_full.with_suffix('.zip')
            
            with zipfile.ZipFile(archive_full, 'w', zipfile.ZIP_DEFLATED) as zipf:
                if source_full.is_file():
                    zipf.write(source_full, source_full.name)
                else:
                    for file_path in source_full.rglob("*"):
                        if file_path.is_file():
                            arcname = file_path.relative_to(source_full.parent)
                            zipf.write(file_path, arcname)
            
            archive_info = self._get_file_info(archive_full)
            
            logger.info(f"Archive créée: {archive_name}")
            return {
                "success": True,
                "archive_info": archive_info,
                "source_path": source_path
            }
            
        except Exception as e:
            logger.error(f"Erreur lors de la création de l'archive {archive_name}: {e}")
            return {"error": str(e)}
    
    def execute_command(self, command: str, working_directory: str = ".") -> Dict[str, Any]:
        """Exécute une commande système de manière sécurisée"""
        try:
            work_dir = self.base_path / working_directory
            
            if not self._is_safe_path(work_dir):
                return {"error": "Répertoire de travail non autorisé"}
            
            # Liste des commandes autorisées
            allowed_commands = [
                'npm', 'yarn', 'pnpm', 'node', 'python', 'python3', 'pip',
                'git', 'ls', 'dir', 'cat', 'head', 'tail', 'grep', 'find',
                'mkdir', 'touch', 'cp', 'mv', 'rm', 'chmod'
            ]
            
            command_parts = command.split()
            if not command_parts or command_parts[0] not in allowed_commands:
                return {"error": f"Commande non autorisée: {command_parts[0] if command_parts else 'vide'}"}
            
            # Exécuter la commande avec timeout
            result = subprocess.run(
                command,
                shell=True,
                cwd=work_dir,
                capture_output=True,
                text=True,
                timeout=30  # Timeout de 30 secondes
            )
            
            return {
                "success": True,
                "command": command,
                "return_code": result.returncode,
                "stdout": result.stdout,
                "stderr": result.stderr,
                "working_directory": working_directory
            }
            
        except subprocess.TimeoutExpired:
            return {"error": "Commande expirée (timeout)"}
        except Exception as e:
            logger.error(f"Erreur lors de l'exécution de '{command}': {e}")
            return {"error": str(e)}

# API Flask pour exposer les fonctionnalités
from flask import Flask, request, jsonify
from flask_cors import CORS

app = Flask(__name__)
CORS(app)

# Instance globale du gestionnaire de fichiers
file_manager = FileOperationsManager()

@app.route('/api/files/list', methods=['GET'])
def api_list_directory():
    directory = request.args.get('directory', '.')
    return jsonify(file_manager.list_directory(directory))

@app.route('/api/files/read', methods=['GET'])
def api_read_file():
    file_path = request.args.get('file_path')
    encoding = request.args.get('encoding', 'utf-8')
    
    if not file_path:
        return jsonify({"error": "file_path requis"}), 400
    
    return jsonify(file_manager.read_file(file_path, encoding))

@app.route('/api/files/write', methods=['POST'])
def api_write_file():
    data = request.get_json()
    
    if not data or 'file_path' not in data or 'content' not in data:
        return jsonify({"error": "file_path et content requis"}), 400
    
    result = file_manager.write_file(
        data['file_path'],
        data['content'],
        data.get('encoding', 'utf-8'),
        data.get('create_dirs', True)
    )
    
    return jsonify(result)

@app.route('/api/files/delete', methods=['DELETE'])
def api_delete_file():
    data = request.get_json()
    
    if not data or 'file_path' not in data:
        return jsonify({"error": "file_path requis"}), 400
    
    result = file_manager.delete_file(
        data['file_path'],
        data.get('create_backup', True)
    )
    
    return jsonify(result)

@app.route('/api/files/move', methods=['POST'])
def api_move_file():
    data = request.get_json()
    
    if not data or 'source_path' not in data or 'destination_path' not in data:
        return jsonify({"error": "source_path et destination_path requis"}), 400
    
    return jsonify(file_manager.move_file(data['source_path'], data['destination_path']))

@app.route('/api/files/copy', methods=['POST'])
def api_copy_file():
    data = request.get_json()
    
    if not data or 'source_path' not in data or 'destination_path' not in data:
        return jsonify({"error": "source_path et destination_path requis"}), 400
    
    return jsonify(file_manager.copy_file(data['source_path'], data['destination_path']))

@app.route('/api/files/search', methods=['GET'])
def api_search_files():
    pattern = request.args.get('pattern')
    directory = request.args.get('directory', '.')
    include_content = request.args.get('include_content', 'false').lower() == 'true'
    
    if not pattern:
        return jsonify({"error": "pattern requis"}), 400
    
    return jsonify(file_manager.search_files(pattern, directory, include_content))

@app.route('/api/files/stats', methods=['GET'])
def api_file_stats():
    directory = request.args.get('directory', '.')
    return jsonify(file_manager.get_file_stats(directory))

@app.route('/api/files/mkdir', methods=['POST'])
def api_create_directory():
    data = request.get_json()
    
    if not data or 'directory_path' not in data:
        return jsonify({"error": "directory_path requis"}), 400
    
    return jsonify(file_manager.create_directory(data['directory_path']))

@app.route('/api/files/archive', methods=['POST'])
def api_create_archive():
    data = request.get_json()
    
    if not data or 'source_path' not in data or 'archive_name' not in data:
        return jsonify({"error": "source_path et archive_name requis"}), 400
    
    return jsonify(file_manager.create_archive(data['source_path'], data['archive_name']))

@app.route('/api/files/execute', methods=['POST'])
def api_execute_command():
    data = request.get_json()
    
    if not data or 'command' not in data:
        return jsonify({"error": "command requis"}), 400
    
    return jsonify(file_manager.execute_command(
        data['command'],
        data.get('working_directory', '.')
    ))

if __name__ == "__main__":
    app.run(host='0.0.0.0', port=5000, debug=True)
