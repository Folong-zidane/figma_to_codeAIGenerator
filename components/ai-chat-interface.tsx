"use client"

import type React from "react"

import { useState, useRef, useEffect } from "react"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { Button } from "@/components/ui/button"
import { Textarea } from "@/components/ui/textarea"
import { Badge } from "@/components/ui/badge"
import { ScrollArea } from "@/components/ui/scroll-area"
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select"
import {
  Send,
  Bot,
  User,
  Code,
  FileText,
  FolderOpen,
  Terminal,
  Sparkles,
  Copy,
  RefreshCw,
  Settings,
  Mic,
  MicOff,
} from "lucide-react"

interface Message {
  id: string
  type: "user" | "assistant" | "system"
  content: string
  timestamp: Date
  actions?: Array<{
    type: "file_created" | "file_modified" | "file_deleted" | "command_executed"
    path?: string
    description: string
  }>
  isLoading?: boolean
}

// NOTE: Les actions rapides restent pour l'ergonomie, elles pré-remplissent le champ de saisie.
interface QuickAction {
  id: string
  label: string
  prompt: string
  icon: React.ReactNode
  category: string
}

export function AIChatInterface() {
  const [messages, setMessages] = useState<Message[]>([
    {
      id: "welcome",
      type: "system",
      content:
        "👋 Salut ! Je suis votre assistant IA. Que voulez-vous faire aujourd'hui ?",
      timestamp: new Date(),
    },
  ])
  const [inputValue, setInputValue] = useState("")
  const [isLoading, setIsLoading] = useState(false)
  const messagesEndRef = useRef<HTMLDivElement>(null)
  const textareaRef = useRef<HTMLTextAreaElement>(null)

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" })
  }

  useEffect(() => {
    scrollToBottom()
  }, [messages])

  // La logique de communication est maintenant réelle
  const handleSendMessage = async () => {
    if (!inputValue.trim() || isLoading) return;

    const userMessage: Message = {
      id: Date.now().toString(),
      type: "user",
      content: inputValue,
      timestamp: new Date(),
    };

    setMessages((prev) => [...prev, userMessage]);
    setInputValue("");
    setIsLoading(true);

    // VRAI APPEL API
    try {
      const response = await fetch('/api/ai/chat', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ prompt: userMessage.content, project_id: "default_project" }), // Assurez-vous que le backend peut gérer cela
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.error || "Une erreur est survenue lors de la communication avec l'IA.");
      }

      // La réponse du backend devrait contenir le message et les actions
      const assistantMessage: Message = {
        id: (Date.now() + 1).toString(),
        type: "assistant",
        content: data.message || "Je ne sais pas quoi répondre.",
        timestamp: new Date(),
        actions: data.actions || [],
      };
      
      setMessages((prev) => [...prev, assistantMessage]);

    } catch (error) {
       const errorMessage: Message = {
        id: (Date.now() + 1).toString(),
        type: "system",
        content: error instanceof Error ? error.message : "Erreur inconnue.",
        timestamp: new Date(),
      };
      setMessages((prev) => [...prev, errorMessage]);
    } finally {
      setIsLoading(false);
    }
  };


  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault()
      handleSendMessage()
    }
  }

  const copyMessage = (content: string) => {
    navigator.clipboard.writeText(content)
  }

  return (
    <Card className="flex flex-col h-full">
      <CardHeader>
        <CardTitle>Interface de Chat IA</CardTitle>
        <CardDescription>Donnez vos instructions en langage naturel.</CardDescription>
      </CardHeader>
      <CardContent className="flex-1 flex flex-col min-h-0 p-0">
        <ScrollArea className="h-full p-4">
          <div className="space-y-4">
            {messages.map((message) => (
              <div
                key={message.id}
                className={`flex gap-3 ${message.type === "user" ? "justify-end" : "justify-start"}`}
              >
                {message.type !== "user" && (
                  <div className="flex-shrink-0 w-8 h-8 rounded-full bg-muted flex items-center justify-center">
                    {message.type === "system" ? <Sparkles className="h-4 w-4" /> : <Bot className="h-4 w-4" />}
                  </div>
                )}
                <div
                  className={`max-w-[80%] rounded-lg px-4 py-2 ${
                    message.type === "user"
                      ? "bg-primary text-primary-foreground"
                      : "bg-muted"
                  }`}
                >
                  <div className="whitespace-pre-wrap">{message.content}</div>
                   {message.actions && message.actions.length > 0 && (
                      <div className="mt-3 space-y-2 border-t pt-2">
                        {message.actions.map((action, index) => (
                          <div key={index} className="flex items-center gap-2 text-xs">
                            <Badge variant="secondary">{action.type.replace('_', ' ').toUpperCase()}</Badge>
                            <span className="font-mono">{action.path}</span>
                          </div>
                        ))}
                      </div>
                    )}
                  <div className="flex items-center justify-end mt-1">
                    <span className="text-xs opacity-70 mr-2">
                      {message.timestamp.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}
                    </span>
                    {message.type !== "user" && (
                      <Button variant="ghost" size="icon" className="h-6 w-6" onClick={() => copyMessage(message.content)}>
                        <Copy className="h-3 w-3" />
                      </Button>
                    )}
                  </div>
                </div>
                 {message.type === "user" && (
                    <div className="flex-shrink-0 w-8 h-8 rounded-full bg-muted flex items-center justify-center">
                       <User className="h-4 w-4" />
                    </div>
                  )}
              </div>
            ))}
            {isLoading && (
              <div className="flex gap-3 justify-start">
                 <div className="flex-shrink-0 w-8 h-8 rounded-full bg-muted flex items-center justify-center"><Bot className="h-4 w-4" /></div>
                 <div className="bg-muted rounded-lg px-4 py-3 flex items-center gap-2">
                    <RefreshCw className="h-4 w-4 animate-spin" />
                    <span>L'IA réfléchit...</span>
                  </div>
              </div>
            )}
          </div>
          <div ref={messagesEndRef} />
        </ScrollArea>
        <div className="border-t p-4">
          <div className="relative">
            <Textarea
              ref={textareaRef}
              value={inputValue}
              onChange={(e) => setInputValue(e.target.value)}
              onKeyDown={handleKeyDown}
              placeholder="Ex: 'Crée un composant Button en TypeScript...'"
              className="min-h-[60px] pr-10"
              disabled={isLoading}
            />
            <Button onClick={handleSendMessage} disabled={!inputValue.trim() || isLoading} size="icon" className="absolute right-2 bottom-2 h-8 w-8">
              <Send className="h-4 w-4" />
            </Button>
          </div>
        </div>
      </CardContent>
    </Card>
  )
}