/**
 * Standard API error structure returned by Django backend custom exception handler.
 * ARCHITECTURE.md §5: {"code", "message", "field_errors": {field: [msg]}, "correlation_id"}
 */
export interface ApiErrorPayload {
  code: string;
  message: string;
  field_errors?: Record<string, string[]>;
  correlation_id?: string;
}

export class ApiError extends Error {
  status: number;
  code: string;
  fieldErrors?: Record<string, string[]>;
  correlationId?: string;

  constructor(status: number, payload: Partial<ApiErrorPayload>) {
    super(payload.message || `Request failed with status ${status}`);
    this.name = "ApiError";
    this.status = status;
    this.code = payload.code || "unknown_error";
    this.fieldErrors = payload.field_errors;
    this.correlationId = payload.correlation_id;
  }
}

/**
 * User roles as defined in MVP_FEATURES §5 and ARCHITECTURE.md §5
 */
export type UserRole = "platform_admin" | "commercial_analyst" | "reviewer";

export interface CurrentUser {
  id: string;
  email: string;
  first_name?: string;
  last_name?: string;
  role: UserRole;
  role_display?: string;
  is_active: boolean;
  is_verified?: boolean;
  is_staff?: boolean;
  date_joined?: string;
  last_login?: string;
  version?: number;
}

export interface CsrfResponse {
  detail?: string;
}

/**
 * ============================================================================
 * Generic DRF Paginated Response structure returned by PageNumberPagination
 * ============================================================================
 */
export interface PaginatedResponse<T> {
  count: number;
  next: string | null;
  previous: string | null;
  results: T[];
}

/**
 * Safely unwraps paginated DRF results or returns a raw array.
 */
export function unwrapPaginated<T>(data: T[] | PaginatedResponse<T> | null | undefined): T[] {
  if (!data) return [];
  if (Array.isArray(data)) return data;
  if (data && typeof data === "object" && "results" in data && Array.isArray((data as PaginatedResponse<T>).results)) {
    return (data as PaginatedResponse<T>).results;
  }
  return [];
}

/**
 * ============================================================================
 * M2: Supplier Registry Types (OpenAPI 3.0.3 Compatible)
 * Lifecycle: draft / complete / archived
 * ============================================================================
 */
/**
 * Supplier lifecycle status (CR v1.3: `Complete` is treated as `Active` for this MVP only,
 * subject to the backend's explicit versioned mapping).
 */
export type SupplierStatus =
  | "draft"
  | "complete"
  | "archived"
  | "Draft"
  | "Complete"
  | "Archived";

export type SupplierType =
  | "manufacturer"
  | "merchant_exporter"
  | "trader"
  | "Manufacturer"
  | "Merchant Exporter"
  | "Trader"
  | "Distributor"
  | "Service Provider"
  | "Other";

export interface SupplierContactDetails {
  contact_name?: string;
  email?: string;
  phone?: string;
}

export interface Supplier {
  id: string;
  supplier_id: string; // Backwards compatibility alias for id
  legal_name: string;
  trade_name?: string;
  country_of_registration: string;
  supplier_type: SupplierType;
  address?: string;
  address_registration_reference?: string; // Backwards compatibility alias for address
  contact_name?: string;
  contact_email?: string;
  contact_phone?: string;
  contact_details?: SupplierContactDetails; // Backwards compatibility alias
  industry_description?: string;
  capability_attributes?: string;
  record_status: SupplierStatus;
  evidence_refs?: string[];
  version: number;
  created_by?: string | null;
  created_at?: string;
  updated_at?: string;
}

export interface SupplierRequest {
  legal_name: string;
  trade_name?: string;
  country_of_registration: string;
  supplier_type?: SupplierType | "";
  address?: string;
  contact_name?: string;
  contact_email?: string;
  contact_phone?: string;
  industry_description?: string;
  record_status?: SupplierStatus;
  version?: number;
}

export type PaginatedSupplierList = PaginatedResponse<Supplier>;

/**
 * ============================================================================
 * M3: Product Catalogue Types (OpenAPI 3.0.3 Compatible)
 * ============================================================================
 */
export type TranslationStatus =
  | "not_provided"
  | "provided_unreviewed"
  | "reviewed"
  | "Not provided"
  | "Provided – unreviewed"
  | "Reviewed";

export type MoqUnit = "MT" | "KG" | "PIECES" | "BOXES" | "CONTAINERS" | string;
export type CurrencyCode = "USD" | "INR" | "CNY" | "EUR" | string;
export type CapacityUnit = "MT" | "KG" | "PIECES" | "BOXES" | "CONTAINERS" | string;
export type CapacityPeriod = "MONTH" | "YEAR" | "QUARTER" | string;
export type LeadTimeUnit = "DAYS" | "WEEKS" | "MONTHS" | string;

export type ProductTypeCode = "CUMIN_SEEDS" | "BLACK_PEPPER";
export type EvidenceSubjectType = "supplier" | "product";

export interface Product {
  id: string;
  product_id: string; // Backwards compatibility alias for id
  supplier: string; // Supplier UUID foreign key
  supplier_id: string; // Backwards compatibility alias for supplier
  supplier_name?: string;
  product_name: string;
  product_category: string;
  product_type_code?: ProductTypeCode | "";
  description?: string;
  product_name_zh?: string;
  short_description_zh?: string;
  translation_status: TranslationStatus;
  origin?: string;
  specifications?: string;
  moq_value?: string | number | null;
  moq_unit?: MoqUnit;
  minimum_order_quantity?: number; // Backwards compatibility alias for moq_value
  minimum_order_unit?: string; // Backwards compatibility alias for moq_unit
  price_min?: string | number | null;
  price_max?: string | number | null;
  indicative_price_min?: number; // Backwards compatibility alias for price_min
  indicative_price_max?: number; // Backwards compatibility alias for price_max
  currency?: CurrencyCode;
  price_basis?: string;
  price_unit?: string;
  declared_attributes?: Record<string, { value: string | number; unit?: string }>;
  capacity_quantity?: string | number | null;
  capacity_unit?: CapacityUnit;
  capacity_period?: CapacityPeriod;
  lead_time_value?: number | null;
  lead_time_unit?: LeadTimeUnit;
  evidence_refs?: string[];
  legacy_fields?: string[];
  version: number;
  created_by?: string | null;
  created_at?: string;
  updated_at?: string;
}

export interface ProductRequest {
  supplier: string;
  product_name: string;
  product_category: string;
  product_type_code: ProductTypeCode;
  description?: string;
  product_name_zh?: string;
  short_description_zh?: string;
  translation_status?: TranslationStatus;
  origin?: string;
  specifications?: string;
  moq_value?: string | null;
  moq_unit?: MoqUnit;
  price_min?: string | null;
  price_max?: string | null;
  currency?: CurrencyCode;
  price_basis?: string;
  price_unit?: string;
  declared_attributes?: Record<string, { value: string | number; unit?: string }>;
  capacity_quantity?: string | null;
  capacity_unit?: CapacityUnit;
  capacity_period?: CapacityPeriod;
  lead_time_value?: number | null;
  lead_time_unit?: LeadTimeUnit;
  version?: number;
}

export type PaginatedProductList = PaginatedResponse<Product>;

/**
 * ============================================================================
 * Evidence Metadata Types (OpenAPI 3.0.3 Compatible)
 * ============================================================================
 */
export type EvidencePresenceStatus = "Provided" | "Missing" | string;
export type EvidenceReviewStatus = "Pending Review" | "Verified" | "Rejected" | string;

export interface EvidenceItem {
  id: string;
  evidence_id: string; // Backwards compatibility alias for id
  subject_type?: EvidenceSubjectType;
  subject_id?: string;
  supplier?: string | null;
  product?: string | null;
  entity_type?: "supplier" | "product"; // Backwards compatibility alias
  entity_id?: string; // Backwards compatibility alias
  document_type: string;
  evidence_reference: string;
  document_name?: string;
  issue_date?: string | null;
  expiry_date?: string | null;
  test_date?: string | null; // laboratory reports (NEW-40)
  lot_number?: string;
  presence_status: EvidencePresenceStatus;
  review_status: EvidenceReviewStatus;
  created_at?: string;
  updated_at?: string;
}

export type EvidenceVerifyCondition =
  | "not_provided"
  | "self_declared"
  | "document_received_unverified"
  | "official_source_checked"
  | "third_party_report_received_unverified"
  | "third_party_report_source_checked"
  | "expired"
  | "discrepancy"
  | "not_applicable";

export interface EvidenceVerifyRequest {
  condition: EvidenceVerifyCondition;
  reason: string;
}

export interface EvidenceItemRequest {
  subject_type?: EvidenceSubjectType;
  subject_id?: string;
  supplier?: string | null;
  product?: string | null;
  document_type: string;
  evidence_reference: string;
  document_name?: string;
  issue_date?: string | null;
  expiry_date?: string | null;
  test_date?: string | null;
  lot_number?: string;
  presence_status?: string;
  review_status?: string;
}

// Backwards compatibility alias
export type EvidenceMetadata = EvidenceItem;
export type PaginatedEvidenceItemList = PaginatedResponse<EvidenceItem>;

/**
 * ============================================================================
 * M4: China-Readiness Assessment Types (Baseline Version 2.2 - 16 Nov 2026)
 * Workflow States: Draft | Submitted | Under Review | Information Required | Review Complete | Archived
 * Outcomes: Ready for Matching | Information Required | Not Currently Eligible | Pending review
 * Evidence Conditions: NOT_PROVIDED | SELF_DECLARED | DOCUMENT_RECEIVED_UNVERIFIED |
 *                      OFFICIAL_SOURCE_CHECKED | THIRD_PARTY_REPORT_RECEIVED_UNVERIFIED |
 *                      THIRD_PARTY_REPORT_SOURCE_CHECKED | EXPIRED | DISCREPANCY | NOT_APPLICABLE
 * ============================================================================
 */
export type AssessmentStatus =
  | "Draft"
  | "Submitted"
  | "Under Review"
  | "Information Required"
  | "Review Complete"
  | "Archived"
  | "More information required"
  | "Reviewed";

export type AssessmentOutcome =
  | "Ready for Matching"
  | "Information Required"
  | "Not Currently Eligible"
  | "Pending review"
  | "China-ready"
  | "Conditionally ready"
  | "Not ready";

export type EvidenceCondition =
  | "NOT_PROVIDED"
  | "SELF_DECLARED"
  | "DOCUMENT_RECEIVED_UNVERIFIED"
  | "OFFICIAL_SOURCE_CHECKED"
  | "THIRD_PARTY_REPORT_RECEIVED_UNVERIFIED"
  | "THIRD_PARTY_REPORT_SOURCE_CHECKED"
  | "EXPIRED"
  | "DISCREPANCY"
  | "NOT_APPLICABLE";

export interface ReadinessQuestion {
  id: string; // e.g. "CR-01" to "CR-18"
  category: string;
  question_text: string;
  guidance: string;
  is_mandatory: boolean;
  in_submission_gate?: boolean;
  response_type?:
  | "text"
  | "enum_text"
  | "text_or_na"
  | "text_or_unknown"
  | "linked_product"
  | "choice"
  | "number_unit_period"
  | "number_unit_days"
  | "amount_text_unknown"
  | "multi_select"
  | "status_pair"
  | "declaration_checkbox";
  options?: string[];
  evidence_rule?: string;
  required_evidence_type?: string;
}

export interface AssessmentAnswer {
  question_id: string;
  response: string;
  evidence_condition?: EvidenceCondition;
  evidence_id?: string;
  evidence_reference?: string;
  notes?: string;
  is_limitation_declared?: boolean;
}

export interface AssessmentHistoryEntry {
  id: string;
  action: "Created" | "Submitted" | "Returned for info" | "Outcome recorded" | "Resubmitted" | "Assignment accepted";
  actor: string;
  timestamp: string;
  notes?: string;
  outcome?: AssessmentOutcome;
}

export interface ReadinessEvidenceWarning {
  criterion_id?: string;
  evidence_id?: string;
  document_name?: string;
  reason?: string;
  message?: string;
  code?: string;
}

export interface SupplierAssessment {
  assessment_id: string;
  supplier_id: string;
  supplier_name: string;
  product_ids?: string[];
  product_name?: string;
  questionnaire_version: string; // "Version 2.2"
  status: AssessmentStatus;
  workflow_state?: AssessmentStatus;
  completeness: CompletenessStatus;
  outcome: AssessmentOutcome;
  outcome_reason?: string;
  information_request_notes?: string;
  evidence_warnings?: (string | ReadinessEvidenceWarning)[];
  missing_items?: string[];
  blocking_items?: string[];
  submitted_by?: string;
  submitted_at?: string;
  reviewed_by?: string;
  reviewed_at?: string;
  answers: AssessmentAnswer[];
  history?: AssessmentHistoryEntry[];
  created_at: string;
  updated_at: string;
}

/**
 * ============================================================================
 * M5: Buyer Requirement Types (from Buyer Requirement Field Dictionary v1.2)
 * ============================================================================
 */
/**
 * Requirement lifecycle status matching OpenAPI `docs/api/openapi.yaml` (`draft` | `ready_for_matching` | `closed`).
 */
export type RequirementStatus =
  | "draft"
  | "ready_for_matching"
  | "closed"
  | "Draft"
  | "Ready for Matching"
  | "Closed";
export type CompletenessStatus = "Complete" | "Incomplete";
export type OrderFrequency = "One-off" | "Monthly" | "Quarterly" | "Annual";

/**
 * Current backend/OpenAPI wire values (`backend/apps/demand/models.py`).
 * Display labels mark `Agriculture and Food` as `Agriculture & Food (Active MVP)`
 * (`AGRICULTURE_FOOD` under CR v1.3) until the backend migration updates stored values.
 */
export type ProductCategory =
  | "AGRICULTURE_FOOD"
  | "MINERALS_METALS"
  | "MARINE_PRODUCTS"
  | "CHEMICALS"
  | "PETROLEUM_PRODUCTS"
  | "Agriculture and Food"
  | "Textiles"
  | "Engineering Goods"
  | "Electronic Goods"
  | "Chemicals"
  | "Minerals & Metals"
  | "Marine Products";

export type MvpCategoryCode = "AGRICULTURE_FOOD";
export type MvpProductTypeCode = "CUMIN_SEEDS" | "BLACK_PEPPER";

export interface RequirementCriterion {
  id: string;
  name: string;
  type: "mandatory" | "preferred";
  notes?: string;
}

/** A readable entry, or a structured comparison with a criterion_key or preference_key. */
export type RequirementCriterionEntry = RequirementCriterion | Record<string, unknown>;

/**
 * APR-15 / NEW-34 (v1.3-C3 / CFG-01):
 * Mandatory evidence items must specify both:
 * - `verification`: `"presence"` or `"source_check"` (two levels; no default)
 * - `declaration_permitted`: separate explicit boolean (`true` or `false`; never `"source_check"` + `true`)
 */
export type EvidenceAssuranceVerification = "presence" | "source_check";

export interface RequiredEvidenceItem {
  id: string;
  document_name: string;
  is_mandatory: boolean; // Mandatory eligibility vs Preference
  verification?: EvidenceAssuranceVerification;
  declaration_permitted?: boolean;
  lot_number?: string; // accept only this tested lot (NEW-40)
  // Other names the API accepts for an existing entry.
  evidence_type?: string;
  document_type?: string;
  classification?: "mandatory" | "preferred";
}

export interface BuyerRequirement {
  requirement_id: string; // BUY-001
  buyer_organisation_name: string; // BUY-002
  buyer_reference?: string; // BUY-003
  owner_user_id?: string; // BUY-004
  target_market: string; // BUY-005 (Target market != delivery destination)
  product_category_id: ProductCategory; // BUY-006 (One of the 7 working categories)
  product_type_code?: ProductTypeCode | "";
  requirement_title: string; // BUY-007
  product_specifications?: string; // BUY-008
  quantity_value?: number; // BUY-009
  quantity_unit?: string; // BUY-010
  order_frequency?: OrderFrequency; // BUY-011
  target_price_min?: number; // BUY-012
  target_price_max?: number; // BUY-013
  currency_code?: string; // BUY-014
  price_basis?: string; // BUY-015
  price_unit?: string; // CFG-07
  required_evidence?: RequiredEvidenceItem[]; // BUY-016
  delivery_location?: string; // BUY-017
  delivery_window_start?: string; // BUY-018
  delivery_window_end?: string; // BUY-019
  required_lead_time_value?: number; // BUY-020
  required_lead_time_unit?: string; // BUY-021
  mandatory_criteria?: RequirementCriterionEntry[]; // BUY-022
  preferred_criteria?: RequirementCriterionEntry[]; // BUY-023
  buyer_preferences?: string; // BUY-025
  requirement_notes?: string; // BUY-026
  requirement_status: RequirementStatus; // BUY-028
  completeness_status: CompletenessStatus; // BUY-029
  version: number; // BUY-030
  matching_ready: boolean; // BUY-032
  blocking_reasons?: string[]; // BUY-032
  legacy_fields?: string[];
  created_at?: string; // BUY-031
  updated_at?: string; // BUY-031
  created_by?: string; // BUY-031
  updated_by?: string; // BUY-031
}

/**
 * ============================================================================
 * M6 & M7: Explainable Matching Engine & Reviewer Disposition Types
 * (Baseline v2.2 - Hard gates Pass/Fail/Unknown, Categorical Ranks, M7-AC5)
 * ============================================================================
 */
export type MatchingEligibility = "eligible" | "insufficient_data" | "excluded";
export type CriterionGateOutcome = "pass" | "fail" | "insufficient_data";
/**
 * D-06 (Decided, REGISTERS.md): Canonical disposition codes for M7 API payloads.
 */
export type DispositionCode = "ACCEPT_FOR_FOLLOW_UP" | "HOLD_FOR_INFORMATION" | "REJECT";
export type ReviewerDisposition = "Accept for Follow-up" | "Hold for Information" | "Reject" | "Pending Review";

export interface CriterionEvaluation {
  criterion_key: string;
  criterion_name: string;
  outcome: CriterionGateOutcome;
  required_value: string;
  declared_value: string;
  reason_code?: string | null;
  detail: string;
}

export type PreferenceOutcomeValue = "MET" | "NOT_MET" | "UNKNOWN";

export interface PreferenceEvaluation {
  preference_key: string;
  preference_name: string;
  outcome: PreferenceOutcomeValue;
  is_met: boolean;
  preferred_condition: string;
  supplier_capability: string;
}

export interface CandidateWarning {
  flag: string;
  field: string;
  message: string;
}

export interface DispositionHistoryEntry {
  id: string;
  outcome: ReviewerDisposition;
  rationale: string;
  actor: string;
  timestamp: string;
}

export interface ApiDispositionRecord {
  id: string;
  match_result?: string;
  outcome: DispositionCode;
  reason: string;
  version?: number;
  supersedes?: string | null;
  actor_email?: string;
  created_at?: string;
}

export interface ConfirmedEvidenceFailure {
  id: string;
  evidence_item?: string;
  requirement?: string | null;
  subject_type?: EvidenceSubjectType | "";
  subject_id?: string | null;
  issue_date?: string | null;
  expiry_date?: string | null;
  lot_number?: string;
  criterion_id: string;
  reason: string;
  reviewer_email?: string;
  confirmed_at?: string;
}

export interface ConfirmEvidenceFailureRequest {
  criterion_id: string;
  requirement_id: string;
  reason: string;
}

export interface RankedCandidate {
  candidate_id: string;
  match_result_id?: string;
  supplier_id: string;
  supplier_name: string;
  product_id?: string;
  product_name?: string;
  eligibility: MatchingEligibility;
  rank: number | null; // M6-AC1: only eligible candidates carry rank; unranked for excluded/insufficient
  readiness_status: AssessmentOutcome;
  preferences_met_count: number;
  preferences_total_count: number;
  declared_price?: string;
  moq?: string;
  fob_port?: string;
  lead_time?: string;
  criteria: CriterionEvaluation[];
  preferences: PreferenceEvaluation[];
  warnings: CandidateWarning[];
  explanation: string[];
  disposition: ReviewerDisposition;
  disposition_rationale?: string;
  disposition_actor?: string;
  disposition_timestamp?: string;
  disposition_version?: number;
  disposition_count?: number;
  history?: DispositionHistoryEntry[];
}

export interface ApiMandatoryFinding {
  rule: string;
  criterion_key: string;
  outcome: "PASS" | "FAIL" | "UNKNOWN" | string;
  reason_code?: string | null;
  detail: string;
}

export interface ApiPreferenceFinding {
  preference_key: string;
  outcome: "MET" | "NOT_MET" | "UNKNOWN" | string;
  detail: string;
}

export interface ApiExcludedCandidate {
  candidate_id: string;
  supplier_id: string;
  reason_code: string;
  detail: string;
}

export interface ApiRecordSnapshot {
  id?: string;
  version?: number;
  content?: Record<string, unknown>;
}

export interface ApiMatchRunResult {
  id: string;
  candidate_id: string;
  supplier_id: string;
  supplier_name?: string;
  product_name?: string;
  supplier_version?: number;
  product_version?: number;
  supplier_snapshot?: ApiRecordSnapshot | null;
  product_snapshot?: ApiRecordSnapshot | null;
  assessment_id?: string;
  assessment_version?: number;
  readiness_outcome: string | null;
  eligibility_result: "ELIGIBLE" | "INFORMATION_REQUIRED" | "NOT_ELIGIBLE";
  mandatory_findings: ApiMandatoryFinding[];
  preferences_evaluated?: boolean;
  preference_findings: ApiPreferenceFinding[];
  preferences_met: number;
  preferences_total: number;
  explanation: string[];
  warnings: Array<{ flag: string; field: string; message: string }>;
  current_disposition?: ApiDispositionRecord | null;
  disposition_count?: number;
}

export interface ApiMatchRun {
  id: string;
  run_id: string;
  requirement_id: string;
  requirement_title: string;
  requirement_version: number;
  status: "completed" | "failed";
  engine: string;
  rules_version: string;
  evaluation_date?: string;
  supplier_status_mapping_version?: string;
  actor?: string;
  correlation_id?: string;
  started_at: string;
  finished_at?: string;
  candidates_submitted: number;
  candidates_eligible: number;
  candidates_information_required: number;
  candidates_not_eligible: number;
  candidates_not_included: number;
  excluded_candidates: ApiExcludedCandidate[];
  run_warnings: string[];
  error_code: string;
  error_message: string;
  error_reference: string;
  results: ApiMatchRunResult[];
}

export interface MatchRun {
  run_id: string;
  requirement_id: string;
  requirement_title: string;
  requirement_version: number;
  criteria_version: string;
  status: "completed" | "in_progress" | "failed";
  engine?: string;
  error_reference?: string;
  error_message?: string;
  created_at: string;
  total_candidates: number;
  eligible_count: number;
  insufficient_data_count: number;
  excluded_count: number;
  candidates_not_included?: number;
  excluded_candidates?: ApiExcludedCandidate[];
  run_warnings?: string[];
  ranked: RankedCandidate[];
  insufficient_data: RankedCandidate[];
  excluded: RankedCandidate[];
}

export interface DispositionRequest {
  match_result: string;
  outcome: DispositionCode;
  reason: string;
}

/**
 * ============================================================================
 * M8: Commercial Opportunity Pipeline Types
 * Stages: Initial contact | Clarification | Commercial discussion | Closed
 * Closure Outcomes: Won | Lost | Withdrawn
 * ============================================================================
 */
export type OpportunityStage =
  | "Initial contact"
  | "Clarification"
  | "Commercial discussion"
  | "Closed";

export type OpportunityClosureOutcome = "Won" | "Lost" | "Withdrawn";

export interface OpportunityActivityEntry {
  id: string;
  action: string;
  from_stage?: OpportunityStage;
  to_stage?: OpportunityStage;
  actor: string;
  timestamp: string;
  notes?: string;
}

export interface Opportunity {
  opportunity_id: string;
  title: string;
  owner: string;
  stage: OpportunityStage;
  is_blocked: boolean;
  blocked_reason?: string;
  supplier_id: string;
  supplier_name: string;
  product_id?: string;
  product_name?: string;
  requirement_id: string;
  requirement_title: string;
  match_run_id: string;
  candidate_id: string;
  disposition_id?: string;
  next_action: string;
  due_date: string;
  notes?: string;
  closure_outcome?: OpportunityClosureOutcome;
  closure_reason?: string;
  history: OpportunityActivityEntry[];
  created_at: string;
  updated_at: string;
}

/**
 * ============================================================================
 * M9: Dashboard Summary Types (IF-07, Baseline v2.2 SCR-01)
 * ============================================================================
 */
export type DashboardWorkflowState =
  | "draft"
  | "submitted"
  | "under_review"
  | "information_required"
  | "review_complete"
  | "archived";

export type DashboardReadinessOutcome =
  | "ready_for_matching"
  | "information_required"
  | "not_currently_eligible";

export type DashboardRequirementStatus = "draft" | "ready_for_matching" | "closed";

export interface WorkQueueItem {
  record_id: string;
  type: "readiness_assessment" | "buyer_requirement";
  title: string;
  state: DashboardWorkflowState | DashboardRequirementStatus;
  state_display: string;
  owner: string | null;
  age_days: number;
  updated_at: string;
  action:
  | "start_review"
  | "complete_review"
  | "submit_assessment"
  | "mark_ready"
  | "ready_for_matching";
  route: "/readiness" | "/requirements";
}

export interface DashboardSummaryResponse {
  generated_at: string;
  total_suppliers: number;
  suppliers_by_status: Record<"draft" | "complete" | "archived", number>;
  total_products: number;
  assessments_needing_review: number;
  assessments_by_state: Record<DashboardWorkflowState, number>;
  readiness_outcomes: Record<DashboardReadinessOutcome, number>;
  readiness_outcomes_history?: Record<DashboardReadinessOutcome, number>;
  open_requirements: number;
  requirements_by_status: Record<DashboardRequirementStatus, number>;
  work_queue: WorkQueueItem[];
}

/**
 * ============================================================================
 * M10: Immutable Audit History Types (IF-06 read side, SCR-07)
 * ============================================================================
 */
export interface AuditFieldChange {
  before?: unknown;
  after?: unknown;
  before_display?: string;
  after_display?: string;
}

export interface AuditEventItem {
  id: string;
  timestamp: string;
  actor: string | null;
  actor_email: string | null;
  actor_role: UserRole | null;
  action: string;
  object_type: string;
  object_id: string;
  outcome: string;
  reason: string;
  changes: Record<string, AuditFieldChange>;
  correlation_id: string;
  user_email: string | null;
  event_type: string;
  summary: string;
}

/**
 * ============================================================================
 * OpenAPI 3.0.3 Generated Type Aliases
 * ============================================================================
 */
export type { paths as ApiPaths, components as ApiComponents } from "./schema";
export type BackendBuyerRequirement = import("./schema").components["schemas"]["BuyerRequirement"];
export type BackendBuyerRequirementRequest = import("./schema").components["schemas"]["BuyerRequirementRequest"];
export type BackendDashboardSummary = import("./schema").components["schemas"]["DashboardSummary"];

