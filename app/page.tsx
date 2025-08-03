// Fichier: app/page.tsx (NOUVELLE INTERFACE PROFESSIONNELLE)
"use client";

import { AIChatInterface } from "@/components/ai-chat-interface";
import { FileManager } from "@/components/file-manager";
import { SystemLogs } from "@/components/system-logs";
import { TaskQueue } from "@/components/task-queue";
import { AgentDashboard } from "@/components/agent-dashboard";
import { ProjectManager } from "@/components/project-manager";
import { ThemeProvider } from "@/components/theme-provider";
import { Toaster as Sonner } from "@/components/ui/sonner";
import { ResizableHandle, ResizablePanel, ResizablePanelGroup } from "@/components/ui/resizable";

export default function ProfessionalIDE() {
  return (
    <ThemeProvider attribute="class" defaultTheme="dark" enableSystem disableTransitionOnChange>
      <div className="h-screen w-screen overflow-hidden bg-background text-foreground flex">
        
        {/* Barre Latérale Gauche - Projets & Fichiers */}
        <div className="w-[300px] flex-shrink-0 border-r flex flex-col">
          <ProjectManager />
          <div className="flex-1 min-h-0">
            <FileManager />
          </div>
        </div>

        {/* Panneau Principal - Flexible */}
        <ResizablePanelGroup direction="horizontal" className="flex-1">
          
          {/* Colonne Centrale - Chat & Agents */}
          <ResizablePanel defaultSize={55}>
            <ResizablePanelGroup direction="vertical">
              
              <ResizablePanel defaultSize={25} minSize={20}>
                <AgentDashboard />
              </ResizablePanel>
              
              <ResizableHandle withHandle />
              
              <ResizablePanel defaultSize={75} minSize={30}>
                <div className="p-4 h-full">
                  <AIChatInterface />
                </div>
              </ResizablePanel>

            </ResizablePanelGroup>
          </ResizablePanel>

          <ResizableHandle withHandle />

          {/* Colonne Droite - Tâches & Logs */}
          <ResizablePanel defaultSize={45}>
            <ResizablePanelGroup direction="vertical">

              <ResizablePanel defaultSize={50} minSize={30}>
                <div className="p-4 h-full">
                  <TaskQueue />
                </div>
              </ResizablePanel>

              <ResizableHandle withHandle />

              <ResizablePanel defaultSize={50} minSize={30}>
                <div className="p-4 h-full">
                  <SystemLogs />
                </div>
              </ResizablePanel>
              
            </ResizablePanelGroup>
          </ResizablePanel>

        </ResizablePanelGroup>
      </div>
      <Sonner />
    </ThemeProvider>
  );
}