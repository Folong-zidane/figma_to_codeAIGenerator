# Fichier: backend/services/figma_asset_service.py (VERSION MULTI-PAGE)

import logging
import re
import json
import aiohttp
import aiofiles
from pathlib import Path
from typing import Dict, Any, List, Optional

from backend.config import settings
from backend.services.file_service import FileService

logger = logging.getLogger(__name__)

class FigmaAssetService:
    BASE_URL = "https://api.figma.com/v1"

    def __init__(self, file_service: FileService):
        if not settings.FIGMA_API_TOKEN:
            raise ValueError("Le FIGMA_API_TOKEN doit être configuré dans le .env")
        self.headers = {'X-Figma-Token': settings.FIGMA_API_TOKEN}
        self.file_service = file_service

    def _extract_file_key(self, figma_url: str) -> str:
        match = re.search(r"figma\.com/(?:file|design)/([a-zA-Z0-9_-]+)", figma_url)
        if not match: raise ValueError("Format d'URL Figma invalide.")
        return match.group(1)

    async def _get_file_nodes(self, session: aiohttp.ClientSession, file_key: str) -> Dict[str, Any]:
        url = f"{self.BASE_URL}/files/{file_key}"
        async with session.get(url) as response:
            response.raise_for_status()
            logger.info(f"Structure du fichier Figma {file_key} récupérée.")
            return await response.json()

    def _find_image_nodes(self, node: Dict[str, Any]) -> List[Dict[str, Any]]:
        images = []
        if node.get('visible', True):
            if 'fills' in node and any(f.get('type') == 'IMAGE' and f.get('visible', True) for f in node.get('fills', [])):
                images.append(node)
            if 'children' in node:
                for child in node['children']:
                    images.extend(self._find_image_nodes(child))
        return images

    async def _get_image_urls(self, session: aiohttp.ClientSession, file_key: str, node_ids: List[str]) -> Dict[str, str]:
        if not node_ids: return {}
        url = f"{self.BASE_URL}/images/{file_key}?ids={','.join(node_ids)}&format=png&scale=2"
        async with session.get(url) as response:
            response.raise_for_status()
            data = await response.json()
            return data.get("images", {})

    async def _download_image(self, session: aiohttp.ClientSession, url: str, save_path: Path):
        async with session.get(url) as response:
            response.raise_for_status()
            save_path.parent.mkdir(parents=True, exist_ok=True)
            async with aiofiles.open(save_path, 'wb') as f:
                await f.write(await response.read())
        logger.info(f"Asset sauvegardé : {save_path}")

    def _sanitize_name(self, name: str) -> str:
        return re.sub(r'[^\w\.-]', '_', name.strip()).lower()

    def _parse_node_to_simplified_structure(self, node: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        if not node.get('visible', True): return None
        
        node_type = node.get('type')
        simplified_type = "div"
        if node_type == 'TEXT': simplified_type = 'text'
        elif 'fills' in node and any(f.get('type') == 'IMAGE' for f in node.get('fills', [])): simplified_type = 'image'
        elif "button" in node.get('name', '').lower(): simplified_type = 'button'

        simplified = {
            "type": simplified_type, "name": node.get('name'), "bounds": node.get('absoluteBoundingBox'),
            "content": node.get('characters'), "children": []
        }
        if 'children' in node:
            for child in node['children']:
                if s_child := self._parse_node_to_simplified_structure(child):
                    simplified['children'].append(s_child)
        return simplified

    async def process_figma_file(self, figma_url: str, project_id: str) -> Dict[str, Any]:
        """Processus complet : télécharge les assets et traduit la structure de TOUTES les pages."""
        async with aiohttp.ClientSession(headers=self.headers) as session:
            file_key = self._extract_file_key(figma_url)
            file_data = await self._get_file_nodes(session, file_key)

            # Sauvegarder le JSON brut pour le contexte futur
            cache_dir = Path.cwd() / "projects" / project_id / ".figma_cache"
            cache_dir.mkdir(parents=True, exist_ok=True)
            async with aiofiles.open(cache_dir / f"{file_key}.json", "w") as f:
                await f.write(json.dumps(file_data, indent=2))
            
            pages_data = []
            
            # Un fichier Figma a un canvas, qui a des enfants qui sont les "Pages" (des Frames)
            for page_node in file_data['document']['children']:
                if page_node.get('type') == 'CANVAS':
                    for top_level_frame in page_node.get('children', []):
                        if top_level_frame.get('type') == 'FRAME':
                            logger.info(f"Processing page: {top_level_frame.get('name')}")
                            
                            image_nodes = self._find_image_nodes(top_level_frame)
                            node_ids = [node['id'] for node in image_nodes]
                            image_urls = await self._get_image_urls(session, file_key, node_ids)
                            
                            downloaded_assets = []
                            assets_dir = Path("public/assets")
                            
                            for node in image_nodes:
                                if node['id'] in image_urls:
                                    filename = f"{self._sanitize_name(node['name'])}.png"
                                    save_path = Path.cwd() / "projects" / project_id / assets_dir / filename
                                    await self._download_image(session, image_urls[node['id']], save_path)
                                    downloaded_assets.append({"node_name": node['name'], "public_path": f"/assets/{filename}"})
                            
                            structure = self._parse_node_to_simplified_structure(top_level_frame)
                            
                            pages_data.append({
                                "page_name": top_level_frame.get('name'),
                                "assets": downloaded_assets,
                                "structure": structure
                            })

            return {
                "design_name": file_data.get("name"),
                "pages": pages_data
            }