import { useState } from "react";
import { supportedLanguages } from "../i18n/languages";

export function LanguageSetup({ onComplete }) {
  const [language, setLanguage] = useState("en");
  return (
    <main className="onboarding-screen">
      <section className="onboarding-card">
        <span className="brand-mark">C</span>
        <p className="eyebrow">Welcome to CircleUp</p>
        <h1>Choose your language</h1>
        <p className="subtitle">You can change this any time in Settings.</p>
        <div className="language-grid">
          {supportedLanguages.map((item) => (
            <button className={language === item.code ? "language-choice language-choice--active" : "language-choice"} type="button" key={item.code} onClick={() => setLanguage(item.code)}>
              {item.label}
            </button>
          ))}
        </div>
        <button type="button" onClick={() => onComplete(language)}>Continue</button>
      </section>
    </main>
  );
}

export { default as Tutorial } from "./GuidedWalkthrough";
