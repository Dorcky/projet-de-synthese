"""Génération du rapport CML `reports/report.md`.

Le rapport contient au minimum (section 5 du cahier des charges) :
- la matrice de confusion ;
- les métriques de classification ;
- l'importance des variables utilisées par le modèle.
"""
from __future__ import annotations

from src.utils.helpers import p, utc_now_iso


def _fmt(value: float) -> str:
    return f"{value:.4f}"


def _fmt_pct(value: float) -> str:
    return f"{value:.2%}"


def build_report_md(metrics: dict, metadata: dict) -> str:
    """Construit le contenu Markdown du rapport CML."""
    ds = metrics["dataset"]
    test = metrics["test"]
    cm = test["confusion_matrix"]
    baseline = metrics["baseline"]
    status = "✅ **VALIDÉ** — la baseline est atteinte" if baseline["passed"] \
        else "❌ **NON VALIDÉ** — la baseline n'est pas atteinte"

    lines: list[str] = []
    lines.append("# Rapport CML — Prédicteur de fraude sur cartes bancaires")
    lines.append("")
    lines.append(
        f"**Version du modèle :** `{metrics['model_version']}` · "
        f"**Algorithme :** {metrics['best_model']} · "
        f"**Date :** {utc_now_iso()[:10]}"
    )
    lines.append("")
    lines.append(f"**Statut de validation :** {status}")
    lines.append("")

    # ------------------------------------------------------------------
    lines.append("## 1. Jeu de données")
    lines.append("")
    lines.append("| Élément | Valeur |")
    lines.append("|---|---|")
    lines.append(f"| Transactions totales | {ds['total_samples']:,} |")
    lines.append(f"| Fraudes | {ds['total_fraud']:,} ({_fmt_pct(ds['total_fraud_rate'])}) |")
    lines.append(f"| Entraînement | {ds['train_size']:,} ({ds['train_fraud']} fraudes) |")
    lines.append(f"| Validation | {ds['val_size']:,} ({ds['val_fraud']} fraudes) |")
    lines.append(f"| Test (isolé) | {ds['test_size']:,} ({ds['test_fraud']} fraudes) |")
    lines.append(f"| Variables | {ds.get('n_features_encoded', '—')} après encodage |")
    lines.append("")
    lines.append("![Déséquilibre des classes](figures/class_distribution.png)")
    lines.append("")

    # ------------------------------------------------------------------
    lines.append("## 2. Comparaison à la baseline")
    lines.append("")
    lines.append("| Métrique | Seuil minimum | Obtenu (test) | Statut |")
    lines.append("|---|---|---|---|")
    for check in baseline["checks"]:
        icon = "✅" if check["passed"] else "❌"
        lines.append(
            f"| {check['metric']} | {check['threshold']:.2f} | "
            f"{_fmt(check['value'])} | {icon} |"
        )
    lines.append("")
    lines.append(f"> Seuil de décision optimal retenu : **{metrics['threshold']:.2f}** "
                 f"(recherche sur le jeu de validation : {metrics['threshold_strategy']}).")
    lines.append("")

    # ------------------------------------------------------------------
    lines.append("## 3. Métriques de classification (jeu de test isolé)")
    lines.append("")
    lines.append("| Métrique | Valeur |")
    lines.append("|---|---|")
    lines.append(f"| Rappel — fraude (classe 1) | {_fmt(test['recall_fraud'])} |")
    lines.append(f"| Précision — fraude (classe 1) | {_fmt(test['precision_fraud'])} |")
    lines.append(f"| F1-score — fraude (classe 1) | {_fmt(test['f1_fraud'])} |")
    lines.append(f"| F1-score — légitime (classe 0) | {_fmt(test['f1_legit'])} |")
    lines.append(f"| F1 macro | {_fmt(test['f1_macro'])} |")
    lines.append(f"| Exactitude (accuracy) | {_fmt(test['accuracy'])} |")
    lines.append(f"| ROC-AUC | {_fmt(test['roc_auc'])} |")
    lines.append(f"| Average Precision (PR-AUC) | {_fmt(test['average_precision'])} |")
    lines.append("")

    # ------------------------------------------------------------------
    lines.append("## 4. Matrice de confusion")
    lines.append("")
    lines.append(f"- **Vrais négatifs (TN)** : {cm['tn']:,}")
    lines.append(f"- **Faux positifs (FP)** : {cm['fp']:,} — transactions légitimes bloquées")
    lines.append(f"- **Faux négatifs (FN)** : {cm['fn']:,} — **fraudes non détectées "
                 f"(erreur la plus coûteuse)**")
    lines.append(f"- **Vrais positifs (TP)** : {cm['tp']:,} — fraudes détectées")
    lines.append("")
    lines.append("![Matrice de confusion](figures/confusion_matrix.png)")
    lines.append("")

    # ------------------------------------------------------------------
    lines.append("## 5. Importance des variables")
    lines.append("")
    lines.append("| Variable | Importance |")
    lines.append("|---|---|")
    for row in metrics["feature_importance"][:10]:
        lines.append(f"| `{row['feature']}` | {row['importance']:.4f} |")
    lines.append("")
    lines.append("![Importance des variables](figures/feature_importance.png)")
    lines.append("")

    # ------------------------------------------------------------------
    lines.append("## 6. Courbes ROC et Précision-Rappel")
    lines.append("")
    lines.append("![Courbes ROC et PR](figures/roc_pr_curves.png)")
    lines.append("")

    # ------------------------------------------------------------------
    lines.append("## 7. Comparaison des modèles entraînés (jeu de validation)")
    lines.append("")
    lines.append("| Modèle | Rappel | Précision | F1 | ROC-AUC | Seuil | Sélectionné |")
    lines.append("|---|---|---|---|---|---|---|")
    for m in metrics["models_compared"]:
        sel = "✅" if m.get("selected") else ""
        v = m["val_metrics"]
        lines.append(
            f"| {m['name']} | {_fmt(v['recall'])} | {_fmt(v['precision'])} | "
            f"{_fmt(v['f1'])} | {_fmt(v['roc_auc'])} | {m['threshold']:.2f} | {sel} |"
        )
    lines.append("")

    # ------------------------------------------------------------------
    lines.append("## 8. Conclusion")
    lines.append("")
    if baseline["passed"]:
        lines.append(
            "Le modèle dépasse la baseline définie (rappel ≥ "
            f"{baseline['recall_min']:.2f}, F1 ≥ {baseline['f1_min']:.2f}, précision ≥ "
            f"{baseline['precision_min']:.2f}). Il est **validé** : le pipeline "
            "poursuit vers l'enregistrement du modèle et le packaging Docker. "
            "En production, la dérive des données (PSI / KS) et les performances "
            "sur requêtes labellisées déclencheront une nouvelle itération si "
            "nécessaire."
        )
    else:
        lines.append(
            "Le modèle **n'atteint pas** la baseline. Conformément au cahier des "
            "charges, le pipeline est marqué comme échoué et **aucun packaging "
            "Docker ni déploiement** n'est effectué."
        )
    lines.append("")
    lines.append("---")
    lines.append(
        "_Rapport généré automatiquement par le pipeline "
        "(GitHub Actions + CML). Sources : `reports/metrics.json`._"
    )
    lines.append("")
    return "\n".join(lines)


def generate_report_file(metrics: dict, metadata: dict, cfg: dict) -> str:
    """Écrit reports/report.md et retourne le chemin."""
    content = build_report_md(metrics, metadata)
    out = p(cfg["paths"]["reports_dir"], "report.md")
    out.write_text(content, encoding="utf-8")
    print(f"[report] Rapport CML écrit : {out}")
    return str(out)
