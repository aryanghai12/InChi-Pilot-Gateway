"use client";

import React from "react";
import { FormField } from "@/components/forms/FormField";
import { Input } from "@/components/forms/Input";
import { Select } from "@/components/forms/Select";
import { withStoredOption } from "@/lib/api/display";
import { Product } from "@/lib/api/types";
import { APPROVED_UNIT_OPTIONS } from "@/lib/requirements/completeness";
import {
  DictionaryAttribute,
  buildDeclaredAttributes,
  declaredToInputs,
} from "@/lib/requirements/dictionary";

/** The product fields that matching compares: price terms, capacity, lead time and attributes. */
export interface ProductTerms {
  currency: string;
  price_basis: string;
  price_unit: string;
  capacity_quantity: string;
  capacity_unit: string;
  capacity_period: string;
  lead_time_value: string;
  lead_time_unit: string;
  attributes: Record<string, string>;
}

export const EMPTY_PRODUCT_TERMS: ProductTerms = {
  currency: "USD",
  price_basis: "FOB",
  price_unit: "",
  capacity_quantity: "",
  capacity_unit: "METRIC_TONNE",
  capacity_period: "MONTH",
  lead_time_value: "",
  lead_time_unit: "DAYS",
  attributes: {},
};

export function productTermsFrom(product: Product): ProductTerms {
  return {
    currency: product.currency || "USD",
    price_basis: product.price_basis || "",
    price_unit: product.price_unit || "",
    capacity_quantity: product.capacity_quantity != null ? String(product.capacity_quantity) : "",
    capacity_unit: product.capacity_unit || "METRIC_TONNE",
    capacity_period: product.capacity_period || "MONTH",
    lead_time_value: product.lead_time_value != null ? String(product.lead_time_value) : "",
    lead_time_unit: product.lead_time_unit || "DAYS",
    attributes: declaredToInputs(product.declared_attributes),
  };
}

export function productTermsPayload(terms: ProductTerms, attributes: DictionaryAttribute[]) {
  const { declared, errors } = buildDeclaredAttributes(attributes, terms.attributes);
  return {
    errors,
    payload: {
      currency: terms.currency,
      price_basis: terms.price_basis,
      price_unit: terms.price_unit,
      capacity_quantity: terms.capacity_quantity || null,
      capacity_unit: terms.capacity_unit,
      capacity_period: terms.capacity_period,
      lead_time_value: terms.lead_time_value ? Number(terms.lead_time_value) : null,
      lead_time_unit: terms.lead_time_unit,
      // Left out while the attributes are off: the API refuses them then.
      ...(attributes.length > 0 ? { declared_attributes: declared } : {}),
    },
  };
}

interface Props {
  idPrefix: string;
  terms: ProductTerms;
  onChange: (terms: ProductTerms) => void;
  errors: Record<string, string[]>;
  attributes: DictionaryAttribute[];
}

const ROW: React.CSSProperties = {
  display: "grid",
  gridTemplateColumns: "repeat(auto-fit, minmax(150px, 1fr))",
  gap: "0.75rem",
};

export function ProductTermsFields({ idPrefix, terms, onChange, errors, attributes }: Props) {
  const id = (name: string) => `${idPrefix}_${name}`;
  const set = (change: Partial<ProductTerms>) => onChange({ ...terms, ...change });
  const options = (list: ReadonlyArray<{ value: string; label: string }>, stored: string) =>
    withStoredOption(list, stored).map((option) => (
      <option key={option.value} value={option.value}>
        {option.label}
      </option>
    ));
  const same = (...values: string[]) => values.map((value) => ({ value, label: value }));

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: "1rem" }}>
      <div style={ROW}>
        <FormField label="Currency" htmlFor={id("currency")} errors={errors.currency}>
          <Select id={id("currency")} value={terms.currency} onChange={(e) => set({ currency: e.target.value })}>
            {options(same("USD", "INR", "CNY"), terms.currency)}
          </Select>
        </FormField>
        <FormField label="Price Basis" htmlFor={id("basis")} errors={errors.price_basis}>
          <Select id={id("basis")} value={terms.price_basis} onChange={(e) => set({ price_basis: e.target.value })}>
            <option value="">Not provided</option>
            {options(same("FOB", "CIF", "EXW"), terms.price_basis)}
          </Select>
        </FormField>
        <FormField
          label="Price Unit"
          htmlFor={id("price_unit")}
          hint="Prices can only be compared when the unit is given"
          errors={errors.price_unit}
        >
          <Select id={id("price_unit")} value={terms.price_unit} onChange={(e) => set({ price_unit: e.target.value })}>
            <option value="">Not provided</option>
            {options(APPROVED_UNIT_OPTIONS, terms.price_unit)}
          </Select>
        </FormField>
      </div>
      <div style={ROW}>
        <FormField label="Capacity per Month" htmlFor={id("capacity")} errors={errors.capacity_quantity}>
          <Input
            id={id("capacity")}
            type="number"
            min="0"
            step="any"
            placeholder="e.g. 200"
            value={terms.capacity_quantity}
            onChange={(e) => set({ capacity_quantity: e.target.value })}
          />
        </FormField>
        <FormField label="Capacity Unit" htmlFor={id("capacity_unit")} errors={errors.capacity_unit}>
          <Select id={id("capacity_unit")} value={terms.capacity_unit} onChange={(e) => set({ capacity_unit: e.target.value })}>
            {options(APPROVED_UNIT_OPTIONS, terms.capacity_unit)}
          </Select>
        </FormField>
        {terms.capacity_period !== "MONTH" && (
          <FormField label="Capacity Period" htmlFor={id("capacity_period")} errors={errors.capacity_period}>
            <Select id={id("capacity_period")} value={terms.capacity_period} onChange={(e) => set({ capacity_period: e.target.value })}>
              {options(same("MONTH"), terms.capacity_period)}
            </Select>
          </FormField>
        )}
        <FormField label="Lead Time (calendar days)" htmlFor={id("lead_time")} errors={errors.lead_time_value}>
          <Input
            id={id("lead_time")}
            type="number"
            min="1"
            placeholder="e.g. 15"
            value={terms.lead_time_value}
            onChange={(e) => set({ lead_time_value: e.target.value })}
          />
        </FormField>
        {terms.lead_time_unit !== "DAYS" && (
          <FormField label="Lead Time Unit" htmlFor={id("lead_time_unit")} errors={errors.lead_time_unit}>
            <Select id={id("lead_time_unit")} value={terms.lead_time_unit} onChange={(e) => set({ lead_time_unit: e.target.value })}>
              {options([{ value: "DAYS", label: "Calendar days (DAYS)" }], terms.lead_time_unit)}
            </Select>
          </FormField>
        )}
      </div>
      {attributes.length > 0 && (
        <div style={ROW}>
          {attributes.map((attribute) => {
            const value = terms.attributes[attribute.key] || "";
            const change = (text: string) => set({ attributes: { ...terms.attributes, [attribute.key]: text } });
            return (
              <FormField
                key={attribute.key}
                label={attribute.unit ? `${attribute.label} (% m/m)` : attribute.label}
                htmlFor={id(attribute.key)}
              >
                {attribute.codes.length > 0 ? (
                  <Select id={id(attribute.key)} value={value} onChange={(e) => change(e.target.value)}>
                    <option value="">Not declared</option>
                    {options(attribute.codes.map((code) => ({ value: code, label: code })), value)}
                  </Select>
                ) : (
                  <Input
                    id={id(attribute.key)}
                    inputMode="decimal"
                    placeholder="0.0 to 100.0"
                    value={value}
                    onChange={(e) => change(e.target.value)}
                  />
                )}
              </FormField>
            );
          })}
        </div>
      )}
      {errors.declared_attributes && (
        <p role="alert" style={{ color: "var(--color-danger-text)", fontSize: "0.8125rem", margin: 0 }}>
          {errors.declared_attributes.join(" ")}
        </p>
      )}
    </div>
  );
}
