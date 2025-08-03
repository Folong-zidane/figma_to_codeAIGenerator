#!/usr/bin/env python3
"""
Indexeur de projets pour la base de données vectorielle
"""

import os
import argparse
import logging
from pathlib import Path
import chromadb
from chromadb.config import Settings
import hashlib
import json
from datetime import datetime

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ProjectIndexer:
    """Indexeur intelligent de projets de code"""
    
    def __init__(self, db_path: str = "./vector_db"):
        self.client = chromadb.PersistentClient(
            path=db_path,
            settings=Settings(anonymized_telemetry=False)
        )
        self.collection = self.client.get_or_create_collection(
            name="codebase_context",
            metadata={"description": "Code source et contexte des projets"}
        )
        
        # Extensions de fichiers supportées
        self.supported_extensions = {
            '.js', '.jsx', '.ts', '.tsx',  # JavaScript/TypeScript
            '.py', '.pyx',                  # Python
            '.html', '.htm',                # HTML
            '.css', '.scss', '.sass',       # CSS
            '.json', '.yaml', '.yml',       # Configuration
            '.md', '.mdx',                  # Documentation
            '.sql',                         # SQL
            '.php',                         # PHP
            '.java', '.kt',                 # Java/Kotlin
            '.swift',                       # Swift
            '.go',                          # Go
            '.rs',                          # Rust
            '.cpp', '.c', '.h',            # C/C++
            '.cs',                          # C#
            '.rb',                          # Ruby
            '.vue',                         # Vue.js
            '.svelte'                       # Svelte
        }
        
        # Dossiers à ignorer
        self.ignored_dirs = {
            'node_modules', '.git', '.svn', '.hg',
            'dist', 'build', 'target', 'bin', 'obj',
            '__pycache__', '.pytest_cache', '.mypy_cache',
            'venv', 'env', '.env', 'virtualenv',
            '.next', '.nuxt', '.vuepress',
            'coverage', '.coverage', '.nyc_output',
            'logs', 'log', 'tmp', 'temp',
            '.DS_Store', 'Thumbs.db'
        }
    
    def should_index_file(self, file_path: Path) -> bool:
        """Détermine si un fichier doit être indexé"""
        # Vérifier l'extension
        if file_path.suffix.lower() not in self.supported_extensions:
            return False
        
        # Vérifier la taille (ignorer les fichiers trop gros)
        try:
            if file_path.stat().st_size > 1024 * 1024:  # 1MB
                return False
        except OSError:
            return False
        
        # Vérifier si c'est un fichier de test ou de configuration
        name_lower = file_path.name.lower()
        if any(pattern in name_lower for pattern in ['.test.', '.spec.', '.min.', '.bundle.']):
            return False
        
        return True
    
    def extract_file_metadata(self, file_path: Path, project_id: str) -> dict:
        """Extrait les métadonnées d'un fichier"""
        try:
            stat = file_path.stat()
            
            # Calculer le hash du contenu pour détecter les changements
            with open(file_path, 'rb') as f:
                content_hash = hashlib.md5(f.read()).hexdigest()
            
            return {
                "project_id": project_id,
                "file_path": str(file_path),
                "file_name": file_path.name,
                "file_extension": file_path.suffix.lower(),
                "file_size": stat.st_size,
                "modified_time": datetime.fromtimestamp(stat.st_mtime).isoformat(),
                "content_hash": content_hash,
                "relative_path": str(file_path.relative_to(file_path.parents[len(file_path.parents)-1]))
            }
        except Exception as e:
            logger.warning(f"Erreur lors de l'extraction des métadonnées de {file_path}: {e}")
            return {}
    
    def chunk_content(self, content: str, max_chunk_size: int = 2000) -> list:
        """Divise le contenu en chunks pour une meilleure recherche"""
        if len(content) <= max_chunk_size:
            return [content]
        
        chunks = []
        lines = content.split('\n')
        current_chunk = []
        current_size = 0
        
        for line in lines:
            line_size = len(line) + 1  # +1 pour le \n
            
            if current_size + line_size > max_chunk_size and current_chunk:
                chunks.append('\n'.join(current_chunk))
                current_chunk = [line]
                current_size = line_size
            else:
                current_chunk.append(line)
                current_size += line_size
        
        if current_chunk:
            chunks.append('\n'.join(current_chunk))
        
        return chunks
    
    def index_file(self, file_path: Path, project_id: str) -> int:
        """Indexe un fichier spécifique"""
        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()
            
            if not content.strip():
                return 0
            
            metadata = self.extract_file_metadata(file_path, project_id)
            chunks = self.chunk_content(content)
            
            documents = []
            metadatas = []
            ids = []
            
            for i, chunk in enumerate(chunks):
                chunk_metadata = metadata.copy()
                chunk_metadata.update({
                    "chunk_index": i,
                    "total_chunks": len(chunks),
                    "chunk_size": len(chunk)
                })
                
                documents.append(chunk)
                metadatas.append(chunk_metadata)
                ids.append(f"{project_id}_{metadata['content_hash']}_{i}")
            
            # Supprimer les anciens chunks de ce fichier
            try:
                existing_ids = self.collection.get(
                    where={"$and": [
                        {"project_id": {"$eq": project_id}},
                        {"file_path": {"$eq": str(file_path)}}
                    ]}
                )["ids"]
                
                if existing_ids:
                    self.collection.delete(ids=existing_ids)
            except Exception:
                pass  # Ignorer si pas d'anciens chunks
            
            # Ajouter les nouveaux chunks
            self.collection.add(
                documents=documents,
                metadatas=metadatas,
                ids=ids
            )
            
            return len(chunks)
            
        except Exception as e:
            logger.error(f"Erreur lors de l'indexation de {file_path}: {e}")
            return 0
    
    def index_project(self, project_path: str, project_id: str, 
                     force_reindex: bool = False) -> dict:
        """Indexe un projet complet"""
        project_path = Path(project_path).resolve()
        
        if not project_path.exists():
            raise ValueError(f"Le chemin {project_path} n'existe pas")
        
        logger.info(f"Indexation du projet {project_id} depuis {project_path}")
        
        stats = {
            "files_processed": 0,
            "files_indexed": 0,
            "chunks_created": 0,
            "files_skipped": 0,
            "errors": 0
        }
        
        # Parcourir récursivement le projet
        for root, dirs, files in os.walk(project_path):
            # Filtrer les dossiers à ignorer
            dirs[:] = [d for d in dirs if d not in self.ignored_dirs]
            
            for file in files:
                file_path = Path(root) / file
                stats["files_processed"] += 1
                
                if not self.should_index_file(file_path):
                    stats["files_skipped"] += 1
                    continue
                
                try:
                    chunks_count = self.index_file(file_path, project_id)
                    if chunks_count > 0:
                        stats["files_indexed"] += 1
                        stats["chunks_created"] += chunks_count
                        logger.debug(f"Indexé {file_path} ({chunks_count} chunks)")
                    else:
                        stats["files_skipped"] += 1
                        
                except Exception as e:
                    stats["errors"] += 1
                    logger.error(f"Erreur lors de l'indexation de {file_path}: {e}")
        
        # Sauvegarder les métadonnées du projet
        project_metadata = {
            "project_id": project_id,
            "project_path": str(project_path),
            "indexed_at": datetime.now().isoformat(),
            "stats": stats
        }
        
        metadata_file = project_path / ".ai_agents_metadata.json"
        try:
            with open(metadata_file, 'w') as f:
                json.dump(project_metadata, f, indent=2)
        except Exception as e:
            logger.warning(f"Impossible de sauvegarder les métadonnées: {e}")
        
        logger.info(f"Indexation terminée: {stats}")
        return stats
    
    def search_project(self, project_id: str, query: str, n_results: int = 10) -> list:
        """Recherche dans un projet spécifique"""
        try:
            results = self.collection.query(
                query_texts=[query],
                n_results=n_results,
                where={"project_id": {"$eq": project_id}}
            )
            
            search_results = []
            if results['documents']:
                for i, doc in enumerate(results['documents'][0]):
                    search_results.append({
                        "content": doc,
                        "metadata": results['metadatas'][0][i],
                        "distance": results['distances'][0][i] if 'distances' in results else 0
                    })
            
            return search_results
            
        except Exception as e:
            logger.error(f"Erreur lors de la recherche: {e}")
            return []
    
    def list_projects(self) -> list:
        """Liste tous les projets indexés"""
        try:
            all_metadata = self.collection.get()["metadatas"]
            projects = {}
            
            for metadata in all_metadata:
                project_id = metadata.get("project_id")
                if project_id:
                    if project_id not in projects:
                        projects[project_id] = {
                            "project_id": project_id,
                            "files": set(),
                            "chunks": 0
                        }
                    
                    projects[project_id]["files"].add(metadata.get("file_path"))
                    projects[project_id]["chunks"] += 1
            
            # Convertir les sets en listes pour la sérialisation JSON
            for project in projects.values():
                project["files"] = len(project["files"])
            
            return list(projects.values())
            
        except Exception as e:
            logger.error(f"Erreur lors de la liste des projets: {e}")
            return []
    
    def delete_project(self, project_id: str) -> bool:
        """Supprime un projet de l'index"""
        try:
            # Récupérer tous les IDs du projet
            project_data = self.collection.get(
                where={"project_id": {"$eq": project_id}}
            )
            
            if project_data["ids"]:
                self.collection.delete(ids=project_data["ids"])
                logger.info(f"Projet {project_id} supprimé ({len(project_data['ids'])} chunks)")
                return True
            else:
                logger.warning(f"Aucun chunk trouvé pour le projet {project_id}")
                return False
                
        except Exception as e:
            logger.error(f"Erreur lors de la suppression du projet {project_id}: {e}")
            return False

def main():
    """Interface en ligne de commande"""
    parser = argparse.ArgumentParser(description="Indexeur de projets pour les agents IA")
    parser.add_argument("command", choices=["index", "search", "list", "delete"], 
                       help="Commande à exécuter")
    parser.add_argument("--project-path", "-p", help="Chemin vers le projet")
    parser.add_argument("--project-id", "-i", help="ID du projet")
    parser.add_argument("--query", "-q", help="Requête de recherche")
    parser.add_argument("--results", "-r", type=int, default=10,
                       help="Nombre de résultats à retourner")
    parser.add_argument("--db-path", "-d", default="./vector_db",
                       help="Chemin vers la base de données vectorielle")
    
    args = parser.parse_args()
    
    indexer = ProjectIndexer(args.db_path)
    
    try:
        if args.command == "index":
            if not args.project_path or not args.project_id:
                print("❌ --project-path et --project-id sont requis pour l'indexation")
                return 1
            
            print(f"🔍 Indexation du projet {args.project_id}...")
            stats = indexer.index_project(args.project_path, args.project_id)
            
            print(f"✅ Indexation terminée !")
            print(f"📁 Fichiers traités: {stats['files_processed']}")
            print(f"📝 Fichiers indexés: {stats['files_indexed']}")
            print(f"🧩 Chunks créés: {stats['chunks_created']}")
            print(f"⏭️  Fichiers ignorés: {stats['files_skipped']}")
            if stats['errors'] > 0:
                print(f"⚠️  Erreurs: {stats['errors']}")
        
        elif args.command == "search":
            if not args.query or not args.project_id:
                print("❌ --query et --project-id sont requis pour la recherche")
                return 1
            
            print(f"🔍 Recherche de '{args.query}' dans le projet {args.project_id}...")
            results = indexer.search_project(args.project_id, args.query, args.results)
            
            if results:
                print(f"✅ {len(results)} résultat(s) trouvé(s) :")
                for i, result in enumerate(results, 1):
                    print(f"\n📄 Résultat {i}:")
                    print(f"   Fichier: {result['metadata']['file_path']}")
                    print(f"   Distance: {result['distance']:.3f}")
                    print(f"   Extrait: {result['content'][:200]}...")
            else:
                print("❌ Aucun résultat trouvé")
        
        elif args.command == "list":
            print("📋 Projets indexés :")
            projects = indexer.list_projects()
            
            if projects:
                for project in projects:
                    print(f"\n🗂️  {project['project_id']}")
                    print(f"   📁 Fichiers: {project['files']}")
                    print(f"   🧩 Chunks: {project['chunks']}")
            else:
                print("❌ Aucun projet indexé")
        
        elif args.command == "delete":
            if not args.project_id:
                print("❌ --project-id est requis pour la suppression")
                return 1
            
            confirm = input(f"⚠️  Êtes-vous sûr de vouloir supprimer le projet '{args.project_id}' ? (y/N): ")
            if confirm.lower() == 'y':
                success = indexer.delete_project(args.project_id)
                if success:
                    print(f"✅ Projet {args.project_id} supprimé")
                else:
                    print(f"❌ Erreur lors de la suppression")
            else:
                print("❌ Suppression annulée")
        
        return 0
        
    except KeyboardInterrupt:
        print("\n❌ Opération interrompue par l'utilisateur")
        return 1
    except Exception as e:
        print(f"❌ Erreur: {e}")
        return 1

if __name__ == "__main__":
    exit(main())
