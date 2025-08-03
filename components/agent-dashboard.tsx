// Fichier: components/agent-dashboard.tsx (VERSION MISE À JOUR)
"use client";

import { useState, useEffect } from "react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Eye, Brain, Code, Shield, Activity, Clock, AlertCircle, TestTube2, GitCommit, BookOpen, Settings2 } from "lucide-react";
import { Skeleton } from "./ui/skeleton";
import { Alert, AlertDescription } from "./ui/alert";

interface AgentStatus {
  is_busy: boolean;
  tasks_completed: number;
}

interface BackendStatus {
  agents_status: {
    [key: string]: AgentStatus;
  };
}

interface AgentDefinition {
  id: string;
  name: string;
  type: string;
  icon: React.ElementType;
  description: string;
  status: AgentStatus;
}

// Définitions de tous nos agents
const agentDefinitions: Omit<AgentDefinition, 'status'>[] = [
  { id: "architect", name: "Architecte", type: "architect", icon: Brain, description: "Planifie les tâches et l'architecture du code." },
  { id: "vision", name: "Vision", type: "vision", icon: Eye, description: "Analyse les designs Figma et extrait les assets." },
  { id: "coder", name: "Codeur", type: "coder", icon: Code, description: "Génère et modifie le code source." },
  { id: "quality", name: "Qualité", type: "quality", icon: Shield, description: "Analyse la qualité et la sécurité du code." },
  { id: "testing", name: "Testeur", type: "testing_agent", icon: TestTube2, description: "Génère les tests unitaires et d'intégration." },
  { id: "documentation", name: "Rédacteur", type: "documentation_agent", icon: BookOpen, description: "Écrit la documentation pour les composants." },
  { id: "versioning", name: "DevOps", type: "versioning_agent", icon: GitCommit, description: "Gère le versionnement avec Git." },
];

export function AgentDashboard() {
  const [agents, setAgents] = useState<AgentDefinition[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const fetchAgentStatus = async () => {
      setError(null);
      try {
        const response = await fetch(`${process.env.NEXT_PUBLIC_PYTHON_BACKEND_URL || 'http://localhost:5000'}/api/v1/status`);
        if (!response.ok) throw new Error('Erreur réseau ou serveur');
        const backendStatus: BackendStatus = await response.json();
        
        const mergedAgents = agentDefinitions.map(def => ({
          ...def,
          status: backendStatus.agents_status[def.type] || { is_busy: false, tasks_completed: 0 },
        }));
        
        setAgents(mergedAgents);
      } catch (err) {
        setError(err instanceof Error ? err.message : "Erreur de chargement du statut des agents.");
      } finally {
        setIsLoading(false);
      }
    };

    fetchAgentStatus();
    const interval = setInterval(fetchAgentStatus, 5000);
    return () => clearInterval(interval);
  }, []);

  const getStatusVariant = (isBusy: boolean) => (isBusy ? "default" : "secondary");
  const getStatusIcon = (isBusy: boolean) => (isBusy ? <Activity className="h-3 w-3" /> : <Clock className="h-3 w-3" />);

  return (
    <div className="p-4">
        <div className="flex items-center gap-2 mb-4">
            <Settings2 className="h-6 w-6" />
            <h2 className="text-2xl font-bold tracking-tight">Tableau de Bord des Agents</h2>
        </div>
        {error && (<Alert variant="destructive" className="mb-4"><AlertCircle className="h-4 w-4" /><AlertDescription>{error}</AlertDescription></Alert>)}
        
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-4">
            {isLoading ? (
                Array.from({length: 4}).map((_, i) => (
                    <Card key={i}><CardHeader><Skeleton className="h-6 w-3/4" /></CardHeader><CardContent><Skeleton className="h-4 w-full" /></CardContent></Card>
                ))
            ) : (
                agents.map((agent) => (
                    <Card key={agent.id} className="hover:shadow-lg transition-shadow duration-300">
                        <CardHeader>
                            <div className="flex items-center justify-between">
                                <agent.icon className="h-7 w-7 text-primary" />
                                <Badge variant={getStatusVariant(agent.status.is_busy)}>
                                    {getStatusIcon(agent.status.is_busy)}
                                    <span className="ml-1">{agent.status.is_busy ? "Actif" : "En attente"}</span>
                                </Badge>
                            </div>
                            <CardTitle className="pt-2">{agent.name}</CardTitle>
                        </CardHeader>
                        <CardContent>
                            <p className="text-sm text-muted-foreground">{agent.description}</p>
                            <p className="text-xs text-muted-foreground mt-4">Tâches complétées : {agent.status.tasks_completed}</p>
                        </CardContent>
                    </Card>
                ))
            )}
        </div>
    </div>
  )
}