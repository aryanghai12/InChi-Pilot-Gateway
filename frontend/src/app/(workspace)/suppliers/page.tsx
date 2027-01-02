"use client";

import React, { useMemo, useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import styles from "./suppliers.module.css";
import { apiFetch, fetchAllPages } from "@/lib/api/client";
import { useEscapeKey } from "@/lib/a11y/useEscapeKey";
import {
  Supplier,
  SupplierStatus,
  SupplierType,
  Product,
  ProductTypeCode,
  EvidenceMetadata,
  EvidenceItemRequest,
  EvidenceVerifyCondition,
  EvidenceVerifyRequest,
  BuyerRequirement,
  ConfirmedEvidenceFailure,
  ConfirmEvidenceFailureRequest,
  CurrentUser,
  TranslationStatus,
  ApiError,
} from "@/lib/api/types";
import { Button } from "@/components/forms/Button";
import { FormField } from "@/components/forms/FormField";
import { Input } from "@/components/forms/Input";
import { Select } from "@/components/forms/Select";
import { Textarea } from "@/components/forms/Textarea";
import { StatusBadge } from "@/components/feedback/StatusBadge";
import { EmptyState } from "@/components/feedback/EmptyState";
import { AlertBanner } from "@/components/feedback/AlertBanner";
import { PageNotice } from "@/components/feedback/PageNotice";
import { LoadingSpinner } from "@/components/feedback/LoadingSpinner";
import {
  ACTIVE_MVP_CATEGORY,
  ACTIVE_PRODUCT_CATEGORY_OPTIONS,
  APPROVED_UNIT_OPTIONS,
  MVP_PRODUCT_TYPES,
  formatCategoryLabel,
} from "@/lib/requirements/completeness";
import { EVIDENCE_TYPE_OPTIONS } from "@/lib/requirements/evidenceTypes";
import { useDictionaryAttributes } from "@/lib/requirements/dictionary";
import {
  SUPPLIER_TYPE_OPTIONS,
  forUpdate,
  supplierFromApi,
  supplierTypeLabel,
  withStoredOption,
} from "@/lib/api/display";
import {
  EMPTY_PRODUCT_TERMS,
  ProductTerms,
  ProductTermsFields,
  productTermsPayload,
} from "@/components/records/ProductTermsFields";

const EMPTY_EVIDENCE = {
  subject: "supplier", // "supplier" or a product ID
  document_type: EVIDENCE_TYPE_OPTIONS[0].value as string,
  document_name: "",
  evidence_reference: "",
  issue_date: "",
  expiry_date: "",
  test_date: "",
  lot_number: "",
};

const COUNTRY_OPTIONS = [
  { value: "IN", label: "India (IN)" },
  { value: "CN", label: "China (CN)" },
  { value: "SG", label: "Singapore (SG)" },
  { value: "VN", label: "Vietnam (VN)" },
  { value: "MY", label: "Malaysia (MY)" },
];

export default function SuppliersPage() {
  const queryClient = useQueryClient();

  // Filters & Search
  const [searchTerm, setSearchTerm] = useState("");
  const [statusFilter, setStatusFilter] = useState<"All" | SupplierStatus>("All");
  const [typeFilter, setTypeFilter] = useState<string>("All");

  // Selection & Detail Tabs
  const [selectedSupplierId, setSelectedSupplierId] = useState<string | null>(null);
  const [detailTab, setDetailTab] = useState<"overview" | "products" | "evidence">("overview");

  // Modals state
  const [isCreateOpen, setIsCreateOpen] = useState(false);
  const [isAddProductOpen, setIsAddProductOpen] = useState(false);
  const [isAddEvidenceOpen, setIsAddEvidenceOpen] = useState(false);
  const [selectedEvidenceForFailure, setSelectedEvidenceForFailure] = useState<EvidenceMetadata | null>(null);
  const [failureCriterionId, setFailureCriterionId] = useState("");
  const [failureRequirementId, setFailureRequirementId] = useState("");
  const [failureReason, setFailureReason] = useState("");
  const [failureError, setFailureError] = useState<string | null>(null);
  const [pendingFailureConfirm, setPendingFailureConfirm] = useState(false);

  const closeFailureModal = () => {
    setSelectedEvidenceForFailure(null);
    setFailureRequirementId("");
    setPendingFailureConfirm(false);
    setFailureError(null);
  };

  useEscapeKey(Boolean(selectedEvidenceForFailure), closeFailureModal);

  const [selectedEvidenceForVerify, setSelectedEvidenceForVerify] = useState<EvidenceMetadata | null>(null);
  const [verifyCondition, setVerifyCondition] = useState<EvidenceVerifyCondition | "">("");
  const [verifyReason, setVerifyReason] = useState("");
  const [verifyError, setVerifyError] = useState<string | null>(null);

  const closeVerifyModal = () => {
    setSelectedEvidenceForVerify(null);
    setVerifyCondition("");
    setVerifyReason("");
    setVerifyError(null);
  };

  useEscapeKey(Boolean(selectedEvidenceForVerify), closeVerifyModal);

  const { data: currentUser } = useQuery<CurrentUser | null>({
    queryKey: ["currentUser"],
    queryFn: async () => {
      try {
        return await apiFetch<CurrentUser>("/api/v1/auth/me/");
      } catch {
        return null;
      }
    },
    staleTime: 5 * 60 * 1000,
    retry: false,
  });

  const canConfirmFailure = currentUser?.role === "reviewer";
  const canEdit = currentUser?.role === "commercial_analyst";
  const dictionaryAttributes = useDictionaryAttributes();
  const [editingSupplier, setEditingSupplier] = useState<Supplier | null>(null);
  const [productTerms, setProductTerms] = useState<ProductTerms>(EMPTY_PRODUCT_TERMS);
  const canRecordEvidenceCondition =
    currentUser?.role === "commercial_analyst" || currentUser?.role === "platform_admin";

  // Notification Banner
  const [notification, setNotification] = useState<{
    type: "success" | "warning" | "error" | "info";
    title?: string;
    message: string;
  } | null>(null);

  // ==========================================================================
  // Backend Queries (Dynamic — Zero Mock Data)
  // ==========================================================================
  const {
    data: suppliers = [],
    isLoading: isLoadingSuppliers,
    isError: isSuppliersError,
  } = useQuery<Supplier[]>({
    queryKey: ["supplierRegistry"],
    queryFn: async () => (await fetchAllPages<Supplier>("/api/v1/suppliers/")).map(supplierFromApi),
    staleTime: 30 * 1000,
    retry: false,
  });

  const selectedSupplier = suppliers.find((s) => (s.id || s.supplier_id) === selectedSupplierId) || null;

  // Products Query for Selected Supplier (supports ?supplier= or ?supplier_id=)
  const {
    data: products = [],
    isLoading: isLoadingProducts,
  } = useQuery<Product[]>({
    queryKey: ["products", selectedSupplierId],
    queryFn: async () => {
      if (!selectedSupplierId) return [];
      try {
        return (
          await fetchAllPages<Product>(`/api/v1/products/?supplier_id=${encodeURIComponent(selectedSupplierId)}`)
        ).map((p) => ({
          ...p,
          product_id: p.id || p.product_id || "",
          supplier_id: p.supplier || p.supplier_id || "",
          minimum_order_quantity: p.moq_value ? Number(p.moq_value) : p.minimum_order_quantity,
          minimum_order_unit: p.moq_unit || p.minimum_order_unit || "",
          indicative_price_min: p.price_min ? Number(p.price_min) : p.indicative_price_min,
          indicative_price_max: p.price_max ? Number(p.price_max) : p.indicative_price_max,
        }));
      } catch (err) {
        if (err instanceof ApiError && err.status === 404) return [];
        throw err;
      }
    },
    enabled: Boolean(selectedSupplierId),
    staleTime: 30 * 1000,
    retry: false,
  });

  const productIds = useMemo(
    () => products.map((p) => p.id || p.product_id || "").filter(Boolean),
    [products]
  );

  // Evidence Query for Selected Supplier (supplier-linked + product-linked)
  const {
    data: evidence = [],
    isLoading: isLoadingEvidence,
  } = useQuery<EvidenceMetadata[]>({
    queryKey: ["evidence", selectedSupplierId, productIds],
    queryFn: async () => {
      if (!selectedSupplierId) return [];
      const fetchEvidenceList = async (url: string): Promise<EvidenceMetadata[]> => {
        try {
          return (await fetchAllPages<EvidenceMetadata>(url)).map((e) => ({
            ...e,
            evidence_id: e.id || e.evidence_id || "",
          }));
        } catch (err) {
          if (err instanceof ApiError && err.status === 404) return [];
          throw err;
        }
      };

      const [supplierEvidence, ...productEvidenceLists] = await Promise.all([
        fetchEvidenceList(`/api/v1/evidence/?subject_type=supplier&subject_id=${encodeURIComponent(selectedSupplierId)}`),
        ...productIds.map((pid) =>
          fetchEvidenceList(`/api/v1/evidence/?subject_type=product&subject_id=${encodeURIComponent(pid)}`)
        ),
      ]);

      const merged = new Map<string, EvidenceMetadata>();
      for (const item of [...supplierEvidence, ...productEvidenceLists.flat()]) {
        const key = item.id || item.evidence_id;
        if (key && !merged.has(key)) {
          merged.set(key, item);
        }
      }
      return Array.from(merged.values());
    },
    enabled: Boolean(selectedSupplierId) && !isLoadingProducts,
    staleTime: 30 * 1000,
    retry: false,
  });

  // ==========================================================================
  // Supplier Form State (M2)
  // ==========================================================================
  const [formData, setFormData] = useState({
    legal_name: "",
    country_of_registration: "IN",
    supplier_type: "manufacturer" as SupplierType,
    contact_name: "",
    email: "",
    phone: "",
    address_registration_reference: "",
    industry_description: "",
    capability_attributes: "",
  });

  const [formErrors, setFormErrors] = useState<Record<string, string[]>>({});

  const handleResetForm = () => {
    setFormData({
      legal_name: "",
      country_of_registration: "IN",
      supplier_type: "manufacturer",
      contact_name: "",
      email: "",
      phone: "",
      address_registration_reference: "",
      industry_description: "",
      capability_attributes: "",
    });
    setFormErrors({});
    setEditingSupplier(null);
  };

  const handleEditSupplier = (supplier: Supplier) => {
    setFormErrors({});
    setNotification(null);
    setEditingSupplier(supplier);
    setFormData({
      legal_name: supplier.legal_name || "",
      country_of_registration: supplier.country_of_registration || "IN",
      supplier_type: supplier.supplier_type || "manufacturer",
      contact_name: supplier.contact_details?.contact_name || "",
      email: supplier.contact_details?.email || "",
      phone: supplier.contact_details?.phone || "",
      address_registration_reference: supplier.address_registration_reference || "",
      industry_description: supplier.industry_description || "",
      capability_attributes: "",
    });
    setSelectedSupplierId(null);
    setIsCreateOpen(true);
  };

  // ==========================================================================
  // Product Form State (M3)
  // ==========================================================================
  const [productFormData, setProductFormData] = useState({
    product_name: "",
    product_category: ACTIVE_MVP_CATEGORY as string,
    product_type_code: "CUMIN_SEEDS" as ProductTypeCode,
    description: "",
    specifications: "",
    origin: "",
    minimum_order_quantity: "",
    minimum_order_unit: "METRIC_TONNE",
    indicative_price_min: "",
    indicative_price_max: "",
    product_name_zh: "",
    short_description_zh: "",
  });

  const [productFormErrors, setProductFormErrors] = useState<Record<string, string[]>>({});

  // ==========================================================================
  // Evidence Form State (EVD)
  // ==========================================================================
  const [evidenceFormData, setEvidenceFormData] = useState(EMPTY_EVIDENCE);

  // ==========================================================================
  // Mutations
  // ==========================================================================
  const createSupplierMutation = useMutation({
    mutationFn: (payload: Partial<Supplier>) =>
      editingSupplier
        ? apiFetch<Supplier>(`/api/v1/suppliers/${encodeURIComponent(editingSupplier.supplier_id)}/`, {
            method: "PATCH",
            body: JSON.stringify({ ...forUpdate(payload), version: editingSupplier.version }),
          })
        : apiFetch<Supplier>("/api/v1/suppliers/", {
            method: "POST",
            body: JSON.stringify(payload),
          }),
    onSuccess: (newSupplier) => {
      queryClient.invalidateQueries({ queryKey: ["supplierRegistry"] });
      queryClient.invalidateQueries({ queryKey: ["suppliers"] });
      setIsCreateOpen(false);
      handleResetForm();
      setNotification({
        type: "success",
        title: "Supplier Created",
        message: `Supplier "${newSupplier.legal_name}" successfully recorded in the registry.`,
      });
    },
    onError: (err) => {
      if (err instanceof ApiError) {
        if (err.fieldErrors) setFormErrors(err.fieldErrors);
        setNotification({
          type: "error",
          title: "Failed to Create Supplier",
          message: err.message || "Could not save supplier record to backend.",
        });
      } else {
        setNotification({
          type: "error",
          title: "Connection Error",
          message: "Backend service is currently unreachable.",
        });
      }
    },
  });

  const updateSupplierMutation = useMutation({
    mutationFn: ({
      supplierId,
      action,
      payload,
    }: {
      supplierId: string;
      action?: "complete" | "archive";
      payload?: Partial<Supplier>;
    }) => {
      if (action === "complete") {
        return apiFetch<Supplier>(`/api/v1/suppliers/${encodeURIComponent(supplierId)}/complete/`, {
          method: "POST",
        });
      }
      if (action === "archive") {
        return apiFetch<Supplier>(`/api/v1/suppliers/${encodeURIComponent(supplierId)}/archive/`, {
          method: "POST",
        });
      }
      return apiFetch<Supplier>(`/api/v1/suppliers/${encodeURIComponent(supplierId)}/`, {
        method: "PATCH",
        body: JSON.stringify(payload),
      });
    },
    onSuccess: (updated) => {
      queryClient.invalidateQueries({ queryKey: ["supplierRegistry"] });
      queryClient.invalidateQueries({ queryKey: ["suppliers"] });
      setNotification({
        type: "success",
        title: "Status Updated",
        message: `Supplier transitioned to ${updated.record_status} (v${updated.version}).`,
      });
    },
    onError: (err) => {
      setNotification({
        type: "error",
        title: "Update Failed",
        message: err instanceof ApiError ? err.message : "Could not update supplier record.",
      });
    },
  });

  const createProductMutation = useMutation({
    mutationFn: (payload: Partial<Product>) =>
      apiFetch<Product>("/api/v1/products/", {
        method: "POST",
        body: JSON.stringify(payload),
      }),
    onSuccess: (newProduct) => {
      queryClient.invalidateQueries({ queryKey: ["products", selectedSupplierId] });
      setIsAddProductOpen(false);
      setProductFormErrors({});
      setProductFormData({
        product_name: "",
        product_category: ACTIVE_MVP_CATEGORY,
        product_type_code: "CUMIN_SEEDS",
        description: "",
        specifications: "",
        origin: "",
        minimum_order_quantity: "",
        minimum_order_unit: "METRIC_TONNE",
        indicative_price_min: "",
        indicative_price_max: "",
        product_name_zh: "",
        short_description_zh: "",
      });
      setProductTerms(EMPTY_PRODUCT_TERMS);
      setNotification({
        type: "success",
        title: "Product Added",
        message: `Product "${newProduct.product_name}" added to catalogue.`,
      });
    },
    onError: (err) => {
      if (err instanceof ApiError) {
        if (err.fieldErrors) setProductFormErrors(err.fieldErrors);
        setNotification({
          type: "error",
          title: "Product Save Failed",
          message: err.message || "Could not save product to database.",
        });
      } else {
        setNotification({
          type: "error",
          title: "Connection Error",
          message: "Backend service is currently unreachable.",
        });
      }
    },
  });

  const createEvidenceMutation = useMutation({
    mutationFn: (payload: EvidenceItemRequest) =>
      apiFetch<EvidenceMetadata>("/api/v1/evidence/", {
        method: "POST",
        body: JSON.stringify(payload),
      }),
    onSuccess: (newEvd) => {
      queryClient.invalidateQueries({ queryKey: ["evidence", selectedSupplierId] });
      setIsAddEvidenceOpen(false);
      setEvidenceFormData(EMPTY_EVIDENCE);
      setNotification({
        type: "success",
        title: "Evidence Reference Recorded",
        message: `Attached metadata for ${newEvd.document_type}.`,
      });
    },
    onError: (err) => {
      setNotification({
        type: "error",
        title: "Evidence Save Failed",
        message:
          err instanceof ApiError
            ? Object.values(err.fieldErrors || {}).flat().join(" ") || err.message
            : "Could not record evidence reference.",
      });
    },
  });

  // ==========================================================================
  // Form Submission Handlers
  // ==========================================================================
  const handleSaveSupplier = (targetStatus: SupplierStatus) => {
    const errors: Record<string, string[]> = {};

    // Validate Complete gate per Lean Field Dictionary: legal_name, country_of_registration, supplier_type
    if (targetStatus === "Complete") {
      if (!formData.legal_name.trim()) {
        errors.legal_name = ["Legal name is required to mark a supplier record as Complete."];
      }
      if (!formData.country_of_registration) {
        errors.country_of_registration = ["Country of registration is required."];
      }
      if (!formData.supplier_type) {
        errors.supplier_type = ["Supplier type classification is required."];
      }
    }

    if (Object.keys(errors).length > 0) {
      setFormErrors(errors);
      return;
    }

    const statusMapping: Record<string, SupplierStatus> = {
      Draft: "draft",
      Complete: "complete",
      Archived: "archived",
    };

    createSupplierMutation.mutate({
      legal_name: formData.legal_name.trim(),
      country_of_registration: formData.country_of_registration,
      supplier_type: formData.supplier_type,
      address: formData.address_registration_reference.trim() || undefined,
      contact_name: formData.contact_name.trim() || undefined,
      contact_email: formData.email.trim() || undefined,
      contact_phone: formData.phone.trim() || undefined,
      industry_description: formData.industry_description.trim() || undefined,
      // An edit keeps the status; it changes only through Complete, Archive and Restore.
      ...(editingSupplier ? {} : { record_status: statusMapping[targetStatus] }),
    });
  };

  const handleUpdateStatus = (supplierId: string, newStatus: SupplierStatus) => {
    const target = suppliers.find((s) => (s.id || s.supplier_id) === supplierId);
    if (!target) return;

    // Transition Validation Gate
    if (newStatus === "Complete" || newStatus === "complete") {
      if (!target.legal_name || !target.country_of_registration || !target.supplier_type) {
        setNotification({
          type: "error",
          title: "Transition Rejected",
          message: "Cannot mark as Complete: Legal Name, Country, and Supplier Type must be defined.",
        });
        return;
      }
      updateSupplierMutation.mutate({
        supplierId,
        action: "complete",
      });
      return;
    }

    if (newStatus === "Archived" || newStatus === "archived") {
      updateSupplierMutation.mutate({
        supplierId,
        action: "archive",
      });
      return;
    }

    updateSupplierMutation.mutate({
      supplierId,
      payload: {
        record_status: (newStatus.toLowerCase()) as SupplierStatus,
        version: target.version,
      },
    });
  };

  const handleCreateProduct = (e: React.FormEvent) => {
    e.preventDefault();
    setProductFormErrors({});

    if (!productFormData.product_name.trim()) {
      setProductFormErrors({ product_name: ["Product name is required."] });
      return;
    }
    if (!selectedSupplierId) {
      setNotification({
        type: "error",
        title: "No Supplier Selected",
        message: "Please select a supplier from the registry first.",
      });
      return;
    }

    const termsResult = productTermsPayload(productTerms, dictionaryAttributes);
    if (termsResult.errors.length > 0) {
      setProductFormErrors({ declared_attributes: termsResult.errors });
      return;
    }

    const hasMandarin = Boolean(
      productFormData.product_name_zh.trim() || productFormData.short_description_zh.trim()
    );
    const translationStatus = hasMandarin ? "provided_unreviewed" : "not_provided";

    createProductMutation.mutate({
      supplier: selectedSupplierId,
      supplier_id: selectedSupplierId,
      product_name: productFormData.product_name.trim(),
      product_category: productFormData.product_category,
      product_type_code: productFormData.product_type_code,
      description: productFormData.description.trim() || undefined,
      specifications: productFormData.specifications.trim() || undefined,
      origin: productFormData.origin.trim() || undefined,
      moq_value: productFormData.minimum_order_quantity ? String(productFormData.minimum_order_quantity) : null,
      moq_unit: (productFormData.minimum_order_unit || "METRIC_TONNE").toUpperCase(),
      minimum_order_quantity: productFormData.minimum_order_quantity ? Number(productFormData.minimum_order_quantity) : undefined,
      minimum_order_unit: productFormData.minimum_order_unit || undefined,
      price_min: productFormData.indicative_price_min ? String(productFormData.indicative_price_min) : null,
      price_max: productFormData.indicative_price_max ? String(productFormData.indicative_price_max) : null,
      indicative_price_min: productFormData.indicative_price_min ? Number(productFormData.indicative_price_min) : undefined,
      indicative_price_max: productFormData.indicative_price_max ? Number(productFormData.indicative_price_max) : undefined,
      ...termsResult.payload,
      product_name_zh: productFormData.product_name_zh.trim() || undefined,
      short_description_zh: productFormData.short_description_zh.trim() || undefined,
      translation_status: translationStatus as TranslationStatus,
    });
  };

  const handleCreateEvidence = (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedSupplierId || !evidenceFormData.evidence_reference.trim()) return;

    createEvidenceMutation.mutate({
      subject_type: evidenceFormData.subject === "supplier" ? "supplier" : "product",
      subject_id: evidenceFormData.subject === "supplier" ? selectedSupplierId : evidenceFormData.subject,
      document_type: evidenceFormData.document_type,
      document_name: evidenceFormData.document_name.trim() || evidenceFormData.evidence_reference.trim(),
      evidence_reference: evidenceFormData.evidence_reference.trim(),
      issue_date: evidenceFormData.issue_date || null,
      expiry_date: evidenceFormData.expiry_date || null,
      test_date: evidenceFormData.test_date || null,
      lot_number: evidenceFormData.lot_number.trim(),
      presence_status: "Provided",
      review_status: "Pending Review",
    });
  };

  const selectedEvidenceId =
    selectedEvidenceForFailure?.id || selectedEvidenceForFailure?.evidence_id || "";

  const {
    data: confirmedFailures = [],
    isLoading: isLoadingFailures,
    isError: isFailuresError,
    error: failuresQueryError,
  } = useQuery<ConfirmedEvidenceFailure[]>({
    queryKey: ["confirmedFailures", selectedEvidenceId],
    enabled: Boolean(selectedEvidenceId),
    queryFn: () =>
      apiFetch<ConfirmedEvidenceFailure[]>(
        `/api/v1/evidence/${encodeURIComponent(selectedEvidenceId)}/confirmed-failures/`
      ),
    staleTime: 15 * 1000,
    retry: false,
  });

  const { data: requirementsForFailure = [] } = useQuery<BuyerRequirement[]>({
    queryKey: ["requirementsForFailure"],
    enabled: Boolean(selectedEvidenceForFailure) && canConfirmFailure,
    queryFn: async () => {
      try {
        return await fetchAllPages<BuyerRequirement>("/api/v1/requirements/");
      } catch {
        return [];
      }
    },
    staleTime: 30 * 1000,
    retry: false,
  });

  const confirmFailureMutation = useMutation({
    mutationFn: ({ evidenceId, payload }: { evidenceId: string; payload: ConfirmEvidenceFailureRequest }) =>
      apiFetch<ConfirmedEvidenceFailure>(
        `/api/v1/evidence/${encodeURIComponent(evidenceId)}/confirm-failure/`,
        {
          method: "POST",
          body: JSON.stringify(payload),
        }
      ),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["confirmedFailures", selectedEvidenceId] });
      setFailureCriterionId("");
      setFailureRequirementId("");
      setFailureReason("");
      setFailureError(null);
      setPendingFailureConfirm(false);
      setNotification({
        type: "success",
        title: "Confirmed Failure Recorded (NEW-28)",
        message: "Confirmed evidence failure recorded. It will take effect on the next match run.",
      });
    },
    onError: (err) => {
      const fieldMsg =
        err instanceof ApiError && err.fieldErrors
          ? [
              ...(err.fieldErrors.criterion_id || []),
              ...(err.fieldErrors.requirement_id || []),
              ...(err.fieldErrors.reason || []),
            ].join(" ")
          : "";
      setFailureError(
        fieldMsg || (err instanceof ApiError ? err.message : "Failed to record confirmed failure.")
      );
    },
  });

  const verifyEvidenceMutation = useMutation({
    mutationFn: ({ evidenceId, payload }: { evidenceId: string; payload: EvidenceVerifyRequest }) =>
      apiFetch<EvidenceMetadata>(`/api/v1/evidence/${encodeURIComponent(evidenceId)}/verify/`, {
        method: "POST",
        body: JSON.stringify(payload),
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["evidence", selectedSupplierId] });
      closeVerifyModal();
      setNotification({
        type: "success",
        title: "Evidence Condition Recorded",
        message: "Evidence condition updated and audited.",
      });
    },
    onError: (err) => {
      const fieldMsg =
        err instanceof ApiError && err.fieldErrors
          ? [
              ...(err.fieldErrors.condition || []),
              ...(err.fieldErrors.evidence_condition || []),
              ...(err.fieldErrors.reason || []),
            ].join(" ")
          : "";
      setVerifyError(
        fieldMsg || (err instanceof ApiError ? err.message : "Failed to record evidence condition.")
      );
    },
  });

  const handleVerifyEvidenceSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    const targetId = selectedEvidenceForVerify?.id || selectedEvidenceForVerify?.evidence_id || "";
    if (!targetId || !canRecordEvidenceCondition) return;
    if (!verifyCondition) {
      setVerifyError("Please select an evidence condition.");
      return;
    }
    const trimmedReason = verifyReason.trim();
    if (!trimmedReason) {
      setVerifyError("A reason is required when recording an evidence condition.");
      return;
    }
    setVerifyError(null);
    verifyEvidenceMutation.mutate({
      evidenceId: targetId,
      payload: { condition: verifyCondition, reason: trimmedReason },
    });
  };

  const handleConfirmFailureSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedEvidenceId || !canConfirmFailure) return;
    const trimmedCrit = failureCriterionId.trim();
    const trimmedReason = failureReason.trim();
    if (!/^[A-Za-z0-9_.:-]{1,100}$/.test(trimmedCrit)) {
      setFailureError("criterion_id must use letters, digits, _ . : - (no spaces, max 100 chars).");
      return;
    }
    if (!failureRequirementId) {
      setFailureError("Please select the buyer requirement this failure applies to.");
      return;
    }
    if (!trimmedReason || trimmedReason.length > 255) {
      setFailureError("Reason is required (max 255 characters).");
      return;
    }
    setFailureError(null);
    if (!pendingFailureConfirm) {
      setPendingFailureConfirm(true);
      return;
    }
    confirmFailureMutation.mutate({
      evidenceId: selectedEvidenceId,
      payload: {
        criterion_id: trimmedCrit,
        requirement_id: failureRequirementId,
        reason: trimmedReason,
      },
    });
  };

  // Filtered suppliers
  const filteredSuppliers = suppliers.filter((s) => {
    const matchesSearch =
      (s.legal_name || "").toLowerCase().includes(searchTerm.toLowerCase()) ||
      (s.supplier_id || s.id || "").toLowerCase().includes(searchTerm.toLowerCase()) ||
      (s.industry_description && s.industry_description.toLowerCase().includes(searchTerm.toLowerCase()));
    const matchesStatus =
      statusFilter === "All" ||
      s.record_status.toLowerCase() === statusFilter.toLowerCase();
    const matchesType =
      typeFilter === "All" ||
      supplierTypeLabel(s.supplier_type) === supplierTypeLabel(typeFilter);
    return matchesSearch && matchesStatus && matchesType;
  });

  return (
    <div className={styles.container}>
      {/* ====================================================================
          PAGE HEADER
          ==================================================================== */}
      <div className={styles.pageHeader}>
        <div>
          <h1 className={styles.pageTitle}>Supplier Registry & Catalogue</h1>
          <p className={styles.pageSubtitle}>
            Maintain supplier profiles, products, commercial specifications and evidence metadata.
            Statuses strictly adhere to <strong>Draft</strong>, <strong>Complete</strong>, and <strong>Archived</strong> lifecycle gates.
          </p>
        </div>
        <div className={styles.headerActions}>
          <Button variant="primary" onClick={() => setIsCreateOpen(true)}>
            + New Supplier Draft
          </Button>
        </div>
      </div>

      <PageNotice notice={notification} aboveDialog={Boolean(selectedSupplierId) || isCreateOpen} onDismiss={() => setNotification(null)} />

      {/* ====================================================================
          CONTROLS BAR: Search & Filters
          ==================================================================== */}
      <div className={styles.controlsBar}>
        <div className={styles.searchBox}>
          <svg className={styles.searchIcon} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
            <circle cx="11" cy="11" r="8" />
            <line x1="21" y1="21" x2="16.65" y2="16.65" />
          </svg>
          <input
            type="search"
            placeholder="Search by legal name, supplier ID or capability..."
            className={styles.searchInput}
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            aria-label="Search suppliers"
          />
        </div>

        <div className={styles.filterGroup}>
          {/* Status Tabs */}
          <div className={styles.statusTabs} role="tablist" aria-label="Filter by lifecycle status">
            {(["All", "Draft", "Complete", "Archived"] as const).map((status) => (
              <button
                key={status}
                type="button"
                role="tab"
                aria-selected={statusFilter === status}
                className={`${styles.statusTab} ${statusFilter === status ? styles.statusTabActive : ""}`}
                onClick={() => setStatusFilter(status)}
              >
                {status}
              </button>
            ))}
          </div>

          {/* Type Filter */}
          <Select
            value={typeFilter}
            onChange={(e) => setTypeFilter(e.target.value)}
            style={{ width: "auto", fontSize: "0.8125rem", padding: "0.35rem 0.75rem" }}
            aria-label="Filter by supplier type"
          >
            <option value="All">All Types</option>
            {SUPPLIER_TYPE_OPTIONS.map((option) => (
              <option key={option.value} value={option.value}>
                {option.label}
              </option>
            ))}
          </Select>
        </div>
      </div>

      {/* ====================================================================
          TABLE ROSTER / ROSTER LIST
          ==================================================================== */}
      <div className={styles.tableCard}>
        <div className={styles.tableHeaderRow}>
          <span className={styles.tableCounter}>
            Showing {filteredSuppliers.length} of {suppliers.length} suppliers
          </span>
        </div>

        {isLoadingSuppliers ? (
          <div style={{ padding: "3rem" }}>
            <LoadingSpinner label="Loading supplier registry from database..." />
          </div>
        ) : isSuppliersError ? (
          <div style={{ padding: "1.5rem" }}>
            <AlertBanner
              type="error"
              title="Suppliers Could Not Be Loaded"
              message="The registry did not answer. Reload the page to try again."
            />
          </div>
        ) : filteredSuppliers.length === 0 ? (
          <EmptyState
            title="No Suppliers Registered"
            guidance={
              searchTerm || statusFilter !== "All"
                ? "No records match the current filter criteria."
                : "No supplier records exist in the database yet. Create a draft to begin capturing company data and products."
            }
            action={
              <Button variant="primary" onClick={() => setIsCreateOpen(true)}>
                Create First Supplier
              </Button>
            }
          />
        ) : (
          <div style={{ overflowX: "auto" }}>
            <table style={{ width: "100%", borderCollapse: "collapse" }}>
              <thead>
                <tr style={{ borderBottom: "1px solid var(--color-border)", backgroundColor: "#FAF7F2", textAlign: "left" }}>
                  <th style={{ padding: "0.75rem 1.25rem", fontSize: "0.75rem", textTransform: "uppercase", color: "var(--color-text-muted)", letterSpacing: "0.05em" }}>
                    Supplier / Legal Name
                  </th>
                  <th style={{ padding: "0.75rem 1rem", fontSize: "0.75rem", textTransform: "uppercase", color: "var(--color-text-muted)", letterSpacing: "0.05em" }}>
                    Type
                  </th>
                  <th style={{ padding: "0.75rem 1rem", fontSize: "0.75rem", textTransform: "uppercase", color: "var(--color-text-muted)", letterSpacing: "0.05em" }}>
                    Country
                  </th>
                  <th style={{ padding: "0.75rem 1rem", fontSize: "0.75rem", textTransform: "uppercase", color: "var(--color-text-muted)", letterSpacing: "0.05em" }}>
                    Status
                  </th>
                  <th style={{ padding: "0.75rem 1rem", fontSize: "0.75rem", textTransform: "uppercase", color: "var(--color-text-muted)", letterSpacing: "0.05em" }}>
                    Ver.
                  </th>
                  <th style={{ padding: "0.75rem 1.25rem", fontSize: "0.75rem", textTransform: "uppercase", color: "var(--color-text-muted)", letterSpacing: "0.05em", textAlign: "right" }}>
                    Actions
                  </th>
                </tr>
              </thead>
              <tbody>
                {filteredSuppliers.map((supplier, idx) => (
                  <tr
                    key={supplier.id || supplier.supplier_id || `supplier-${idx}`}
                    style={{ borderBottom: "1px solid var(--color-border-subtle)", transition: "background 0.15s ease" }}
                  >
                    <td style={{ padding: "0.9rem 1.25rem" }}>
                      <div style={{ display: "flex", flexDirection: "column" }}>
                        <span style={{ fontWeight: 600, color: "var(--color-text-main)", fontSize: "0.9375rem" }}>
                          {supplier.legal_name || "(Draft Supplier)"}
                        </span>
                        <span style={{ fontSize: "0.75rem", color: "var(--color-text-muted)", fontFamily: "var(--font-family-mono)" }}>
                          {supplier.supplier_id}
                        </span>
                      </div>
                    </td>
                    <td style={{ padding: "0.9rem 1rem", fontSize: "0.875rem", color: "var(--color-text-main)" }}>
                      {supplierTypeLabel(supplier.supplier_type)}
                    </td>
                    <td style={{ padding: "0.9rem 1rem", fontSize: "0.875rem" }}>
                      <span style={{ display: "inline-flex", alignItems: "center", gap: "0.35rem", fontWeight: 500 }}>
                        {supplier.country_of_registration === "IN" ? "🇮🇳 India" : supplier.country_of_registration === "CN" ? "🇨🇳 China" : supplier.country_of_registration}
                      </span>
                    </td>
                    <td style={{ padding: "0.9rem 1rem" }}>
                      <StatusBadge status={supplier.record_status} />
                    </td>
                    <td style={{ padding: "0.9rem 1rem", fontSize: "0.75rem", color: "var(--color-text-muted)", fontFamily: "var(--font-family-mono)" }}>
                      v{supplier.version}
                    </td>
                    <td style={{ padding: "0.9rem 1.25rem", textAlign: "right" }}>
                      <div className={styles.actionBtnGroup} style={{ justifyContent: "flex-end" }}>
                        <button
                          type="button"
                          className={styles.actionLink}
                          onClick={() => {
                            setSelectedSupplierId(supplier.supplier_id);
                            setDetailTab("overview");
                          }}
                        >
                          Manage
                        </button>
                        {canEdit && supplier.record_status !== "Archived" && (
                          <button type="button" className={styles.actionLink} onClick={() => handleEditSupplier(supplier)}>
                            Edit
                          </button>
                        )}
                        {canEdit && supplier.record_status === "Draft" && (
                          <button
                            type="button"
                            className={styles.actionLink}
                            onClick={() => handleUpdateStatus(supplier.supplier_id, "Complete")}
                          >
                            Complete
                          </button>
                        )}
                        {canEdit && supplier.record_status === "Complete" && (
                          <button
                            type="button"
                            className={`${styles.actionLink} ${styles.actionLinkDanger}`}
                            onClick={() => handleUpdateStatus(supplier.supplier_id, "Archived")}
                          >
                            Archive
                          </button>
                        )}
                        {canEdit && supplier.record_status === "Archived" && (
                          <button
                            type="button"
                            className={styles.actionLink}
                            onClick={() => handleUpdateStatus(supplier.supplier_id, "Draft")}
                          >
                            Restore
                          </button>
                        )}
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* ====================================================================
          MODAL: CREATE NEW SUPPLIER (M2)
          ==================================================================== */}
      {isCreateOpen && (
        <div className={styles.modalBackdrop} role="dialog" aria-modal="true" aria-labelledby="create-modal-title">
          <div className={styles.modalCard}>
            <div className={styles.modalHeader}>
              <h2 id="create-modal-title" className={styles.modalTitle}>{editingSupplier ? "Edit Supplier Record" : "New Supplier Record"}</h2>
              <button
                type="button"
                className={styles.modalCloseBtn}
                onClick={() => {
                  setIsCreateOpen(false);
                  handleResetForm();
                }}
                aria-label="Close modal"
              >
                &times;
              </button>
            </div>

            <div className={styles.modalBody}>
              <p style={{ fontSize: "0.875rem", color: "var(--color-text-muted)" }}>
                Drafts allow partial saves. Transitioning to <strong>Complete</strong> requires Legal Name, Country, and Supplier Type.
              </p>

              <FormField
                label="Legal Registered Name"
                htmlFor="legal_name"
                hint="Registered commercial entity name"
                errors={formErrors.legal_name}
              >
                <Input
                  id="legal_name"
                  placeholder="e.g. Bharat Agro Exports Pvt Ltd"
                  value={formData.legal_name}
                  onChange={(e) => setFormData({ ...formData, legal_name: e.target.value })}
                  hasError={Boolean(formErrors.legal_name)}
                />
              </FormField>

              <div className={styles.formRow2}>
                <FormField
                  label="Country of Registration"
                  htmlFor="country_of_registration"
                  errors={formErrors.country_of_registration}
                >
                  <Select
                    id="country_of_registration"
                    value={formData.country_of_registration}
                    onChange={(e) => setFormData({ ...formData, country_of_registration: e.target.value })}
                  >
                    {withStoredOption(COUNTRY_OPTIONS, formData.country_of_registration).map((option) => (
                      <option key={option.value} value={option.value}>
                        {option.label}
                      </option>
                    ))}
                  </Select>
                </FormField>

                <FormField
                  label="Supplier Classification"
                  htmlFor="supplier_type"
                  errors={formErrors.supplier_type}
                >
                  <Select
                    id="supplier_type"
                    value={formData.supplier_type}
                    onChange={(e) => setFormData({ ...formData, supplier_type: e.target.value as SupplierType })}
                  >
                    {SUPPLIER_TYPE_OPTIONS.map((option) => (
                      <option key={option.value} value={option.value}>
                        {option.label}
                      </option>
                    ))}
                  </Select>
                </FormField>
              </div>

              <span className={styles.sectionTitle}>Contact & Location (Optional in Draft)</span>

              <div className={styles.formRow3}>
                <FormField label="Contact Person" htmlFor="contact_name">
                  <Input
                    id="contact_name"
                    placeholder="e.g. Rajesh Patel"
                    value={formData.contact_name}
                    onChange={(e) => setFormData({ ...formData, contact_name: e.target.value })}
                  />
                </FormField>

                <FormField label="Email" htmlFor="email">
                  <Input
                    id="email"
                    type="email"
                    placeholder="contact@company.com"
                    value={formData.email}
                    onChange={(e) => setFormData({ ...formData, email: e.target.value })}
                  />
                </FormField>

                <FormField label="Phone" htmlFor="phone">
                  <Input
                    id="phone"
                    placeholder="+91 98..."
                    value={formData.phone}
                    onChange={(e) => setFormData({ ...formData, phone: e.target.value })}
                  />
                </FormField>
              </div>

              <FormField label="Registered Address / License Reference" htmlFor="address">
                <Textarea
                  id="address"
                  rows={2}
                  placeholder="Plot/Street, City, State, Registration / Tax number..."
                  value={formData.address_registration_reference}
                  onChange={(e) => setFormData({ ...formData, address_registration_reference: e.target.value })}
                />
              </FormField>

              <FormField label="Industry & Capability Overview" htmlFor="industry">
                <Textarea
                  id="industry"
                  rows={2}
                  placeholder="Summary of manufacturing capacity, facilities, standards..."
                  value={formData.industry_description}
                  onChange={(e) => setFormData({ ...formData, industry_description: e.target.value })}
                />
              </FormField>
            </div>

            <div className={styles.modalFooter}>
              <Button
                variant="outline"
                onClick={() => {
                  setIsCreateOpen(false);
                  handleResetForm();
                }}
              >
                Cancel
              </Button>
              {editingSupplier ? (
                <Button
                  variant="primary"
                  isLoading={createSupplierMutation.isPending}
                  onClick={() => handleSaveSupplier(editingSupplier.record_status)}
                >
                  Save Changes
                </Button>
              ) : (
                <>
                  <Button
                    variant="secondary"
                    isLoading={createSupplierMutation.isPending}
                    onClick={() => handleSaveSupplier("Draft")}
                  >
                    Save as Draft
                  </Button>
                  <Button
                    variant="primary"
                    isLoading={createSupplierMutation.isPending}
                    onClick={() => handleSaveSupplier("Complete")}
                  >
                    Validate & Save as Complete
                  </Button>
                </>
              )}
            </div>
          </div>
        </div>
      )}

      {/* ====================================================================
          MODAL: SUPPLIER DETAILS & PRODUCTS CATALOGUE (M2 / M3 / EVD)
          ==================================================================== */}
      {selectedSupplier && (
        <div className={styles.modalBackdrop} role="dialog" aria-modal="true" aria-labelledby="detail-modal-title">
          <div className={`${styles.modalCard} ${styles.modalCardWide}`}>
            <div className={styles.modalHeader}>
              <div>
                <h2 id="detail-modal-title" className={styles.modalTitle}>{selectedSupplier.legal_name}</h2>
                <span style={{ fontSize: "0.75rem", color: "var(--color-text-muted)", fontFamily: "var(--font-family-mono)" }}>
                  ID: {selectedSupplier.supplier_id} · Version: v{selectedSupplier.version}
                </span>
              </div>
              <div style={{ display: "flex", alignItems: "center", gap: "0.75rem" }}>
                <StatusBadge status={selectedSupplier.record_status} />
                <button
                  type="button"
                  className={styles.modalCloseBtn}
                  onClick={() => setSelectedSupplierId(null)}
                  aria-label="Close details"
                >
                  &times;
                </button>
              </div>
            </div>

            {/* Navigation Tabs inside Supplier Detail */}
            <div style={{ padding: "0 1.75rem", backgroundColor: "#FAFAF8" }}>
              <div className={styles.detailTabs}>
                <button
                  type="button"
                  className={`${styles.detailTab} ${detailTab === "overview" ? styles.detailTabActive : ""}`}
                  onClick={() => setDetailTab("overview")}
                >
                  Overview & Details
                </button>
                <button
                  type="button"
                  className={`${styles.detailTab} ${detailTab === "products" ? styles.detailTabActive : ""}`}
                  onClick={() => setDetailTab("products")}
                >
                  Product Catalogue ({products.length})
                </button>
                <button
                  type="button"
                  className={`${styles.detailTab} ${detailTab === "evidence" ? styles.detailTabActive : ""}`}
                  onClick={() => setDetailTab("evidence")}
                >
                  Evidence & Documents ({evidence.length})
                </button>
              </div>
            </div>

            <div className={styles.modalBody}>
              {/* TAB 1: OVERVIEW */}
              {detailTab === "overview" && (
                <div style={{ display: "flex", flexDirection: "column", gap: "1.25rem" }}>
                  <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(200px, 1fr))", gap: "1rem", backgroundColor: "#FAF7F2", padding: "1rem", borderRadius: "var(--radius-md)" }}>
                    <div>
                      <span style={{ fontSize: "0.6875rem", textTransform: "uppercase", color: "var(--color-text-muted)", fontWeight: 700 }}>
                        Supplier Type
                      </span>
                      <div style={{ fontSize: "0.9375rem", fontWeight: 600 }}>{supplierTypeLabel(selectedSupplier.supplier_type)}</div>
                    </div>
                    <div>
                      <span style={{ fontSize: "0.6875rem", textTransform: "uppercase", color: "var(--color-text-muted)", fontWeight: 700 }}>
                        Country of Registration
                      </span>
                      <div style={{ fontSize: "0.9375rem", fontWeight: 600 }}>
                        {selectedSupplier.country_of_registration === "IN" ? "India (IN)" : selectedSupplier.country_of_registration}
                      </div>
                    </div>
                    <div>
                      <span style={{ fontSize: "0.6875rem", textTransform: "uppercase", color: "var(--color-text-muted)", fontWeight: 700 }}>
                        Lifecycle State
                      </span>
                      <div><StatusBadge status={selectedSupplier.record_status} /></div>
                    </div>
                  </div>

                  <div>
                    <h3 style={{ fontSize: "0.875rem", fontWeight: 700, color: "var(--color-primary)", textTransform: "uppercase", marginBottom: "0.5rem" }}>
                      Contact Information
                    </h3>
                    <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr", gap: "1rem", fontSize: "0.875rem" }}>
                      <div>
                        <span style={{ color: "var(--color-text-muted)", display: "block" }}>Contact Name</span>
                        <strong>{selectedSupplier.contact_details?.contact_name || "—"}</strong>
                      </div>
                      <div>
                        <span style={{ color: "var(--color-text-muted)", display: "block" }}>Email</span>
                        <strong>{selectedSupplier.contact_details?.email || "—"}</strong>
                      </div>
                      <div>
                        <span style={{ color: "var(--color-text-muted)", display: "block" }}>Phone</span>
                        <strong>{selectedSupplier.contact_details?.phone || "—"}</strong>
                      </div>
                    </div>
                  </div>

                  <div>
                    <h3 style={{ fontSize: "0.875rem", fontWeight: 700, color: "var(--color-primary)", textTransform: "uppercase", marginBottom: "0.5rem" }}>
                      Address & Registration Reference
                    </h3>
                    <p style={{ fontSize: "0.875rem", color: "var(--color-text-main)" }}>
                      {selectedSupplier.address_registration_reference || "No address details supplied."}
                    </p>
                  </div>

                  <div>
                    <h3 style={{ fontSize: "0.875rem", fontWeight: 700, color: "var(--color-primary)", textTransform: "uppercase", marginBottom: "0.5rem" }}>
                      Industry & Business Capabilities
                    </h3>
                    <p style={{ fontSize: "0.875rem", color: "var(--color-text-main)", marginBottom: "0.5rem" }}>
                      {selectedSupplier.industry_description || "No industry overview supplied."}
                    </p>
                    {selectedSupplier.capability_attributes && (
                      <p style={{ fontSize: "0.8125rem", color: "var(--color-text-muted)" }}>
                        <strong>Capabilities:</strong> {selectedSupplier.capability_attributes}
                      </p>
                    )}
                  </div>
                </div>
              )}

              {/* TAB 2: PRODUCT CATALOGUE (M3) */}
              {detailTab === "products" && (
                <div style={{ display: "flex", flexDirection: "column", gap: "1rem" }}>
                  <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                    <span style={{ fontSize: "0.875rem", color: "var(--color-text-muted)" }}>
                      Registered products for {selectedSupplier.legal_name}. Includes source and optional Mandarin-ready specifications.
                    </span>
                    <Button variant="primary" onClick={() => setIsAddProductOpen(true)}>
                      + Add Product
                    </Button>
                  </div>

                  {isLoadingProducts ? (
                    <LoadingSpinner label="Loading products..." />
                  ) : products.length === 0 ? (
                    <EmptyState
                      title="No Products Registered"
                      guidance="Add products with commercial attributes (MOQ, indicative pricing, lead time) to enable matching against buyer requirements."
                      action={
                        <Button variant="primary" onClick={() => setIsAddProductOpen(true)}>
                          Add First Product
                        </Button>
                      }
                    />
                  ) : (
                    <div style={{ display: "flex", flexDirection: "column", gap: "0.75rem" }}>
                      {products.map((product, idx) => (
                        <div key={product.id || product.product_id || `product-${idx}`} className={styles.productCard}>
                          <div className={styles.productHeader}>
                            <div>
                              <div className={styles.productName}>{product.product_name}</div>
                              {product.product_name_zh && (
                                <div className={styles.productMandarin}>{product.product_name_zh}</div>
                              )}
                              <span style={{ fontSize: "0.75rem", color: "var(--color-text-muted)" }}>
                                {formatCategoryLabel(product.product_category)} · ID: {product.product_id}
                              </span>
                            </div>
                            <div style={{ display: "flex", alignItems: "center", gap: "0.5rem" }}>
                              <StatusBadge status={product.translation_status} />
                            </div>
                          </div>

                          {product.legacy_fields && product.legacy_fields.length > 0 && (
                            <div style={{ fontSize: "0.78rem", color: "var(--color-warning-text)" }}>
                              Legacy values needing correction: <strong>{product.legacy_fields.join(", ")}</strong>
                            </div>
                          )}

                          {product.description && (
                            <p style={{ fontSize: "0.8125rem", color: "var(--color-text-muted)" }}>
                              {product.description}
                            </p>
                          )}

                          <div className={styles.productGrid}>
                            <div className={styles.productMetaItem}>
                              <span className={styles.productMetaLabel}>Origin</span>
                              <span className={styles.productMetaValue}>{product.origin || "Not provided"}</span>
                            </div>
                            <div className={styles.productMetaItem}>
                              <span className={styles.productMetaLabel}>MOQ</span>
                              <span className={styles.productMetaValue}>
                                {product.minimum_order_quantity ? `${product.minimum_order_quantity} ${product.minimum_order_unit}` : "—"}
                              </span>
                            </div>
                            <div className={styles.productMetaItem}>
                              <span className={styles.productMetaLabel}>Indicative Price</span>
                              <span className={styles.productMetaValue}>
                                {product.indicative_price_min != null && product.indicative_price_max != null
                                  ? `${product.currency} ${product.indicative_price_min}–${product.indicative_price_max} (${product.price_basis})`
                                  : "—"}
                              </span>
                            </div>
                            <div className={styles.productMetaItem}>
                              <span className={styles.productMetaLabel}>Capacity</span>
                              <span className={styles.productMetaValue}>
                                {product.capacity_quantity ? `${product.capacity_quantity} ${product.capacity_unit} ${product.capacity_period}` : "—"}
                              </span>
                            </div>
                            <div className={styles.productMetaItem}>
                              <span className={styles.productMetaLabel}>Lead Time</span>
                              <span className={styles.productMetaValue}>
                                {product.lead_time_value ? `${product.lead_time_value} ${product.lead_time_unit}` : "—"}
                              </span>
                            </div>
                          </div>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              )}

              {/* TAB 3: EVIDENCE METADATA (EVD) */}
              {detailTab === "evidence" && (
                <div style={{ display: "flex", flexDirection: "column", gap: "1rem" }}>
                  <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                    <span style={{ fontSize: "0.875rem", color: "var(--color-text-muted)" }}>
                      Regulatory licenses, test reports, and compliance document metadata references.
                    </span>
                    <Button variant="primary" onClick={() => setIsAddEvidenceOpen(true)}>
                      + Add Evidence Ref
                    </Button>
                  </div>

                  {isLoadingEvidence ? (
                    <LoadingSpinner label="Loading evidence..." />
                  ) : evidence.length === 0 ? (
                    <EmptyState
                      title="No Supporting Documents"
                      guidance="Attach metadata references for licenses, ISO certifications, or lab test reports. Document presence is recorded separately from human verification."
                      action={
                        <Button variant="primary" onClick={() => setIsAddEvidenceOpen(true)}>
                          Add Evidence Reference
                        </Button>
                      }
                    />
                  ) : (
                    <div style={{ display: "flex", flexDirection: "column", gap: "0.75rem" }}>
                      {evidence.map((evd, idx) => (
                        <div key={evd.id || evd.evidence_id || `evidence-${idx}`} className={styles.evidenceRow}>
                          <div className={styles.evidenceLeft}>
                            <span className={styles.evidenceDocType}>{evd.document_type}</span>
                            <span style={{ fontSize: "0.8125rem", color: "var(--color-text-main)" }}>
                              {evd.document_name}
                            </span>
                            <span className={styles.evidenceRef}>
                              Ref: {evd.evidence_reference} ·{" "}
                              {evd.subject_type === "product"
                                ? `Product: ${products.find((p) => p.product_id === evd.subject_id)?.product_name || evd.subject_id}`
                                : "Supplier"}
                              {evd.test_date ? ` · Tested: ${evd.test_date}` : ""}
                              {evd.lot_number ? ` · Lot: ${evd.lot_number}` : ""}
                            </span>
                          </div>
                          <div style={{ display: "flex", alignItems: "center", gap: "0.75rem" }}>
                            {evd.expiry_date && (
                              <span style={{ fontSize: "0.75rem", color: "var(--color-text-muted)" }}>
                                Expires: {evd.expiry_date}
                              </span>
                            )}
                            <StatusBadge status={evd.presence_status} />
                            <StatusBadge status={evd.review_status} />
                            {(evd.id || evd.evidence_id) && canRecordEvidenceCondition && (
                              <Button
                                variant="outline"
                                onClick={() => {
                                  setSelectedEvidenceForVerify(evd);
                                  setVerifyCondition("");
                                  setVerifyReason("");
                                  setVerifyError(null);
                                }}
                              >
                                Record Condition
                              </Button>
                            )}
                            {(evd.id || evd.evidence_id) && (
                              <Button
                                variant="secondary"
                                onClick={() => {
                                  setSelectedEvidenceForFailure(evd);
                                  setFailureCriterionId("");
                                  setFailureRequirementId("");
                                  setFailureReason("");
                                  setFailureError(null);
                                }}
                              >
                                {canConfirmFailure ? "Confirm Failure" : "Failures"}
                              </Button>
                            )}
                          </div>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              )}
            </div>

            <div className={styles.modalFooter}>
              <div style={{ marginRight: "auto", display: "flex", gap: "0.5rem" }}>
                {canEdit && selectedSupplier.record_status === "Draft" && (
                  <Button
                    variant="primary"
                    isLoading={updateSupplierMutation.isPending}
                    onClick={() => handleUpdateStatus(selectedSupplier.supplier_id, "Complete")}
                  >
                    Mark as Complete
                  </Button>
                )}
                {canEdit && selectedSupplier.record_status === "Complete" && (
                  <Button
                    variant="danger"
                    isLoading={updateSupplierMutation.isPending}
                    onClick={() => handleUpdateStatus(selectedSupplier.supplier_id, "Archived")}
                  >
                    Archive Supplier
                  </Button>
                )}
                {canEdit && selectedSupplier.record_status === "Archived" && (
                  <Button
                    variant="secondary"
                    isLoading={updateSupplierMutation.isPending}
                    onClick={() => handleUpdateStatus(selectedSupplier.supplier_id, "Draft")}
                  >
                    Restore to Draft
                  </Button>
                )}
              </div>
              <Button variant="outline" onClick={() => setSelectedSupplierId(null)}>
                Close
              </Button>
            </div>
          </div>
        </div>
      )}

      {/* ====================================================================
          SUB-MODAL: ADD PRODUCT (M3)
          ==================================================================== */}
      {isAddProductOpen && (
        <div className={styles.modalBackdrop} role="dialog" aria-modal="true" aria-labelledby="add-product-title">
          <div className={styles.modalCard}>
            <div className={styles.modalHeader}>
              <h2 id="add-product-title" className={styles.modalTitle}>Add Product to Catalogue</h2>
              <button
                type="button"
                className={styles.modalCloseBtn}
                onClick={() => setIsAddProductOpen(false)}
                aria-label="Close modal"
              >
                &times;
              </button>
            </div>

            <form onSubmit={handleCreateProduct}>
              <div className={styles.modalBody}>
                {productFormErrors.non_field_errors && (
                  <div style={{ marginBottom: "1rem" }}>
                    <AlertBanner
                      type="error"
                      title="Validation Error"
                      message={productFormErrors.non_field_errors.join(" ")}
                    />
                  </div>
                )}
                <FormField label="Product Name (English / Source)" htmlFor="p_name" required errors={productFormErrors.product_name}>
                  <Input
                    id="p_name"
                    required
                    placeholder="e.g. Mulberry Raw Silk Yarn (20/22D)"
                    value={productFormData.product_name}
                    onChange={(e) => setProductFormData({ ...productFormData, product_name: e.target.value })}
                  />
                </FormField>

                <div className={styles.formRow2}>
                  <FormField label="Product Category" htmlFor="p_cat" errors={productFormErrors.product_category}>
                    <Select
                      id="p_cat"
                      value={productFormData.product_category}
                      onChange={(e) => setProductFormData({ ...productFormData, product_category: e.target.value })}
                    >
                      {ACTIVE_PRODUCT_CATEGORY_OPTIONS.map((opt) => (
                        <option key={opt.value} value={opt.value}>
                          {opt.label}
                        </option>
                      ))}
                    </Select>
                  </FormField>

                  <FormField label="Product Type" htmlFor="p_type_code" required errors={productFormErrors.product_type_code}>
                    <Select
                      id="p_type_code"
                      value={productFormData.product_type_code}
                      onChange={(e) => setProductFormData({ ...productFormData, product_type_code: e.target.value as ProductTypeCode })}
                    >
                      {MVP_PRODUCT_TYPES.map((pt) => (
                        <option key={pt.code} value={pt.code}>
                          {pt.label}
                        </option>
                      ))}
                    </Select>
                  </FormField>
                </div>

                <FormField label="Country of Origin" htmlFor="p_origin" hint="Optional (e.g. IN or CN; leave blank if unknown)" errors={productFormErrors.origin}>
                  <Input
                    id="p_origin"
                    placeholder="e.g. IN or CN (leave blank if unknown)"
                    value={productFormData.origin}
                    onChange={(e) => setProductFormData({ ...productFormData, origin: e.target.value })}
                  />
                </FormField>

                <FormField label="Product Description" htmlFor="p_desc" errors={productFormErrors.description}>
                  <Textarea
                    id="p_desc"
                    rows={2}
                    placeholder="Grade, process, features, intended applications..."
                    value={productFormData.description}
                    onChange={(e) => setProductFormData({ ...productFormData, description: e.target.value })}
                  />
                </FormField>

                <FormField label="Technical Specifications" htmlFor="p_spec" errors={productFormErrors.specifications}>
                  <Input
                    id="p_spec"
                    placeholder="e.g. Grade 4A, Moisture <11%, Denier 20/22D"
                    value={productFormData.specifications}
                    onChange={(e) => setProductFormData({ ...productFormData, specifications: e.target.value })}
                  />
                </FormField>

                <span className={styles.sectionTitle}>Commercial Terms (M3)</span>

                <div className={styles.formRow2}>
                  <FormField label="Minimum Order Qty (MOQ)" htmlFor="p_moq" errors={productFormErrors.moq_value || productFormErrors.minimum_order_quantity}>
                    <Input
                      id="p_moq"
                      type="number"
                      min="0"
                      placeholder="e.g. 100"
                      value={productFormData.minimum_order_quantity}
                      onChange={(e) => setProductFormData({ ...productFormData, minimum_order_quantity: e.target.value })}
                    />
                  </FormField>

                  <FormField label="MOQ Unit" htmlFor="p_moq_unit" errors={productFormErrors.moq_unit || productFormErrors.minimum_order_unit}>
                    <Select
                      id="p_moq_unit"
                      value={productFormData.minimum_order_unit}
                      onChange={(e) => setProductFormData({ ...productFormData, minimum_order_unit: e.target.value })}
                    >
                      {APPROVED_UNIT_OPTIONS.map((u) => (
                        <option key={u.value} value={u.value}>
                          {u.label}
                        </option>
                      ))}
                    </Select>
                  </FormField>
                </div>

                <div className={styles.formRow2}>
                  <FormField label="Min Price" htmlFor="p_pmin" errors={productFormErrors.price_min || productFormErrors.indicative_price_min}>
                    <Input
                      id="p_pmin"
                      type="number"
                      step="0.01"
                      min="0"
                      placeholder="0.00"
                      value={productFormData.indicative_price_min}
                      onChange={(e) => setProductFormData({ ...productFormData, indicative_price_min: e.target.value })}
                    />
                  </FormField>
                  <FormField label="Max Price" htmlFor="p_pmax" errors={productFormErrors.price_max || productFormErrors.indicative_price_max}>
                    <Input
                      id="p_pmax"
                      type="number"
                      step="0.01"
                      min="0"
                      placeholder="0.00"
                      value={productFormData.indicative_price_max}
                      onChange={(e) => setProductFormData({ ...productFormData, indicative_price_max: e.target.value })}
                    />
                  </FormField>
                </div>

                <ProductTermsFields
                  idPrefix="p"
                  terms={productTerms}
                  onChange={setProductTerms}
                  errors={productFormErrors}
                  attributes={dictionaryAttributes}
                />

                <span className={styles.sectionTitle}>Mandarin-Ready Fields (Optional per M3-AC4)</span>

                <FormField label="Mandarin Product Name (中文名称)" htmlFor="p_zh_name">
                  <Input
                    id="p_zh_name"
                    placeholder="e.g. 桑蚕生丝纱线"
                    value={productFormData.product_name_zh}
                    onChange={(e) => setProductFormData({ ...productFormData, product_name_zh: e.target.value })}
                  />
                </FormField>

                <FormField label="Mandarin Short Description (中文简述)" htmlFor="p_zh_desc">
                  <Input
                    id="p_zh_desc"
                    placeholder="e.g. 高等级环保天然丝绸原料"
                    value={productFormData.short_description_zh}
                    onChange={(e) => setProductFormData({ ...productFormData, short_description_zh: e.target.value })}
                  />
                </FormField>
              </div>

              <div className={styles.modalFooter}>
                <Button variant="outline" type="button" onClick={() => setIsAddProductOpen(false)}>
                  Cancel
                </Button>
                <Button variant="primary" type="submit" isLoading={createProductMutation.isPending}>
                  Save Product to Catalogue
                </Button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* ====================================================================
          SUB-MODAL: ADD EVIDENCE REFERENCE (EVD)
          ==================================================================== */}
      {isAddEvidenceOpen && (
        <div className={styles.modalBackdrop} role="dialog" aria-modal="true" aria-labelledby="add-evd-title">
          <div className={styles.modalCard}>
            <div className={styles.modalHeader}>
              <h2 id="add-evd-title" className={styles.modalTitle}>Add Evidence Reference</h2>
              <button
                type="button"
                className={styles.modalCloseBtn}
                onClick={() => setIsAddEvidenceOpen(false)}
                aria-label="Close modal"
              >
                &times;
              </button>
            </div>

            <form onSubmit={handleCreateEvidence}>
              <div className={styles.modalBody}>
                <p style={{ fontSize: "0.875rem", color: "var(--color-text-muted)" }}>
                  Records a supporting document reference. Document presence is separate from reviewer verification.
                </p>

                <FormField label="Evidence For" htmlFor="evd_subject" required>
                  <Select
                    id="evd_subject"
                    value={evidenceFormData.subject}
                    onChange={(e) => setEvidenceFormData({ ...evidenceFormData, subject: e.target.value })}
                  >
                    <option value="supplier">The supplier</option>
                    {products.map((p) => (
                      <option key={p.product_id} value={p.product_id}>
                        Product: {p.product_name}
                      </option>
                    ))}
                  </Select>
                </FormField>

                <FormField label="Document Type" htmlFor="evd_type" required>
                  <Select
                    id="evd_type"
                    value={evidenceFormData.document_type}
                    onChange={(e) => setEvidenceFormData({ ...evidenceFormData, document_type: e.target.value })}
                  >
                    {EVIDENCE_TYPE_OPTIONS.map((option) => (
                      <option key={option.value} value={option.value}>
                        {option.label}
                      </option>
                    ))}
                  </Select>
                </FormField>

                <FormField label="Document Title / Name" htmlFor="evd_name">
                  <Input
                    id="evd_name"
                    placeholder="e.g. Certificate of Incorporation or IEC 2026"
                    value={evidenceFormData.document_name}
                    onChange={(e) => setEvidenceFormData({ ...evidenceFormData, document_name: e.target.value })}
                  />
                </FormField>

                <FormField label="Evidence Reference / File Key" htmlFor="evd_ref" required hint="File name, registry index or reference ID">
                  <Input
                    id="evd_ref"
                    required
                    placeholder="e.g. IEC-REG-2024-IN.pdf"
                    value={evidenceFormData.evidence_reference}
                    onChange={(e) => setEvidenceFormData({ ...evidenceFormData, evidence_reference: e.target.value })}
                  />
                </FormField>

                <div className={styles.formRow2}>
                  <FormField label="Issue Date" htmlFor="evd_issue">
                    <Input
                      id="evd_issue"
                      type="date"
                      value={evidenceFormData.issue_date}
                      onChange={(e) => setEvidenceFormData({ ...evidenceFormData, issue_date: e.target.value })}
                    />
                  </FormField>

                  <FormField label="Expiry Date (if applicable)" htmlFor="evd_exp" hint="Leave blank if non-expiring">
                    <Input
                      id="evd_exp"
                      type="date"
                      value={evidenceFormData.expiry_date}
                      onChange={(e) => setEvidenceFormData({ ...evidenceFormData, expiry_date: e.target.value })}
                    />
                  </FormField>
                </div>

                <div className={styles.formRow2}>
                  <FormField
                    label="Test Date"
                    htmlFor="evd_test_date"
                    hint="Laboratory reports only. A report counts for 90 days after this date"
                  >
                    <Input
                      id="evd_test_date"
                      type="date"
                      value={evidenceFormData.test_date}
                      onChange={(e) => setEvidenceFormData({ ...evidenceFormData, test_date: e.target.value })}
                    />
                  </FormField>

                  <FormField label="Tested Lot" htmlFor="evd_lot" hint="Leave blank if the document names no lot">
                    <Input
                      id="evd_lot"
                      maxLength={100}
                      value={evidenceFormData.lot_number}
                      onChange={(e) => setEvidenceFormData({ ...evidenceFormData, lot_number: e.target.value })}
                    />
                  </FormField>
                </div>
              </div>

              <div className={styles.modalFooter}>
                <Button variant="outline" type="button" onClick={() => setIsAddEvidenceOpen(false)}>
                  Cancel
                </Button>
                <Button variant="primary" type="submit" isLoading={createEvidenceMutation.isPending}>
                  Record Evidence Reference
                </Button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Modal: Record Evidence Condition (POST /api/v1/evidence/{id}/verify/) */}
      {selectedEvidenceForVerify && (
        <div className={styles.modalOverlay} onClick={closeVerifyModal}>
          <div
            className={styles.modalDialog}
            onClick={(e) => e.stopPropagation()}
            role="dialog"
            aria-modal="true"
            aria-label="Record Evidence Condition"
          >
            <div className={styles.modalHeader}>
              <div>
                <h2 className={styles.modalTitle}>Record Evidence Condition</h2>
                <p className={styles.modalSubtitle}>
                  {selectedEvidenceForVerify.document_type} — {selectedEvidenceForVerify.document_name}
                </p>
              </div>
              <button
                type="button"
                className={styles.closeButton}
                onClick={closeVerifyModal}
                aria-label="Close"
              >
                &times;
              </button>
            </div>

            <form
              onSubmit={handleVerifyEvidenceSubmit}
              className={styles.modalBody}
              style={{ display: "flex", flexDirection: "column", gap: "0.75rem" }}
            >
              <FormField label="Evidence Condition" htmlFor="evd_condition" required>
                <p style={{ margin: "0 0 0.35rem", fontSize: "0.75rem", color: "var(--color-text-muted)" }}>
                  Current condition: <strong>{selectedEvidenceForVerify.review_status || "Pending Review"}</strong>
                </p>
                <Select
                  id="evd_condition"
                  value={verifyCondition}
                  onChange={(e) => {
                    setVerifyCondition(e.target.value as EvidenceVerifyCondition | "");
                    if (verifyError) setVerifyError(null);
                  }}
                  required
                >
                  <option value="" disabled>
                    Select a condition
                  </option>
                  <option value="document_received_unverified">Document Received (Unverified)</option>
                  <option value="official_source_checked">Official Source Checked</option>
                  <option value="third_party_report_received_unverified">Third Party Report Received (Unverified)</option>
                  <option value="third_party_report_source_checked">Third Party Report Source Checked</option>
                  <option value="self_declared">Self Declared</option>
                  <option value="not_provided">Not Provided</option>
                  <option value="expired">Expired</option>
                  <option value="discrepancy">Discrepancy</option>
                  <option value="not_applicable">Not Applicable</option>
                </Select>
              </FormField>

              <FormField label="Reason" htmlFor="evd_verify_reason" required>
                <Textarea
                  id="evd_verify_reason"
                  rows={2}
                  placeholder="Basis for recording this evidence condition..."
                  value={verifyReason}
                  onChange={(e) => setVerifyReason(e.target.value)}
                  required
                />
              </FormField>

              {verifyError && (
                <AlertBanner type="error" title="Validation Error" message={verifyError} />
              )}

              <div style={{ display: "flex", justifyContent: "flex-end", gap: "0.5rem" }}>
                <Button type="button" variant="outline" onClick={closeVerifyModal}>
                  Cancel
                </Button>
                <Button type="submit" variant="primary" isLoading={verifyEvidenceMutation.isPending}>
                  Save Condition
                </Button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Modal: NEW-28 Confirmed Evidence Failure */}
      {selectedEvidenceForFailure && (
        <div className={styles.modalOverlay} onClick={closeFailureModal}>
          <div
            className={styles.modalDialog}
            onClick={(e) => e.stopPropagation()}
            role="dialog"
            aria-modal="true"
            aria-label="Confirmed Evidence Failures (NEW-28)"
          >
            <div className={styles.modalHeader}>
              <div>
                <h2 className={styles.modalTitle}>Confirmed Evidence Failures (NEW-28)</h2>
                <p className={styles.modalSubtitle}>
                  {selectedEvidenceForFailure.document_type} — {selectedEvidenceForFailure.document_name}
                </p>
              </div>
              <button
                type="button"
                className={styles.closeButton}
                onClick={closeFailureModal}
                aria-label="Close"
              >
                &times;
              </button>
            </div>

            <div className={styles.modalBody} style={{ display: "flex", flexDirection: "column", gap: "1rem" }}>
              {isLoadingFailures ? (
                <LoadingSpinner label="Loading confirmed failures..." />
              ) : isFailuresError ? (
                <AlertBanner
                  type="error"
                  title="Failed to Load Confirmed Failures"
                  message={
                    failuresQueryError instanceof ApiError
                      ? failuresQueryError.message
                      : "Could not load confirmed evidence failures."
                  }
                />
              ) : confirmedFailures.length === 0 ? (
                <p style={{ fontSize: "0.8125rem", color: "var(--color-text-muted)" }}>
                  No confirmed evidence failures recorded for this evidence item.
                </p>
              ) : (
                <div style={{ display: "flex", flexDirection: "column", gap: "0.5rem" }}>
                  {confirmedFailures.map((cf) => (
                    <div key={cf.id} className={styles.evidenceRow}>
                      <div className={styles.evidenceLeft}>
                        <span className={styles.evidenceDocType}>{cf.criterion_id}</span>
                        <span style={{ fontSize: "0.8125rem", color: "var(--color-text-main)" }}>
                          {cf.reason}
                        </span>
                        <span className={styles.evidenceRef}>
                          {cf.requirement
                            ? `Requirement: ${cf.requirement}`
                            : "Legacy confirmation (pre-NEW-39; no longer applies)"}
                          {cf.subject_type && cf.subject_id
                            ? ` · ${cf.subject_type}: ${cf.subject_id}`
                            : ""}
                          {cf.issue_date || cf.expiry_date
                            ? ` · Dates: ${cf.issue_date || "—"} to ${cf.expiry_date || "—"}`
                            : ""}
                          {cf.lot_number ? ` · Lot: ${cf.lot_number}` : ""}
                        </span>
                        {(cf.reviewer_email || cf.confirmed_at) && (
                          <span className={styles.evidenceRef}>
                            Confirmed by {cf.reviewer_email || "Reviewer"}{" "}
                            {cf.confirmed_at ? `(${new Date(cf.confirmed_at).toLocaleString()})` : ""}
                          </span>
                        )}
                      </div>
                    </div>
                  ))}
                </div>
              )}

              {canConfirmFailure && (
                <form onSubmit={handleConfirmFailureSubmit} style={{ display: "flex", flexDirection: "column", gap: "0.75rem", borderTop: "1px solid var(--color-border)", paddingTop: "0.75rem" }}>
                  <p style={{ margin: 0, fontSize: "0.75rem", color: "var(--color-text-muted)" }}>
                    A renewed document is added as a new record.
                  </p>
                  <FormField label="Buyer Requirement (NEW-39 Scope)" htmlFor="cf_requirement_id" required>
                    <Select
                      id="cf_requirement_id"
                      value={failureRequirementId}
                      onChange={(e) => {
                        setFailureRequirementId(e.target.value);
                        if (pendingFailureConfirm) setPendingFailureConfirm(false);
                      }}
                      required
                    >
                      <option value="" disabled>
                        Select a buyer requirement
                      </option>
                      {requirementsForFailure.map((req) => (
                        <option key={req.requirement_id} value={req.requirement_id}>
                          {req.requirement_title} ({req.requirement_id})
                        </option>
                      ))}
                    </Select>
                  </FormField>
                  <FormField label="Criterion ID" htmlFor="cf_criterion_id" required>
                    <Input
                      id="cf_criterion_id"
                      placeholder="e.g. BUY-022"
                      value={failureCriterionId}
                      onChange={(e) => {
                        setFailureCriterionId(e.target.value);
                        if (pendingFailureConfirm) setPendingFailureConfirm(false);
                      }}
                      required
                    />
                  </FormField>
                  <FormField label="Confirmed Failure Reason (max 255 chars)" htmlFor="cf_reason" required>
                    <Textarea
                      id="cf_reason"
                      rows={2}
                      maxLength={255}
                      placeholder="Objective failure established by Reviewer..."
                      value={failureReason}
                      onChange={(e) => {
                        setFailureReason(e.target.value);
                        if (pendingFailureConfirm) setPendingFailureConfirm(false);
                      }}
                      required
                    />
                  </FormField>
                  {failureError && (
                    <AlertBanner type="error" title="Validation Error" message={failureError} />
                  )}
                  {pendingFailureConfirm && (
                    <AlertBanner
                      type="warning"
                      title="Confirm Permanent Evidence Failure"
                      message={`Record confirmed failure for "${selectedEvidenceForFailure.document_type} — ${selectedEvidenceForFailure.document_name}" (${selectedEvidenceForFailure.subject_type || "subject"}: ${selectedEvidenceForFailure.subject_id || "—"}; dates: ${selectedEvidenceForFailure.issue_date || "—"} to ${selectedEvidenceForFailure.expiry_date || "—"}; lot: ${selectedEvidenceForFailure.lot_number || "none recorded"}) on requirement ${failureRequirementId} and criterion ${failureCriterionId.trim()} ("${failureReason.trim()}")? This record is append-only and cannot be withdrawn.`}
                    />
                  )}
                  <div style={{ display: "flex", justifyContent: "flex-end", gap: "0.5rem" }}>
                    {pendingFailureConfirm ? (
                      <>
                        <Button
                          type="button"
                          variant="outline"
                          onClick={() => setPendingFailureConfirm(false)}
                          disabled={confirmFailureMutation.isPending}
                        >
                          Back
                        </Button>
                        <Button type="submit" variant="primary" isLoading={confirmFailureMutation.isPending}>
                          Confirm &amp; Record Failure
                        </Button>
                      </>
                    ) : (
                      <>
                        <Button type="button" variant="outline" onClick={closeFailureModal}>
                          Close
                        </Button>
                        <Button type="submit" variant="primary" isLoading={confirmFailureMutation.isPending}>
                          Confirm Failure
                        </Button>
                      </>
                    )}
                  </div>
                </form>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
