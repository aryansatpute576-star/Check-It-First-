import React, { useState } from "react";
import { useTranslation } from "react-i18next";
import {
  AlertOctagon,
  AlertTriangle,
  ArrowLeft,
  CheckCircle2,
  ClipboardCheck,
  ExternalLink,
  Info,
  ShieldAlert,
  Trash2
} from "lucide-react";

const RISK_STYLES = {
  HIGH_RISK: {
    box: "border-rose-300 bg-rose-50 text-rose-950",
    badge: "bg-rose-600 text-white",
    icon: ShieldAlert
  },
  MEDIUM_RISK: {
    box: "border-amber-300 bg-amber-50 text-amber-950",
    badge: "bg-amber-600 text-white",
    icon: AlertTriangle
  },
  LOW_RISK: {
    box: "border-emerald-300 bg-emerald-50 text-emerald-950",
    badge: "bg-emerald-600 text-white",
    icon: CheckCircle2
  }
};

export default function StepRiskDashboard({ report, onBackToReview, onWipeStartOver }) {
  const { t } = useTranslation();
  const [checklist, setChecklist] = useState({
    npci: false,
    minor: false,
    clerk: false
  });

  if (!report) return null;

  const style = RISK_STYLES[report.overall_risk] || RISK_STYLES.MEDIUM_RISK;
  const VerdictIcon = style.icon;

  return (
    <div className="space-y-6">
      <section
        role="status"
        aria-live="polite"
        className={`rounded-2xl border p-5 shadow-xs sm:p-6 ${style.box}`}
      >
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div className="flex items-start gap-3">
            <VerdictIcon className="mt-0.5 h-7 w-7 shrink-0" />
            <div>
              <span className={`inline-block rounded-full px-3 py-0.5 text-xs font-bold ${style.badge}`}>
                {t(`step4.risk.${report.overall_risk}`)}
              </span>
              <h2 className="mt-2 text-lg font-bold">{report.scheme_name}</h2>
              <p className="mt-1 text-sm opacity-90">{t(`step4.riskDesc.${report.overall_risk}`)}</p>
            </div>
          </div>

          <div className="grid grid-cols-3 gap-2 text-center">
            <div className="rounded-xl bg-white/80 px-3 py-2 ring-1 ring-black/5">
              <div className="text-lg font-bold text-rose-700">{report.critical_count}</div>
              <div className="text-[11px] font-medium text-slate-600">{t("step4.criticalCount")}</div>
            </div>
            <div className="rounded-xl bg-white/80 px-3 py-2 ring-1 ring-black/5">
              <div className="text-lg font-bold text-amber-700">{report.warning_count}</div>
              <div className="text-[11px] font-medium text-slate-600">{t("step4.warningCount")}</div>
            </div>
            <div className="rounded-xl bg-white/80 px-3 py-2 ring-1 ring-black/5">
              <div className="text-lg font-bold text-emerald-700">
                {report.passed_checks?.length || 0}
              </div>
              <div className="text-[11px] font-medium text-slate-600">{t("step4.passedCount")}</div>
            </div>
          </div>
        </div>
      </section>

      <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs sm:p-6">
        <h3 className="text-base font-bold text-slate-900">{t("step4.findingsTitle")}</h3>

        {report.findings?.length > 0 ? (
          <ul className="mt-3 space-y-2.5">
            {report.findings.map((item, idx) => {
              const docType = item.meta?.doc_type;
              const docLabel = docType
                ? t(`docs.${docType}`, { defaultValue: docType })
                : "";
              const reasonKey = item.meta?.reason;
              const reasonLabel = reasonKey
                ? t(`reasons.${reasonKey}`, {
                    ...item.meta,
                    defaultValue: reasonKey
                  })
                : "";
              const message = t(`errors.${item.code}`, {
                ...item.meta,
                docLabel,
                reason: reasonLabel,
                defaultValue: item.code
              });

              const severityUI =
                item.severity === "CRITICAL"
                  ? {
                      row: "border-rose-200 bg-rose-50 text-rose-900",
                      icon: <AlertOctagon className="mt-0.5 h-4 w-4 shrink-0 text-rose-600" />
                    }
                  : item.severity === "WARNING"
                    ? {
                        row: "border-amber-200 bg-amber-50 text-amber-900",
                        icon: <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-amber-600" />
                      }
                    : {
                        row: "border-sky-200 bg-sky-50 text-sky-900",
                        icon: <Info className="mt-0.5 h-4 w-4 shrink-0 text-sky-600" />
                      };

              return (
                <li
                  key={`${item.check}-${item.code}-${idx}`}
                  className={`flex items-start gap-2.5 rounded-xl border p-3.5 text-sm ${severityUI.row}`}
                >
                  {severityUI.icon}
                  <div>
                    <span className="mr-2 rounded bg-white/80 px-1.5 py-0.5 text-[11px] font-bold uppercase ring-1 ring-black/10">
                      {item.severity}
                    </span>
                    <span>{message}</span>
                  </div>
                </li>
              );
            })}
          </ul>
        ) : (
          <div className="mt-3 flex items-center gap-3 rounded-xl border border-emerald-200 bg-emerald-50 p-4 text-sm text-emerald-900">
            <CheckCircle2 className="h-5 w-5 shrink-0 text-emerald-600" />
            <div>
              <p className="font-semibold">{t("step4.noIssuesTitle")}</p>
              <p className="text-xs text-emerald-800">{t("step4.noIssuesDesc")}</p>
            </div>
          </div>
        )}

        {report.passed_checks?.length > 0 && (
          <div className="mt-6">
            <h4 className="text-sm font-bold text-slate-800">{t("step4.passedTitle")}</h4>
            <ul className="mt-2 grid gap-2 sm:grid-cols-2">
              {report.passed_checks.map((checkKey) => (
                <li
                  key={checkKey}
                  className="flex items-center gap-2 rounded-lg bg-emerald-50/70 px-3 py-2 text-xs font-medium text-emerald-900 ring-1 ring-emerald-200/70"
                >
                  <CheckCircle2 className="h-3.5 w-3.5 shrink-0 text-emerald-600" />
                  <span>{t(`passedChecks.${checkKey}`, { defaultValue: checkKey })}</span>
                </li>
              ))}
            </ul>
          </div>
        )}
      </section>

      <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs sm:p-6">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <ClipboardCheck className="h-5 w-5 text-teal-700" aria-hidden="true" />
            <h3 className="text-base font-bold text-slate-900">{t("step4.checklistTitle")}</h3>
          </div>
          <span className="rounded-full bg-slate-100 px-2.5 py-0.5 text-xs font-semibold text-slate-700">
            {Object.values(checklist).filter(Boolean).length} / 3
          </span>
        </div>
        <p className="mt-1 text-xs text-slate-600">{t("step4.checklistSubtitle")}</p>

        <div className="mt-4 space-y-3">
          {[
            { key: "npci", titleKey: "step4.checklist.npciTitle", descKey: "step4.checklist.npciDesc" },
            { key: "minor", titleKey: "step4.checklist.minorTitle", descKey: "step4.checklist.minorDesc" },
            { key: "clerk", titleKey: "step4.checklist.clerkTitle", descKey: "step4.checklist.clerkDesc" }
          ].map((item) => (
            <label
              key={item.key}
              className="flex cursor-pointer items-start gap-3 rounded-xl border border-slate-200 p-3.5 transition hover:bg-slate-50"
            >
              <input
                type="checkbox"
                checked={checklist[item.key]}
                onChange={(e) =>
                  setChecklist((prev) => ({ ...prev, [item.key]: e.target.checked }))
                }
                className="mt-1 h-4 w-4 rounded border-slate-300 text-teal-700 focus-visible:ring-2 focus-visible:ring-teal-600"
              />
              <div>
                <p className="text-sm font-semibold text-slate-900">{t(item.titleKey)}</p>
                <p className="mt-0.5 text-xs text-slate-600">{t(item.descKey)}</p>
              </div>
            </label>
          ))}
        </div>
      </section>

      <section className="rounded-2xl border border-slate-200 bg-slate-100/80 p-4 text-xs text-slate-700 sm:p-5">
        <p className="font-bold text-slate-900">{t("step4.disclaimerTitle")}</p>
        <p className="mt-1 leading-relaxed">{t("step4.disclaimerBody")}</p>
        <div className="mt-3 flex flex-wrap items-center gap-4 text-slate-600">
          <span>
            {t("step4.lastVerifiedLabel")}: <strong>{report.scheme_last_verified}</strong>
          </span>
          <a
            href={report.source_url}
            target="_blank"
            rel="noopener noreferrer"
            className="inline-flex items-center gap-1 font-semibold text-teal-700 hover:underline"
          >
            {t("step4.officialLinkLabel")}
            <ExternalLink className="h-3 w-3" />
          </a>
        </div>
      </section>

      <div className="flex flex-wrap items-center justify-between gap-3">
        <button
          type="button"
          onClick={onBackToReview}
          className="inline-flex items-center gap-2 rounded-xl border border-slate-300 bg-white px-4 py-2.5 text-sm font-semibold text-slate-700 transition hover:bg-slate-50 focus-visible:ring-2 focus-visible:ring-teal-600 focus-visible:outline-none"
        >
          <ArrowLeft className="h-4 w-4" aria-hidden="true" />
          {t("step4.backToReviewBtn")}
        </button>

        <button
          type="button"
          onClick={onWipeStartOver}
          className="inline-flex items-center gap-2 rounded-xl bg-rose-600 px-5 py-2.5 text-sm font-semibold text-white shadow-xs transition hover:bg-rose-700 focus-visible:ring-2 focus-visible:ring-rose-500 focus-visible:outline-none"
        >
          <Trash2 className="h-4 w-4" aria-hidden="true" />
          {t("step4.wipeStartOverBtn")}
        </button>
      </div>
    </div>
  );
}
