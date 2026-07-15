import React, { useEffect, useRef, useState } from "react";
import { useDispatch, useSelector } from "react-redux";
import { confirmDraft, resetChat, sendMessage, startChatSession } from "../store/chatSlice";

export default function ChatInterface() {
  const dispatch = useDispatch();
  const { sessionId, messages, status, isComplete, draftInteraction, confirmStatus, error } =
    useSelector((s) => s.chat);
  const [input, setInput] = useState("");
  const scrollRef = useRef(null);

  useEffect(() => {
    if (!sessionId) dispatch(startChatSession(undefined));
  }, [sessionId, dispatch]);

  useEffect(() => {
    scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight, behavior: "smooth" });
  }, [messages]);

  const handleSend = (e) => {
    e.preventDefault();
    if (!input.trim() || status === "loading") return;
    dispatch(sendMessage({ sessionId, content: input.trim() }));
    setInput("");
  };

  if (confirmStatus === "succeeded") {
    return (
      <div className="success-panel">
        <h3>Interaction logged ✓</h3>
        <p>The AI-drafted record has been saved to the CRM.</p>
        <button className="btn btn--primary" onClick={() => dispatch(resetChat())}>
          Log another interaction
        </button>
      </div>
    );
  }

  return (
    <div className="chat-interface">
      <div className="chat-interface__messages" ref={scrollRef}>
        {messages.map((m, i) => (
          <div key={i} className={`chat-bubble chat-bubble--${m.role}`}>
            {m.content}
          </div>
        ))}
        {status === "loading" && (
          <div className="chat-bubble chat-bubble--assistant chat-bubble--typing">
            <span className="typing-dot" />
            <span className="typing-dot" />
            <span className="typing-dot" />
          </div>
        )}
      </div>

      {error && <p className="form-error">{error}</p>}

      {isComplete ? (
        <div className="chat-interface__confirm">
          <button
            className="btn btn--primary"
            disabled={confirmStatus === "loading"}
            onClick={() => dispatch(confirmDraft(draftInteraction.id))}
          >
            {confirmStatus === "loading" ? "Confirming…" : "Confirm & submit to CRM"}
          </button>
          <button className="btn btn--outline" onClick={() => dispatch(resetChat())}>
            Start over
          </button>
        </div>
      ) : (
        <form className="chat-interface__input-row" onSubmit={handleSend}>
          <input
            className="text-input"
            placeholder="Describe your visit… e.g. 'Saw Dr. Patel this morning for 20 min about Cardiozin'"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            disabled={!sessionId || status === "loading"}
          />
          <button type="submit" className="btn btn--primary" disabled={!sessionId || status === "loading"}>
            Send
          </button>
        </form>
      )}
    </div>
  );
}
