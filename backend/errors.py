# backend/errors.py

class AgentError(Exception):
    """Erreur de base pour les agents."""
    pass

class CommandExecutionError(AgentError):
    """Erreur lors de l'exécution d'une commande."""
    pass

class InvalidCommandError(AgentError):
    """L'IA a généré une commande invalide."""
    pass