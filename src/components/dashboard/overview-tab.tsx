"use client";

import {
  ArrowDown,
  BrainCircuit,
  CheckCircle2,
  ChevronRight,
  ClipboardCheck,
  Container,
  Database,
  Filter,
  Gauge,
  Layers,
  MonitorSmartphone,
  PackageCheck,
  Radar,
  RotateCcw,
  TriangleAlert,
  Workflow,
  Wrench,
  type LucideIcon,
} from "lucide-react";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Card, CardContent } from "@/components/ui/card";
import {
  MiniBadge,
  SectionTitle,
  StatCard,
  StatCardSkeleton,
  formatInt,
  formatPct,
  type Metrics,
} from "./shared";

export type MetricsStatus = "loading" | "ready" | "missing";

const TECHNOLOGIES = [
  "Python",
  "scikit-learn",
  "XGBoost",
  "Joblib",
  "Flask",
  "SQLite",
  "Docker",
  "GitHub Actions",
  "CML",
  "pytest",
] as const;

const LIVRABLES = [
  "Dépôt GitHub structuré (src, tests, config, rapports)",
  "Pipeline CI automatisé (GitHub Actions)",
  "Rapport CML généré (report.md en commentaire de PR)",
  "Modèle Joblib validé par la gate baseline",
  "Image Docker publiée (GHCR)",
  "Interface Flask de prédiction live",
  "Base de données Data Live (SQLite)",
  "Mécanisme de relance CD sur dérive détectée",
] as const;

function FlowStep({ icon: Icon, title, sub }: { icon: LucideIcon; title: string; sub: string }) {
  return (
    <div className="flex flex-1 items-center gap-3 rounded-lg border bg-card p-3 shadow-sm">
      <span className="flex size-9 shrink-0 items-center justify-center rounded-md border border-teal-200 bg-teal-50 text-teal-700 dark:border-teal-900 dark:bg-teal-950 dark:text-teal-300">
        <Icon className="size-4" aria-hidden="true" />
      </span>
      <div className="min-w-0">
        <p className="truncate text-sm font-medium leading-tight">{title}</p>
        <p className="truncate text-xs text-muted-foreground">{sub}</p>
      </div>
    </div>
  );
}

function FlowArrow() {
  return (
    <ChevronRight
      className="mx-auto size-5 shrink-0 rotate-90 text-muted-foreground md:rotate-0"
      aria-hidden="true"
    />
  );
}

export function OverviewTab({ metrics, status }: { metrics: Metrics | null; status: MetricsStatus }) {
  const ds = metrics?.dataset;

  return (
    <div className="space-y-8">
      {/* Statistiques clés du jeu de données */}
      {status === "loading" ? (
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
          {Array.from({ length: 4 }).map((_, i) => (
            <StatCardSkeleton key={i} />
          ))}
        </div>
      ) : !ds ? (
        <Alert variant="destructive">
          <TriangleAlert />
          <AlertTitle>Artefacts indisponibles</AlertTitle>
          <AlertDescription>
            Les artefacts du pipeline (reports/metrics.json) sont introuvables. Lancez «&nbsp;python
            scripts/run_pipeline.py&nbsp;» dans mlops-fraud-detection/ puis actualisez la page.
          </AlertDescription>
        </Alert>
      ) : (
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
          <StatCard
            icon={Database}
            label="Jeu de données"
            value={formatInt(ds.total_samples)}
            sub={`${formatInt(ds.total_fraud)} fraudes · split 70/15/15 stratifié`}
          />
          <StatCard
            icon={Gauge}
            label="Taux de fraude"
            value={formatPct(ds.total_fraud_rate, 2)}
            sub="fort déséquilibre des classes"
            tone="rose"
          />
          <StatCard
            icon={ClipboardCheck}
            label="Fraudes dans le test"
            value={formatInt(ds.test_fraud)}
            sub={`sur ${formatInt(ds.test_size)} échantillons de test`}
            tone="amber"
          />
          <StatCard
            icon={Layers}
            label="Variables"
            value={formatInt(ds.n_features_encoded)}
            sub="après encodage des variables catégorielles"
          />
        </div>
      )}

      {/* Diagramme d’architecture */}
      <section className="space-y-3">
        <SectionTitle
          icon={Workflow}
          title="Architecture du pipeline MLOps"
          description="De la donnée synthétique au monitoring en production, avec boucle de ré-entraînement automatique."
        />
        <Card className="p-4 sm:p-6">
          <div className="flex flex-col gap-1.5 md:flex-row md:items-stretch md:gap-0">
            <FlowStep icon={Database} title="Données synthétiques" sub="déséquilibre 0,7 %" />
            <FlowArrow />
            <FlowStep icon={Filter} title="Préparation" sub="split 70/15/15 stratifié" />
            <FlowArrow />
            <FlowStep icon={BrainCircuit} title="Entraînement" sub="RF + XGBoost · poids de classes" />
            <FlowArrow />
            <FlowStep icon={Gauge} title="Évaluation" sub="test isolé" />
          </div>
          <div className="flex justify-center py-1.5">
            <ArrowDown className="size-5 text-muted-foreground" aria-hidden="true" />
          </div>
          <div className="flex flex-col gap-1.5 md:flex-row md:items-stretch md:gap-0">
            <FlowStep icon={ClipboardCheck} title="Baseline" sub="≥ 0,85 rappel (gate)" />
            <FlowArrow />
            <FlowStep icon={Container} title="Packaging Docker" sub="image versionnée (GHCR)" />
            <FlowArrow />
            <FlowStep icon={MonitorSmartphone} title="API Flask + SQLite" sub="prédiction live" />
            <FlowArrow />
            <FlowStep icon={Radar} title="Monitoring Drift" sub="PSI · KS · alertes" />
          </div>
          <div className="mt-3 flex items-center justify-center gap-2 rounded-lg border border-dashed border-amber-300 bg-amber-50 p-3 text-center text-sm text-amber-800 dark:border-amber-900 dark:bg-amber-950/50 dark:text-amber-300">
            <RotateCcw className="size-4 shrink-0" aria-hidden="true" />
            <p>
              <span className="font-semibold">Boucle CD&nbsp;:</span> si une dérive est détectée par le
              monitoring, le pipeline est relancé automatiquement (nouvelle itération du modèle).
            </p>
          </div>
        </Card>
      </section>

      {/* Technologies */}
      <section className="space-y-3">
        <SectionTitle
          icon={Wrench}
          title="Technologies"
          description="Stack open source utilisée de bout en bout."
        />
        <Card className="flex flex-wrap gap-2 p-4 sm:p-6">
          {TECHNOLOGIES.map((tech) => (
            <MiniBadge
              key={tech}
              className="border-teal-200 bg-teal-50 px-2.5 py-1 text-teal-800 dark:border-teal-900 dark:bg-teal-950 dark:text-teal-300"
            >
              {tech}
            </MiniBadge>
          ))}
        </Card>
      </section>

      {/* Livrables */}
      <section className="space-y-3">
        <SectionTitle
          icon={PackageCheck}
          title="Livrables"
          description="Ce que produit le projet, du dépôt Git au modèle en production."
        />
        <Card className="p-4 sm:p-6">
          <ul className="grid gap-2.5 sm:grid-cols-2">
            {LIVRABLES.map((item) => (
              <li key={item} className="flex items-start gap-2 text-sm">
                <CheckCircle2
                  className="mt-0.5 size-4 shrink-0 text-emerald-600 dark:text-emerald-400"
                  aria-hidden="true"
                />
                <span>{item}</span>
              </li>
            ))}
          </ul>
        </Card>
      </section>
    </div>
  );
}
