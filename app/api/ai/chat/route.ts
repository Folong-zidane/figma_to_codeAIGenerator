// app/api/ai/chat/route.ts
import { type NextRequest, NextResponse } from "next/server";

const PYTHON_BACKEND_URL = process.env.PYTHON_BACKEND_URL || "http://localhost:5000";

export async function POST(request: NextRequest) {
  try {
    // Récupère le corps de la requête envoyée par le frontend
    const body = await request.json(); 

    // CORRECTION: Ajout du préfixe /api/v1
    const pythonResponse = await fetch(`${PYTHON_BACKEND_URL}/api/v1/ai/chat`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body), // Transfère le corps tel quel au backend
    });

    // Récupère la réponse du backend pour la renvoyer au client
    const data = await pythonResponse.json();

    // Si le backend a renvoyé une erreur, on la propage.
    if (!pythonResponse.ok) {
      return NextResponse.json(data, { status: pythonResponse.status });
    }

    // Si tout va bien, on renvoie la réponse de l'IA.
    return NextResponse.json(data);

  } catch (error) {
    console.error("Erreur de proxy vers le backend Python (chat):", error);
    // Erreur de connexion (ECONNREFUSED, etc.)
    const errorMessage = error instanceof Error ? error.message : "Unknown error";
    return NextResponse.json(
      { error: "Failed to connect to the backend AI service.", details: errorMessage }, 
      { status: 503 } // 503 Service Unavailable
    );
  }
}