import { useEffect, useRef, useState } from "react";
import Dashboard from "../Dashboard";

const steps = [
  { route: "dashboard", selector: '[data-walkthrough="create-group"]', title: "Create a group", text: "Start here to create a CircleUp group. The walkthrough will not create anything.", demo: "Create Group" },
  { route: "groups", selector: '[data-walkthrough="open-group-chat"]', title: "Open a group chat", text: "Use Open Group Chat to enter the selected group's conversation.", demo: "Open Group Chat" },
  { route: "groups", selector: '[data-walkthrough="member-message"]', title: "Message a member", text: "Every group member has a Message button for a private conversation.", demo: "Message" },
  { route: "chat", selector: '[data-walkthrough="direct-chat"]', title: "Open a direct chat", text: "Choose a direct conversation from the conversation list.", demo: "Direct Chat", chatId: "chat-asha" },
  { route: "chat", selector: '[data-walkthrough="group-chat-send"]', title: "Send a group message", text: "Type in the composer and press Enter. Shift+Enter adds a new line.", demo: "Send", chatId: "chat-weekend" },
  { route: "photos", selector: '[data-walkthrough="upload-photos"]', title: "Upload photos", text: "Upload Photos opens the shared group album picker.", demo: "Upload Photos" },
  { route: "expenses", selector: '[data-walkthrough="add-expense"]', title: "Add an expense", text: "Add Expense opens the split form. This demo does not save anything.", demo: "Add Expense" },
  { route: "events", selector: '[data-walkthrough="rsvp"]', title: "Choose an RSVP", text: "Yes, No and Maybe update the event response.", demo: "RSVP" },
  { route: "location", selector: '[data-walkthrough="location-controls"]', title: "Location sharing", text: "The controls demonstrate one-time and temporary location sharing.", demo: "Share Location" },
  { route: "calls", selector: '[data-walkthrough="join-call"]', title: "Join a call", text: "Join Call demonstrates the simulated audio/video controls.", demo: "Join Call" },
  { route: "profile", selector: '[data-walkthrough="edit-profile"]', title: "Edit your profile", text: "Edit Profile opens the name and picture controls.", demo: "Edit Profile" },
];

export default function GuidedWalkthrough({ onFinish, onSkip }) {
  const [stepIndex, setStepIndex] = useState(0);
  const [paused, setPaused] = useState(false);
  const [pointer, setPointer] = useState({ left: "76%", top: "78%" });
  const [spotlight, setSpotlight] = useState(null);
  const [cardPosition, setCardPosition] = useState({ top: "20%", left: "68%" });
  const [clicking, setClicking] = useState(false);
  const targetRef = useRef(null);
  const step = steps[stepIndex];

  useEffect(() => {
    let moveTimer;
    let clickTimer;
    const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

    function positionTarget() {
      targetRef.current?.classList.remove("walkthrough-highlight");
      const target = document.querySelector(step.selector);
      targetRef.current = target;
      if (!target) {
        setSpotlight(null);
        return;
      }

      target.scrollIntoView({ behavior: reducedMotion ? "auto" : "smooth", block: "center" });
      const rect = target.getBoundingClientRect();
      setSpotlight({ left: rect.left - 8, top: rect.top - 8, width: rect.width + 16, height: rect.height + 16 });
      setCardPosition({
        left: rect.left > window.innerWidth * 0.55
          ? Math.max(16, rect.left - 330)
          : Math.max(16, Math.min(window.innerWidth - 326, rect.right + 18)),
        top: Math.max(92, Math.min(window.innerHeight - 230, rect.top)),
      });
      target.classList.add("walkthrough-highlight");
      setPointer({ left: `${rect.left + rect.width / 2}px`, top: `${rect.top + rect.height / 2}px` });
      if (!paused) {
        clickTimer = window.setTimeout(() => setClicking(true), reducedMotion ? 80 : 900);
      }
    }

    moveTimer = window.setTimeout(() => {
      setPointer({ left: "76%", top: "78%" });
      setClicking(false);
      positionTarget();
    }, reducedMotion ? 0 : 420);

    return () => {
      window.clearTimeout(moveTimer);
      window.clearTimeout(clickTimer);
      targetRef.current?.classList.remove("walkthrough-highlight");
    };
  }, [step, paused]);

  function next() {
    if (stepIndex === steps.length - 1) onFinish();
    else setStepIndex((current) => current + 1);
  }

  function back() {
    setStepIndex((current) => Math.max(0, current - 1));
  }

  return (
    <div className={`guided-walkthrough ${paused ? "guided-walkthrough--paused" : ""}`}>
      <Dashboard forcedPage={step.route} forcedChatId={step.chatId} />
      {spotlight && (
        <span className="walkthrough-spotlight" style={spotlight} aria-hidden="true" />
      )}
      <span
        className={`walkthrough-pointer ${clicking ? "walkthrough-pointer--clicking" : ""}`}
        style={pointer}
        aria-hidden="true"
      >
        <i />
      </span>
      <section className="walkthrough-card" style={cardPosition} aria-live="polite">
        <p className="eyebrow">CircleUp walkthrough · {stepIndex + 1} of {steps.length}</p>
        <h2>{step.title}</h2>
        <p>{step.text}</p>
        <div className="walkthrough-demo"><span>Demo interaction</span><strong>{step.demo}</strong></div>
        <div className="walkthrough-progress">
          {steps.map((item, index) => <span className={index === stepIndex ? "progress-active" : ""} key={item.title} />)}
        </div>
        <div className="walkthrough-controls">
          <button className="secondary-button" type="button" onClick={onSkip}>Skip</button>
          <button className="secondary-button" type="button" onClick={onSkip}>Exit</button>
          <button className="secondary-button" type="button" onClick={() => setPaused((value) => !value)}>{paused ? "Resume" : "Pause"}</button>
          <button className="secondary-button" type="button" onClick={back} disabled={stepIndex === 0}>Back</button>
          <button type="button" onClick={next}>{stepIndex === steps.length - 1 ? "Finish" : "Next"}</button>
        </div>
      </section>
    </div>
  );
}
