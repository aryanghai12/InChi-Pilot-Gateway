import React from "react";
import { AlertBanner } from "./AlertBanner";

interface Notice {
  type: "error" | "warning" | "info" | "success";
  title?: string;
  message: string;
  correlationId?: string;
}

interface PageNoticeProps {
  notice: Notice | null;
  /** True while a dialog is open: the message is then drawn above it instead of behind it. */
  aboveDialog: boolean;
  onDismiss: () => void;
}

const ABOVE: React.CSSProperties = {
  position: "fixed",
  top: "0.75rem",
  left: "50%",
  transform: "translateX(-50%)",
  width: "min(46rem, calc(100vw - 2rem))",
  zIndex: 2000,
};

export function PageNotice({ notice, aboveDialog, onDismiss }: PageNoticeProps) {
  if (!notice) return null;
  return (
    <div style={aboveDialog ? ABOVE : { position: "relative" }}>
      <AlertBanner {...notice} />
      <button
        type="button"
        aria-label="Dismiss message"
        onClick={onDismiss}
        style={{
          position: "absolute",
          top: "0.5rem",
          right: "0.75rem",
          border: 0,
          background: "none",
          color: "inherit",
          cursor: "pointer",
          fontSize: "1.1rem",
          lineHeight: 1,
          padding: "0.25rem",
        }}
      >
        &times;
      </button>
    </div>
  );
}
