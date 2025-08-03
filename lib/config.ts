import { promises as fs } from "fs"
import path from "path"
import type { SystemConfig } from "@/types/config"

const configPath = path.join(process.cwd(), "config.json")

export async function loadConfig(): Promise<SystemConfig> {
  try {
    const configFile = await fs.readFile(configPath, "utf-8")
    return JSON.parse(configFile)
  } catch (error) {
    console.error("Fichier config.json non trouvé ou invalide. Assurez-vous qu'il existe à la racine.")
    // Retourner une configuration vide ou par défaut en cas d'erreur
    return {
      apis: [],
      fileSystem: { basePath: '.', allowedExtensions: [], maxFileSize: 0 },
      ai: { defaultProvider: '', maxRetries: 0, timeout: 0 }
    }
  }
}

export async function saveConfig(config: SystemConfig): Promise<void> {
  try {
    await fs.writeFile(configPath, JSON.stringify(config, null, 2))
  } catch (error) {
    console.error("Échec de la sauvegarde de la configuration:", error)
    throw error
  }
}