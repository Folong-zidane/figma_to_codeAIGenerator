"use client"

import { useState, useEffect } from "react"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { Badge } from "@/components/ui/badge"
import { Progress } from "@/components/ui/progress"
import { Switch } from "@/components/ui/switch"
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog"
import { Alert, AlertDescription } from "@/components/ui/alert"
import { Plus, Key, AlertTriangle, RefreshCw, Trash2, Eye, EyeOff } from "lucide-react"
import { Skeleton } from "./ui/skeleton"

interface Account {
  id: string;
  name: string;
  provider: string;
  model: string;
  status: "active" | "standby" | "error";
  apiKey: string;
  usage: {
    current: number;
    limit: number;
  };
  autoRotation: boolean;
  priority: number;
}

// Simule une fonction d'appel API pour les comptes
async function fetchAccounts(): Promise<Account[]> {
  console.warn("API Call Simulated: fetchAccounts. Endpoint non implémenté dans le backend.");
  return new Promise(resolve => {
    setTimeout(() => {
      resolve([
        {
          id: "claude-1", name: "Claude Principal", provider: "Anthropic", model: "Claude 3 Haiku",
          status: "active", apiKey: "sk-ant-...", usage: { current: 45, limit: 100 }, autoRotation: true, priority: 1,
        },
        {
          id: "gemini-1", name: "AI Studio", provider: "Google", model: "Gemini 1.5 Pro",
          status: "active", apiKey: "AIzaSy...", usage: { current: 23000, limit: 1000000 }, autoRotation: true, priority: 1,
        },
        {
          id: "deepseek-1", name: "DeepSeek Local", provider: "Ollama", model: "DeepSeek Coder",
          status: "standby", apiKey: "local", usage: { current: 0, limit: 999999 }, autoRotation: false, priority: 2,
        },
      ]);
    }, 1000);
  });
}

export function AccountManager() {
  const [accounts, setAccounts] = useState<Account[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [showApiKeys, setShowApiKeys] = useState<{ [key: string]: boolean }>({});

  const loadAccounts = async () => {
    setIsLoading(true);
    setError(null);
    try {
      const data = await fetchAccounts();
      setAccounts(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Erreur de chargement des comptes.");
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    loadAccounts();
  }, []);

  const getStatusVariant = (status: Account['status']): "default" | "secondary" | "destructive" => {
    switch (status) {
      case "active": return "default";
      case "standby": return "secondary";
      case "error": return "destructive";
    }
  };

  const getUsagePercentage = (usage: Account['usage']) => (usage.limit > 0 ? (usage.current / usage.limit) * 100 : 0);

  const toggleApiKeyVisibility = (accountId: string) => {
    setShowApiKeys((prev) => ({ ...prev, [accountId]: !prev[accountId] }));
  };

  if (isLoading) {
    return (
        <Card>
            <CardHeader><CardTitle>Gestionnaire de Comptes</CardTitle></CardHeader>
            <CardContent className="space-y-4">
                <Skeleton className="h-24 w-full" />
                <Skeleton className="h-24 w-full" />
            </CardContent>
        </Card>
    )
  }

  return (
    <Card>
        <CardHeader>
            <div className="flex justify-between items-center">
                <CardTitle>Gestionnaire de Comptes</CardTitle>
                <Dialog>
                    <DialogTrigger asChild><Button><Plus className="h-4 w-4 mr-2" />Ajouter</Button></DialogTrigger>
                    <DialogContent>
                        <DialogHeader><DialogTitle>Ajouter un Compte API</DialogTitle></DialogHeader>
                        <p>Fonctionnalité à implémenter.</p>
                    </DialogContent>
                </Dialog>
            </div>
            <CardDescription>Gérez vos clés API et la rotation automatique.</CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
            {error && <Alert variant="destructive"><AlertTriangle className="h-4 w-4" /><AlertDescription>{error}</AlertDescription></Alert>}
            
            {accounts.map((account) => (
                <div key={account.id} className="p-4 border rounded-md space-y-3">
                    <div className="flex justify-between items-start">
                        <div>
                            <p className="font-semibold">{account.name}</p>
                            <p className="text-sm text-muted-foreground">{account.provider} - {account.model}</p>
                        </div>
                        <Badge variant={getStatusVariant(account.status)}>{account.status}</Badge>
                    </div>

                    <div>
                        <Label className="text-xs">Utilisation</Label>
                        <Progress value={getUsagePercentage(account.usage)} className="h-2 mt-1" />
                        <p className="text-xs text-muted-foreground mt-1 text-right">
                            {account.usage.current.toLocaleString()} / {account.usage.limit.toLocaleString()}
                        </p>
                    </div>

                    <div>
                        <Label className="text-xs">Clé API</Label>
                        <div className="flex items-center gap-2">
                            <Input
                                type={showApiKeys[account.id] ? "text" : "password"}
                                value={account.apiKey}
                                readOnly
                                className="font-mono h-8"
                            />
                            <Button variant="ghost" size="icon" className="h-8 w-8" onClick={() => toggleApiKeyVisibility(account.id)}>
                                {showApiKeys[account.id] ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                            </Button>
                        </div>
                    </div>
                </div>
            ))}
        </CardContent>
    </Card>
  )
}

export default AccountManager;