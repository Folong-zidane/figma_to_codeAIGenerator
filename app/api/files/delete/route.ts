// app/api/files/delete/route.ts
import { type NextRequest, NextResponse } from "next/server";

const PYTHON_BACKEND_URL = process.env.PYTHON_BACKEND_URL || "http://localhost:5000";

export async function DELETE(request: NextRequest) {
  try {
    const body = await request.json();
    if (!body.path) {
      return NextResponse.json({ success: false, error: "Chemin requis" }, { status: 400 });
    }

    const response = await fetch(`${PYTHON_BACKEND_URL}/api/v1/files/delete`, {
      method: 'DELETE',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    });
    
    const data = await response.json();
    return NextResponse.json(data, { status: response.status });
  } catch (error) {
    console.error("Erreur API Delete Proxy:", error);
    return NextResponse.json({ success: false, error: "Erreur de communication avec le service de fichiers" }, { status: 503 });
  }
}