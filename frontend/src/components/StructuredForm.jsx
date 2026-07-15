import React from "react";
import { useDispatch, useSelector } from "react-redux";
import {
  addProduct,
  removeProduct,
  resetForm,
  setHCP,
  submitStructuredInteraction,
  updateField,
  updateProduct,
} from "../store/interactionSlice";
import HCPAutocomplete from "./HCPAutocomplete.jsx";

const INTERACTION_TYPES = [
  { value: "in_person_visit", label: "In-person visit" },
  { value: "virtual_meeting", label: "Virtual meeting" },
  { value: "phone_call", label: "Phone call" },
  { value: "email", label: "Email" },
  { value: "conference_booth", label: "Conference booth" },
  { value: "sample_drop", label: "Sample drop" },
];

const SENTIMENTS = ["positive", "neutral", "negative", "mixed"];

export default function StructuredForm() {
  const dispatch = useDispatch();
  const { form, submitStatus, submitError } = useSelector((s) => s.interaction);

  const set = (field) => (e) =>
    dispatch(updateField({ field, value: e.target.type === "checkbox" ? e.target.checked : e.target.value }));

  const handleAddProduct = () => {
    dispatch(addProduct({ product_id: "", name: "", notes: "", hcp_reaction: "neutral" }));
  };

  const handleSubmit = (e) => {
    e.preventDefault();
    dispatch(submitStructuredInteraction());
  };

  if (submitStatus === "succeeded") {
    return (
      <div className="success-panel">
        <h3>Interaction logged ✓</h3>
        <p>Your visit with {form.hcp?.full_name} has been saved to the CRM.</p>
        <button className="btn btn--primary" onClick={() => dispatch(resetForm())}>
          Log another interaction
        </button>
      </div>
    );
  }

  return (
    <form className="structured-form" onSubmit={handleSubmit}>
      <HCPAutocomplete value={form.hcp} onSelect={(hcp) => dispatch(setHCP(hcp))} />

      <div className="field-row">
        <div className="field">
          <label className="field-label" htmlFor="interaction_type">Interaction type</label>
          <select id="interaction_type" className="text-input" value={form.interaction_type} onChange={set("interaction_type")}>
            {INTERACTION_TYPES.map((t) => (
              <option key={t.value} value={t.value}>{t.label}</option>
            ))}
          </select>
        </div>
        <div className="field">
          <label className="field-label" htmlFor="occurred_at">Date &amp; time</label>
          <input id="occurred_at" type="datetime-local" className="text-input" value={form.occurred_at} onChange={set("occurred_at")} required />
        </div>
        <div className="field field--narrow">
          <label className="field-label" htmlFor="duration_minutes">Duration (min)</label>
          <input id="duration_minutes" type="number" min="0" className="text-input" value={form.duration_minutes} onChange={set("duration_minutes")} />
        </div>
      </div>

      <div className="field">
        <label className="field-label" htmlFor="location">Location</label>
        <input id="location" className="text-input" placeholder="Clinic name, city, or virtual" value={form.location} onChange={set("location")} />
      </div>

      <div className="field">
        <label className="field-label" htmlFor="key_topics">Key topics discussed</label>
        <input id="key_topics" className="text-input" placeholder="e.g. efficacy data, dosing, side-effect profile" value={form.key_topics} onChange={set("key_topics")} />
      </div>

      <div className="field">
        <label className="field-label" htmlFor="discussion_summary">Discussion summary</label>
        <textarea id="discussion_summary" className="text-input textarea" rows={3} value={form.discussion_summary} onChange={set("discussion_summary")} />
        <button
          type="button"
          className="btn btn--ghost btn--ghost-inline"
          title="Requires HCP consent to record; not wired to audio transcription in this reference build"
          onClick={() => alert("Voice-note summarization requires consent and audio transcription, which are out of scope for this reference build - see README.")}
        >
          🎤 Summarize from voice note (requires consent)
        </button>
      </div>

      <div className="field">
        <label className="field-label">Products discussed</label>
        {form.products.map((p, i) => (
          <div className="product-row" key={i}>
            <input
              className="text-input"
              placeholder="Product name"
              value={p.name}
              onChange={(e) => {
                dispatch(updateProduct({ index: i, field: "name", value: e.target.value }));
                dispatch(updateProduct({ index: i, field: "product_id", value: e.target.value }));
              }}
            />
            <select
              className="text-input"
              value={p.hcp_reaction}
              onChange={(e) =>
                dispatch(updateProduct({ index: i, field: "hcp_reaction", value: e.target.value }))
              }
            >
              {SENTIMENTS.map((s) => <option key={s} value={s}>{s}</option>)}
            </select>
            <button type="button" className="btn btn--ghost" onClick={() => dispatch(removeProduct(i))}>Remove</button>
          </div>
        ))}
        <button type="button" className="btn btn--outline" onClick={handleAddProduct}>+ Add product</button>
      </div>

      <div className="field-row">
        <div className="field">
          <label className="field-label" htmlFor="sentiment">Overall sentiment</label>
          <select id="sentiment" className="text-input" value={form.sentiment} onChange={set("sentiment")}>
            {SENTIMENTS.map((s) => <option key={s} value={s}>{s}</option>)}
          </select>
        </div>
        <div className="field field--checkbox">
          <label className="checkbox-label">
            <input type="checkbox" checked={form.follow_up_required} onChange={set("follow_up_required")} />
            Follow-up required
          </label>
        </div>
        <div className="field field--checkbox">
          <label className="checkbox-label">
            <input type="checkbox" checked={form.consent_captured} onChange={set("consent_captured")} />
            Consent captured
          </label>
        </div>
      </div>

      {form.follow_up_required && (
        <div className="field">
          <label className="field-label" htmlFor="follow_up_notes">Follow-up notes</label>
          <textarea id="follow_up_notes" className="text-input textarea" rows={2} value={form.follow_up_notes} onChange={set("follow_up_notes")} />
        </div>
      )}

      {submitError && <p className="form-error">{submitError}</p>}

      <div className="form-actions">
        <button type="submit" className="btn btn--primary" disabled={submitStatus === "loading"}>
          {submitStatus === "loading" ? "Submitting…" : "Submit interaction"}
        </button>
      </div>
    </form>
  );
}
