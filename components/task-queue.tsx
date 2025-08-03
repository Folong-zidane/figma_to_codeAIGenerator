// Fichier: components/task-queue.tsx (VERSION AVEC ANNULATION)
"use client";

import React, { useState, useEffect } from "react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Progress } from "@/components/ui/progress";
import { Button } from "@/components/ui/button";
import { Clock, CheckCircle, AlertCircle, Play, RefreshCw, Bot, AlertTriangle, Eye, XCircle, Shield, Zap } from "lucide-react";
import { Skeleton } from "@/components/ui/skeleton";
import {
  Dialog, DialogContent, DialogHeader, DialogTitle, DialogTrigger,
} from "@/components/ui/dialog";
import { toast } from "sonner";
import ReactDiffViewer from 'react-diff-viewer';

interface Action {
  action: string;
  parameters: { path?: string; content?: string; instructions?: string; command?: string };
}

interface Evaluation {
  approval_level: string;
  risk_level: { value: number; name: string };
  reasoning: string;
}

interface ActionWithContext {
  action: string;
  parameters: any;
  context: { diff?: string };
  evaluation: Evaluation;
}

interface Task {
  id: string;
  title: string;
  status: "queued" | "running" | "completed" | "error" | "paused" | "scheduled" | "cancelled";
  result?: { status?: string; progress?: number; message?: string; plan?: Action[]; plan_details?: ActionWithContext[] };
  error?: string;
  scheduled_at?: number; // Timestamp
}

interface SystemStatus {
  running_tasks: Task[];
  queued_tasks: Task[];
}

const Countdown: React.FC<{ scheduledAt: number }> = ({ scheduledAt }) => {
    const [countdown, setCountdown] = useState(0);
    
    useEffect(() => {
        const calculateCountdown = () => {
            const now = Date.now() / 1000;
            const remaining = Math.max(0, scheduledAt - now);
            setCountdown(Math.round(remaining));
        };
        
        calculateCountdown();
        const interval = setInterval(calculateCountdown, 1000);
        return () => clearInterval(interval);
    }, [scheduledAt]);
    
    return <span className="font-mono">({countdown}s)</span>;
};

export function TaskQueue() {
  const [tasks, setTasks] = useState<Task[]>([]);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    const fetchStatus = async () => {
      try {
        const response = await fetch(`${process.env.NEXT_PUBLIC_PYTHON_BACKEND_URL || 'http://localhost:5000'}/api/v1/status`);
        if (!response.ok) throw new Error("Failed to fetch system status");
        const data: SystemStatus = await response.json();
        // Concaténer les tâches en cours (qui peuvent être en pause) et les tâches en attente
        setTasks([...data.running_tasks, ...data.queued_tasks]);
      } catch (error) {
        console.error("Failed to fetch system status:", error);
      } finally {
        if (isLoading) setIsLoading(false);
      }
    };
    fetchStatus();
    const interval = setInterval(fetchStatus, 2000);
    return () => clearInterval(interval);
  }, [isLoading]);

  const handleApprove = async (taskId: string) => {
    toast.info("Approbation du plan en cours...");
    try {
        const response = await fetch(`${process.env.NEXT_PUBLIC_PYTHON_BACKEND_URL || 'http://localhost:5000'}/api/v1/tasks/${taskId}/approve`, {
            method: 'POST',
        });
        const data = await response.json();
        if (!response.ok) throw new Error(data.detail || "Échec de l'approbation");
        toast.success("Plan approuvé ! L'exécution a commencé.");
    } catch (error) {
        toast.error("Erreur lors de l'approbation", {
            description: error instanceof Error ? error.message : "Erreur inconnue."
        });
    }
  };

  const handleCancel = async (taskId: string) => {
    toast.info("Annulation de la tâche...");
    try {
        const response = await fetch(`${process.env.NEXT_PUBLIC_PYTHON_BACKEND_URL || 'http://localhost:5000'}/api/v1/tasks/${taskId}/cancel`, {
            method: 'POST',
        });
        const data = await response.json();
        if (!response.ok) throw new Error(data.detail || "Échec de l'annulation");
        toast.success("Tâche annulée !");
    } catch (error) {
        toast.error("Erreur lors de l'annulation", {
            description: error instanceof Error ? error.message : "Erreur inconnue."
        });
    }
  };

  const getStatusVariant = (status: Task["status"]): "default" | "secondary" | "destructive" | "outline" => {
    if (status === 'running') return "default";
    if (status === 'queued') return "secondary";
    if (status === 'error') return "destructive";
    if (status === 'paused') return "secondary";
    if (status === 'scheduled') return "outline";
    if (status === 'cancelled') return "outline";
    return "outline";
  };
  
  const getStatusIcon = (status: Task["status"]) => {
    if (status === 'running') return <Play className="h-3 w-3" />;
    if (status === 'queued') return <Clock className="h-3 w-3" />;
    if (status === 'error') return <AlertCircle className="h-3 w-3" />;
    if (status === 'paused') return <AlertTriangle className="h-3 w-3 text-yellow-500" />;
    if (status === 'scheduled') return <Clock className="h-3 w-3 text-blue-500" />;
    if (status === 'cancelled') return <XCircle className="h-3 w-3 text-muted-foreground" />;
    return <CheckCircle className="h-3 w-3" />;
  };
  
  return (
    <Card className="h-full flex flex-col">
      <CardHeader>
        <div className="flex items-center justify-between">
            <CardTitle className="flex items-center gap-2"><Bot size={20} /> File d'Attente des Tâches</CardTitle>
            <RefreshCw className={isLoading ? "animate-spin text-muted-foreground" : "text-muted-foreground"} size={16}/>
        </div>
        <CardDescription>Suivez et validez les actions de l'IA.</CardDescription>
      </CardHeader>
      <CardContent className="flex-1 overflow-auto">
        {isLoading ? (
            <div className="space-y-4"><Skeleton className="h-24 w-full" /><Skeleton className="h-24 w-full" /></div>
        ) : (
          <div className="space-y-3">
            {tasks.length === 0 && <p className="text-muted-foreground text-center pt-8">Aucune tâche active.</p>}
            {tasks.map((task) => (
              <div key={task.id} className="p-3 border rounded-lg space-y-2 bg-card">
                <div className="flex items-center justify-between">
                  <p className="font-medium text-sm truncate pr-2">{task.title}</p>
                  <Badge variant={getStatusVariant(task.status)} className="flex items-center gap-1 shrink-0">
                    {getStatusIcon(task.status)} {task.status}
                  </Badge>
                </div>
                
                {task.status === "running" && task.result && (
                    <div>
                        <p className="text-xs text-muted-foreground mb-1 truncate">{task.result.status || 'Démarrage...'}</p>
                        <Progress value={task.result.progress || 5} className="h-2" />
                    </div>
                )}
                
                {task.status === "scheduled" && task.scheduled_at && (
                    <div className="flex items-center justify-between gap-2 pt-2 border-t">
                        <p className="text-xs text-blue-500 flex items-center gap-1.5">
                            Exécution programmée <Countdown scheduledAt={task.scheduled_at} />
                        </p>
                        <Button size="sm" variant="destructive" onClick={() => handleCancel(task.id)}>
                            <XCircle className="h-4 w-4 mr-2" />
                            Annuler
                        </Button>
                    </div>
                )}
                
                {task.status === "paused" && task.result?.plan && (
                    <div className="flex items-center justify-between gap-2 pt-2 border-t">
                        <p className="text-xs text-yellow-500">{task.result.plan.length} étape(s) en attente d'approbation.</p>
                        <div className="flex gap-2">
                            <Dialog>
                                <DialogTrigger asChild>
                                    <Button size="sm" variant="outline"><Eye className="h-4 w-4 mr-2" />Voir le plan</Button>
                                </DialogTrigger>
                                <DialogContent className="max-w-2xl">
                                    <DialogHeader><DialogTitle>Plan d'exécution pour : {task.title}</DialogTitle></DialogHeader>
                                    <div className="max-h-[60vh] overflow-auto p-1 bg-muted rounded-md">
                                      <pre className="text-xs">{JSON.stringify(task.result.plan, null, 2)}</pre>
                                    </div>
                                    <div className="flex gap-2 justify-end">
                                        <Button variant="destructive" onClick={() => handleCancel(task.id)}>
                                            <XCircle className="h-4 w-4 mr-2" />
                                            Annuler
                                        </Button>
                                        <Button onClick={() => handleApprove(task.id)}>Approuver et Lancer</Button>
                                    </div>
                                </DialogContent>
                            </Dialog>
                            <Button size="sm" variant="destructive" onClick={() => handleCancel(task.id)}>
                                <XCircle className="h-4 w-4 mr-2" />
                                Annuler
                            </Button>
                        </div>
                    </div>
                )}
                
                {(task.status === "queued" || task.status === "running") && (
                    <div className="flex justify-end pt-2 border-t">
                        <Button size="sm" variant="destructive" onClick={() => handleCancel(task.id)}>
                            <XCircle className="h-4 w-4 mr-2" />
                            Annuler
                        </Button>
                    </div>
                )}
                
                {task.status === "error" && (
                    <p className="text-xs text-destructive truncate">{task.error}</p>
                )}
                
                {task.status === "cancelled" && (
                    <p className="text-xs text-muted-foreground">Tâche annulée</p>
                )}
              </div>
            ))}
          </div>
        )}
      </CardContent>
    </Card>
  );
}