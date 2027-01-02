"use client";

import React, { useState } from "react";
import { Button } from "@/components/forms/Button";
import { Input } from "@/components/forms/Input";
import { Select } from "@/components/forms/Select";
import { CriterionEntry, DictionaryAttribute } from "@/lib/requirements/dictionary";
import { validatePctMassInput } from "@/lib/requirements/pctMass";

const OPERATOR_LABELS: Record<string, string> = {
  equals: "is",
  in: "is one of",
  lte: "at most",
  gte: "at least",
  between: "between",
};

interface Props {
  attributes: DictionaryAttribute[];
  onAdd: (kind: "mandatory" | "preferred", entry: CriterionEntry) => void;
}

/** Adds one dictionary criterion to a buyer requirement. Draws nothing while the switch is off. */
export function DictionaryCriterionInput({ attributes, onAdd }: Props) {
  const [key, setKey] = useState("");
  const [operator, setOperator] = useState("");
  const [values, setValues] = useState<string[]>([]);
  const [kind, setKind] = useState<"mandatory" | "preferred">("mandatory");
  const [error, setError] = useState("");

  if (attributes.length === 0) return null;
  const attribute = attributes.find((item) => item.key === key);
  const isCode = Boolean(attribute && attribute.codes.length > 0);

  const reset = (nextKey: string) => {
    const next = attributes.find((item) => item.key === nextKey);
    setKey(nextKey);
    setOperator(next?.operators[0] || "");
    setValues([]);
    setError("");
  };

  const handleAdd = () => {
    if (!attribute) return setError("Choose an attribute.");
    let compared: unknown;
    if (isCode) {
      if (values.length === 0) return setError("Choose a value.");
      compared = operator === "in" ? values : values[0];
    } else {
      const wanted = operator === "between" ? 2 : 1;
      const checked = Array.from({ length: wanted }, (_, i) => validatePctMassInput(values[i] || ""));
      const problem = checked.find((item) => !item.valid);
      if (problem) return setError(problem.error || "Enter a valid percentage.");
      const numbers = checked.map((item) => item.value as number);
      if (wanted === 2 && numbers[0] > numbers[1]) {
        return setError("The minimum must not be above the maximum.");
      }
      compared = wanted === 2 ? numbers : numbers[0];
    }
    const value = attribute.unit ? { value: compared, unit: attribute.unit } : { value: compared };
    onAdd(
      kind,
      kind === "mandatory"
        ? { criterion_key: attribute.key, operator, value }
        : { preference_key: attribute.key, value: { operator, ...value } }
    );
    reset("");
  };

  const setValueAt = (index: number, text: string) =>
    setValues((previous) => {
      const next = [...previous];
      next[index] = text;
      return next;
    });

  return (
    <fieldset style={{ border: "1px solid var(--color-border)", borderRadius: "var(--radius-md)", padding: "0.75rem" }}>
      <legend style={{ fontSize: "0.8125rem", fontWeight: 700 }}>Compare a product attribute</legend>
      <div style={{ display: "flex", flexWrap: "wrap", gap: "0.5rem", alignItems: "center" }}>
        <Select aria-label="Attribute" value={key} onChange={(e) => reset(e.target.value)}>
          <option value="">Choose an attribute</option>
          {attributes.map((item) => (
            <option key={item.key} value={item.key}>
              {item.label}
            </option>
          ))}
        </Select>
        {attribute && (
          <Select
            aria-label="Comparison"
            value={operator}
            onChange={(e) => {
              setOperator(e.target.value);
              setValues([]);
            }}
          >
            {attribute.operators.map((item) => (
              <option key={item} value={item}>
                {OPERATOR_LABELS[item] || item}
              </option>
            ))}
          </Select>
        )}
        {attribute && isCode && operator !== "in" && (
          <Select aria-label="Value" value={values[0] || ""} onChange={(e) => setValues(e.target.value ? [e.target.value] : [])}>
            <option value="">Choose a value</option>
            {attribute.codes.map((code) => (
              <option key={code} value={code}>
                {code}
              </option>
            ))}
          </Select>
        )}
        {attribute &&
          isCode &&
          operator === "in" &&
          attribute.codes.map((code) => (
            <label key={code} style={{ fontSize: "0.8125rem" }}>
              <input
                type="checkbox"
                checked={values.includes(code)}
                onChange={(e) =>
                  setValues(e.target.checked ? [...values, code] : values.filter((item) => item !== code))
                }
              />{" "}
              {code}
            </label>
          ))}
        {attribute && !isCode && (
          <>
            <Input
              aria-label={operator === "between" ? "Minimum percentage" : "Percentage"}
              inputMode="decimal"
              placeholder="e.g. 10.0"
              value={values[0] || ""}
              onChange={(e) => setValueAt(0, e.target.value)}
              style={{ width: "8rem" }}
            />
            {operator === "between" && (
              <Input
                aria-label="Maximum percentage"
                inputMode="decimal"
                placeholder="e.g. 12.0"
                value={values[1] || ""}
                onChange={(e) => setValueAt(1, e.target.value)}
                style={{ width: "8rem" }}
              />
            )}
            <span style={{ fontSize: "0.8125rem" }}>% (m/m)</span>
          </>
        )}
        <Select aria-label="Criterion kind" value={kind} onChange={(e) => setKind(e.target.value as "mandatory" | "preferred")}>
          <option value="mandatory">Mandatory</option>
          <option value="preferred">Preference</option>
        </Select>
        <Button variant="secondary" type="button" onClick={handleAdd}>
          Add attribute
        </Button>
      </div>
      {error && (
        <p role="alert" style={{ color: "var(--color-danger-text)", fontSize: "0.8125rem", margin: "0.5rem 0 0" }}>
          {error}
        </p>
      )}
    </fieldset>
  );
}
