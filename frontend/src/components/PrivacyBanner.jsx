import React from "react";
import { useTranslation } from "react-i18next";
import { Lock, Trash2 } from "lucide-react";

export default function PrivacyBanner({ onWipeSession, hasData }) {
  const { t } = useTranslation();

  return (
    <section
      aria-label={t("privacy.badge")}
      className="border-b border-teal-200 bg-teal-50/90"
    >
      <div className="mx-auto flex max-w-5xl flex-wrap items-center justify-between gap-2 px-4 py-2.5 text-xs sm:px-6">
        <div className="flex items-start gap-2 text-teal-900 sm:items-center">
          <Lock className="mt-0.5 h-4 w-4 shrink-0 text-teal-700 sm:mt-0" aria-hidden="true" />
          <div>
            <span className="font-semibold">{t("privacy.badge")}: </span>
            <span className="text-teal-800">{t("privacy.detail")}</span>
          </div>
        </div>

        {hasData && (
          <button
            type="button"
            onClick={onWipeSession}
            className="inline-flex items-center gap-1.5 rounded-md border border-rose-300 bg-white px-2.5 py-1 text-xs font-semibold text-rose-700 transition hover:bg-rose-50 focus-visible:ring-2 focus-visible:ring-rose-500 focus-visible:outline-none"
          >
            <Trash2 className="h-3.5 w-3.5" aria-hidden="true" />
            {t("privacy.wipeBtn")}
          </button>
        )}
      </div>
    </section>
  );
}
