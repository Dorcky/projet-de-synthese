"use client";

import { BarChart3, Check, ClipboardCheck, Gauge, History, LayoutGrid, Scale, TriangleAlert } from "lucide-react";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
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
  SectionTitle,
  StatCard,
  StatCardSkeleton,
  ToneBadge,
  featureLabel,
  formatDateFr,
  formatDecimal,
  formatInt,
  formatPct,
  type Metrics,
  type Registry,
} from "./shared";
import type { MetricsStatus } from "./overview-tab";

function ConfusionCell({
  code,
  label,
  count,
  className,
}: {
  code: string;
  label: string;
  count: number;
  className: string;
}) {
  return (
    <div className={`rounded-lg border p-4 ${className}`}>
      <div className="flex items-center justify-between gap-2">
        <span className="text-xs font-bold tracking-widest opacity-70">{code}</span>
        <span className="text-2xl font-semibold tabular-nums">{formatInt(count)}</span>
      </div>
      <p className="mt-1 text-xs leading-snug">{label}</p>
    </div>
  );
}

export function MetricsTab({
  metrics,
  registry,
  status,
}: {
  metrics: Metrics | null;
  registry: Registry | null;
  status: MetricsStatus;
}) {
  if (status === "loading") {
    return (
      <div className="space-y-8">
        <div className="grid grid-cols-2 gap-4 md:grid-cols-3 xl:grid-cols-6">
          {Array.from({ length: 6 }).map((_, i) => (
            <StatCardSkeleton key={i} />
          ))}
        </div>
        <Card className="p-6">
          <div className="h-40 w-full animate-pulse rounded-lg bg-muted" />
        </Card>
      </div>
    );
  }

  if (!metrics) {
    return (
      <Alert variant="destructive">
        <TriangleAlert />
        <AlertTitle>Métriques indisponibles</AlertTitle>
        <AlertDescription>
          Aucun artefact de métriques trouvé. Entraînez le modèle (pipeline CI ou script local) puis
          actualisez.
        </AlertDescription>
      </Alert>
    );
  }

  const t = metrics.test;
  const topFeatures = metrics.feature_importance.slice(0, 8);
  const maxImportance = Math.max(...topFeatures.map((f) => f.importance), 1e-9);
  const iterations = [...(registry?.iterations ?? [])].reverse();

  return (
    <div className="space-y-8">
      {/* Performances sur le jeu de test */}
      <section className="space-y-3">
        <SectionTitle
          icon={Gauge}
          title="Performances sur le jeu de test"
          description={`Modèle ${metrics.best_model} ${metrics.model_version} · seuil de décision ${formatDecimal(metrics.threshold, 2)} · ${metrics.threshold_strategy}`}
        />
        <div className="grid grid-cols-2 gap-4 md:grid-cols-3 xl:grid-cols-6">
          <StatCard label="Rappel fraude" value={formatPct(t.recall_fraud, 2)} tone="emerald" sub="fraudes détectées" />
          <StatCard label="Précision fraude" value={formatPct(t.precision_fraud, 2)} tone="teal" sub="alertes justifiées" />
          <StatCard label="F1 fraude" value={formatPct(t.f1_fraud, 2)} tone="teal" sub="compromis rappel/précision" />
          <StatCard label="Accuracy" value={formatPct(t.accuracy, 2)} tone="neutral" sub="toutes classes confondues" />
          <StatCard label="ROC-AUC" value={formatDecimal(t.roc_auc, 3)} tone="teal" sub="pouvoir discriminant" />
          <StatCard label="Average Precision" value={formatDecimal(t.average_precision, 3)} tone="teal" sub="précision moyenne (PR-AUC)" />
        </div>
      </section>

      {/* Comparaison à la baseline */}
      <section className="space-y-3">
        <SectionTitle
          icon={ClipboardCheck}
          title="Comparaison à la baseline qualité"
          description={
            metrics.baseline.passed
              ? "Tous les seuils minimums du projet sont atteints — le modèle est validé."
              : "Au moins un seuil minimum n’est pas atteint — le modèle est rejeté par la gate."
          }
        />
        <Card className="p-4 sm:p-6">
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Métrique</TableHead>
                <TableHead>Seuil minimum</TableHead>
                <TableHead>Obtenu (test)</TableHead>
                <TableHead className="text-right">Statut</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {metrics.baseline.checks.map((check) => (
                <TableRow key={check.metric}>
                  <TableCell className="font-medium">{check.metric}</TableCell>
                  <TableCell>
                    {formatPct(check.threshold, 0)} {check.comparison === ">=" ? "≥" : check.comparison}
                  </TableCell>
                  <TableCell className="tabular-nums">{formatPct(check.value, 2)}</TableCell>
                  <TableCell className="text-right">
                    {check.passed ? (
                      <ToneBadge tone="emerald">
                        <Check aria-hidden="true" /> Atteint
                      </ToneBadge>
                    ) : (
                      <ToneBadge tone="rose">
                        <TriangleAlert aria-hidden="true" /> Échec
                      </ToneBadge>
                    )}
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </Card>
      </section>

      {/* Matrice de confusion */}
      <section className="space-y-3">
        <SectionTitle
          icon={LayoutGrid}
          title="Matrice de confusion"
          description="Répartition des prédictions sur le jeu de test isolé."
        />
        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
          <ConfusionCell
            code="TN"
            label="Vrais négatifs — légitimes corrects"
            count={t.confusion_matrix.tn}
            className="border-emerald-200 bg-emerald-50 text-emerald-900 dark:border-emerald-900 dark:bg-emerald-950/60 dark:text-emerald-200"
          />
          <ConfusionCell
            code="FP"
            label="Faux positifs — légitimes bloqués"
            count={t.confusion_matrix.fp}
            className="border-amber-200 bg-amber-50 text-amber-900 dark:border-amber-900 dark:bg-amber-950/60 dark:text-amber-200"
          />
          <ConfusionCell
            code="FN"
            label="Faux négatifs — fraudes manquées (coût maximal)"
            count={t.confusion_matrix.fn}
            className="border-rose-200 bg-rose-50 text-rose-900 dark:border-rose-900 dark:bg-rose-950/60 dark:text-rose-200"
          />
          <ConfusionCell
            code="TP"
            label="Vrais positifs — fraudes détectées"
            count={t.confusion_matrix.tp}
            className="border-emerald-300 bg-emerald-100 text-emerald-900 dark:border-emerald-800 dark:bg-emerald-900/60 dark:text-emerald-100"
          />
        </div>
      </section>

      {/* Importance des variables */}
      <section className="space-y-3">
        <SectionTitle
          icon={BarChart3}
          title="Importance des variables"
          description={`Top ${topFeatures.length} des variables les plus influentes (source : ${metrics.importance_source}).`}
        />
        <Card className="p-4 sm:p-6">
          <div className="space-y-4">
            {topFeatures.map((f) => (
              <div key={f.feature} className="space-y-1.5">
                <div className="flex items-baseline justify-between gap-2 text-sm">
                  <span className="min-w-0 truncate font-medium">
                    {featureLabel(f.feature)}
                    <span className="ml-1.5 font-mono text-xs text-muted-foreground">{f.feature}</span>
                  </span>
                  <span className="shrink-0 tabular-nums text-muted-foreground">
                    {formatDecimal(f.importance, 3)}
                  </span>
                </div>
                <div className="h-2 overflow-hidden rounded-full bg-muted">
                  <div
                    className="h-full rounded-full bg-teal-600 transition-all"
                    style={{ width: `${Math.max(2, (f.importance / maxImportance) * 100)}%` }}
                  />
                </div>
              </div>
            ))}
          </div>
        </Card>
      </section>

      {/* Comparaison des modèles */}
      <section className="space-y-3">
        <SectionTitle
          icon={Scale}
          title="Comparaison des modèles"
          description="Métriques de validation et seuils retenus pour chaque algorithme candidat."
        />
        <Card className="p-4 sm:p-6">
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Modèle</TableHead>
                <TableHead>Rappel val.</TableHead>
                <TableHead>Précision val.</TableHead>
                <TableHead>F1 val.</TableHead>
                <TableHead>ROC-AUC</TableHead>
                <TableHead>Seuil</TableHead>
                <TableHead className="text-right">Sélectionné</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {metrics.models_compared.map((model) => (
                <TableRow
                  key={model.name}
                  className={model.selected ? "bg-teal-50/60 dark:bg-teal-950/40" : undefined}
                >
                  <TableCell className="font-medium">{model.name}</TableCell>
                  <TableCell className="tabular-nums">{formatPct(model.val_metrics.recall, 2)}</TableCell>
                  <TableCell className="tabular-nums">{formatPct(model.val_metrics.precision, 2)}</TableCell>
                  <TableCell className="tabular-nums">{formatPct(model.val_metrics.f1, 2)}</TableCell>
                  <TableCell className="tabular-nums">{formatDecimal(model.val_metrics.roc_auc, 3)}</TableCell>
                  <TableCell className="tabular-nums">{formatDecimal(model.threshold, 2)}</TableCell>
                  <TableCell className="text-right">
                    {model.selected ? (
                      <ToneBadge tone="emerald">
                        <Check aria-hidden="true" /> Oui
                      </ToneBadge>
                    ) : (
                      <span className="text-xs text-muted-foreground">Non</span>
                    )}
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </Card>
      </section>

      {/* Historique des itérations */}
      <section className="space-y-3">
        <SectionTitle
          icon={History}
          title="Historique des itérations"
          description="Toutes les versions entraînées par le pipeline, de la plus récente à la plus ancienne."
        />
        <div className="max-h-48 overflow-y-auto rounded-lg border">
          <Table>
            <TableHeader className="sticky top-0 bg-background">
              <TableRow>
                <TableHead>Version</TableHead>
                <TableHead>Date</TableHead>
                <TableHead>Algorithme</TableHead>
                <TableHead>Rappel</TableHead>
                <TableHead>F1</TableHead>
                <TableHead className="text-right">Statut validation</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {iterations.length === 0 ? (
                <TableRow>
                  <TableCell colSpan={6} className="py-6 text-center text-sm text-muted-foreground">
                    Aucune itération enregistrée pour le moment.
                  </TableCell>
                </TableRow>
              ) : (
                iterations.map((it) => (
                  <TableRow key={it.version}>
                    <TableCell className="font-mono font-medium">{it.version}</TableCell>
                    <TableCell className="tabular-nums">{formatDateFr(it.trained_at)}</TableCell>
                    <TableCell>{it.algorithm}</TableCell>
                    <TableCell className="tabular-nums">{formatPct(it.test_recall, 2)}</TableCell>
                    <TableCell className="tabular-nums">{formatPct(it.test_f1, 2)}</TableCell>
                    <TableCell className="text-right">
                      {it.validation_passed ? (
                        <ToneBadge tone="emerald">Validée</ToneBadge>
                      ) : (
                        <ToneBadge tone="rose">Rejetée</ToneBadge>
                      )}
                    </TableCell>
                  </TableRow>
                ))
              )}
            </TableBody>
          </Table>
        </div>
      </section>
    </div>
  );
}
