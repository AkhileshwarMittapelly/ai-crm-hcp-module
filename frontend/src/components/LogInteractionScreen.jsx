import React from "react";
import { useSelector } from "react-redux";
import ModeToggle from "./ModeToggle.jsx";
import StructuredForm from "./StructuredForm.jsx";
import ChatInterface from "./ChatInterface.jsx";
import LiveDraftPanel from "./LiveDraftPanel.jsx";

export default function LogInteractionScreen() {
  const mode = useSelector((s) => s.interaction.mode);

  return (
    <div className="log-screen">
      <div className="log-screen__primary">
        <div className="log-screen__title-row">
          <h1>Log an interaction</h1>
          <ModeToggle />
        </div>
        <div className="log-screen__body">
          {mode === "structured_form" ? <StructuredForm /> : <ChatInterface />}
        </div>
      </div>
      <LiveDraftPanel />
    </div>
  );
}
