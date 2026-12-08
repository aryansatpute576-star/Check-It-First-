import React from "react";
import { useTranslation } from "react-i18next";
import { AlertTriangle, ArrowLeft, CheckCircle2, FileText, Loader2 } from "lucide-react";

const DEFAULT_FIELDS_BY_DOC = {
  aadhaar: { full_name: "", dob: "", gender: "", aadhaar_last4: "" },
  income_certificate: {
    applicant_or_parent_name: "",
    annual_income_inr: "",
    issue_date: "",
    valid_until: "",
    issuing_authority: ""
  },
  domicile: { holder_name: "", state: "", issue_date: "", certificate_number: "" },
  marksheet_previous: { student_name: "", exam_year: "", percentage: "", result_status: "" },
  bank_passbook: { account_holder_name: "", ifsc_code: "", account_last4: "" },
  caste_certificate: { holder_name: "", caste_category: "", issue_date: "", certificate_number: "" },
  caste_validity: { holder_name: "", caste_category: "", issue_date: "", certificate_number: "" },
  non_creamy_layer: { holder_name: "", caste_category: "", issue_date: "", valid_until: "" },
  gap_certificate: { holder_name: "", gap_years: "", issue_date: "", certificate_number: "" }
};

const NUMERIC_FIELDS = new Set(["annual_income_inr", "exam_year", "percentage", "gap_years"]);

export default function StepOcrReview({
  scheme,
  documents,
  uploads,
  extractedMeta,
  onFieldChange,
  onBack,
  onRunVerify,
  verifying,
  verifyError
}) {
  const { t } = useTranslation();
  const docRules = scheme?.required_documents || [];

  return (
    <section className="space-y-5">
      <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs sm:p-6">
        <h2 className="text-lg font-bold text-slate-900">{t("step3.title")}</h2>
        <p className="mt-1 text-sm text-slate-600">{t("step3.subtitle")}</p>

        {verifyError && (
          <div className="mt-4 rounded-xl bg-rose-50 p-3 text-sm text-rose-800 ring-1 ring-rose-200">
            {t(`errors.${verifyError}`)}
          </div>
        )}

        <div className="mt-5 space-y-5">
          {docRules.map((rule) => {
            const docType = rule.doc_type;
            const uploadEntry = uploads[docType];
            const meta = extractedMeta[docType] || {};
            const currentDoc = documents[docType] || {};
            const template = DEFAULT_FIELDS_BY_DOC[docType] || {};
            const fieldKeys = Array.from(
              new Set([...Object.keys(template), ...Object.keys(currentDoc)])
            ).filter((k) => !k.startsWith("_"));

            const needsAttention =
              Boolean(meta.needs_manual_review) || (meta.quality_warnings?.length || 0) > 0;
            const hasValues = Object.values(currentDoc).some(
              (v) => v !== "" && v !== null && v !== undefined
            );

            return (
              <div
                key={docType}
                className={`rounded-2xl border p-4 sm:p-5 ${
                  needsAttention
                    ? "border-amber-300 bg-amber-50/40"
                    : hasValues
                      ? "border-slate-200 bg-white"
                      : "border-dashed border-slate-300 bg-slate-50/50"
                }`}
              >
                <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-200/80 pb-3">
                  <div className="flex items-center gap-2">
                    <FileText className="h-4 w-4 text-teal-700" />
                    <h3 className="text-sm font-bold text-slate-900">{t(`docs.${docType}`)}</h3>
                  </div>
                  {typeof meta.avg_confidence === "number" && (
                    <span
                      className={`rounded-full px-2.5 py-0.5 text-xs font-semibold ${
                        needsAttention
                          ? "bg-amber-100 text-amber-900"
                          : "bg-emerald-100 text-emerald-800"
                      }`}
                    >
                      {t("step2.confidenceLabel")}: {meta.avg_confidence}%
                    </span>
                  )}
                </div>

                {needsAttention && (
                  <div className="mt-3 flex items-start gap-2 rounded-xl bg-amber-100/80 p-3 text-xs text-amber-950">
                    <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-amber-700" />
                    <div className="space-y-1">
                      <p className="font-semibold">{t("step3.manualReviewAlert")}</p>
                      {meta.quality_warnings?.map((w) => (
                        <p key={w}>• {t(`warnings.${w}`)}</p>
                      ))}
                    </div>
                  </div>
                )}

                <div className="mt-4 grid gap-4 lg:grid-cols-2">
                  <div className="rounded-xl border border-slate-200 bg-slate-50 p-3">
                    <p className="mb-2 text-xs font-semibold text-slate-600">
                      {t("step3.previewTitle")}
                    </p>
                    {uploadEntry?.previewUrl ? (
                      uploadEntry.isPdf ? (
                        <iframe
                          title={docType}
                          src={uploadEntry.previewUrl}
                          className="h-64 w-full rounded-lg border border-slate-200 bg-white"
                        />
                      ) : (
                        <img
                          src={uploadEntry.previewUrl}
                          alt={t(`docs.${docType}`)}
                          className="max-h-64 w-full rounded-lg object-contain"
                        />
                      )
                    ) : (
                      <div className="flex h-40 items-center justify-center rounded-lg border border-dashed border-slate-300 bg-white p-4 text-center text-xs text-slate-500">
                        {hasValues ? t("step3.noPreviewDemo") : t("step3.noDocUploaded")}
                      </div>
                    )}
                  </div>

                  <div>
                    <p className="mb-2 text-xs font-semibold text-slate-600">
                      {t("step3.fieldsTitle")}
                    </p>
                    <div className="grid gap-3 sm:grid-cols-2">
                      {fieldKeys.map((fieldKey) => {
                        const val = currentDoc[fieldKey] ?? "";
                        const isNumeric = NUMERIC_FIELDS.has(fieldKey);
                        return (
                          <div key={fieldKey}>
                            <label
                              htmlFor={`${docType}-${fieldKey}`}
                              className="block text-xs font-medium text-slate-700"
                            >
                              {t(`fields.${fieldKey}`, { defaultValue: fieldKey })}
                            </label>
                            <input
                              id={`${docType}-${fieldKey}`}
                              type={isNumeric ? "number" : "text"}
                              step={fieldKey === "percentage" ? "0.01" : "1"}
                              value={val}
                              onChange={(e) => {
                                const raw = e.target.value;
                                const parsed =
                                  isNumeric && raw !== "" ? Number(raw) : raw;
                                onFieldChange(docType, fieldKey, parsed);
                              }}
                              className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-sm text-slate-900 focus:border-teal-600 focus:ring-2 focus:ring-teal-500/20 focus:outline-none"
                            />
                          </div>
                        );
                      })}
                    </div>
                  </div>
                </div>
              </div>
            );
          })}
        </div>

        <div className="mt-6 flex flex-wrap items-center justify-between gap-3">
          <button
            type="button"
            onClick={onBack}
            className="inline-flex items-center gap-2 rounded-xl border border-slate-300 bg-white px-4 py-2.5 text-sm font-semibold text-slate-700 transition hover:bg-slate-50"
          >
            <ArrowLeft className="h-4 w-4" />
            {t("step3.backBtn")}
          </button>

          <button
            type="button"
            disabled={verifying}
            onClick={onRunVerify}
            className="inline-flex items-center gap-2 rounded-xl bg-teal-700 px-5 py-2.5 text-sm font-semibold text-white shadow-xs transition hover:bg-teal-800 disabled:opacity-60"
          >
            {verifying ? (
              <>
                <Loader2 className="h-4 w-4 animate-spin" />
                {t("step3.verifying")}
              </>
            ) : (
              <>
                <CheckCircle2 className="h-4 w-4" />
                {t("step3.runCheckBtn")}
              </>
            )}
          </button>
        </div>
      </div>
    </section>
  );
}
