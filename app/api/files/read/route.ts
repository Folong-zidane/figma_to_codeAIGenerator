// app/api/files/read/route.ts
import { type NextRequest, NextResponse } from "next/server";

const PYTHON_BACKEND_URL = process.env.PYTHON_BACKEND_URL || "http://localhost:5000";

export async function GET(request: NextRequest) {
  const { searchParams } = new URL(request.url);
  const path = searchParams.get("path");

  if (!path) {
    return NextResponse.json({ success: false, error: "Chemin requis" }, { status: 400 });
  }

  try {
    const response = await fetch(`${PYTHON_BACKEND_URL}/api/v1/files/read?path=${encodeURIComponent(path)}`);
    const data = await response.json();
    return NextResponse.json(data, { status: response.status });
  } catch (error) {
    console.error("Erreur API Read Proxy:", error);
    return NextResponse.json({ success: false, error: "Erreur de communication avec le service de fichiers" }, { status: 503 });
  }
}