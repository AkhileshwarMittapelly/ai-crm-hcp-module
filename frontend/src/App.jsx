import React from "react";
import LogInteractionScreen from "./components/LogInteractionScreen.jsx";

export default function App() {
  return (
    <div className="app-shell">
      <header className="app-header">
        <div className="app-header__brand">
          <span className="app-header__mark">RxConnect</span>
          <span className="app-header__module">HCP Module</span>
        </div>
        <div className="app-header__user">Alex Rivera · Field Rep · Northeast Territory</div>
      </header>
      <main className="app-main">
        <LogInteractionScreen />
      </main>
    </div>
  );
}
