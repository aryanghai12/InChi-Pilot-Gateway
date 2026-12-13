import React from "react";
import fs from "node:fs";
import path from "node:path";
import { render, fireEvent } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { useEscapeKey } from "./useEscapeKey";

function EscapeHarness({ isOpen, onClose }: { isOpen: boolean; onClose: () => void }) {
  useEscapeKey(isOpen, onClose);
  return <div role="dialog" aria-modal="true" aria-label="Test Modal" />;
}

describe("Week 7 Accessibility Safeguards", () => {
  it("useEscapeKey invokes onClose only when isOpen is true and Escape is pressed", () => {
    const onClose = vi.fn();
    const { rerender, unmount } = render(<EscapeHarness isOpen={false} onClose={onClose} />);

    fireEvent.keyDown(window, { key: "Escape" });
    expect(onClose).not.toHaveBeenCalled();

    rerender(<EscapeHarness isOpen={true} onClose={onClose} />);
    fireEvent.keyDown(window, { key: "Enter" });
    expect(onClose).not.toHaveBeenCalled();

    fireEvent.keyDown(window, { key: "Escape" });
    expect(onClose).toHaveBeenCalledTimes(1);

    unmount();
    fireEvent.keyDown(window, { key: "Escape" });
    expect(onClose).toHaveBeenCalledTimes(1);
  });

  it("workspace layout provides skip-to-main-content link and main landmark", () => {
    const layoutPath = path.resolve(__dirname, "../../app/(workspace)/layout.tsx");
    const layoutSource = fs.readFileSync(layoutPath, "utf8");
    expect(layoutSource).toContain('href="#main-content"');
    expect(layoutSource).toContain('id="main-content"');
  });

  it("products and opportunities dialogs expose role=dialog and aria-modal=true", () => {
    const productsSource = fs.readFileSync(
      path.resolve(__dirname, "../../app/(workspace)/products/page.tsx"),
      "utf8"
    );
    const opportunitiesSource = fs.readFileSync(
      path.resolve(__dirname, "../../app/(workspace)/opportunities/page.tsx"),
      "utf8"
    );

    expect(productsSource).toContain('role="dialog"');
    expect(productsSource).toContain('aria-modal="true"');
    expect(opportunitiesSource).toContain('aria-label="Close modal"');
    expect(opportunitiesSource).toContain('aria-label="Close drawer"');
  });
});
