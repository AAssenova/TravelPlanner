import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { CalendarDays, ChevronLeft, LoaderCircle, Sparkles } from "lucide-react";
import { createTrip } from "../api";
import type { TripRequest } from "../types";

const interests = ["History", "Food", "Architecture", "Walking", "Nature", "Museums", "Nightlife", "Shopping"];

export default function CreateTripPage() {
  const navigate = useNavigate();
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [selectedInterests, setSelectedInterests] = useState(["History", "Food"]);
  const [form, setForm] = useState<TripRequest>({
    destination: "",
    departure_date: "",
    return_date: "",
    travelers: 2,
    budget: 600,
    currency: "EUR",
    interests: [],
  });

  const update = (field: keyof TripRequest, value: string | number) => setForm({ ...form, [field]: value });
  const toggleInterest = (interest: string) => setSelectedInterests((items) =>
    items.includes(interest) ? items.filter((item) => item !== interest) : [...items, interest],
  );

  const submit = async (event: React.FormEvent) => {
    event.preventDefault();
    setError("");
    setLoading(true);
    try {
      const trip = await createTrip({ ...form, interests: selectedInterests });
      navigate(`/progress/${trip.id}`);
    } catch (err: any) {
      setError(err?.response?.data?.detail || "Could not start the travel planner.");
      setLoading(false);
    }
  };

  return (
    <main className="page-shell">
      <button className="back-link" onClick={() => navigate(-1)}><ChevronLeft size={16} /> Back</button>
      <div className="form-heading">
        <span className="eyebrow"><Sparkles size={15} /> New journey</span>
        <h1>Where would you<br />like to go?</h1>
        <p>Tell us the essentials. Your specialist agents will handle the rest.</p>
      </div>
      <form className="trip-form" onSubmit={submit}>
        <div className="form-section">
          <div className="section-number">01</div>
          <div className="section-fields">
            <label>Destination<input required placeholder="Rome, Italy" value={form.destination} onChange={(e) => update("destination", e.target.value)} /></label>
            <div className="field-grid">
              <label><span><CalendarDays size={15} /> Departure</span><input required type="date" value={form.departure_date} onChange={(e) => update("departure_date", e.target.value)} /></label>
              <label><span><CalendarDays size={15} /> Return</span><input required type="date" value={form.return_date} onChange={(e) => update("return_date", e.target.value)} /></label>
            </div>
          </div>
        </div>
        <div className="form-section">
          <div className="section-number">02</div>
          <div className="section-fields">
            <div className="field-grid">
              <label>Travelers<input required type="number" min="1" max="50" value={form.travelers} onChange={(e) => update("travelers", Number(e.target.value))} /></label>
              <label>Currency<select value={form.currency} onChange={(e) => update("currency", e.target.value)}><option>EUR</option><option>USD</option><option>GBP</option></select></label>
            </div>
            <label>Total trip budget<input required type="number" min="1" value={form.budget} onChange={(e) => update("budget", Number(e.target.value))} /></label>
          </div>
        </div>
        <div className="form-section">
          <div className="section-number">03</div>
          <div className="section-fields">
            <span className="label">Interests</span>
            <div className="chips">{interests.map((interest) => <button type="button" key={interest} className={selectedInterests.includes(interest) ? "chip active" : "chip"} onClick={() => toggleInterest(interest)}>{interest}</button>)}</div>
            <div className="field-grid">
              <label>Accommodation<select value={form.accommodation_preference || ""} onChange={(e) => update("accommodation_preference", e.target.value)}><option value="">Any</option><option>Budget hotel</option><option>Mid-range hotel</option><option>Apartment</option><option>Boutique hotel</option></select></label>
              <label>Travel style<select value={form.travel_style || ""} onChange={(e) => update("travel_style", e.target.value)}><option value="">Balanced</option><option>Relaxed</option><option>Packed</option><option>Adventure</option></select></label>
            </div>
            <label>Dietary preferences<input placeholder="Vegetarian, allergies..." value={form.dietary_preferences || ""} onChange={(e) => update("dietary_preferences", e.target.value)} /></label>
            <label>Additional instructions<textarea placeholder="Anything else the team should know?" value={form.additional_instructions || ""} onChange={(e) => update("additional_instructions", e.target.value)} /></label>
          </div>
        </div>
        {error && <div className="error">{error}</div>}
        <button className="primary generate" disabled={loading}>{loading ? <><LoaderCircle className="spin" size={18} /> Starting agents</> : <>Generate travel plan <Sparkles size={18} /></>}</button>
      </form>
    </main>
  );
}
