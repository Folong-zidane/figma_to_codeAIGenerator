# Fichier: backend/agents/routing_agent.py (NOUVEAU FICHIER)

import logging
import json
from typing import List
from backend.agents.base_agent import BaseAgent
from backend.models import AgentType, TaskInput
from backend.services.ai_service import AIService
from backend.services.vector_db import VectorDB
from backend.services.file_service import FileService
from backend.config import settings
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import JsonOutputParser

logger = logging.getLogger(__name__)

class RoutingAgent(BaseAgent):
    """
    Agent qui analyse l'ensemble des pages générées et le contexte du projet
    pour créer la navigation et les liens entre les composants.
    """
    type = AgentType.ROUTING_AGENT
    capabilities: List[str] = ["routing_analysis", "interaction_design", "nextjs_routing"]

    def __init__(self, ai_service: AIService, vector_db: VectorDB, file_service: FileService):
        super().__init__(ai_service, vector_db, file_service)

    async def execute_task(self, task: TaskInput) -> dict:
        """
        Le prompt de la tâche contiendra le "brief de projet" complet.
        """
        project_context = json.loads(task.prompt)
        logger.info(f"🔗 RoutingAgent: Analyzing project context for routing...")
        self.is_busy = True

        try:
            prompt = ChatPromptTemplate.from_template("""
                You are a Senior Frontend Architect specializing in Next.js.
                Your task is to analyze the provided project context, which includes the file structure and the content of key components, and then create a comprehensive routing plan.

                ### PROJECT CONTEXT:
                ```json
                {context}
                ```

                ### YOUR TASK:
                Generate a JSON plan with `modify_file` actions to implement navigation.
                1.  **Identify Navigation Links**: Look for buttons or links with names like "About", "Contact", "Home", "Login", etc.
                2.  **Determine Target Pages**: Match these links to the corresponding generated page components. For example, a "Login" button should link to the `LoginScreen.tsx` component.
                3.  **Use Next.js `<Link>`**: All navigation must be implemented using `<Link href="...">` from `next/link`.
                4.  **Create a Navbar (if needed)**: If multiple pages exist, it's good practice to create a central `Navbar.tsx` component, import it into `app/layout.tsx`, and make it responsible for navigation.
                5.  **Modify Components**: Generate `modify_file` actions to wrap the navigation elements (like `<button>`) with the appropriate `<Link>` tag.

                ### EXAMPLE RESPONSE (JSON only):
                ```json
                {{
                  "plan": [
                    {{
                      "action": "write_file",
                      "parameters": {{
                        "path": "projects/default_project/components/Navbar.tsx",
                        "content": "import Link from 'next/link'; export const Navbar = () => ( <nav>...</nav> );"
                      }}
                    }},
                    {{
                      "action": "modify_file",
                      "parameters": {{
                        "path": "projects/default_project/app/layout.tsx",
                        "instructions": "Import the new Navbar component and add it inside the body tag, before the {children}."
                      }}
                    }},
                    {{
                      "action": "modify_file",
                      "parameters": {{
                        "path": "projects/default_project/components/generated/HomeScreen.tsx",
                        "instructions": "Find the button with the text 'About Us' and wrap it with a Next.js <Link> component pointing to '/about'."
                      }}
                    }}
                  ]
                }}
                ```
                Now, generate the complete routing plan.
            """)
            
            llm = self.ai_service.get_model(provider=settings.ARCHITECT_PROVIDER)
            chain = prompt | llm | JsonOutputParser()
            
            routing_plan = await chain.ainvoke({"context": json.dumps(project_context, indent=2)})
            
            logger.info(f"✅ Routing plan generated with {len(routing_plan.get('plan', []))} steps.")
            return {"success": True, "data": routing_plan}

        except Exception as e:
            logger.error(f"Error in RoutingAgent: {e}", exc_info=True)
            return {"success": False, "error": str(e)}
        finally:
            self.is_busy = False