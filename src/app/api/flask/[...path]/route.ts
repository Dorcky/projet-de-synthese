import { NextRequest, NextResponse } from "next/server";

export const dynamic = "force-dynamic";

// Proxy serveur vers le mini-service Flask (modèle de fraude, port 5000).
// Le navigateur n'appelle que des chemins relatifs /api/flask/*, la
// redirection vers localhost:5000 se fait côté serveur Next.js.
const FLASK_BASE = process.env.FLASK_API_URL ?? "http://127.0.0.1:5000";

async function proxy(req: NextRequest, path: string[]) {
  const target = `${FLASK_BASE}/${path.join("/")}${req.nextUrl.search}`;
  const init: RequestInit = {
    method: req.method,
    headers: { "Content-Type": "application/json" },
    cache: "no-store",
  };
  if (req.method !== "GET" && req.method !== "HEAD") {
    init.body = await req.text();
  }
  try {
    const res = await fetch(target, init);
    const text = await res.text();
    return new NextResponse(text, {
      status: res.status,
      headers: { "Content-Type": "application/json", "Cache-Control": "no-store" },
    });
  } catch {
    return NextResponse.json(
      {
        error:
          "Service Flask indisponible sur le port 5000 (mini-service fraud-api arrêté).",
      },
      { status: 502 },
    );
  }
}

type Ctx = { params: Promise<{ path: string[] }> };

export async function GET(req: NextRequest, ctx: Ctx) {
  const { path } = await ctx.params;
  return proxy(req, path);
}

export async function POST(req: NextRequest, ctx: Ctx) {
  const { path } = await ctx.params;
  return proxy(req, path);
}
