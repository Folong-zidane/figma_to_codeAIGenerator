"use client";

import { useState, useEffect } from "react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Settings, Save, RefreshCw, AlertCircle } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Alert, AlertDescription } from "@/components/ui/alert";
import { Skeleton } from "@/components/ui/skeleton";

// Interface correspondant au modèle Pydantic `SystemConfig` du backend
interface SystemConfig {
  model_provider: string;
  openai_api_key_set: boolean;
  anthropic_api_key_set: boolean;
}

export function ConfigurationManager() {
  const [config, setConfig] = useState<SystemConfig | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [isSaving, setIsSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadConfiguration = async () => {
    setIsLoading(true);
    setError(null);
    try {
      const response = await fetch("/api/config"); // Endpoint GET
      if (!response.ok) {
        throw new Error("Impossible de charger la configuration.");
      }
      const data: SystemConfig = await response.json();
      setConfig(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Une erreur est survenue.");
    } finally {
      setIsLoading(false);
    }
  };

  const saveConfiguration = async () => {
    if (!config) return;
    
    setIsSaving(true);
    setError(null);
    try {
      const response = await fetch("/api/config", { // Endpoint POST
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(config),
      });

      if (!response.ok) {
        throw new Error("Échec de la sauvegarde de la configuration.");
      }
      // Optionnel: afficher une confirmation
    } catch (err) {
      setError(err instanceof Error ? err.message : "Une erreur est survenue lors de la sauvegarde.");
    } finally {
      setIsSaving(false);
    }
  };

  useEffect(() => {
    loadConfiguration();
  }, []);

  const handleInputChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (config) {
      setConfig({
        ...config,
        [e.target.name]: e.target.value,
      });
    }
  };

  if (isLoading) {
    return (
      <Card>
        <CardHeader>
          <Skeleton className="h-6 w-3/4" />
          <Skeleton className="h-4 w-1/2" />
        </CardHeader>
        <CardContent className="space-y-4">
          <Skeleton className="h-8 w-full" />
          <Skeleton className="h-8 w-full" />
          <Skeleton className="h-10 w-full" />
        </CardContent>
      </Card>
    );
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex items-center gap-2">
          <Settings className="h-5 w-5" />
          Configuration Système
        </CardTitle>
        <CardDescription>Gérer les paramètres du backend.</CardDescription>
      </CardHeader>
      <CardContent className="space-y-4">
        {error && (
          <Alert variant="destructive">
            <AlertCircle className="h-4 w-4" />
            <AlertDescription>{error}</AlertDescription>
          </Alert>
        )}
        {config && (
          <>
            <div>
              <Label htmlFor="model_provider">Fournisseur de Modèle par Défaut</Label>
              <Input
                id="model_provider"
                name="model_provider"
                value={config.model_provider}
                onChange={handleInputChange}
                className="mt-1"
              />
            </div>
            <div className="flex items-center justify-between">
              <Label>Clé API OpenAI</Label>
              <Badge variant={config.openai_api_key_set ? "default" : "secondary"}>
                {config.openai_api_key_set ? "Définie" : "Manquante"}
              </Badge>
            </div>
            <div className="flex items-center justify-between">
              <Label>Clé API Anthropic</Label>
              <Badge variant={config.anthropic_api_key_set ? "default" : "secondary"}>
                {config.anthropic_api_key_set ? "Définie" : "Manquante"}
              </Badge>
            </div>
            <Button
              onClick={saveConfiguration}
              disabled={isSaving}
              className="w-full"
            >
              {isSaving ? (
                <RefreshCw className="h-4 w-4 animate-spin mr-2" />
              ) : (
                <Save className="h-4 w-4 mr-2" />
              )}
              Sauvegarder
            </Button>
          </>
        )}
      </CardContent>
    </Card>
  );
}

export default ConfigurationManager;