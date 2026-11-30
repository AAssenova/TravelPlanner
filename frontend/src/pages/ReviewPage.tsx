import { FormEvent, useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { Check, LoaderCircle, MessageSquareText, X } from "lucide-react";
import { getResults, reviewTrip } from "../api";

export default function ReviewPage() {
  const { id } = useParams();
  const navigate = useNavigate();
  const [draft, setDraft] = useState<any>(null);
  const [feedback, setFeedback] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (!id) return;
    getResults(id)
      .then((result) => setDraft(result.final_plan))
      .catch((err) => setError(err?.response?.data?.detail || "Could not load the draft itinerary."));
  }, [id]);

  const submit = async (decision: "approve" | "revise" | "reject") => {
    if (!id) return;
    setBusy(true);
    setError("");
    try {
      const result = await reviewTrip(id, {
        decision,
        feedback: decision === "revise" ? feedback.trim() : undefined,
      });
      if (result.status === "awaiting_review") {
        setDraft(result.draft);
        setFeedback("");
      } else if (decision === "approve") {
        navigate(`/results/${id}`);
      } else {
        navigate("/trips");
      }
    } catch (err: any) {
      setError(err?.response?.data?.detail || "Could not submit your review.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <main className="review-shell">
      <section className="review-heading">
        <span className="eyebrow"><MessageSquareText size={15} /> Human review checkpoint</span>
        <h1>Review your trip draft</h1>
        <p>The planning graph is paused here. Approve the plan, request changes with feedback, or reject it.</p>
      </section>
      {!draft && !error && <div className="chat-loading"><LoaderCircle size={17} className="spin" /> Loading draft…</div>}
      {draft && (
        <section className="review-card">
          <h2>{draft.title || "Draft travel plan"}</h2>
          {draft.summary && <p className="review-summary">{draft.summary}</p>}
          {draft._data_status && <div className="data-note">{draft._data_status}</div>}
          <details>
            <summary>View full draft</summary>
            <pre className="plan-json">{JSON.stringify(draft, null, 2)}</pre>
          </details>
          <form onSubmit={(event: FormEvent) => { event.preventDefault(); void submit("revise"); }}>
            <label htmlFor="review-feedback">What would you like changed?</label>
            <textarea
              id="review-feedback"
              value={feedback}
              onChange={(event) => setFeedback(event.target.value)}
              placeholder="For example: lower the accommodation budget and make the schedule more relaxed."
              rows={3}
            />
            <div className="review-actions">
              <button type="button" className="secondary reject" disabled={busy} onClick={() => void submit("reject")}><X size={16} /> Reject</button>
              <button type="submit" className="secondary" disabled={busy || !feedback.trim()}><MessageSquareText size={16} /> Revise with feedback</button>
              <button type="button" className="primary" disabled={busy} onClick={() => void submit("approve")}><Check size={16} /> Approve plan</button>
            </div>
          </form>
        </section>
      )}
      {busy && <div className="chat-loading"><LoaderCircle size={17} className="spin" /> Resuming the planning graph…</div>}
      {error && <div className="error">{error}</div>}
    </main>
  );
}
