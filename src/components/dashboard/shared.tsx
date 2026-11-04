"use client";

import * as React from "react";
import { motion } from "framer-motion";
import type { LucideIcon } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Card } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { cn } from "@/lib/utils";

/* ---------------------------------- Types --------------------------------- */

export interface DatasetInfo {
  total_samples: number;
  total_fraud: number;
  total_fraud_rate: number;
  train_size: number;
  val_size: number;
  test_size: number;
  train_fraud: number;
  val_fraud: number;
  test_fraud: number;
  train_fraud_rate: number;
  test_fraud_rate: number;
  n_features_encoded: number;
}

export interface ValMetrics {
  recall: number;
  precision: number;
  f1: number;
  roc_auc: number;
}

export interface ComparedModel {
  name: string;
  threshold: number;
  selected: boolean;
  val_metrics: ValMetrics;
  strategy: string;
}

export interface ConfusionMatrix {
  tn: number;
  fp: number;
  fn: number;
  tp: number;
}

export interface TestMetrics {
  accuracy: number;
  recall_fraud: number;
  precision_fraud: number;
  f1_fraud: number;
  recall_legit: number;
  precision_legit: number;
  f1_legit: number;
  f1_macro: number;
  roc_auc: number;
  average_precision: number;
  confusion_matrix: ConfusionMatrix;
  fraud_rate_predicted: number;
  n_false_negatives: number;
  n_false_positives: number;
}

export interface BaselineCheck {
  metric: string;
  value: number;
  threshold: number;
  comparison: string;
  passed: boolean;
}

export interface Baseline {
  recall_min: number;
  f1_min: number;
  precision_min: number;
  checks: BaselineCheck[];
  passed: boolean;
}

export interface FeatureImportanceItem {
  feature: string;
  importance: number;
}

export interface Metrics {
  generated_at: string;
  model_version: string;
  iteration: number;
  best_model: string;
  threshold: number;
  threshold_strategy: string;
  importance_source: string;
  dataset: DatasetInfo;
  models_compared: ComparedModel[];
  test: TestMetrics;
  baseline: Baseline;
  feature_importance: FeatureImportanceItem[];
}

export interface RegistryIteration {
  version: string;
  trained_at: string;
  algorithm: string;
  threshold: number;
  test_recall: number;
  test_precision: number;
  test_f1: number;
  validation_passed: boolean;
}

export interface Registry {
  iterations: RegistryIteration[];
}

export interface MetricsPayload {
  ok: boolean;
  metrics?: Metrics;
  registry?: Registry | null;
  metadata?: Record<string, unknown> | null;
  error?: string;
}

export interface WorkflowPayload {
  ok: boolean;
  ci: string;
  cd: string;
}

export interface ReportPayload {
  ok: boolean;
  report: string;
}

export interface FlaskHealth {
  status?: string;
  model_loaded: boolean;
  model_version?: string;
  time?: string;
}

export interface PredictResponse {
  prediction: 0 | 1;
  label: string;
  fraud_probability: number;
  threshold: number;
  model_version: string;
  saved_id?: number;
}

export interface ApiErrorResponse {
  error?: string;
  details?: string[];
}

export interface SimulateResponse {
  inserted: number;
  drift: boolean;
  fraud_predicted?: number;
  model_version?: string;
}

export interface LiveStats {
  total: number;
  fraud_predicted: number;
  fraud_rate: number;
  avg_fraud_probability: number;
  last_request_at?: string | null;
  model_version?: string;
}

export interface LivePerformance {
  n_labeled: number;
  recall?: number;
  precision?: number;
  f1?: number;
  confusion_matrix?: ConfusionMatrix;
  message?: string;
}

export type DriftStatus = "stable" | "warning" | "drift";

export interface DriftFeature {
  feature: string;
  type: "numeric" | "categorical";
  psi?: number;
  total_variation?: number;
  ks_stat?: number;
  ks_pvalue?: number;
  mean_reference?: number;
  mean_live?: number;
  status: DriftStatus;
}

export interface DriftReport {
  n_samples: number;
  drifted: boolean;
  retrain_recommended: boolean;
  features: DriftFeature[];
  prediction: {
    expected_rate: number;
    actual_rate: number;
    relative_change: number;
    drifted: boolean;
  };
  n_drifted_features: number;
  n_warning_features: number;
  reasons: string[];
  message: string;
  created_at: string;
  reference_version: string;
}

export interface RetrainResponse {
  ok: boolean;
  model_version: string;
  algorithm: string;
  validation_passed: boolean;
  test: {
    recall_fraud: number;
    precision_fraud: number;
    f1_fraud: number;
    confusion_matrix: ConfusionMatrix;
  };
  log_tail: string;
}

/* --------------------------------- Helpers -------------------------------- */

export interface FetchResult<T> {
  ok: boolean;
  status: number;
  data: T | null;
}

/** Fetch JSON tolérant : ne lève jamais, renvoie toujours un objet { ok, status, data }. */
export async function fetchJson<T>(url: string, init?: RequestInit): Promise<FetchResult<T>> {
  try {
    const res = await fetch(url, { cache: "no-store", ...init });
    let data: unknown = null;
    try {
      data = await res.json();
    } catch {
      data = null;
    }
    return { ok: res.ok, status: res.status, data: (data as T) ?? null };
  } catch {
    return { ok: false, status: 0, data: null };
  }
}

const intFmt = new Intl.NumberFormat("fr-FR");

export function formatInt(value: number | null | undefined): string {
  if (value === null || value === undefined || Number.isNaN(value)) return "—";
  return intFmt.format(value);
}

export function formatPct(value: number | null | undefined, digits = 1): string {
  if (value === null || value === undefined || Number.isNaN(value)) return "—";
  return new Intl.NumberFormat("fr-FR", {
    style: "percent",
    minimumFractionDigits: digits,
    maximumFractionDigits: digits,
  }).format(value);
}

export function formatDecimal(value: number | null | undefined, digits = 3): string {
  if (value === null || value === undefined || Number.isNaN(value)) return "—";
  return new Intl.NumberFormat("fr-FR", {
    minimumFractionDigits: digits,
    maximumFractionDigits: digits,
  }).format(value);
}

export function formatDateFr(iso: string | null | undefined): string {
  if (!iso) return "—";
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso;
  return d.toLocaleString("fr-FR", {
    day: "2-digit",
    month: "2-digit",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

/* ------------------------ Libellés français (données) ---------------------- */

export const FEATURE_LABELS: Record<string, string> = {
  amount: "Montant (€)",
  hour: "Heure locale (0–23)",
  time_since_last_tx: "Temps depuis la dernière transaction (min)",
  distance_from_home: "Distance du domicile (km)",
  ratio_amount_median: "Ratio montant / médiane client",
  nb_tx_24h: "Nb. transactions 24 h",
  nb_tx_7d: "Nb. transactions 7 j",
  account_age_days: "Ancienneté du compte (jours)",
  avg_amount_30d: "Montant moyen 30 j (€)",
  location_risk_score: "Score de risque de localisation (0–1)",
  merchant_category: "Catégorie du marchand",
  transaction_type: "Type de transaction",
};

export function featureLabel(feature: string): string {
  return FEATURE_LABELS[feature] ?? feature;
}

export interface OptionItem {
  value: string;
  label: string;
}

export const MERCHANT_CATEGORIES: OptionItem[] = [
  { value: "grocery", label: "Alimentation" },
  { value: "restaurant", label: "Restaurant" },
  { value: "fuel", label: "Carburant" },
  { value: "online_shopping", label: "Achats en ligne" },
  { value: "travel", label: "Voyage" },
  { value: "electronics", label: "Électronique" },
  { value: "entertainment", label: "Loisirs" },
  { value: "other", label: "Autre" },
];

export const TRANSACTION_TYPES: OptionItem[] = [
  { value: "contactless", label: "Sans contact" },
  { value: "chip", label: "Puce" },
  { value: "online", label: "En ligne" },
  { value: "manual", label: "Saisie manuelle" },
];

export function optionLabel(options: OptionItem[], value: string): string {
  return options.find((o) => o.value === value)?.label ?? value;
}

/* ------------------------------ Composants UI ------------------------------ */

export type Tone = "teal" | "emerald" | "rose" | "amber" | "neutral";

const toneBadgeClasses: Record<Tone, string> = {
  teal: "border-teal-200 bg-teal-50 text-teal-800 dark:border-teal-900 dark:bg-teal-950 dark:text-teal-300",
  emerald:
    "border-emerald-200 bg-emerald-50 text-emerald-800 dark:border-emerald-900 dark:bg-emerald-950 dark:text-emerald-300",
  rose: "border-rose-200 bg-rose-50 text-rose-800 dark:border-rose-900 dark:bg-rose-950 dark:text-rose-300",
  amber:
    "border-amber-200 bg-amber-50 text-amber-800 dark:border-amber-900 dark:bg-amber-950 dark:text-amber-300",
  neutral: "",
};

const toneIconClasses: Record<Tone, string> = {
  teal: "border-teal-200 bg-teal-50 text-teal-700 dark:border-teal-900 dark:bg-teal-950 dark:text-teal-300",
  emerald:
    "border-emerald-200 bg-emerald-50 text-emerald-700 dark:border-emerald-900 dark:bg-emerald-950 dark:text-emerald-300",
  rose: "border-rose-200 bg-rose-50 text-rose-700 dark:border-rose-900 dark:bg-rose-950 dark:text-rose-300",
  amber:
    "border-amber-200 bg-amber-50 text-amber-700 dark:border-amber-900 dark:bg-amber-950 dark:text-amber-300",
  neutral: "bg-muted text-muted-foreground",
};

/** Petit badge de statut coloré (succès émeraude, alerte ambre, erreur rose…). */
export function ToneBadge({
  tone = "neutral",
  className,
  children,
}: {
  tone?: Tone;
  className?: string;
  children: React.ReactNode;
}) {
  return (
    <Badge variant="outline" className={cn("font-medium", toneBadgeClasses[tone], className)}>
      {children}
    </Badge>
  );
}

/** Badge neutre discret (technologies, tags). */
export function MiniBadge({ className, children }: { className?: string; children: React.ReactNode }) {
  return (
    <Badge variant="outline" className={cn("bg-muted/50 font-normal text-muted-foreground", className)}>
      {children}
    </Badge>
  );
}

/** Carte de statistique compacte : icône + libellé + valeur + sous-texte. */
export function StatCard({
  icon: Icon,
  label,
  value,
  sub,
  tone = "teal",
  className,
}: {
  icon?: LucideIcon;
  label: string;
  value: React.ReactNode;
  sub?: React.ReactNode;
  tone?: Tone;
  className?: string;
}) {
  return (
    <Card className={cn("gap-1.5 p-4", className)}>
      <div className="flex items-center gap-2 text-muted-foreground">
        {Icon ? (
          <span
            className={cn(
              "flex size-7 shrink-0 items-center justify-center rounded-md border",
              toneIconClasses[tone],
            )}
          >
            <Icon className="size-3.5" aria-hidden="true" />
          </span>
        ) : null}
        <span className="text-xs font-medium uppercase tracking-wide">{label}</span>
      </div>
      <div className="text-2xl font-semibold leading-none tabular-nums">{value}</div>
      {sub ? <div className="text-xs text-muted-foreground">{sub}</div> : null}
    </Card>
  );
}

/** Squelette de StatCard pendant le chargement. */
export function StatCardSkeleton() {
  return (
    <Card className="gap-2 p-4">
      <Skeleton className="h-3 w-24" />
      <Skeleton className="h-7 w-20" />
      <Skeleton className="h-3 w-32" />
    </Card>
  );
}

/** Titre de section avec icône et description optionnelle. */
export function SectionTitle({
  icon: Icon,
  title,
  description,
}: {
  icon: LucideIcon;
  title: string;
  description?: string;
}) {
  return (
    <div className="flex items-start gap-2.5">
      <span className="mt-0.5 flex size-8 shrink-0 items-center justify-center rounded-md border border-teal-200 bg-teal-50 text-teal-700 dark:border-teal-900 dark:bg-teal-950 dark:text-teal-300">
        <Icon className="size-4" aria-hidden="true" />
      </span>
      <div className="min-w-0">
        <h2 className="text-base font-semibold leading-tight tracking-tight">{title}</h2>
        {description ? <p className="text-sm text-muted-foreground">{description}</p> : null}
      </div>
    </div>
  );
}

/** Petite animation d’apparition (fade-in) pour les résultats. */
export function FadeIn({
  children,
  className,
  delay = 0,
}: {
  children: React.ReactNode;
  className?: string;
  delay?: number;
}) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.35, ease: "easeOut", delay }}
      className={className}
    >
      {children}
    </motion.div>
  );
}

/** Barre de progression fine et colorée (probabilité de fraude). */
export function ProbabilityBar({ value, tone }: { value: number; tone: "rose" | "emerald" }) {
  const pct = Math.max(0, Math.min(100, value * 100));
  return (
    <div
      className="h-3 w-full overflow-hidden rounded-full bg-muted"
      role="progressbar"
      aria-valuenow={Math.round(pct)}
      aria-valuemin={0}
      aria-valuemax={100}
      aria-label="Probabilité de fraude"
    >
      <div
        className={cn(
          "h-full rounded-full transition-all duration-500",
          tone === "rose" ? "bg-rose-600" : "bg-emerald-600",
        )}
        style={{ width: `${pct}%` }}
      />
    </div>
  );
}
