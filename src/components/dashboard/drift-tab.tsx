"use client";

import { useCallback, useEffect, useState } from "react";
import {
  CheckCircle2,
  Database,
  FlaskConical,
  Loader2,
  Percent,
  Radar,
  RefreshCw,
  Rocket,
  Syringe,
  TriangleAlert,
} from "lucide-react";
import { toast } from "sonner";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import {
  FadeIn,
  SectionTitle,
  StatCard,
  StatCardSkeleton,
  ToneBadge,
  fetchJson,
  featureLabel,
  formatDateFr,
  formatDecimal,
  formatInt,
  formatPct,
  type ApiErrorResponse,
  type DriftReport,
  type LivePerformance,
  type LiveStats,
  type RetrainResponse,
  type SimulateResponse,
} from "./shared";

type SimKey = "normal" | "drift";

interface RetrainError {
  message: string;
  logTail: string | null;
}

export function DriftTab({ onMetricsRefresh }: { onMetricsRefresh: () => void | Promise<void> }) {
  const [stats, setStats] = useState<LiveStats | null>(null);
  const [performance, setPerformance] = useState<LivePerformance | null>(null);
  const [liveLoading, setLiveLoading] = useState(true);
  const [simLoading, setSimLoading] = useState<SimKey | null>(null);
  const [driftLoading, setDriftLoading] = useState(false);
  const [report, setReport] = useState<DriftReport | null>(null);
  const [driftError, setDriftError] = useState<string | null>(null);
  const [retrainLoading, setRetrainLoading] = useState(false);
  const [retrain, setRetrain] = useState<RetrainResponse | null>(null);
  const [retrainError, setRetrainError] = useState<RetrainError | null>(null);

  const loadLive = useCallback(async () => {
    setLiveLoading(true);
    const [statsRes, perfRes] = await Promise.all([
      fetchJson<LiveStats>("/api/flask/api/live/stats"),
      fetchJson<LivePerformance>("/api/flask/api/live/performance"),
    ]);
    setStats(statsRes.ok && statsRes.data ? statsRes.data : null);
    setPerformance(perfRes.ok && perfRes.data ? perfRes.data : null);
    setLiveLoading(false);
  }, []);

  useEffect(() => {
    let cancelled = false;
    const run = async () => {
      const [statsRes, perfRes] = await Promise.all([
        fetchJson<LiveStats>("/api/flask/api/live/stats"),
        fetchJson<LivePerformance>("/api/flask/api/live/performance"),
      ]);
      if (cancelled) return;
      setStats(statsRes.ok && statsRes.data ? statsRes.data : null);
      setPerformance(perfRes.ok && perfRes.data ? perfRes.data : null);
      setLiveLoading(false);
    };
    void run();
    return () => {
      cancelled = true;
    };
  }, []);

  const simulate = async (key: SimKey) => {
    setSimLoading(key);
    const body = key === "drift" ? { n: 500, drift: true, drift_level: 1.0 } : { n: 500, drift: false };
    const res = await fetchJson<SimulateResponse>("/api/flask/api/simulate/live", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    setSimLoading(null);
    if (res.ok && res.data && typeof res.data.inserted === "number") {
      toast.success(
        `${formatInt(res.data.inserted)} transactions injectées${res.data.drift ? " (dérive appliquée)" : ""}`,
      );
      await loadLive();
    } else {
      toast.error("Échec de l’injection — le service Flask est-il démarré ?");
    }
  };

  const runDriftCheck = async () => {
    setDriftLoading(true);
    setDriftError(null);
    const res = await fetchJson<DriftReport & ApiErrorResponse>("/api/flask/api/drift/check", {
      method: "POST",
    });
    setDriftLoading(false);
    if (res.ok && res.data && !res.data.error) {
      setReport(res.data);
      toast[res.data.drifted ? "warning" : "success"](
        res.data.drifted
          ? `Dérive détectée sur ${formatInt(res.data.n_drifted_features)} variable(s)`
          : "Aucune dérive significative détectée",
      );
    } else {
      setReport(null);
      setDriftError(
        res.data?.error ??
          "Analyse impossible — le service Flask est-il démarré et des transactions sont-elles stockées ?",
      );
    }
  };

  const refreshAll = useCallback(async () => {
    await Promise.all([loadLive(), onMetricsRefresh()]);
  }, [loadLive, onMetricsRefresh]);

  const runRetrain = async () => {
    setRetrainLoading(true);
    setRetrainError(null);
    toast.info("Ré-entraînement en cours… (20–60 s)");
    const res = await fetchJson<RetrainResponse & ApiErrorResponse>("/api/flask/api/retrain", {
      method: "POST",
    });
    setRetrainLoading(false);
    if (res.ok && res.data && !res.data.error && res.data.model_version) {
      setRetrain(res.data);
      toast.success(`Itération ${res.data.model_version} entraînée et rechargée`);
      await refreshAll();
    } else {
      const message =
        res.data?.error ?? "Échec du ré-entraînement — consultez les logs du pipeline.";
      setRetrainError({ message, logTail: res.data?.log_tail ?? null });
      toast.error(message);
    }
  };

  const hasStats = !liveLoading && stats !== null;

  return (
    <div className="space-y-8">
      {/* Statistiques Data Live */}
      <section className="space-y-3">
        <SectionTitle
          icon={Database}
          title="Base Data Live"
          description="Transactions réelles (ou simulées) stockées par l’API Flask dans SQLite."
        />
        {liveLoading ? (
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
            {Array.from({ length: 3 }).map((_, i) => (
              <StatCardSkeleton key={i} />
            ))}
          </div>
        ) : hasStats ? (
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
            <StatCard
              icon={Database}
              label="Transactions stockées"
              value={formatInt(stats?.total)}
              sub={`dernière requête : ${stats?.last_request_at ? formatDateFr(stats.last_request_at) : "—"}`}
            />
            <StatCard
              icon={Percent}
              label="Taux de fraude prédit"
              value={formatPct(stats?.fraud_rate ?? null, 2)}
              sub={`${formatInt(stats?.fraud_predicted)} transactions prédites frauduleuses`}
              tone="rose"
            />
            <StatCard
              icon={Percent}
              label="Probabilité moyenne"
              value={formatPct(stats?.avg_fraud_probability ?? null, 2)}
              sub={`modèle ${stats?.model_version ?? "—"}`}
              tone="amber"
            />
          </div>
        ) : (
          <Alert variant="destructive">
            <TriangleAlert />
            <AlertTitle>Data Live indisponible</AlertTitle>
            <AlertDescription>
              Impossible de lire les statistiques live — démarrez le service Flask puis actualisez.
            </AlertDescription>
          </Alert>
        )}

        {performance && performance.n_labeled > 0 ? (
          <Card className="flex flex-wrap items-center gap-x-6 gap-y-2 p-4">
            <p className="text-sm font-medium">
              Performance étiquetée ({formatInt(performance.n_labeled)} transactions avec label réel)
            </p>
            <span className="text-sm text-muted-foreground">
              Rappel&nbsp;: <span className="font-medium text-foreground">{formatPct(performance.recall ?? null, 2)}</span>
            </span>
            <span className="text-sm text-muted-foreground">
              Précision&nbsp;: <span className="font-medium text-foreground">{formatPct(performance.precision ?? null, 2)}</span>
            </span>
            <span className="text-sm text-muted-foreground">
              F1&nbsp;: <span className="font-medium text-foreground">{formatPct(performance.f1 ?? null, 2)}</span>
            </span>
            {performance.confusion_matrix ? (
              <span className="text-xs text-muted-foreground">
                (TP {formatInt(performance.confusion_matrix.tp)} · FP {formatInt(performance.confusion_matrix.fp)} ·
                &nbsp;FN {formatInt(performance.confusion_matrix.fn)} · TN {formatInt(performance.confusion_matrix.tn)})
              </span>
            ) : null}
          </Card>
        ) : performance?.message ? (
          <p className="text-sm text-muted-foreground">{performance.message}</p>
        ) : null}
      </section>

      {/* Simuler du trafic */}
      <section className="space-y-3">
        <SectionTitle
          icon={Syringe}
          title="Simuler du trafic de production"
          description="Injecte des transactions synthétiques dans la base Data Live via l’API Flask."
        />
        <Card className="flex flex-wrap items-center gap-3 p-4">
          <Button
            type="button"
            variant="outline"
            onClick={() => void simulate("normal")}
            disabled={simLoading !== null}
          >
            {simLoading === "normal" ? (
              <Loader2 className="animate-spin" aria-hidden="true" />
            ) : (
              <CheckCircle2 aria-hidden="true" />
            )}
            Injecter 500 transactions normales
          </Button>
          <Button
            type="button"
            variant="outline"
            className="border-amber-300 text-amber-800 hover:bg-amber-50 hover:text-amber-900 dark:border-amber-900 dark:text-amber-300 dark:hover:bg-amber-950/50"
            onClick={() => void simulate("drift")}
            disabled={simLoading !== null}
          >
            {simLoading === "drift" ? (
              <Loader2 className="animate-spin" aria-hidden="true" />
            ) : (
              <TriangleAlert aria-hidden="true" />
            )}
            Injecter 500 transactions avec dérive
          </Button>
          {simLoading ? (
            <span className="text-sm text-muted-foreground">Injection en cours…</span>
          ) : null}
        </Card>
      </section>

      {/* Analyse du drift */}
      <section className="space-y-3">
        <SectionTitle
          icon={Radar}
          title="Analyse du Data Drift"
          description="Compare la distribution des variables live à la référence d’entraînement (PSI, TV, KS)."
        />
        <Card className="flex flex-wrap items-center gap-3 p-4">
          <Button
            type="button"
            onClick={() => void runDriftCheck()}
            disabled={driftLoading}
            className="bg-teal-700 text-white hover:bg-teal-800"
          >
            {driftLoading ? (
              <Loader2 className="animate-spin" aria-hidden="true" />
            ) : (
              <Radar aria-hidden="true" />
            )}
            {driftLoading ? "Analyse en cours…" : "Lancer l’analyse du Data Drift"}
          </Button>
          {report ? (
            <span className="text-sm text-muted-foreground">
              {formatInt(report.n_samples)} transactions analysées · référence {report.reference_version}
            </span>
          ) : null}
        </Card>

        {driftError ? (
          <Alert variant="destructive">
            <TriangleAlert />
            <AlertTitle>Analyse impossible</AlertTitle>
            <AlertDescription>{driftError}</AlertDescription>
          </Alert>
        ) : null}

        {report ? (
          <FadeIn className="space-y-4">
            {report.drifted ? (
              <Alert variant="destructive">
                <TriangleAlert />
                <AlertTitle>
                  Dérive détectée — {formatInt(report.n_drifted_features)} variable(s) en dérive,{" "}
                  {formatInt(report.n_warning_features)} en alerte
                </AlertTitle>
                <AlertDescription>
                  <ul className="list-disc pl-4">
                    {report.reasons.map((reason) => (
                      <li key={reason}>{reason}</li>
                    ))}
                  </ul>
                </AlertDescription>
              </Alert>
            ) : (
              <Alert className="border-emerald-200 bg-emerald-50 text-emerald-900 [&>svg]:text-emerald-600 dark:border-emerald-900 dark:bg-emerald-950/50 dark:text-emerald-200">
                <CheckCircle2 />
                <AlertTitle>Aucune dérive significative</AlertTitle>
                <AlertDescription className="text-emerald-800/90 dark:text-emerald-300/90">
                  {report.message}
                </AlertDescription>
              </Alert>
            )}

            <Card className="p-4">
              <p className="text-sm">
                Taux de fraude prédit&nbsp;:{" "}
                <span className="font-semibold tabular-nums">{formatPct(report.prediction.actual_rate, 2)}</span>{" "}
                vs <span className="tabular-nums">{formatPct(report.prediction.expected_rate, 2)}</span> attendu
                (variation{" "}
                <span
                  className={`font-semibold tabular-nums ${report.prediction.drifted ? "text-rose-700 dark:text-rose-400" : "text-emerald-700 dark:text-emerald-400"}`}
                >
                  {report.prediction.relative_change >= 0 ? "+" : ""}
                  {formatPct(report.prediction.relative_change, 1)}
                </span>
                )
              </p>
              <p className="mt-1 text-xs text-muted-foreground">
                Analyse du {formatDateFr(report.created_at)} · seuils de dérive configurés dans
                config/config.yaml
              </p>
            </Card>

            <div className="max-h-80 overflow-y-auto rounded-lg border">
              <Table>
                <TableHeader className="sticky top-0 bg-background">
                  <TableRow>
                    <TableHead>Variable</TableHead>
                    <TableHead>Type</TableHead>
                    <TableHead>PSI ou TV</TableHead>
                    <TableHead>KS p-value</TableHead>
                    <TableHead className="text-right">Statut</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {report.features.map((feature) => {
                    const psiOrTv = feature.psi ?? feature.total_variation;
                    return (
                      <TableRow key={feature.feature}>
                        <TableCell>
                          <span className="font-medium">{featureLabel(feature.feature)}</span>
                          <span className="block font-mono text-xs text-muted-foreground">
                            {feature.feature}
                          </span>
                        </TableCell>
                        <TableCell>
                          {feature.type === "numeric" ? "Numérique" : "Catégorielle"}
                        </TableCell>
                        <TableCell className="tabular-nums">{formatDecimal(psiOrTv, 2)}</TableCell>
                        <TableCell className="tabular-nums">
                          {feature.ks_pvalue !== undefined ? formatDecimal(feature.ks_pvalue, 4) : "—"}
                        </TableCell>
                        <TableCell className="text-right">
                          {feature.status === "stable" ? (
                            <ToneBadge tone="neutral">Stable</ToneBadge>
                          ) : feature.status === "warning" ? (
                            <ToneBadge tone="amber">Alerte</ToneBadge>
                          ) : (
                            <ToneBadge tone="rose">Dérive</ToneBadge>
                          )}
                        </TableCell>
                      </TableRow>
                    );
                  })}
                </TableBody>
              </Table>
            </div>

            {report.retrain_recommended && !retrain ? (
              <div className="flex flex-col items-start gap-2 rounded-lg border border-rose-300 bg-rose-50 p-4 dark:border-rose-900 dark:bg-rose-950/40">
                <p className="text-sm font-semibold text-rose-900 dark:text-rose-200">
                  Le pipeline de ré-entraînement est recommandé — déclenchez une nouvelle itération CD.
                </p>
                <Button
                  type="button"
                  onClick={() => void runRetrain()}
                  disabled={retrainLoading}
                  className="bg-rose-600 text-white hover:bg-rose-700"
                >
                  {retrainLoading ? (
                    <Loader2 className="animate-spin" aria-hidden="true" />
                  ) : (
                    <Rocket aria-hidden="true" />
                  )}
                  {retrainLoading
                    ? "Ré-entraînement en cours… (20–60 s)"
                    : "Relancer le pipeline (nouvelle itération CD)"}
                </Button>
              </div>
            ) : null}
          </FadeIn>
        ) : null}
      </section>

      {/* Résultat du ré-entraînement */}
      {retrainError ? (
        <Alert variant="destructive">
          <TriangleAlert />
          <AlertTitle>{retrainError.message}</AlertTitle>
          {retrainError.logTail ? (
            <AlertDescription>
              <pre className="max-h-40 overflow-y-auto rounded-md bg-zinc-950 p-3 font-mono text-xs text-zinc-100">
                {retrainError.logTail}
              </pre>
            </AlertDescription>
          ) : null}
        </Alert>
      ) : null}

      {retrain ? (
        <FadeIn>
          <Card className="gap-3 border-emerald-300 bg-emerald-50/70 p-4 sm:p-6 dark:border-emerald-900 dark:bg-emerald-950/40">
            <div className="flex items-center gap-2">
              <FlaskConical className="size-5 text-emerald-700 dark:text-emerald-400" aria-hidden="true" />
              <h3 className="text-base font-semibold text-emerald-900 dark:text-emerald-200">
                Nouvelle itération déployée : {retrain.model_version} ({retrain.algorithm})
              </h3>
              {retrain.validation_passed ? (
                <ToneBadge tone="emerald">
                  <CheckCircle2 aria-hidden="true" /> Validation passée
                </ToneBadge>
              ) : (
                <ToneBadge tone="rose">Validation échouée</ToneBadge>
              )}
            </div>
            <div className="flex flex-wrap gap-x-6 gap-y-1 text-sm">
              <span>
                Rappel fraude&nbsp;:{" "}
                <span className="font-semibold tabular-nums">{formatPct(retrain.test.recall_fraud, 2)}</span>
              </span>
              <span>
                Précision fraude&nbsp;:{" "}
                <span className="font-semibold tabular-nums">{formatPct(retrain.test.precision_fraud, 2)}</span>
              </span>
              <span>
                F1 fraude&nbsp;:{" "}
                <span className="font-semibold tabular-nums">{formatPct(retrain.test.f1_fraud, 2)}</span>
              </span>
              {retrain.test.confusion_matrix ? (
                <span className="text-muted-foreground">
                  (TP {formatInt(retrain.test.confusion_matrix.tp)} · FP {formatInt(retrain.test.confusion_matrix.fp)} ·
                  &nbsp;FN {formatInt(retrain.test.confusion_matrix.fn)} · TN {formatInt(retrain.test.confusion_matrix.tn)})
                </span>
              ) : null}
            </div>
            <p className="text-xs text-emerald-800/90 dark:text-emerald-300/90">
              Le modèle a été rechargé par l’API Flask — les nouvelles prédictions live utilisent
              désormais cette version.
            </p>
            <Button type="button" variant="outline" size="sm" onClick={() => void refreshAll()}>
              <RefreshCw aria-hidden="true" /> Rafraîchir les métriques et les statistiques
            </Button>
          </Card>
        </FadeIn>
      ) : null}
    </div>
  );
}
