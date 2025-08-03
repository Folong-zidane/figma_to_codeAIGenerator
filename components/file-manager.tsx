"use client"

import React, { useState, useEffect } from "react"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Textarea } from "@/components/ui/textarea"
import { Alert, AlertDescription } from "@/components/ui/alert"
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog"
import { ContextMenu, ContextMenuContent, ContextMenuItem, ContextMenuTrigger } from "@/components/ui/context-menu"
import {
  FolderOpen,
  File,
  Plus,
  Edit,
  Trash2,
  Search,
  RefreshCw,
  Code,
  ImageIcon,
  FileText,
  Eye,
  Save,
  X,
  AlertCircle,
  Folder,
} from "lucide-react"
import { cn } from "@/lib/utils"

interface FileItem {
  name: string
  path: string
  type: "file" | "directory"
  size?: number
  modified?: string
  extension?: string
}

export function FileManager({ selectedProject }: { selectedProject?: string | null }) {
  const [currentPath, setCurrentPath] = useState(selectedProject || ".");
  const [files, setFiles] = useState<FileItem[]>([])
  const [searchQuery, setSearchQuery] = useState("")
  const [isLoading, setIsLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [editingFile, setEditingFile] = useState<FileItem | null>(null)
  const [fileContent, setFileContent] = useState("")
  const [isSaving, setIsSaving] = useState(false)

  const loadFiles = async (path: string) => {
    setIsLoading(true)
    setError(null)
    try {
      const response = await fetch(`/api/files/list?path=${encodeURIComponent(path)}`)
      const data = await response.json()
      if (!response.ok || data.success === false) {
        throw new Error(data.error || "Échec du chargement des fichiers")
      }
      setFiles(data.files || [])
    } catch (err) {
      setError(err instanceof Error ? err.message : "Une erreur inconnue est survenue")
      setFiles([])
    } finally {
      setIsLoading(false)
    }
  }

  useEffect(() => {
    loadFiles(currentPath)
  }, [currentPath])

  const handleItemClick = async (item: FileItem) => {
    if (item.type === "directory") {
      setCurrentPath(item.path)
    } else {
      setIsLoading(true);
      setError(null);
      try {
        const res = await fetch(`/api/files/read?path=${encodeURIComponent(item.path)}`);
        const data = await res.json();
        if (!res.ok || data.success === false) throw new Error(data.error || "Impossible de lire le fichier");
        setEditingFile(item);
        setFileContent(data.content);
      } catch (e) {
        setError(e instanceof Error ? e.message : "Erreur de lecture");
      } finally {
        setIsLoading(false);
      }
    }
    
   }

   useEffect(() => {
    // Mettre à jour le chemin lorsque le projet sélectionné change
    if (selectedProject) {
      setCurrentPath(selectedProject);
    }
  }, [selectedProject]);

  useEffect(() => {
    // Charger les fichiers lorsque le chemin change
    if(currentPath) {
      loadFiles(currentPath);
    }
  }, [currentPath]);
  
  
    const handleSaveFile = async () => {
    if (!editingFile) return;
    setIsSaving(true);
    setError(null);
    try {
      const res = await fetch(`/api/files/write`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ path: editingFile.path, content: fileContent }),
      });
      const data = await res.json();
      if (!res.ok || data.success === false) throw new Error(data.error || "Erreur de sauvegarde");
      setEditingFile(null);
      setFileContent('');
      await loadFiles(currentPath); // Recharger la liste
    } catch (e) {
      setError(e instanceof Error ? e.message : "Erreur de sauvegarde");
    } finally {
      setIsSaving(false);
    }
  };

  const handleDeleteFile = async (item: FileItem) => {
    if (confirm(`Êtes-vous sûr de vouloir supprimer "${item.name}" ?`)) {
      setError(null);
      try {
        const res = await fetch(`/api/files/delete`, {
          method: 'DELETE',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ path: item.path }),
        });
        const data = await res.json();
        if (!res.ok || data.success === false) throw new Error(data.error || "Erreur de suppression");
        await loadFiles(currentPath);
      } catch (e) {
        setError(e instanceof Error ? e.message : "Erreur de suppression");
      }
    }
  };


  const getFileIcon = (item: FileItem) => {
    if (item.type === "directory") return <Folder className="h-4 w-4 text-blue-500" />
    switch (item.extension) {
      case ".js": case ".ts": case ".jsx": case ".tsx": return <Code className="h-4 w-4 text-yellow-500" />
      case ".png": case ".jpg": case ".svg": return <ImageIcon className="h-4 w-4 text-green-500" />
      default: return <File className="h-4 w-4 text-gray-500" />
    }
  }

  const filteredFiles = files.filter((file) => file.name.toLowerCase().includes(searchQuery.toLowerCase()))
  const pathParts = currentPath === '.' ? [] : currentPath.split("/").filter(Boolean);
  const navigateToPath = (index: number) => setCurrentPath(index < 0 ? '.' : pathParts.slice(0, index + 1).join("/"));

  return (
    <div className="flex flex-col h-full">
        <div className="flex items-center gap-2 p-2 border-b">
             <Button onClick={() => loadFiles(currentPath)} variant="outline" size="icon" disabled={isLoading}>
                <RefreshCw className={cn("h-4 w-4", isLoading && "animate-spin")} />
            </Button>
            <Input placeholder="Rechercher..." value={searchQuery} onChange={(e) => setSearchQuery(e.target.value)} className="w-full" />
        </div>
        <div className="flex items-center gap-1 p-2 text-sm border-b">
            <Button variant="ghost" size="icon" onClick={() => navigateToPath(-1)} className="h-6 w-6"><FolderOpen className="h-4 w-4" /></Button>
            <span>/</span>
            {pathParts.map((part, i) => (
              <React.Fragment key={i}>
                <Button variant="link" className="p-0 h-auto" onClick={() => navigateToPath(i)}>{part}</Button>
                <span>/</span>
              </React.Fragment>
            ))}
        </div>
        {error && <Alert variant="destructive" className="m-2"><AlertCircle className="h-4 w-4" /><AlertDescription>{error}</AlertDescription></Alert>}
        <div className="flex-grow overflow-auto p-2">
            {isLoading ? <p className="text-center text-muted-foreground">Chargement...</p> : 
                !filteredFiles.length ? <p className="text-center text-muted-foreground">Dossier vide.</p> :
                filteredFiles.map((item) => (
                    <ContextMenu key={item.path}>
                        <ContextMenuTrigger>
                            <div className="flex items-center gap-2 p-1.5 rounded-md hover:bg-muted" onDoubleClick={() => handleItemClick(item)}>
                                {getFileIcon(item)}
                                <span className="flex-1 truncate">{item.name}</span>
                            </div>
                        </ContextMenuTrigger>
                        <ContextMenuContent>
                            <ContextMenuItem onClick={() => handleItemClick(item)}>{item.type === 'directory' ? 'Ouvrir' : 'Éditer'}</ContextMenuItem>
                            <ContextMenuItem onClick={() => handleDeleteFile(item)} className="text-destructive">Supprimer</ContextMenuItem>
                        </ContextMenuContent>
                    </ContextMenu>
            ))}
        </div>

        <Dialog open={!!editingFile} onOpenChange={() => setEditingFile(null)}>
          <DialogContent className="max-w-4xl h-[80vh] flex flex-col">
            <DialogHeader>
              <DialogTitle>{editingFile?.name}</DialogTitle>
              <DialogDescription>{editingFile?.path}</DialogDescription>
            </DialogHeader>
            <div className="flex-grow min-h-0">
              <Textarea value={fileContent} onChange={(e) => setFileContent(e.target.value)} className="h-full w-full resize-none font-mono" />
            </div>
            <div className="flex justify-end gap-2 pt-4">
              <Button variant="ghost" onClick={() => setEditingFile(null)}>Fermer</Button>
              <Button onClick={handleSaveFile} disabled={isSaving}>
                {isSaving ? <RefreshCw className="h-4 w-4 animate-spin mr-2"/> : <Save className="h-4 w-4 mr-2" />}
                Sauvegarder
              </Button>
            </div>
          </DialogContent>
        </Dialog>
    </div>
  )
}