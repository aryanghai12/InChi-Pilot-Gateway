import { useQuery } from "@tanstack/react-query";
import { apiFetch } from "@/lib/api/client";
import { validatePctMassInput } from "./pctMass";

/**
 * Dictionary v0.9.2 attributes (NEW-54, APR-14). They stay off until BNCS activates them. The
 * server says whether they are active and which values are allowed; nothing is drawn while off.
 */
export interface DictionaryAttribute {
  key: string;
  label: string;
  codes: string[];
  unit: string;
  operators: string[];
}

interface DictionaryAttributes {
  enabled: boolean;
  dictionary_version: string;
  attributes: DictionaryAttribute[];
}

export type CriterionEntry = Record<string, unknown>;
export type DeclaredAttributes = Record<string, { value: string | number; unit?: string }>;

export function useDictionaryAttributes(): DictionaryAttribute[] {
  const { data } = useQuery<DictionaryAttributes>({
    queryKey: ["dictionaryAttributes"],
    queryFn: () => apiFetch<DictionaryAttributes>("/api/v1/dictionary-attributes/"),
    staleTime: 5 * 60 * 1000,
    retry: false,
  });
  return data?.enabled ? data.attributes || [] : [];
}

/** Form text to the stored shape, with one message per invalid value. Empty inputs are left out. */
export function buildDeclaredAttributes(
  attributes: DictionaryAttribute[],
  inputs: Record<string, string>
): { declared: DeclaredAttributes; errors: string[] } {
  const declared: DeclaredAttributes = {};
  const errors: string[] = [];
  for (const attribute of attributes) {
    const raw = (inputs[attribute.key] || "").trim();
    if (!raw) continue;
    if (attribute.codes.length > 0) {
      declared[attribute.key] = { value: raw };
      continue;
    }
    const result = validatePctMassInput(raw);
    if (result.valid) declared[attribute.key] = { value: result.value!, unit: attribute.unit };
    else errors.push(`${attribute.label}: ${result.error}`);
  }
  return { declared, errors };
}

export function declaredToInputs(declared: DeclaredAttributes | undefined): Record<string, string> {
  return Object.fromEntries(
    Object.entries(declared || {}).map(([key, entry]) => [key, String(entry.value)])
  );
}

/** Readable text for a stored criterion or preference, free text or structured. */
export function criterionLabel(entry: CriterionEntry): string {
  for (const key of ["name", "text", "description", "document_name", "label"]) {
    const text = entry[key];
    if (typeof text === "string" && text.trim()) return text;
  }
  const value = (entry.value || {}) as Record<string, unknown>;
  const operator = String(entry.operator || value.operator || "");
  const compared = Array.isArray(value.value) ? value.value.join(", ") : String(value.value ?? "");
  const unit = value.unit === "PCT_MASS" ? "% (m/m)" : String(value.unit || "");
  return `${entry.criterion_key || entry.preference_key || "Criterion"} ${operator} ${compared} ${unit}`.trim();
}
