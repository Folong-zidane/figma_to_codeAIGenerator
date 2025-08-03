// Fichier: components/system-logs.tsx (VERSION AMÉLIORÉE)
"use client";

import { useState, useEffect } from "react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { AlertCircle, CheckCircle, Info, RefreshCw, TriangleAlert, Bot } from "lucide-react";
import { Skeleton } from "@/components/ui/skeleton";
import { Button } from "@/components/ui/button";
import { ScrollArea } from "@/components/ui/scroll-area";
import { cn } from "@/lib/utils";

interface Log {
  id: string;
  level: "info" | "success" | "warning" | "error" | "debug";
  message: string;
  timestamp: string;
  agent?: string;
}

function parseLogLine(line: string, index: number): Log | null {
    // Regex améliorée pour capturer le timestamp, le nom du module, le niveau et le message
    const match = line.match(/^(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2},\d{3}) - ([\w\.]+) - (\w+) - (.*)/);
    if (!match) return null;

    const [, timestamp, agent, level, message] = match;
    let parsedLevel: Log['level'] = 'info';
    const lowerLevel = level.toLowerCase();

    if (lowerLevel === 'error' || lowerLevel === 'critical') parsedLevel = 'error';
    else if (lowerLevel === 'warning') parsedLevel = 'warning';
    else if (lowerLevel === 'debug') parsedLevel = 'debug';
    
    // Détection sémantique du succès
    const lowerMessage = message.toLowerCase();
    if (lowerMessage.includes('succès') || lowerMessage.includes('successfully') || lowerMessage.includes('terminée')) {
        parsedLevel = 'success';
    }

    return {
        id: `log-${index}-${timestamp}`,
        level: parsedLevel,
        message,
        timestamp,
        // Nettoyage du nom de l'agent pour plus de lisibilité
        agent: agent.replace('backend.services.', '').replace('backend.agents.', '')
    };
}

export function SystemLogs() {
  const [logs, setLogs] = useState<Log[]>([]);
  const [isLoading, setIsLoading] = useState(true);

  const loadLogs = async () => {
    setIsLoading(true);
    try {
        const response = await fetch(`${process.env.NEXT_PUBLIC_PYTHON_BACKEND_URL || 'http://localhost:5000'}/api/v1/logs`);
        if (!response.ok) throw new Error("Failed to fetch logs");

        const data: { logs: string[] } = await response.json();
        // Parser, filtrer les logs non-valides, et les inverser pour avoir les plus récents en haut
        const parsedLogs = data.logs.map(parseLogLine).filter(Boolean).reverse() as Log[];
        setLogs(parsedLogs);
    } catch(e) {
        console.error("Error fetching logs", e);
        setLogs([{ id: 'error-1', level: 'error', message: 'Impossible de charger les logs.', timestamp: new Date().toISOString(), agent: 'Frontend' }]);
    } finally {
        setIsLoading(false);
    }
  };

  useEffect(() => {
    loadLogs();
    const interval = setInterval(loadLogs, 5000); // Rafraîchir toutes les 5 secondes
    return () => clearInterval(interval);
  }, []);

  const levelConfig = {
    error: { icon: AlertCircle, color: "text-red-500", variant: "destructive" as const },
    warning: { icon: TriangleAlert, color: "text-yellow-500", variant: "secondary" as const },
    success: { icon: CheckCircle, color: "text-green-500", variant: "default" as const },
    info: { icon: Info, color: "text-blue-500", variant: "outline" as const },
    debug: { icon: Bot, color: "text-gray-500", variant: "outline" as const },
  };

  return (
    <Card className="h-full flex flex-col">
      <CardHeader>
        <div className="flex items-center justify-between">
            <CardTitle>Logs Système</CardTitle>
            <Button variant="ghost" size="icon" onClick={loadLogs} disabled={isLoading}>
                <RefreshCw className={cn("h-4 w-4", isLoading && "animate-spin")}/>
            </Button>
        </div>
        <CardDescription>Activité en temps réel des agents et services.</CardDescription>
      </CardHeader>
      <CardContent className="flex-1 overflow-hidden p-0">
        <ScrollArea className="h-full p-4">
          <div className="space-y-4">
            {isLoading && logs.length === 0 ? (
              Array.from({ length: 7 }).map((_, i) => <Skeleton key={i} className="h-12 w-full" />)
            ) : (
              logs.map((log) => {
                const config = levelConfig[log.level] || levelConfig.info;
                const Icon = config.icon;
                return (
                  <div key={log.id} className="flex items-start gap-3 text-sm">
                    <div><Icon className={cn("h-4 w-4 mt-0.5", config.color)} /></div>
                    <div className="flex-1 space-y-1">
                      <p className="font-medium leading-none">{log.message}</p>
                      <div className="flex items-center gap-2 text-xs text-muted-foreground">
                        <Badge variant={config.variant} className="capitalize">{log.level}</Badge>
                        <span className="font-semibold">{log.agent}</span>
                        <span>{new Date(log.timestamp).toLocaleTimeString()}</span>
                      </div>
                    </div>
                  </div>
                )
              })
            )}
             {logs.length === 0 && !isLoading && (
                <p className="text-center text-muted-foreground pt-10">Aucun log à afficher.</p>
            )}
          </div>
        </ScrollArea>
      </CardContent>
    </Card>
  );
}