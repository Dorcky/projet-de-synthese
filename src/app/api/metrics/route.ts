import { NextResponse } from "next/server";
import { readFile } from "fs/promises";
import path from "path";

export const dynamic = "force-dynamic";

// Racine du projet MLOps Python embarqué dans le dépôt
const MLOPS_ROOT = path.join(process.cwd(), "mlops-fraud-detection");

async function readJsonSafe(relPath: string): Promise<unknown> {
  try {
    const raw = await readFile(path.join(MLOPS_ROOT, relPath), "utf-8");
    return JSON.parse(raw);
  } catch {
    return null;
  }
}

export async function GET() {
  const metrics = await readJsonSafe("reports/metrics.json");
  if (!metrics) {
    return NextResponse.json(
      {
        ok: false,
        error:
          "Artefacts absents — exécutez `python scripts/run_pipeline.py` dans mlops-fraud-detection/",
      },
      { status: 404, headers: { "Cache-Control": "no-store" } },
    );
  }
  const registry = await readJsonSafe("models/registry.json");
  const metadata = await readJsonSafe("models/metadata.json");
  return NextResponse.json(
    { ok: true, metrics, registry, metadata },
    { headers: { "Cache-Control": "no-store" } },
  );
}
