import { NextResponse } from "next/server";
import { readFile } from "fs/promises";
import path from "path";

export const dynamic = "force-dynamic";

const MLOPS_ROOT = path.join(process.cwd(), "mlops-fraud-detection");

export async function GET() {
  try {
    const [ci, cd] = await Promise.all([
      readFile(path.join(MLOPS_ROOT, ".github", "workflows", "ci-cd.yml"), "utf-8"),
      readFile(path.join(MLOPS_ROOT, ".github", "workflows", "cd-monitor.yml"), "utf-8"),
    ]);
    return NextResponse.json(
      { ok: true, ci, cd },
      { headers: { "Cache-Control": "no-store" } },
    );
  } catch {
    return NextResponse.json(
      { ok: false, error: "Workflows absents." },
      { status: 404, headers: { "Cache-Control": "no-store" } },
    );
  }
}
