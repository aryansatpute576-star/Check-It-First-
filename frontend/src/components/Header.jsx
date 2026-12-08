import React from "react";
import { useTranslation } from "react-i18next";
import { ShieldCheck, Activity, Globe } from "lucide-react";

const LANGUAGES = [
  { code: "en", label: "EN" },
  { code: "mr", label: "मराठी" },
  { code: "hi", label: "हिंदी" }
];

const STEPS = ["load", "extract", "review", "explain"];

export default function Header({ currentStep, onStepClick, serverStatus, maxReachedStep }) {
  const { t, i18n } = useTranslation();

  const statusConfig = {
    checking: { dot: "bg-amber-400 animate-pulse", text: t("status.checkingServer") },
    ready: { dot: "bg-emerald-400", text: t("status.ocrReady") },
    waking: { dot: "bg-amber-400 animate-pulse", text: t("status.wakingServer") },
    offline: { dot: "bg-rose-400", text: t("status.offlineFallback") }
  }[serverStatus] || { dot: "bg-amber-400", text: t("status.checkingServer") };

  return (
    <header className="bg-teal-800 text-white shadow-sm">
      <div className="mx-auto max-w-5xl px-4 py-4 sm:px-6">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-teal-600/80 ring-1 ring-white/20">
              <ShieldCheck className="h-6 w-6 text-teal-50" />
            </div>
            <div>
              <div className="flex flex-wrap items-center gap-2">
                <h1 className="text-lg font-bold tracking-tight sm:text-xl">
                  {t("brand.title")}
                </h1>
                <span className="rounded-full bg-teal-900/70 px-2.5 py-0.5 text-[11px] font-medium text-teal-100 ring-1 ring-teal-500/40">
                  {t("brand.campusTag")}
                </span>
              </div>
              <p className="text-xs text-teal-100/90">{t("brand.subtitle")}</p>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2.5">
            <div
              role="status"
              aria-live="polite"
              className="flex items-center gap-1.5 rounded-full bg-teal-900/70 px-3 py-1 text-xs text-teal-50 ring-1 ring-white/15"
            >
              <Activity className="h-3.5 w-3.5 text-teal-200" />
              <span className={`h-2 w-2 rounded-full ${statusConfig.dot}`} />
              <span>{statusConfig.text}</span>
            </div>

            <div
              className="flex items-center rounded-lg bg-teal-900/70 p-0.5 ring-1 ring-white/15"
              role="group"
              aria-label="Language switcher"
            >
              <Globe className="mx-1.5 h-3.5 w-3.5 text-teal-200" />
              {LANGUAGES.map((lang) => {
                const active = i18n.language === lang.code;
                return (
                  <button
                    key={lang.code}
                    type="button"
                    aria-pressed={active}
                    onClick={() => i18n.changeLanguage(lang.code)}
                    className={`rounded-md px-2.5 py-1 text-xs font-semibold transition ${
                      active
                        ? "bg-white text-teal-900 shadow-xs"
                        : "text-teal-100 hover:bg-teal-700/60"
                    }`}
                  >
                    {lang.label}
                  </button>
                );
              })}
            </div>
          </div>
        </div>

        <nav aria-label="Progress" className="mt-4">
          <ol className="grid grid-cols-2 gap-2 sm:grid-cols-4">
            {STEPS.map((key, idx) => {
              const stepNum = idx + 1;
              const isCurrent = currentStep === stepNum;
              const isReachable = stepNum <= maxReachedStep;
              return (
                <li key={key}>
                  <button
                    type="button"
                    disabled={!isReachable}
                    aria-current={isCurrent ? "step" : undefined}
                    onClick={() => isReachable && onStepClick(stepNum)}
                    className={`w-full rounded-lg px-3 py-2 text-left text-xs font-medium transition focus-visible:ring-2 focus-visible:ring-white focus-visible:outline-none ${
                      isCurrent
                        ? "bg-white text-teal-900 shadow-xs"
                        : isReachable
                          ? "bg-teal-700/70 text-white hover:bg-teal-700"
                          : "cursor-not-allowed bg-teal-950/40 text-teal-100/80"
                    }`}
                  >
                    {t(`steps.${key}`)}
                  </button>
                </li>
              );
            })}
          </ol>
        </nav>
      </div>
    </header>
  );
}
