# Fichier: backend/agents/design_system_agent.py (NOUVEAU FICHIER)

import logging
import json
from typing import List
from backend.agents.base_agent import BaseAgent
from backend.models import AgentType, TaskInput
from backend.services.ai_service import AIService
from backend.services.vector_db import VectorDB
from backend.services.file_service import FileService
from backend.services.figma_asset_service import FigmaAssetService
from backend.config import settings
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import JsonOutputParser

logger = logging.getLogger(__name__)

class DesignSystemAgent(BaseAgent):
    """
    Agent qui analyse un fichier Figma pour en extraire les "Design Tokens"
    (couleurs, typographies, espacements) et les préparer pour une utilisation
    dans un projet web (ex: tailwind.config.js).
    """
    type = AgentType.DESIGN_SYSTEM_AGENT
    capabilities: List[str] = ["design_system_analysis", "design_token_extraction", "figma_styles"]

    def __init__(self, ai_service: AIService, vector_db: VectorDB, file_service: FileService):
        super().__init__(ai_service, vector_db, file_service)
        self.figma_service = FigmaAssetService(file_service) # Utilise le service existant

    async def execute_task(self, task: TaskInput) -> dict:
        figma_url = task.prompt
        logger.info(f"🎨 DesignSystemAgent: Extracting design tokens from {figma_url}...")
        self.is_busy = True
        try:
            file_key = self.figma_service._extract_file_key(figma_url)
            
            # Figma API a un endpoint spécifique pour les styles du fichier
            async with self.figma_service.session as session:
                 url = f"{self.figma_service.BASE_URL}/files/{file_key}/styles"
                 async with session.get(url) as response:
                    response.raise_for_status()
                    styles_data = await response.json()

            prompt = ChatPromptTemplate.from_template("""
                You are a Design System Specialist. Your task is to analyze the provided Figma styles data and convert it into a structured JSON object of design tokens compatible with Tailwind CSS.

                ### FIGMA STYLES DATA:
                ```json
                {figma_styles}
                ```

                ### YOUR TASK:
                1.  **Extract Colors**: Identify all color styles. Create a `colors` object. Use descriptive names (e.g., `primary`, `background`, `text-muted`).
                2.  **Extract Typography**: Identify all text styles. Create a `typography` object detailing `fontFamily`, `fontSize`, and `fontWeight` for different text types (e.g., `heading1`, `body`, `caption`).
                3.  **Propose Spacing**: Based on common layouts, propose a base spacing unit and a scale (e.g., `sm`, `md`, `lg`).

                ### JSON RESPONSE FORMAT:
                ```json
                {{
                  "colors": {{
                    "primary": "#4A90E2",
                    "secondary": "#50E3C2",
                    "background": "#FFFFFF",
                    "text-main": "#333333"
                  }},
                  "typography": {{
                    "h1": {{ "fontFamily": "Inter", "fontSize": "32px", "fontWeight": 700 }},
                    "body": {{ "fontFamily": "Inter", "fontSize": "16px", "fontWeight": 400 }}
                  }},
                  "spacing": {{
                    "base": "4px",
                    "scale": {{ "sm": "8px", "md": "16px", "lg": "24px" }}
                  }}
                }}
                ```
                Now, generate the design tokens JSON.
            """)
            
            llm = self.ai_service.get_model(provider=settings.VISION_PROVIDER)
            chain = prompt | llm | JsonOutputParser()
            
            design_tokens = await chain.ainvoke({"figma_styles": json.dumps(styles_data, indent=2)})

            # Créer un plan pour écrire le fichier de design tokens
            plan = [{
                "action": "write_file",
                "parameters": {
                    "path": f"projects/{task.project_id}/design_tokens.json",
                    "content": json.dumps(design_tokens, indent=2)
                }
            }]
            
            logger.info(f"✅ Design tokens extracted successfully for project {task.project_id}.")
            return {"success": True, "data": {"plan": plan, "message": "Design tokens générés."}}

        except Exception as e:
            logger.error(f"Error in DesignSystemAgent: {e}", exc_info=True)
            return {"success": False, "error": str(e)}
        finally:
            self.is_busy = False