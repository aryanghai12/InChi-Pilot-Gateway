/** Matching compares evidence by type name, so both forms offer the same names. */
export const EVIDENCE_TYPE_OPTIONS = [
  { value: "Phytosanitary Certificate", label: "Phytosanitary Certificate" },
  { value: "Quality Certificate", label: "Quality Certificate" },
  { value: "Organic Certificate", label: "Organic Certificate" },
  { value: "Test Report", label: "Lab Test / Purity Report" },
  { value: "Export License", label: "Export License / IEC" },
  { value: "Business Registration", label: "Business Registration / Incorporation" },
  { value: "ISO Certificate", label: "ISO Quality Certification" },
  { value: "Tax Certificate", label: "Tax / GST Registration" },
  { value: "Other", label: "Other Supporting Document" },
] as const;
