# Fichier: backend/models.py

from pydantic import BaseModel, Field
from typing import List, Optional, Literal, Dict, Any
from enum import Enum
import time

# --- Modèles pour la Configuration ---

class APIConfig(BaseModel):
    id: str
    name: str
    provider: Literal["anthropic", "google", "openai", "groq", "deepinfra"]
    apiKey: str
    model: str
    enabled: bool
    priority: int
    maxTokens: Optional[int] = 4000
    temperature: Optional[float] = 0.7

class FileSystemConfig(BaseModel):
    basePath: str
    allowedExtensions: List[str]
    maxFileSize: int

class AIConfig(BaseModel):
    defaultProvider: str
    maxRetries: int
    timeout: int
    rotationThreshold: Optional[int] = 95

# NOTE: J'ai modifié ce modèle pour correspondre à son utilisation dans `main.py`
class SystemConfig(BaseModel):
    model_provider: str
    openai_api_key_set: bool
    anthropic_api_key_set: bool

# --- Modèles pour les Tâches & Agents ---

class AgentType(str, Enum):
    ARCHITECT = "architect"
    CODER = "coder"
    QUALITY = "quality"
    VISION = "vision"
    CONTEXT_ANALYZER = "context_analyzer"
    PREPROCESSOR="preprocessor"
    TASK_PREPROCESSOR = "task_preprocessor" 
    LEARNING_AGENT = "learning_agent"       
    TESTING_AGENT = "testing_agent"
    SECURITY_AGENT = "security_agent"
    DOCUMENTATION_AGENT = "documentation_agent"
    DESIGN_SYSTEM_AGENT = "design_system_agent"
    ROUTING_AGENT = "routing_agent"
    VERSIONING_AGENT = "versioning_agent"
    DEPLOYMENT_AGENT = "deployment_agent"
   
   
class TaskStatus(str, Enum):
    QUEUED = "queued"
    RUNNING = "running"
    COMPLETED = "completed"
    ERROR = "error"
    PAUSED = "paused"
    CANCELLED = "cancelled"
    SCHEDULED = "scheduled"
    

class Task(BaseModel):
    id: str
    title: str
    description: str
    project_id: str
    priority: int
    status: TaskStatus = TaskStatus.QUEUED
    type: Optional[AgentType] = None
    created_at: float = Field(default_factory=time.time)
    started_at: Optional[float] = None
    completed_at: Optional[float] = None
    result: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    sub_tasks: List[Dict[str, Any]] = []
    status: TaskStatus = TaskStatus.QUEUED
    type: AgentType
    scheduled_at: Optional[float] = None 
    plan_to_execute: Optional[List[Dict[str, Any]]] = None 
    created_at: float = Field(default_factory=time.time)
    estimated_complexity: float = 0.5
    required_capabilities: List[str] = []
    plan_to_execute: Optional[List[Dict[str, Any]]] = None
    parent_task_id: Optional[str] = None
    result: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    
class TaskInput(BaseModel):
    prompt: str
    project_id: str = "default_project"

# ====================================================================
# --- AJOUT DES MODÈLES MANQUANTS ---
# ====================================================================

# --- Modèles pour la gestion de fichiers ---
class FilePath(BaseModel):
    path: str

class FileContent(BaseModel):
    path: str
    content: str

class FileList(BaseModel):
    files: List[Dict[str, Any]]

# --- Modèle pour le fournisseur d'IA ---
class AIProvider(str, Enum):
    OPENAI = "openai"
    ANTHROPIC = "anthropic"