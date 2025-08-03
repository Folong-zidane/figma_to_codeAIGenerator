// app/api/files/list/route.ts
import { type NextRequest, NextResponse } from "next/server";

const PYTHON_BACKEND_URL = process.env.PYTHON_BACKEND_URL || "http://localhost:5000";

export async function GET(request: NextRequest) {
  const { searchParams } = new URL(request.url);
  const path = searchParams.get("path") || ".";
  
  try {
    // CORRECTION: Ajout du préfixe /api/v1
    const response = await fetch(`${PYTHON_BACKEND_URL}/api/v1/files/list?path=${encodeURIComponent(path)}`);
    
    // Si la réponse du backend n'est pas OK, on la propage au client.
    if (!response.ok) {
      const errorData = await response.json();
      return NextResponse.json(errorData, { status: response.status });
    }

    // Si tout va bien, on renvoie les données du backend.
    const data = await response.json();
    return NextResponse.json(data);

  } catch (error) {
    console.error("Erreur de proxy vers le backend Python (list):", error);
    // Erreur de connexion (ECONNREFUSED, etc.)
    return NextResponse.json(
      { success: false, error: "Erreur de communication avec le service de fichiers." },
      { status: 503 } // 503 Service Unavailable
    );
  }
}