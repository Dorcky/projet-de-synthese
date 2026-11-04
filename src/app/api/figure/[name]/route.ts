import { NextRequest, NextResponse } from "next/server";
import { readFile } from "fs/promises";
import path from "path";

export const dynamic = "force-dynamic";

const FIGURES_DIR = path.join(
  process.cwd(),
  "mlops-fraud-detection",
  "reports",
  "figures",
);

// Sert les figures générées par le pipeline (matrice de confusion, etc.)
export async function GET(
  _req: NextRequest,
  ctx: { params: Promise<{ name: string }> },
) {
  const { name } = await ctx.params;
  if (!/^[a-z0-9_]+\.png$/i.test(name)) {
    return NextResponse.json({ error: "Nom de figure invalide" }, { status: 400 });
  }
  try {
    const png = await readFile(path.join(FIGURES_DIR, name));
    return new NextResponse(new Uint8Array(png), {
      headers: {
        "Content-Type": "image/png",
        "Cache-Control": "no-store",
      },
    });
  } catch {
    return NextResponse.json({ error: "Figure introuvable" }, { status: 404 });
  }
}
