// Fichier: app/api/config/route.ts (NOUVEAU FICHIER)

import { type NextRequest, NextResponse } from "next/server";

const PYTHON_BACKEND_URL = process.env.PYTHON_BACKEND_URL || "http://localhost:5000";

// Gérer les requêtes GET pour récupérer la config
export async function GET(request: NextRequest) {
  try {
    const response = await fetch(`${PYTHON_BACKEND_URL}/api/v1/config`);
    const data = await response.json();
    
    if (!response.ok) {
        return NextResponse.json(data, { status: response.status });
    }
    return NextResponse.json(data);
  } catch (error) {
    console.error("Erreur API Config GET Proxy:", error);
    return NextResponse.json({ success: false, error: "Erreur de communication avec le service de configuration" }, { status: 503 });
  }
}

// Gérer les requêtes POST pour sauvegarder la config (pour le futur)
export async function POST(request: NextRequest) {
    try {
        const body = await request.json();
        const response = await fetch(`${PYTHON_BACKEND_URL}/api/v1/config`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(body),
        });

        const data = await response.json();
        if (!response.ok) {
            return NextResponse.json(data, { status: response.status });
        }
        return NextResponse.json(data);
    } catch (error) {
        console.error("Erreur API Config POST Proxy:", error);
        return NextResponse.json({ success: false, error: "Erreur de communication avec le service de configuration" }, { status: 503 });
    }
}