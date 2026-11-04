"use client";

import { useCallback, useEffect, useState } from "react";
import {
  Cpu,
  Gauge,
  LayoutDashboard,
  Radar,
  RefreshCw,
  ShieldAlert,
  ShieldCheck,
  TriangleAlert,
  Workflow,
  Zap,
} from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { OverviewTab, type MetricsStatus } from "@/components/dashboard/overview-tab";
import { MetricsTab } from "@/components/dashboard/metrics-tab";
import { PipelineTab } from "@/components/dashboard/pipeline-tab";
import { PredictTab } from "@/components/dashboard/predict-tab";
import { DriftTab } from "@/components/dashboard/drift-tab";
import { ToneBadge, fetchJson, formatPct, type Metrics, type MetricsPayload, type Registry } from "@/components/dashboard/shared";

export default function HomePage() {
  const [metrics, setMetrics] = useState<Metrics | null>(null);
  const [registry, setRegistry] = useState<Registry | null>(null);
  const [status, setStatus] = useState<MetricsStatus>("loading");
  const [refreshing, setRefreshing] = useState(false);

  const loadMetrics = useCallback(async () => {
    const res = await fetchJson<MetricsPayload>("/api/metrics");
    if (res.ok && res.data?.ok && res.data.metrics) {
      setMetrics(res.data.metrics);
      setRegistry(res.data.registry ?? null);
      setStatus("ready");
    } else {
      setMetrics(null);
      setRegistry(null);
      setStatus("missing");
    }
  }, []);

  useEffect(() => {
    let cancelled = false;
    const run = async () => {
      const res = await fetchJson<MetricsPayload>("/api/metrics");
      if (cancelled) return;
      if (res.ok && res.data?.ok && res.data.metrics) {
        setMetrics(res.data.metrics);
        setRegistry(res.data.registry ?? null);
        setStatus("ready");
      } else {
        setMetrics(null);
        setRegistry(null);
        setStatus("missing");
      }
    };
    void run();
    return () => {
      cancelled = true;
    };
  }, []);

  const handleRefresh = async () => {
    setRefreshing(true);
    await loadMetrics();
    setRefreshing(false);
  };

  return (
    <div className="flex min-h-screen flex-col bg-background">
      {/* En-tête */}
      <header className="sticky top-0 z-40 border-b bg-background/90 backdrop-blur">
        <div className="mx-auto flex w-full max-w-7xl flex-wrap items-center gap-x-4 gap-y-3 px-4 py-3">
          <div className="flex min-w-0 items-center gap-3">
            <span className="flex size-10 shrink-0 items-center justify-center rounded-lg border border-teal-200 bg-teal-50 text-teal-700 dark:border-teal-900 dark:bg-teal-950 dark:text-teal-300">
              <ShieldAlert className="size-5" aria-hidden="true" />
            </span>
            <div className="min-w-0">
              <h1 className="truncate text-base font-bold leading-tight tracking-tight sm:text-lg">
                Prédicteur de Fraude sur Cartes Bancaires
              </h1>
              <p className="truncate text-xs text-muted-foreground sm:text-sm">
                Classification &amp; Monitoring — Projet MLOps
              </p>
            </div>
          </div>

          <div className="ml-auto flex flex-wrap items-center gap-2">
            {status === "loading" ? (
              <>
                <Skeleton className="h-5 w-24 rounded-md" />
                <Skeleton className="h-5 w-28 rounded-md" />
              </>
            ) : metrics ? (
              <>
                <Badge variant="secondary" className="gap-1.5">
                  <Cpu className="size-3" aria-hidden="true" />
                  Modèle {metrics.model_version}
                  <span className="text-muted-foreground">· itération {metrics.iteration}</span>
                </Badge>
                {metrics.baseline.passed ? (
                  <ToneBadge tone="emerald">
                    <ShieldCheck aria-hidden="true" /> Baseline validée
                  </ToneBadge>
                ) : (
                  <ToneBadge tone="rose">
                    <TriangleAlert aria-hidden="true" /> Baseline non validée
                  </ToneBadge>
                )}
                <Badge variant="outline">
                  Rappel test {formatPct(metrics.test.recall_fraud, 1)}
                </Badge>
                <Badge variant="outline">F1 test {formatPct(metrics.test.f1_fraud, 1)}</Badge>
              </>
            ) : (
              <ToneBadge tone="rose">
                <TriangleAlert aria-hidden="true" /> Artefacts absents
              </ToneBadge>
            )}
            <Button
              variant="outline"
              size="sm"
              onClick={() => void handleRefresh()}
              disabled={refreshing}
            >
              <RefreshCw className={refreshing ? "animate-spin" : undefined} aria-hidden="true" />
              Actualiser
            </Button>
          </div>
        </div>
      </header>

      {/* Contenu principal */}
      <main className="mx-auto w-full max-w-7xl flex-1 px-4 py-6">
        <Tabs defaultValue="overview" className="gap-6">
          <div className="overflow-x-auto">
            <TabsList>
              <TabsTrigger value="overview">
                <LayoutDashboard aria-hidden="true" /> Vue d’ensemble
              </TabsTrigger>
              <TabsTrigger value="metrics">
                <Gauge aria-hidden="true" /> Modèle &amp; Métriques
              </TabsTrigger>
              <TabsTrigger value="pipeline">
                <Workflow aria-hidden="true" /> Pipeline CI/CD
              </TabsTrigger>
              <TabsTrigger value="predict">
                <Zap aria-hidden="true" /> Prédiction live
              </TabsTrigger>
              <TabsTrigger value="drift">
                <Radar aria-hidden="true" /> Drift &amp; CD
              </TabsTrigger>
            </TabsList>
          </div>

          <TabsContent value="overview">
            <OverviewTab metrics={metrics} status={status} />
          </TabsContent>
          <TabsContent value="metrics">
            <MetricsTab metrics={metrics} registry={registry} status={status} />
          </TabsContent>
          <TabsContent value="pipeline">
            <PipelineTab />
          </TabsContent>
          <TabsContent value="predict">
            <PredictTab />
          </TabsContent>
          <TabsContent value="drift">
            <DriftTab onMetricsRefresh={loadMetrics} />
          </TabsContent>
        </Tabs>
      </main>

      {/* Pied de page */}
      <footer className="mt-auto border-t bg-background">
        <div className="mx-auto w-full max-w-7xl px-4 py-6 text-center text-sm text-muted-foreground">
          Projet MLOps — Détection de fraude sur cartes bancaires · Pipeline CI/CD GitHub Actions +
          CML · Packaging Docker · Surveillance Data Drift · © 2026
        </div>
      </footer>
    </div>
  );
}
