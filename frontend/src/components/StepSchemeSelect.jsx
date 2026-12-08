import React from "react";
import { useTranslation } from "react-i18next";
import { ArrowRight, ExternalLink, Sparkles, AlertTriangle, CheckCircle2 } from "lucide-react";

const CATEGORY_OPTIONS = ["OPEN", "EWS", "SEBC", "OBC", "SC", "ST", "VJNT", "NT", "SBC"];
const YEAR_OPTIONS = [2025, 2026, 2027];

export default function StepSchemeSelect({
  schemes,
  loadingSchemes,
  selectedSchemeId,
  onSelectScheme,
  applicantProfile,
  onChangeProfile,
  onNext,
  onLaunchDemo
}) {
  const { t } = useTranslation();
  const activeScheme = schemes.find((s) => s.scheme_id === selectedSchemeId) || schemes[0];

  return (
    <div className="space-y-6">
      <section className="rounded-2xl border border-teal-200 bg-gradient-to-br from-teal-50 via-white to-slate-50 p-5 shadow-xs">
        <div className="flex items-start gap-3">
          <div className="rounded-xl bg-teal-700 p-2 text-white">
            <Sparkles className="h-5 w-5" />
          </div>
          <div className="flex-1">
            <h2 className="text-base font-bold text-slate-900">{t("step1.demoHeader")}</h2>
            <p className="mt-0.5 text-sm text-slate-600">{t("step1.demoHint")}</p>
            <div className="mt-4 grid gap-3 sm:grid-cols-2">
              <button
                type="button"
                onClick={() => onLaunchDemo("highRiskObc")}
                className="flex items-center justify-center gap-2 rounded-xl border border-rose-300 bg-rose-50 px-4 py-3 text-left text-sm font-semibold text-rose-900 transition hover:bg-rose-100 focus-visible:ring-2 focus-visible:ring-teal-600 focus-visible:outline-none"
              >
                <AlertTriangle className="h-4 w-4 shrink-0 text-rose-600" />
                <span>{t("step1.demo1Btn")}</span>
              </button>
              <button
                type="button"
                onClick={() => onLaunchDemo("cleanEbc")}
                className="flex items-center justify-center gap-2 rounded-xl border border-emerald-300 bg-emerald-50 px-4 py-3 text-left text-sm font-semibold text-emerald-900 transition hover:bg-emerald-100 focus-visible:ring-2 focus-visible:ring-teal-600 focus-visible:outline-none"
              >
                <CheckCircle2 className="h-4 w-4 shrink-0 text-emerald-600" />
                <span>{t("step1.demo2Btn")}</span>
              </button>
            </div>
          </div>
        </div>
      </section>

      <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs sm:p-6">
        <h2 className="text-lg font-bold text-slate-900">{t("step1.title")}</h2>
        <p className="mt-1 text-sm text-slate-600">{t("step1.subtitle")}</p>

        {loadingSchemes && schemes.length === 0 ? (
          <p className="mt-4 text-sm text-slate-500">{t("step1.loadingSchemes")}</p>
        ) : (
          <div className="mt-5 grid gap-4 sm:grid-cols-2">
            <div className="sm:col-span-2">
              <label className="block text-sm font-semibold text-slate-700" htmlFor="scheme-select">
                {t("step1.schemeLabel")}
              </label>
              <select
                id="scheme-select"
                value={selectedSchemeId}
                onChange={(e) => onSelectScheme(e.target.value)}
                className="mt-1.5 w-full rounded-xl border border-slate-300 bg-white px-3.5 py-2.5 text-sm text-slate-900 focus:border-teal-600 focus:ring-2 focus:ring-teal-500/20 focus:outline-none"
              >
                {schemes.map((scheme) => (
                  <option key={scheme.scheme_id} value={scheme.scheme_id}>
                    {scheme.scheme_name}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-sm font-semibold text-slate-700" htmlFor="category-select">
                {t("step1.categoryLabel")}
              </label>
              <select
                id="category-select"
                value={applicantProfile.category}
                onChange={(e) =>
                  onChangeProfile({ ...applicantProfile, category: e.target.value })
                }
                className="mt-1.5 w-full rounded-xl border border-slate-300 bg-white px-3.5 py-2.5 text-sm text-slate-900 focus:border-teal-600 focus:ring-2 focus:ring-teal-500/20 focus:outline-none"
              >
                {CATEGORY_OPTIONS.map((cat) => (
                  <option key={cat} value={cat}>
                    {cat}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-sm font-semibold text-slate-700" htmlFor="course-select">
                {t("step1.courseTypeLabel")}
              </label>
              <select
                id="course-select"
                value={applicantProfile.course_type}
                onChange={(e) =>
                  onChangeProfile({ ...applicantProfile, course_type: e.target.value })
                }
                className="mt-1.5 w-full rounded-xl border border-slate-300 bg-white px-3.5 py-2.5 text-sm text-slate-900 focus:border-teal-600 focus:ring-2 focus:ring-teal-500/20 focus:outline-none"
              >
                <option value="professional">{t("step1.courseProfessional")}</option>
                <option value="non_professional">{t("step1.courseNonProfessional")}</option>
              </select>
            </div>

            <div>
              <label className="block text-sm font-semibold text-slate-700" htmlFor="year-select">
                {t("step1.academicYearLabel")}
              </label>
              <select
                id="year-select"
                value={applicantProfile.current_academic_year}
                onChange={(e) =>
                  onChangeProfile({
                    ...applicantProfile,
                    current_academic_year: Number(e.target.value)
                  })
                }
                className="mt-1.5 w-full rounded-xl border border-slate-300 bg-white px-3.5 py-2.5 text-sm text-slate-900 focus:border-teal-600 focus:ring-2 focus:ring-teal-500/20 focus:outline-none"
              >
                {YEAR_OPTIONS.map((yr) => (
                  <option key={yr} value={yr}>
                    {yr}
                  </option>
                ))}
              </select>
            </div>
          </div>
        )}

        {activeScheme && (
          <div className="mt-6 rounded-xl border border-slate-200 bg-slate-50 p-4 text-xs text-slate-700">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <span className="font-bold text-slate-900">{t("step1.eligibilitySummary")}</span>
              <span className="text-slate-600">
                {t("step1.lastVerified")}: {activeScheme.last_verified}
              </span>
            </div>
            <div className="mt-2.5 grid gap-2 sm:grid-cols-3">
              <div>
                <span className="text-slate-600">{t("step1.incomeCap")}: </span>
                <span className="font-semibold text-slate-900">
                  ₹{Number(activeScheme.eligibility?.max_annual_income_inr || 0).toLocaleString("en-IN")}
                </span>
              </div>
              <div>
                <span className="text-slate-600">{t("step1.allowedCategories")}: </span>
                <span className="font-semibold text-slate-900">
                  {(activeScheme.eligibility?.allowed_categories || []).join(", ")}
                </span>
              </div>
              <div>
                <span className="text-slate-600">{t("step1.domicileReq")}: </span>
                <span className="font-semibold text-slate-900">
                  {activeScheme.eligibility?.domicile_state}
                </span>
              </div>
            </div>
            <div className="mt-2.5">
              <a
                href={activeScheme.source_url}
                target="_blank"
                rel="noopener noreferrer"
                className="inline-flex items-center gap-1 font-semibold text-teal-700 hover:text-teal-800 hover:underline"
              >
                {t("step1.officialPortal")}
                <ExternalLink className="h-3 w-3" />
              </a>
            </div>
          </div>
        )}

        <div className="mt-6 flex justify-end">
          <button
            type="button"
            onClick={onNext}
            className="inline-flex items-center gap-2 rounded-xl bg-teal-700 px-5 py-2.5 text-sm font-semibold text-white shadow-xs transition hover:bg-teal-800"
          >
            {t("step1.nextBtn")}
            <ArrowRight className="h-4 w-4" />
          </button>
        </div>
      </section>
    </div>
  );
}
