"use client";

import { useEffect, useState, type FormEvent } from "react";
import {
  CreditCard,
  Loader2,
  TriangleAlert,
  UserRound,
  Zap,
} from "lucide-react";
import { toast } from "sonner";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import {
  FEATURE_LABELS,
  MERCHANT_CATEGORIES,
  TRANSACTION_TYPES,
  ProbabilityBar,
  ToneBadge,
  FadeIn,
  fetchJson,
  formatDecimal,
  formatPct,
  optionLabel,
  type ApiErrorResponse,
  type FlaskHealth,
  type PredictResponse,
} from "./shared";
import { cn } from "@/lib/utils";

interface TransactionForm {
  amount: string;
  hour: string;
  merchant_category: string;
  transaction_type: string;
  time_since_last_tx: string;
  distance_from_home: string;
  ratio_amount_median: string;
  nb_tx_24h: string;
  nb_tx_7d: string;
  account_age_days: string;
  avg_amount_30d: string;
  location_risk_score: string;
}

const DEFAULT_FORM: TransactionForm = {
  amount: "42.9",
  hour: "13",
  merchant_category: "grocery",
  transaction_type: "contactless",
  time_since_last_tx: "120",
  distance_from_home: "3.2",
  ratio_amount_median: "1.1",
  nb_tx_24h: "4",
  nb_tx_7d: "22",
  account_age_days: "1500",
  avg_amount_30d: "35",
  location_risk_score: "0.12",
};

const FRAUD_FORM: TransactionForm = {
  amount: "1890",
  hour: "2",
  merchant_category: "online_shopping",
  transaction_type: "online",
  time_since_last_tx: "4",
  distance_from_home: "187",
  ratio_amount_median: "9.5",
  nb_tx_24h: "14",
  nb_tx_7d: "40",
  account_age_days: "85",
  avg_amount_30d: "38",
  location_risk_score: "0.82",
};

const NUMERIC_FIELDS: Array<{ key: keyof TransactionForm; step: string; min?: string; max?: string }> = [
  { key: "amount", step: "0.01", min: "0" },
  { key: "hour", step: "1", min: "0", max: "23" },
  { key: "time_since_last_tx", step: "1", min: "0" },
  { key: "distance_from_home", step: "0.1", min: "0" },
  { key: "ratio_amount_median", step: "0.1", min: "0" },
  { key: "nb_tx_24h", step: "1", min: "0" },
  { key: "nb_tx_7d", step: "1", min: "0" },
  { key: "account_age_days", step: "1", min: "0" },
  { key: "avg_amount_30d", step: "0.01", min: "0" },
  { key: "location_risk_score", step: "0.01", min: "0", max: "1" },
];

const BEHAVIOR_FIELDS = NUMERIC_FIELDS.filter(({ key }) => key !== "amount" && key !== "hour");

function NumericField({
  id,
  label,
  value,
  onChange,
  step,
  min,
  max,
}: {
  id: string;
  label: string;
  value: string;
  onChange: (value: string) => void;
  step: string;
  min?: string;
  max?: string;
}) {
  return (
    <div className="space-y-1.5">
      <Label htmlFor={id}>{label}</Label>
      <Input
        id={id}
        type="number"
        inputMode="decimal"
        step={step}
        min={min}
        max={max}
        value={value}
        onChange={(e) => onChange(e.target.value)}
      />
    </div>
  );
}

export function PredictTab() {
  const [health, setHealth] = useState<"checking" | "ok" | "down">("checking");
  const [form, setForm] = useState<TransactionForm>(DEFAULT_FORM);
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<PredictResponse | null>(null);
  const [errorState, setErrorState] = useState<{ title: string; details: string[] } | null>(null);

  useEffect(() => {
    let cancelled = false;
    void (async () => {
      const res = await fetchJson<FlaskHealth>("/api/flask/health");
      if (cancelled) return;
      setHealth(res.ok && res.data?.model_loaded ? "ok" : "down");
    })();
    return () => {
      cancelled = true;
    };
  }, []);

  const setField = (key: keyof TransactionForm, value: string) =>
    setForm((prev) => ({ ...prev, [key]: value }));

  const applyPreset = (preset: TransactionForm) => {
    setForm(preset);
    setResult(null);
    setErrorState(null);
  };

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (loading) return;

    // Validation côté client des champs numériques
    const invalid = NUMERIC_FIELDS.filter(
      ({ key }) => form[key].trim() === "" || Number.isNaN(Number(form[key])),
    );
    if (invalid.length > 0) {
      setErrorState({
        title: "Champs numériques invalides",
        details: invalid.map(({ key }) => `${FEATURE_LABELS[key] ?? key} doit être un nombre.`),
      });
      return;
    }

    setLoading(true);
    setErrorState(null);

    const payload = {
      amount: Number(form.amount),
      hour: Number(form.hour),
      merchant_category: form.merchant_category,
      transaction_type: form.transaction_type,
      time_since_last_tx: Number(form.time_since_last_tx),
      distance_from_home: Number(form.distance_from_home),
      ratio_amount_median: Number(form.ratio_amount_median),
      nb_tx_24h: Number(form.nb_tx_24h),
      nb_tx_7d: Number(form.nb_tx_7d),
      account_age_days: Number(form.account_age_days),
      avg_amount_30d: Number(form.avg_amount_30d),
      location_risk_score: Number(form.location_risk_score),
    };

    const res = await fetchJson<PredictResponse & ApiErrorResponse>("/api/flask/api/predict", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    setLoading(false);

    if (res.ok && res.data && typeof res.data.prediction === "number") {
      const data = res.data;
      setResult(data);
      if (data.prediction === 1) {
        toast.error(`Transaction frauduleuse — probabilité de fraude ${formatPct(data.fraud_probability, 1)}`);
      } else {
        toast.success(`Transaction légitime — probabilité de fraude ${formatPct(data.fraud_probability, 1)}`);
      }
      return;
    }

    setResult(null);
    if (res.status === 400 && res.data?.details?.length) {
      setErrorState({ title: res.data.error ?? "Entrées invalides", details: res.data.details });
      toast.error("Entrées invalides — corrigez le formulaire");
    } else if (res.status === 502 || res.status === 0 || res.status === 503) {
      setErrorState({
        title: "Service de prédiction indisponible",
        details: ["Le mini-service Flask (port 5000) ne répond pas ou le modèle n’est pas chargé."],
      });
      setHealth("down");
    } else {
      setErrorState({
        title: "Erreur inattendue",
        details: [res.data?.error ?? `Le serveur a répondu ${res.status || "de façon invalide"}.`],
      });
    }
  };

  const fraud = result?.prediction === 1;

  return (
    <div className="space-y-6">
      {health === "checking" ? (
        <Alert>
          <Loader2 className="animate-spin" />
          <AlertTitle>Vérification du service de prédiction…</AlertTitle>
          <AlertDescription>Interrogation de /api/flask/health.</AlertDescription>
        </Alert>
      ) : health === "down" ? (
        <Alert variant="destructive">
          <TriangleAlert />
          <AlertTitle>Service de prédiction indisponible</AlertTitle>
          <AlertDescription>
            Le mini-service Flask (port 5000) est hors ligne ou le modèle n’est pas chargé. Démarrez
            l’API fraud (docker compose ou python app/) puis réessayez — le formulaire reste visible
            mais les analyses échoueront.
          </AlertDescription>
        </Alert>
      ) : null}

      <form onSubmit={(e) => void handleSubmit(e)} className="space-y-6">
        <div className="grid gap-6 lg:grid-cols-2">
          {/* Carte Transaction */}
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <CreditCard className="size-4 text-teal-700 dark:text-teal-400" aria-hidden="true" />
                Transaction
              </CardTitle>
              <CardDescription>Caractéristiques de la transaction elle-même.</CardDescription>
            </CardHeader>
            <CardContent className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              <NumericField
                id="amount"
                label={FEATURE_LABELS.amount}
                value={form.amount}
                onChange={(v) => setField("amount", v)}
                step="0.01"
                min="0"
              />
              <NumericField
                id="hour"
                label={FEATURE_LABELS.hour}
                value={form.hour}
                onChange={(v) => setField("hour", v)}
                step="1"
                min="0"
                max="23"
              />
              <div className="space-y-1.5">
                <Label htmlFor="merchant_category">{FEATURE_LABELS.merchant_category}</Label>
                <Select
                  value={form.merchant_category}
                  onValueChange={(v) => setField("merchant_category", v)}
                >
                  <SelectTrigger id="merchant_category" className="w-full">
                    <SelectValue placeholder="Choisir une catégorie" />
                  </SelectTrigger>
                  <SelectContent>
                    {MERCHANT_CATEGORIES.map((opt) => (
                      <SelectItem key={opt.value} value={opt.value}>
                        {opt.label}
                        <span className="ml-1 font-mono text-xs text-muted-foreground">{opt.value}</span>
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>
              <div className="space-y-1.5">
                <Label htmlFor="transaction_type">{FEATURE_LABELS.transaction_type}</Label>
                <Select
                  value={form.transaction_type}
                  onValueChange={(v) => setField("transaction_type", v)}
                >
                  <SelectTrigger id="transaction_type" className="w-full">
                    <SelectValue placeholder="Choisir un type" />
                  </SelectTrigger>
                  <SelectContent>
                    {TRANSACTION_TYPES.map((opt) => (
                      <SelectItem key={opt.value} value={opt.value}>
                        {opt.label}
                        <span className="ml-1 font-mono text-xs text-muted-foreground">{opt.value}</span>
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>
            </CardContent>
          </Card>

          {/* Carte Comportement client */}
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <UserRound className="size-4 text-teal-700 dark:text-teal-400" aria-hidden="true" />
                Comportement client
              </CardTitle>
              <CardDescription>
                Variables comportementales agrégées utilisées par le modèle.
              </CardDescription>
            </CardHeader>
            <CardContent className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              {BEHAVIOR_FIELDS.map(({ key, step, min, max }) => (
                <NumericField
                  key={key}
                  id={key}
                  label={FEATURE_LABELS[key] ?? key}
                  value={form[key]}
                  onChange={(v) => setField(key, v)}
                  step={step}
                  min={min}
                  max={max}
                />
              ))}
            </CardContent>
          </Card>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <Button
            type="button"
            variant="outline"
            size="sm"
            onClick={() => applyPreset(DEFAULT_FORM)}
          >
            Exemple légitime
          </Button>
          <Button
            type="button"
            variant="outline"
            size="sm"
            onClick={() => applyPreset(FRAUD_FORM)}
          >
            Exemple frauduleux
          </Button>
          <Button
            type="submit"
            disabled={loading || health !== "ok"}
            className="bg-teal-700 text-white hover:bg-teal-800"
          >
            {loading ? <Loader2 className="animate-spin" aria-hidden="true" /> : <Zap aria-hidden="true" />}
            {loading ? "Analyse en cours…" : "Analyser la transaction"}
          </Button>
        </div>
      </form>

      {errorState ? (
        <FadeIn>
          <Alert variant="destructive">
            <TriangleAlert />
            <AlertTitle>{errorState.title}</AlertTitle>
            <AlertDescription>
              <ul className="list-disc pl-4">
                {errorState.details.map((detail) => (
                  <li key={detail}>{detail}</li>
                ))}
              </ul>
            </AlertDescription>
          </Alert>
        </FadeIn>
      ) : null}

      {/* Panneau résultat */}
      <div aria-live="polite" className="mx-auto w-full max-w-xl">
        {result ? (
          <FadeIn>
            <Card
              className={cn(
                "items-center gap-4 p-6 text-center",
                fraud
                  ? "border-rose-300 bg-rose-50/70 dark:border-rose-900 dark:bg-rose-950/40"
                  : "border-emerald-300 bg-emerald-50/70 dark:border-emerald-900 dark:bg-emerald-950/40",
              )}
            >
              <ToneBadge tone={fraud ? "rose" : "emerald"} className="px-3 py-1 text-sm">
                {fraud ? "⚠️ Transaction FRAUDULEUSE" : "✅ Transaction LÉGITIME"}
              </ToneBadge>
              <div>
                <p className="text-xs font-medium uppercase tracking-wide text-muted-foreground">
                  Probabilité de fraude
                </p>
                <p
                  className={cn(
                    "text-4xl font-bold tabular-nums",
                    fraud ? "text-rose-700 dark:text-rose-400" : "text-emerald-700 dark:text-emerald-400",
                  )}
                >
                  {formatPct(result.fraud_probability, 1)}
                </p>
              </div>
              <ProbabilityBar value={result.fraud_probability} tone={fraud ? "rose" : "emerald"} />
              <p className="text-sm text-muted-foreground">
                Probabilité de fraude&nbsp;: {formatPct(result.fraud_probability, 1)} · seuil de décision{" "}
                {formatDecimal(result.threshold, 2)} · modèle {result.model_version}
              </p>
              {typeof result.saved_id === "number" ? (
                <p className="text-xs text-muted-foreground">
                  Requête enregistrée en base Data Live (#{result.saved_id})
                </p>
              ) : null}
            </Card>
          </FadeIn>
        ) : (
          <Card className="items-center gap-2 border-dashed p-6 text-center text-sm text-muted-foreground">
            <Zap className="size-5 text-teal-700 dark:text-teal-400" aria-hidden="true" />
            <p>
              Renseignez une transaction puis cliquez sur «&nbsp;Analyser la transaction&nbsp;» — le
              résultat du modèle s’affichera ici.
            </p>
            <p className="text-xs">
              Astuce&nbsp;: utilisez les exemples préremplis pour comparer une transaction légitime et
              une frauduleuse.
            </p>
          </Card>
        )}
      </div>

      {/* Libellé sélectionné (accessibilité des Select) */}
      <p className="sr-only">
        Catégorie du marchand sélectionnée&nbsp;:{" "}
        {optionLabel(MERCHANT_CATEGORIES, form.merchant_category)} · type de transaction&nbsp;:{" "}
        {optionLabel(TRANSACTION_TYPES, form.transaction_type)}
      </p>
    </div>
  );
}
