import { useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { Check, Circle, LoaderCircle, MapPin, Search, BedDouble, Route, WalletCards, Bot } from "lucide-react";
import { getStatus } from "../api";
import type { AgentStatus } from "../types";

const agents = [
  ["Destination Research Agent", "Exploring attractions and local culture", Search],
  ["Accommodation Agent", "Matching stays to your preferences", BedDouble],
  ["Activities and Itinerary Agent", "Building a realistic daily itinerary", Route],
  ["Budget Optimization Agent", "Checking costs and alternatives", WalletCards],
  ["Travel Coordinator Agent", "Validating and combining all outputs", Bot],
] as const;

export default function ProgressPage() {
  const { id } = useParams();
  const navigate = useNavigate();
  const [status, setStatus] = useState<AgentStatus | null>(null);

  useEffect(() => {
    if (!id) return;
    let stopped = false;
    const poll = async () => {
      try {
        const next = await getStatus(id);
        if (!stopped) setStatus(next);
        if (next.status === "awaiting_review") {
          navigate(`/review/${id}`);
        } else if (next.status === "completed") {
          setTimeout(() => navigate(`/results/${id}`), 700);
        } else if (next.status !== "failed" && next.status !== "rejected") {
          setTimeout(poll, 1200);
        }
      } catch {
        if (!stopped) setTimeout(poll, 2000);
      }
    };
    poll();
    return () => { stopped = true; };
  }, [id, navigate]);

  return (
    <main className="progress-shell">
      <div className="progress-head">
        <span className="eyebrow"><LoaderCircle size={15} className="spin" /> Live planning</span>
        <h1>Our team is planning<br />your journey</h1>
        <p>Five specialist agents are sharing results through the workflow.</p>
      </div>
      <div className="agent-grid">
        {agents.map(([name, description, Icon]) => {
          const state = status?.agents[name] || (name === "Travel Coordinator Agent" ? "Running" : "Waiting");
          return (
            <article className={`agent-card ${state.toLowerCase()}`} key={name}>
              <div className="agent-icon"><Icon size={22} /></div>
              <div><h3>{name}</h3><p>{description}</p></div>
              <div className="agent-status">
                {state === "Completed" ? <Check size={17} /> : state === "Running" ? <LoaderCircle size={17} className="spin" /> : <Circle size={17} />}
                {state}
              </div>
            </article>
          );
        })}
      </div>
      {status?.error && <div className="error">{status.error}</div>}
    </main>
  );
}
