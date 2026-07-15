import React from "react";
import { useDispatch, useSelector } from "react-redux";
import { setMode } from "../store/interactionSlice";

const OPTIONS = [
  { value: "structured_form", label: "Structured form", hint: "Fast, field-by-field" },
  { value: "conversational", label: "Talk it through", hint: "AI drafts it for you" },
];

export default function ModeToggle() {
  const dispatch = useDispatch();
  const mode = useSelector((s) => s.interaction.mode);

  return (
    <div className="mode-toggle" role="tablist" aria-label="Interaction logging mode">
      {OPTIONS.map((opt) => (
        <button
          key={opt.value}
          role="tab"
          aria-selected={mode === opt.value}
          className={`mode-toggle__option ${mode === opt.value ? "is-active" : ""}`}
          onClick={() => dispatch(setMode(opt.value))}
        >
          <span className="mode-toggle__label">{opt.label}</span>
          <span className="mode-toggle__hint">{opt.hint}</span>
        </button>
      ))}
    </div>
  );
}
