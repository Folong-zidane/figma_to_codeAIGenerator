// Fichier: components/project-manager.tsx (VERSION COMPLÈTE ET CORRIGÉE)

"use client"

import { useState, useEffect } from "react"
import { Card, CardHeader, CardTitle, CardContent } from "@/components/ui/card"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog"
import { Label } from "@/components/ui/label"
import { Folder, Plus, Database, RefreshCw } from "lucide-react" 
import { Skeleton } from "@/components/ui/skeleton"
import { Badge } from "@/components/ui/badge"
import { toast } from "sonner" // Utiliser un toast pour un meilleur feedback

// L'interface correspond à la réponse de l'API /api/v1/projects/list
interface Project {
  project_id: string;
  files: number;
  chunks: number;
}

export function ProjectManager() {
  const [projects, setProjects] = useState<Project[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [selectedProject, setSelectedProject] = useState<string | null>(null);
  const [isIndexing, setIsIndexing] = useState<string | null>(null); // Suivre l'indexation par projet

  // Fonction pour récupérer la liste des projets depuis le backend
  const fetchProjects = async () => {
    setIsLoading(true);
    try {
        const response = await fetch(`${process.env.NEXT_PUBLIC_PYTHON_BACKEND_URL || 'http://localhost:5000'}/api/v1/projects/list`);
        if (!response.ok) {
            throw new Error("Erreur de chargement des projets.");
        }
        const data = await response.json();
        const projectList: Project[] = data.projects || [];
        setProjects(projectList);

        // Sélectionner le premier projet par défaut si aucun n'est sélectionné
        if (projectList.length > 0 && !selectedProject) {
            setSelectedProject(projectList[0].project_id);
        }
    } catch (error) {
        console.error("Échec du fetch des projets:", error);
        toast.error("Impossible de charger les projets", { description: error instanceof Error ? error.message : "Erreur inconnue." });
        setProjects([]); // Vider en cas d'erreur
    } finally {
        setIsLoading(false);
    }
  };

  // Charger les projets au montage du composant
  useEffect(() => {
    fetchProjects();
  }, []);

  // Gérer l'indexation d'un projet
  const handleIndexProject = async (projectId: string) => {
    // Le chemin est déduit du nom du projet, comme le suggère votre structure de projet
    const projectPath = `projects/${projectId}`;
    
    setIsIndexing(projectId);
    toast.info(`Indexation du projet '${projectId}' en cours...`);

    try {
        const response = await fetch(`${process.env.NEXT_PUBLIC_PYTHON_BACKEND_URL || 'http://localhost:5000'}/api/v1/projects/index`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ project_id: projectId, path: projectPath }),
        });
        const data = await response.json();
        if (!response.ok) {
            throw new Error(data.detail || "Échec de l'indexation");
        }
        toast.success(`Projet '${projectId}' indexé avec succès !`, {
          description: `${data.stats.files_indexed} fichiers et ${data.stats.chunks_created} chunks ajoutés.`,
        });
        // Rafraîchir la liste pour voir les nouvelles stats
        await fetchProjects();
    } catch (error) {
        toast.error(`Échec de l'indexation de '${projectId}'`, {
            description: error instanceof Error ? error.message : "Une erreur est survenue.",
        });
    } finally {
        setIsIndexing(null);
    }
  };

  if (isLoading) {
    return (
      <Card className="flex flex-col h-full border-0 shadow-none rounded-none">
          <CardHeader className="p-2 border-b">
              <Skeleton className="h-6 w-3/4" />
          </CardHeader>
          <CardContent className="p-2 space-y-2">
            <Skeleton className="h-10 w-full" />
            <Skeleton className="h-10 w-full" />
            <Skeleton className="h-10 w-full" />
          </CardContent>
      </Card>
    );
  }

  return (
   
  <div className="flex flex-col p-2 border-b">
    <div className="flex justify-between items-center mb-2">
      <h3 className="text-lg font-semibold px-2">Projets</h3>
      <Dialog>
        <DialogTrigger asChild>
          <Button size="sm" variant="ghost">
            <Plus className="h-4 w-4" />
          </Button>
        </DialogTrigger>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Nouveau Projet</DialogTitle>
          </DialogHeader>
          <div className="pt-4 space-y-4">
            <div>
              <Label htmlFor="project-name">Nom du projet</Label>
              <Input id="project-name" placeholder="mon-super-projet" />
            </div>
            <Button className="w-full" disabled>
              Créer (Bientôt disponible)
            </Button>
          </div>
        </DialogContent>
      </Dialog>
    </div>
    
    <div className="p-2 flex-1 overflow-auto">
      <div className="space-y-1">
        {projects.map(project => (
          <div key={project.project_id} className="flex items-center gap-1">
            <Button
              variant={selectedProject === project.project_id ? "secondary" : "ghost"}
              className="w-full justify-start gap-2 h-9"
              onClick={() => setSelectedProject(project.project_id)}
            >
              <Folder className="h-4 w-4" />
              <span className="truncate">{project.project_id}</span>
              <Badge variant="outline" className="ml-auto">
                {project.files} fichiers
              </Badge>
            </Button>
            <Button 
              size="icon" 
              variant="ghost" 
              className="h-9 w-9 flex-shrink-0"
              onClick={() => handleIndexProject(project.project_id)}
              disabled={isIndexing === project.project_id}
              title={`Indexer le projet ${project.project_id}`}
            >
              {isIndexing === project.project_id ? (
                <RefreshCw className="h-4 w-4 animate-spin" />
              ) : (
                <Database className="h-4 w-4" />
              )}
            </Button>
          </div>
        ))}
      </div>
    </div>
  </div>
);
}

export default ProjectManager;