import React, { useEffect, useRef, useState } from "react";
import { useTranslation } from "react-i18next";
import Header from "./components/Header";
import PrivacyBanner from "./components/PrivacyBanner";
import StepSchemeSelect from "./components/StepSchemeSelect";
import StepDocUploader from "./components/StepDocUploader";
import StepOcrReview from "./components/StepOcrReview";
import StepRiskDashboard from "./components/StepRiskDashboard";
import { fetchSchemes, pingHealth, verifyApplication } from "./api/client";
import { DEMO_PROFILES } from "./data/demoProfiles";
import { FALLBACK_SCHEMES } from "./data/fallbackSchemes";

const INITIAL_PROFILE = {
  category: "OBC",
  course_type: "professional",
  current_academic_year: 2026
};

export default function App() {
  const { t, i18n } = useTranslation();
  const [serverStatus, setServerStatus] = useState("checking");
  const [schemes, setSchemes] = useState(FALLBACK_SCHEMES);
  const [loadingSchemes, setLoadingSchemes] = useState(true);

  const [currentStep, setCurrentStep] = useState(1);
  const [maxReachedStep, setMaxReachedStep] = useState(1);

  const [selectedSchemeId, setSelectedSchemeId] = useState("mahadbt_obc_post_matric");
  const [applicantProfile, setApplicantProfile] = useState(INITIAL_PROFILE);

  // Ephemeral in-memory state ONLY — never persisted to localStorage, sessionStorage, or IndexedDB
  const [uploads, setUploads] = useState({});
  const [documents, setDocuments] = useState({});
  const [extractedMeta, setExtractedMeta] = useState({});
  const [report, setReport] = useState(null);
  const [verifying, setVerifying] = useState(false);
  const [verifyError, setVerifyError] = useState(null);

  const activeBlobUrlsRef = useRef(new Set());

  const revokeAllBlobs = () => {
    activeBlobUrlsRef.current.forEach((url) => {
      try {
        URL.revokeObjectURL(url);
      } catch {
        // Ignore already-revoked URLs
      }
    });
    activeBlobUrlsRef.current.clear();
  };

  useEffect(() => {
    document.documentElement.lang = i18n.language || "en";
  }, [i18n.language]);

  useEffect(() => {
    let active = true;
    const coldStartTimer = setTimeout(() => {
      if (active) {
        setServerStatus((prev) => (prev === "checking" ? "waking" : prev));
      }
    }, 1500);

    pingHealth()
      .then(() => {
        if (active) setServerStatus("ready");
      })
      .catch(() => {
        if (active) setServerStatus("offline");
      })
      .finally(() => clearTimeout(coldStartTimer));

    fetchSchemes()
      .then((res) => {
        if (!active) return;
        const list = res?.schemes || [];
        setSchemes(list);
        if (list.length > 0 && !list.some((s) => s.scheme_id === selectedSchemeId)) {
          setSelectedSchemeId(list[0].scheme_id);
        }
      })
      .catch(() => {
        // Handled cleanly via status pill
      })
      .finally(() => {
        if (active) setLoadingSchemes(false);
      });

    return () => {
      active = false;
      clearTimeout(coldStartTimer);
      revokeAllBlobs();
    };
  }, []);

  const activeScheme = schemes.find((s) => s.scheme_id === selectedSchemeId) || schemes[0] || null;

  const handleFileExtracted = (docType, payload) => {
    setUploads((prev) => {
      if (prev[docType]?.previewUrl) {
        URL.revokeObjectURL(prev[docType].previewUrl);
        activeBlobUrlsRef.current.delete(prev[docType].previewUrl);
      }
      const previewUrl = URL.createObjectURL(payload.originalFile);
      activeBlobUrlsRef.current.add(previewUrl);
      const isPdf =
        payload.originalFile.type === "application/pdf" ||
        payload.originalFile.name.toLowerCase().endsWith(".pdf");

      return {
        ...prev,
        [docType]: {
          previewUrl,
          isPdf,
          portalReadyFile: payload.portalReadyFile,
          avg_confidence: payload.result.avg_confidence,
          quality_warnings: payload.result.quality_warnings || []
        }
      };
    });

    setDocuments((prev) => ({
      ...prev,
      [docType]: payload.result.fields || {}
    }));

    setExtractedMeta((prev) => ({
      ...prev,
      [docType]: {
        avg_confidence: payload.result.avg_confidence,
        quality_warnings: payload.result.quality_warnings || [],
        needs_manual_review: Boolean(payload.result.needs_manual_review)
      }
    }));
  };

  const handleRemoveDoc = (docType) => {
    setUploads((prev) => {
      if (prev[docType]?.previewUrl) {
        URL.revokeObjectURL(prev[docType].previewUrl);
        activeBlobUrlsRef.current.delete(prev[docType].previewUrl);
      }
      const next = { ...prev };
      delete next[docType];
      return next;
    });
    setDocuments((prev) => {
      const next = { ...prev };
      delete next[docType];
      return next;
    });
    setExtractedMeta((prev) => {
      const next = { ...prev };
      delete next[docType];
      return next;
    });
  };

  const handleFieldChange = (docType, fieldKey, value) => {
    setDocuments((prev) => ({
      ...prev,
      [docType]: {
        ...(prev[docType] || {}),
        [fieldKey]: value
      }
    }));
  };

  const handleRunVerify = async (overridePayload = null) => {
    setVerifying(true);
    setVerifyError(null);
    try {
      const payload = overridePayload || {
        scheme_id: selectedSchemeId,
        applicant_profile: applicantProfile,
        documents
      };
      const result = await verifyApplication(payload);
      setReport(result);
      setCurrentStep(4);
      setMaxReachedStep(4);
    } catch (err) {
      setVerifyError(err.code || "NETWORK_ERROR");
    } finally {
      setVerifying(false);
    }
  };

  const handleLaunchDemo = async (demoKey) => {
    const demo = DEMO_PROFILES[demoKey];
    if (!demo) return;
    revokeAllBlobs();
    setUploads({});
    setSelectedSchemeId(demo.schemeId);
    setApplicantProfile({ ...demo.applicantProfile });
    setDocuments(structuredClone(demo.documents));
    setExtractedMeta(structuredClone(demo.extractedMeta));
    setVerifyError(null);
    setCurrentStep(3);
    setMaxReachedStep(3);
  };

  const handleWipeSession = () => {
    revokeAllBlobs();
    setUploads({});
    setDocuments({});
    setExtractedMeta({});
    setReport(null);
    setVerifyError(null);
    setApplicantProfile(INITIAL_PROFILE);
    setCurrentStep(1);
    setMaxReachedStep(1);
  };

  const hasSessionData =
    Object.keys(uploads).length > 0 ||
    Object.keys(documents).length > 0 ||
    report !== null;

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900">
      <a
        href="#main-content"
        className="sr-only focus:not-sr-only focus:fixed focus:top-2 focus:left-2 focus:z-50 focus:rounded-lg focus:bg-teal-900 focus:px-4 focus:py-2 focus:text-sm focus:font-semibold focus:text-white focus:shadow-md"
      >
        {t("nav.skipToContent")}
      </a>
      <Header
        currentStep={currentStep}
        maxReachedStep={maxReachedStep}
        onStepClick={(step) => setCurrentStep(step)}
        serverStatus={serverStatus}
      />
      <PrivacyBanner onWipeSession={handleWipeSession} hasData={hasSessionData} />

      <main id="main-content" className="mx-auto max-w-5xl px-4 py-6 sm:px-6 sm:py-8">
        {currentStep === 1 && (
          <StepSchemeSelect
            schemes={schemes}
            loadingSchemes={loadingSchemes}
            selectedSchemeId={selectedSchemeId}
            onSelectScheme={setSelectedSchemeId}
            applicantProfile={applicantProfile}
            onChangeProfile={setApplicantProfile}
            onNext={() => {
              setCurrentStep(2);
              setMaxReachedStep((prev) => Math.max(prev, 2));
            }}
            onLaunchDemo={handleLaunchDemo}
          />
        )}

        {currentStep === 2 && (
          <StepDocUploader
            scheme={activeScheme}
            applicantProfile={applicantProfile}
            uploads={uploads}
            onFileExtracted={handleFileExtracted}
            onRemoveDoc={handleRemoveDoc}
            onBack={() => setCurrentStep(1)}
            onNext={() => {
              setCurrentStep(3);
              setMaxReachedStep((prev) => Math.max(prev, 3));
            }}
          />
        )}

        {currentStep === 3 && (
          <StepOcrReview
            scheme={activeScheme}
            documents={documents}
            uploads={uploads}
            extractedMeta={extractedMeta}
            onFieldChange={handleFieldChange}
            onBack={() => setCurrentStep(2)}
            onRunVerify={() => handleRunVerify()}
            verifying={verifying}
            verifyError={verifyError}
          />
        )}

        {currentStep === 4 && (
          <StepRiskDashboard
            report={report}
            onBackToReview={() => setCurrentStep(3)}
            onWipeStartOver={handleWipeSession}
          />
        )}
      </main>
    </div>
  );
}
