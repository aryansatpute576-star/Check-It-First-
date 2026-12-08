import React, { useState } from "react";
import { useTranslation } from "react-i18next";
import {
  ArrowLeft,
  ArrowRight,
  CheckCircle2,
  Download,
  FileWarning,
  Loader2,
  Trash2,
  Upload
} from "lucide-react";
import { extractDocument } from "../api/client";
import {
  prepareImageForUpload,
  triggerBlobDownload,
  validateFileBeforeUpload
} from "../utils/fileGuard";

export default function StepDocUploader({
  scheme,
  applicantProfile,
  uploads,
  onFileExtracted,
  onRemoveDoc,
  onBack,
  onNext
}) {
  const { t } = useTranslation();
  const [busyDoc, setBusyDoc] = useState(null);
  const [busyPhase, setBusyPhase] = useState("");
  const [uploadErrors, setUploadErrors] = useState({});

  const docRules = scheme?.required_documents || [];

  const handleFileChange = async (docType, event) => {
    const file = event.target.files?.[0];
    event.target.value = "";
    if (!file) return;

    setUploadErrors((prev) => ({ ...prev, [docType]: null }));
    const check = validateFileBeforeUpload(file);
    if (!check.valid) {
      setUploadErrors((prev) => ({ ...prev, [docType]: check.code }));
      return;
    }

    try {
      setBusyDoc(docType);
      setBusyPhase("compressing");
      const { ocrFile, portalReadyFile } = await prepareImageForUpload(file);

      setBusyPhase("extracting");
      const result = await extractDocument(docType, ocrFile);
      onFileExtracted(docType, {
        originalFile: file,
        ocrFile,
        portalReadyFile,
        result
      });
    } catch (err) {
      setUploadErrors((prev) => ({ ...prev, [docType]: err.code || "NETWORK_ERROR" }));
    } finally {
      setBusyDoc(null);
      setBusyPhase("");
    }
  };

  return (
    <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs sm:p-6">
      <div className="flex flex-wrap items-start justify-between gap-2">
        <div>
          <h2 className="text-lg font-bold text-slate-900">{t("step2.title")}</h2>
          <p className="mt-1 text-sm text-slate-600">{t("step2.subtitle")}</p>
        </div>
      </div>

      <p className="mt-3 rounded-xl bg-slate-50 px-3.5 py-2.5 text-xs text-slate-600 ring-1 ring-slate-200">
        {t("step2.noFileNotice")}
      </p>

      <div className="mt-5 grid gap-4 sm:grid-cols-2">
        {docRules.map((rule) => {
          const docType = rule.doc_type;
          const entry = uploads[docType];
          const isBusy = busyDoc === docType;
          const errCode = uploadErrors[docType];

          let tagLabel = t("step2.optionalTag");
          let tagStyle = "bg-slate-100 text-slate-700";
          if (rule.required) {
            tagLabel = t("step2.requiredTag");
            tagStyle = "bg-teal-100 text-teal-800";
          } else if (
            rule.required_if?.course_type &&
            rule.required_if.course_type === applicantProfile.course_type
          ) {
            tagLabel = t("step2.conditionalTag");
            tagStyle = "bg-amber-100 text-amber-900";
          }

          return (
            <div
              key={docType}
              className={`flex flex-col justify-between rounded-xl border p-4 transition ${
                entry
                  ? "border-teal-300 bg-teal-50/30"
                  : "border-slate-200 bg-white hover:border-slate-300"
              }`}
            >
              <div>
                <div className="flex items-start justify-between gap-2">
                  <h3 className="text-sm font-bold text-slate-900">{t(`docs.${docType}`)}</h3>
                  <span className={`shrink-0 rounded-full px-2 py-0.5 text-[11px] font-semibold ${tagStyle}`}>
                    {tagLabel}
                  </span>
                </div>

                {entry && (
                  <div className="mt-2.5 space-y-1.5 text-xs">
                    <div className="flex items-center gap-1.5 font-semibold text-emerald-700">
                      <CheckCircle2 className="h-4 w-4" />
                      <span>{t("step2.extractedBadge")}</span>
                      {typeof entry.avg_confidence === "number" && (
                        <span className="text-slate-600">
                          • {t("step2.confidenceLabel")}: {entry.avg_confidence}%
                        </span>
                      )}
                    </div>

                    {entry.quality_warnings?.length > 0 && (
                      <div className="space-y-1 rounded-lg bg-amber-50 p-2 text-amber-900 ring-1 ring-amber-200">
                        {entry.quality_warnings.map((w) => (
                          <div key={w} className="flex items-start gap-1.5">
                            <FileWarning className="mt-0.5 h-3.5 w-3.5 shrink-0 text-amber-600" />
                            <span>{t(`warnings.${w}`)}</span>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                )}

                {errCode && (
                  <div
                    role="alert"
                    className="mt-2.5 rounded-lg bg-rose-50 p-2.5 text-xs text-rose-800 ring-1 ring-rose-200"
                  >
                    {t(`errors.${errCode}`)}
                  </div>
                )}
              </div>

              <div className="mt-4 flex flex-wrap items-center gap-2">
                <label className="inline-flex cursor-pointer items-center gap-1.5 rounded-lg bg-teal-700 px-3 py-1.5 text-xs font-semibold text-white transition hover:bg-teal-800 focus-within:ring-2 focus-within:ring-teal-500 focus-within:ring-offset-1">
                  {isBusy ? (
                    <>
                      <Loader2 className="h-3.5 w-3.5 animate-spin" />
                      <span>{t(`step2.${busyPhase}`)}</span>
                    </>
                  ) : (
                    <>
                      <Upload className="h-3.5 w-3.5" />
                      <span>{entry ? t("step2.replaceBtn") : t("step2.uploadBtn")}</span>
                    </>
                  )}
                  <input
                    type="file"
                    accept=".pdf,.jpg,.jpeg,.png,application/pdf,image/jpeg,image/png"
                    disabled={isBusy}
                    aria-label={`${entry ? t("step2.replaceBtn") : t("step2.uploadBtn")} - ${t(`docs.${docType}`)}`}
                    onChange={(e) => handleFileChange(docType, e)}
                    className="sr-only"
                  />
                </label>

                {entry?.portalReadyFile && (
                  <button
                    type="button"
                    onClick={() =>
                      triggerBlobDownload(entry.portalReadyFile, `${docType}_mahadbt_ready.jpg`)
                    }
                    className="inline-flex items-center gap-1.5 rounded-lg border border-teal-300 bg-white px-2.5 py-1.5 text-xs font-semibold text-teal-800 transition hover:bg-teal-50"
                  >
                    <Download className="h-3.5 w-3.5" />
                    <span>
                      {t("step2.downloadReadyBtn")} (
                      {Math.max(1, Math.round(entry.portalReadyFile.size / 1024))} KB)
                    </span>
                  </button>
                )}

                {entry && (
                  <button
                    type="button"
                    onClick={() => onRemoveDoc(docType)}
                    className="inline-flex items-center gap-1 rounded-lg px-2 py-1.5 text-xs font-medium text-slate-600 hover:bg-slate-100 hover:text-rose-700"
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                    <span>{t("step2.removeBtn")}</span>
                  </button>
                )}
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
          {t("step2.backBtn")}
        </button>
        <button
          type="button"
          onClick={onNext}
          className="inline-flex items-center gap-2 rounded-xl bg-teal-700 px-5 py-2.5 text-sm font-semibold text-white shadow-xs transition hover:bg-teal-800"
        >
          {t("step2.nextBtn")}
          <ArrowRight className="h-4 w-4" />
        </button>
      </div>
    </section>
  );
}
