import { NextResponse } from "next/server";
import { readFile } from "fs/promises";
import path from "path";

export const dynamic = "force-dynamic";

const MLOPS_ROOT = path.join(process.cwd(), "mlops-fraud-detection");

export async function GET() {
  try {
    const report = await readFile(
      path.join(MLOPS_ROOT, "reports", "report.md"),
      "utf-8",
    );
    return NextResponse.json(
      { ok: true, report },
      { headers: { "Cache-Control": "no-store" } },
    );
  } catch {
    return NextResponse.json(
      { ok: false, error: "Rapport CML absent — exécutez le pipeline." },
      { status: 404, headers: { "Cache-Control": "no-store" } },
    );
  }
}
