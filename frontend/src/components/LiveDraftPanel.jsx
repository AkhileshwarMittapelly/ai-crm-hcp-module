import React from "react";
import { useSelector } from "react-redux";

function Row({ label, value }) {
  const filled = value !== undefined && value !== null && value !== "" &&
    !(Array.isArray(value) && value.length === 0);
  return (
    <div className={`draft-row ${filled ? "is-filled" : "is-empty"}`}>
      <span className="draft-row__label">{label}</span>
      <span className="draft-row__value">
        {filled ? (Array.isArray(value) ? value.join(", ") : String(value)) : "—"}
      </span>
    </div>
  );
}

export default function LiveDraftPanel() {
  const mode = useSelector((s) => s.interaction.mode);
  const form = useSelector((s) => s.interaction.form);
  const chat = useSelector((s) => s.chat);

  const isChat = mode === "conversational";
  const extracted = isChat ? chat.extractedFields : null;

  const hcpName = isChat ? extracted?.hcp_name : form.hcp?.full_name;
  const interactionType = isChat ? extracted?.interaction_type : form.interaction_type;
  const occurredAt = isChat ? extracted?.occurred_at : form.occurred_at;
  const topics = isChat ? extracted?.key_topics : form.key_topics;
  const sentiment = isChat ? extracted?.sentiment : form.sentiment;
  const products = isChat
    ? (extracted?.products_discussed || []).map((p) => p.name)
    : form.products.map((p) => p.name).filter(Boolean);

  return (
    <aside className="live-draft">
      <div className="live-draft__header">
        <span className="live-draft__eyebrow">Living record</span>
        <h4>What we'll save</h4>
      </div>

      <Row label="HCP" value={hcpName} />
      <Row label="Type" value={interactionType} />
      <Row label="When" value={occurredAt} />
      <Row label="Topics" value={topics} />
      <Row label="Products" value={products} />
      <Row label="Sentiment" value={sentiment} />

      {isChat && chat.missingFields?.length > 0 && (
        <p className="live-draft__hint">
          Still need: {chat.missingFields.join(", ")}
        </p>
      )}

      {isChat && chat.draftInteraction && (
        <div className="live-draft__ai-block">
          <p className="live-draft__eyebrow">AI summary</p>
          <p>{chat.draftInteraction.discussion_summary}</p>
          <p className="live-draft__eyebrow">Suggested next step</p>
          <p>{chat.draftInteraction.next_best_action}</p>
          {chat.draftInteraction.compliance_flag && (
            <p className="live-draft__compliance-flag">
              ⚠ Flagged for compliance review: {chat.draftInteraction.compliance_notes}
            </p>
          )}
        </div>
      )}
    </aside>
  );
}
