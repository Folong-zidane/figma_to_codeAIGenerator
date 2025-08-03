# Fichier: backend/services/figma_asset_service.py (VERSION FINALE, ROBUSTE ET OPTIMISÉE)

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
    # NOUVEAU : Liste des noms de pages à ignorer pour éviter de traiter les guides de style.
    IGNORE_PAGE_NAMES = ['colors', 'typography', 'icon', 'components', 'variants', 'header', 'section', 'style guide']

    def __init__(self, file_service: FileService):
        if not settings.FIGMA_API_TOKEN:
            raise ValueError("Le FIGMA_API_TOKEN doit être configuré dans le .env")
        self.headers = {'X-Figma-Token': settings.FIGMA_API_TOKEN}
        self.file_service = file_service

    def _extract_file_key(self, figma_url: str) -> str:
        match = re.search(r"figma\.com/(?:file|design)/([a-zA-Z0-9_-]+)", figma_url)
        if not match:
            raise ValueError("Format d'URL Figma invalide.")
        return match.group(1)

    async def _get_file_nodes(self, session: aiohttp.ClientSession, file_key: str) -> Dict[str, Any]:
        url = f"{self.BASE_URL}/files/{file_key}"
        async with session.get(url) as response:
            response.raise_for_status()
            logger.info(f"Structure du fichier Figma {file_key} récupérée avec succès.")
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
        save_path.parent.mkdir(parents=True, exist_ok=True)
        async with session.get(url) as response:
            response.raise_for_status()
            async with aiofiles.open(save_path, 'wb') as f:
                await f.write(await response.read())
        logger.info(f"Asset sauvegardé : {save_path}")

    def _sanitize_name(self, name: Optional[str]) -> str:
        if not name:
            return "untitled_asset"
        return re.sub(r'[^\w\.-]', '_', name.strip()).lower()

    def _parse_node_to_simplified_structure(self, node: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        if not node.get('visible', True): return None

        node_type, content = node.get('type'), node.get('characters')
        simplified_type = "div"
        if node_type == 'TEXT': simplified_type = 'text'
        elif 'fills' in node and any(f.get('type') == 'IMAGE' for f in node.get('fills', [])): simplified_type = 'image'
        elif "button" in node.get('name', '').lower(): simplified_type = 'button'

        # --- DÉBUT DE LA NOUVELLE LOGIQUE D'EXTRACTION DE STYLE ---
        style_properties = {}
        
        # Extraire la couleur de fond (fills)
        if fills := node.get('fills'):
            for fill in fills:
                if fill.get('type') == 'SOLID' and fill.get('visible', True):
                    color = fill.get('color')
                    if color:
                        # Convertir RGBA (0-1) en HEX (#RRGGBB)
                        r = int(color.get('r', 0) * 255)
                        g = int(color.get('g', 0) * 255)
                        b = int(color.get('b', 0) * 255)
                        style_properties['backgroundColor'] = f'#{r:02x}{g:02x}{b:02x}'
                    break # On prend la première couleur solide visible

        # Extraire les propriétés du texte
        if node_type == 'TEXT':
            if style := node.get('style'):
                style_properties['fontSize'] = style.get('fontSize')
                style_properties['fontWeight'] = style.get('fontWeight')
                style_properties['textAlignHorizontal'] = style.get('textAlignHorizontal')
                # La couleur du texte est aussi dans 'fills' pour un noeud de type TEXT
                if 'backgroundColor' in style_properties:
                     style_properties['color'] = style_properties.pop('backgroundColor')

        # Extraire le rayon des coins
        if cornerRadius := node.get('cornerRadius'):
            style_properties['borderRadius'] = cornerRadius
            
        # --- FIN DE LA NOUVELLE LOGIQUE ---

        simplified = {
            "type": simplified_type, 
            "name": node.get('name'), 
            "bounds": node.get('absoluteBoundingBox'), 
            "content": content,
            "style": style_properties, # AJOUT DE L'OBJET DE STYLE
            "children": []
        }
        if 'children' in node:
            for child in node['children']:
                if s_child := self._parse_node_to_simplified_structure(child):
                    simplified['children'].append(s_child)
        return simplified
    

    async def analyze_figma_file(self, figma_url: str, assets_path: str) -> Dict[str, Any]:
        """Processus complet, optimisé et robuste : télécharge les assets et traduit la structure."""
        project_root = Path(assets_path).parent
        save_path = Path(assets_path)
        save_path.mkdir(parents=True, exist_ok=True)
        
        logger.info(f"Démarrage de l'analyse Figma. Assets sauvegardés dans : {save_path}")

        async with aiohttp.ClientSession(headers=self.headers) as session:
            file_key = self._extract_file_key(figma_url)
            file_data = await self._get_file_nodes(session, file_key)

            # NOUVEAU : Mise en cache du JSON brut pour le débogage
            cache_dir = project_root / ".figma_cache"
            cache_dir.mkdir(parents=True, exist_ok=True)
            async with aiofiles.open(cache_dir / f"{file_key}.json", "w") as f:
                await f.write(json.dumps(file_data, indent=2))
            logger.info(f"Structure Figma brute sauvegardée dans le cache : {cache_dir / f'{file_key}.json'}")
            
            pages_data = []
            for canvas in file_data['document']['children']:
                if canvas.get('type') == 'CANVAS':
                    for page_frame in canvas.get('children', []):
                        page_name_lower = page_frame.get('name', 'UntitledPage').lower()
                        
                        # CORRECTION : On ne traite que les FRAMES qui ne sont pas dans la liste d'ignorés
                        if page_frame.get('type') == 'FRAME' and not any(ignored in page_name_lower for ignored in self.IGNORE_PAGE_NAMES):
                            page_name_original = page_frame.get('name', 'UntitledPage')
                            logger.info(f"Traitement de la page d'application : '{page_name_original}'")
                            
                            image_nodes = self._find_image_nodes(page_frame)
                            image_urls = await self._get_image_urls(session, file_key, [n['id'] for n in image_nodes])
                            
                            downloaded_assets = []
                            for node in image_nodes:
                                if node_id := node.get('id'):
                                    if image_url := image_urls.get(node_id):
                                        filename = f"{self._sanitize_name(node.get('name') or f'image_{node_id}')}.png"
                                        try: # CORRECTION : Ajout de la gestion d'erreur pour un téléchargement robuste
                                            await self._download_image(session, image_url, save_path / filename)
                                            downloaded_assets.append({"node_name": node.get('name'), "public_path": f"/assets/{filename}"})
                                        except Exception as e:
                                            logger.warning(f"Impossible de télécharger l'asset '{filename}': {e}")
                            
                            structure = self._parse_node_to_simplified_structure(page_frame)
                            pages_data.append({"page_name": page_name_original, "assets": downloaded_assets, "structure": structure})
                        else:
                            # Log pour confirmer que les pages non pertinentes sont bien ignorées
                            logger.info(f"Page de guide de style ignorée : '{page_frame.get('name')}'")

            return {"design_name": file_data.get("name"), "pages": pages_data}