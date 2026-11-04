"use client";

import { useEffect, useState } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import type { Components } from "react-markdown";
import {
  BrainCircuit,
  ClipboardCheck,
  Database,
  FileCode2,
  FileText,
  Filter,
  FlaskConical,
  Gauge,
  HeartPulse,
  Package,
  Upload,
  type LucideIcon,
} from "lucide-react";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Card } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { ToneBadge, fetchJson, type ReportPayload, type WorkflowPayload } from "./shared";

interface CiStep {
  icon: LucideIcon;
  name: string;
  description: string;
}

const CI_STEPS: CiStep[] = [
  {
    icon: FlaskConical,
    name: "Tests pytest",
    description: "Suites de tests unitaires (données, modèle, API) exécutées à chaque push et pull request.",
  },
  {
    icon: Database,
    name: "Génération des données",
    description: "Jeu de données synthétique avec ~0,7 % de fraudes, rejouable et versionné.",
  },
  {
    icon: Filter,
    name: "Préparation",
    description: "Split stratifié 70/15/15, encodage des variables catégorielles et standardisation.",
  },
  {
    icon: BrainCircuit,
    name: "Entraînement RF/XGBoost",
    description: "Deux algorithmes comparés, poids de classes et recherche du seuil optimal.",
  },
  {
    icon: Gauge,
    name: "Évaluation test isolé",
    description: "Métriques calculées sur un jeu de test jamais vu pendant l’entraînement.",
  },
  {
    icon: ClipboardCheck,
    name: "Gate baseline",
    description: "python -m src.models.validate : rappel ≥ 0,85, F1 ≥ 0,80, précision ≥ 0,55.",
  },
  {
    icon: FileText,
    name: "Rapport CML",
    description: "report.md généré et publié automatiquement en commentaire de la pull request.",
  },
  {
    icon: Package,
    name: "Packaging Docker",
    description: "Construction de l’image du pipeline (needs: train-evaluate) après validation.",
  },
  {
    icon: HeartPulse,
    name: "Smoke test /health",
    description: "Démarrage du conteneur et vérification de l’endpoint /health de l’API.",
  },
  {
    icon: Upload,
    name: "Publication GHCR",
    description: "Image versionnée poussée sur GitHub Container Registry, prête pour le déploiement.",
  },
];

const markdownComponents: Components = {
  h1: ({ children }) => (
    <h1 className="mb-3 border-b pb-2 text-xl font-bold tracking-tight">{children}</h1>
  ),
  h2: ({ children }) => <h2 className="mt-5 mb-2 text-lg font-semibold">{children}</h2>,
  h3: ({ children }) => <h3 className="mt-4 mb-2 text-base font-semibold">{children}</h3>,
  p: ({ children }) => <p className="my-2 text-sm leading-relaxed">{children}</p>,
  ul: ({ children }) => <ul className="my-2 list-disc space-y-1 pl-5 text-sm">{children}</ul>,
  ol: ({ children }) => <ol className="my-2 list-decimal space-y-1 pl-5 text-sm">{children}</ol>,
  li: ({ children }) => <li className="leading-relaxed">{children}</li>,
  strong: ({ children }) => <strong className="font-semibold">{children}</strong>,
  em: ({ children }) => <em className="italic">{children}</em>,
  a: ({ children, href }) => (
    <a href={href} className="text-teal-700 underline underline-offset-2 dark:text-teal-400">
      {children}
    </a>
  ),
  blockquote: ({ children }) => (
    <blockquote className="my-3 border-l-4 border-teal-300 pl-3 text-sm text-muted-foreground">
      {children}
    </blockquote>
  ),
  hr: () => <hr className="my-4 border-border" />,
  code: ({ children, className }) => {
    const isBlock = typeof className === "string" && className.includes("language-");
    if (isBlock) {
      return <code className="font-mono text-xs text-zinc-100">{children}</code>;
    }
    return (
      <code className="rounded bg-zinc-200/70 px-1 py-0.5 font-mono text-[0.8em] dark:bg-zinc-800">
        {children}
      </code>
    );
  },
  pre: ({ children }) => (
    <pre className="my-3 max-h-96 overflow-auto rounded-lg bg-zinc-950 p-4 font-mono text-xs text-zinc-100">
      {children}
    </pre>
  ),
  table: ({ children }) => (
    <div className="my-3 overflow-x-auto">
      <table className="w-full border-collapse text-sm">{children}</table>
    </div>
  ),
  thead: ({ children }) => <thead className="bg-muted/60">{children}</thead>,
  th: ({ children }) => (
    <th className="border px-2.5 py-1.5 text-left font-semibold whitespace-nowrap">{children}</th>
  ),
  td: ({ children }) => <td className="border px-2.5 py-1.5 align-top">{children}</td>,
  img: (props) => {
    const { src, alt } = props;
    // Les figures du rapport CML sont servies par /api/figure/<name>
    const resolved =
      typeof src === "string" && src.startsWith("figures/")
        ? `/api/figure/${src.slice("figures/".length)}`
        : src;
    return (
      <img
        src={resolved}
        alt={alt ?? ""}
        className="my-2 max-w-full rounded-md border bg-white"
      />
    );
  },
};

function CodeBlock({ title, code }: { title: string; code: string }) {
  return (
    <Card className="gap-3 p-4">
      <div className="flex items-center gap-2">
        <FileCode2 className="size-4 shrink-0 text-teal-700 dark:text-teal-400" aria-hidden="true" />
        <h3 className="font-mono text-sm font-semibold">{title}</h3>
      </div>
      <pre className="max-h-96 overflow-y-auto rounded-lg bg-zinc-950 p-4 font-mono text-xs text-zinc-100">
        <code>{code}</code>
      </pre>
    </Card>
  );
}

export function PipelineTab() {
  const [workflow, setWorkflow] = useState<WorkflowPayload | null>(null);
  const [report, setReport] = useState<string | null>(null);
  const [status, setStatus] = useState<"loading" | "ready" | "error">("loading");

  useEffect(() => {
    let cancelled = false;
    const load = async () => {
      const [wf, rep] = await Promise.all([
        fetchJson<WorkflowPayload>("/api/workflow"),
        fetchJson<ReportPayload>("/api/report"),
      ]);
      if (cancelled) return;
      setWorkflow(wf.ok && wf.data?.ok ? wf.data : null);
      setReport(rep.ok && rep.data?.ok ? rep.data.report : null);
      setStatus(wf.ok && rep.ok ? "ready" : "error");
    };
    void load();
    return () => {
      cancelled = true;
    };
  }, []);

  return (
    <div className="space-y-8">
      {/* Timeline du pipeline CI */}
      <section className="space-y-3">
        <h2 className="text-base font-semibold tracking-tight">Pipeline CI — étapes exécutées</h2>
        <Card className="p-4 sm:p-6">
          <ol className="relative ml-3 space-y-5 border-l">
            {CI_STEPS.map((step) => {
              const Icon = step.icon;
              return (
                <li key={step.name} className="relative pl-7">
                  <span className="absolute -left-[13px] top-0 flex size-6 items-center justify-center rounded-full border bg-background text-teal-700 dark:text-teal-400">
                    <Icon className="size-3.5" aria-hidden="true" />
                  </span>
                  <div className="flex flex-wrap items-center gap-2">
                    <p className="text-sm font-semibold">{step.name}</p>
                    <ToneBadge tone="emerald">Validé par le pipeline</ToneBadge>
                  </div>
                  <p className="mt-0.5 text-sm text-muted-foreground">{step.description}</p>
                </li>
              );
            })}
          </ol>
        </Card>
      </section>

      {/* Workflows YAML */}
      <section className="space-y-3">
        <h2 className="text-base font-semibold tracking-tight">Workflows GitHub Actions</h2>
        {status === "loading" ? (
          <div className="grid gap-4 lg:grid-cols-2">
            <Skeleton className="h-72 w-full" />
            <Skeleton className="h-72 w-full" />
          </div>
        ) : !workflow ? (
          <Alert variant="destructive">
            <FileCode2 />
            <AlertTitle>Workflows indisponibles</AlertTitle>
            <AlertDescription>
              Impossible de charger les fichiers YAML (.github/workflows). Vérifiez le dépôt puis
              actualisez.
            </AlertDescription>
          </Alert>
        ) : (
          <div className="grid items-start gap-4 lg:grid-cols-2">
            <CodeBlock title=".github/workflows/ci-cd.yml" code={workflow.ci} />
            <CodeBlock title=".github/workflows/cd-monitor.yml" code={workflow.cd} />
          </div>
        )}
      </section>

      {/* Rapport CML */}
      <section className="space-y-3">
        <h2 className="text-base font-semibold tracking-tight">Rapport CML généré</h2>
        <Card className="gap-3 p-4 sm:p-6">
          {status === "loading" ? (
            <div className="space-y-2">
              <Skeleton className="h-6 w-1/3" />
              <Skeleton className="h-4 w-2/3" />
              <Skeleton className="h-48 w-full" />
            </div>
          ) : !report ? (
            <Alert variant="destructive">
              <FileText />
              <AlertTitle>Rapport CML indisponible</AlertTitle>
              <AlertDescription>
                Le rapport (reports/report.md) n’a pas pu être chargé. Exécutez le pipeline pour le
                générer.
              </AlertDescription>
            </Alert>
          ) : (
            <div className="max-h-[32rem] overflow-y-auto rounded-lg border bg-muted/30 p-4 sm:p-6">
              <ReactMarkdown remarkPlugins={[remarkGfm]} components={markdownComponents}>
                {report}
              </ReactMarkdown>
            </div>
          )}
        </Card>
      </section>
    </div>
  );
}
