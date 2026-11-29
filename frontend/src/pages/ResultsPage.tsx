import { useEffect, useState } from "react";
import { useParams, Link } from "react-router-dom";
import { BedDouble, CalendarDays, CircleDollarSign, MapPin, Utensils, WalletCards } from "lucide-react";
import { getResults } from "../api";

export default function ResultsPage() {
  const { id } = useParams();
  const [data, setData] = useState<any>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    if (id) getResults(id).then(setData).catch(() => setError("The travel plan could not be loaded."));
  }, [id]);

  if (error) return <main className="page-shell"><div className="error">{error}</div></main>;
  if (!data) return <main className="page-shell">Loading travel plan...</main>;

  const plan = data.final_plan || {};
  const destination = plan.destination || {};
  const accommodation = plan.accommodation || {};
  const itinerary = plan.itinerary || {};
  const budget = plan.budget || {};
  const trip = data.trip;
  const mapsUrl = `https://www.openstreetmap.org/search?query=${encodeURIComponent(trip.destination)}`;

  return (
    <main className="results-shell">
      <section className="results-hero">
        <div>
          <span className="eyebrow">Your travel plan</span>
          <h1>{trip.destination}</h1>
          <p><CalendarDays size={16} /> {trip.departure_date} — {trip.return_date} · {trip.travelers} traveler{trip.travelers > 1 ? "s" : ""}</p>
        </div>
        <a className="secondary" href={mapsUrl} target="_blank" rel="noreferrer"><MapPin size={17} /> View on map</a>
      </section>

      <div className="data-note">{plan._data_status || "Agent-generated plan"}</div>

      <section className="result-grid">
        <article className="result-card wide">
          <div className="card-title"><MapPin /><h2>Destination overview</h2></div>
          <p>{destination.overview}</p>
          <div className="tag-list">{destination.neighborhoods?.map((item: string) => <span key={item}>{item}</span>)}</div>
          {destination.attractions?.length > 0 && <div className="mini-list">{destination.attractions.map((item: any, index: number) => <div key={index}><b>{item.name}</b><span>{item.description}</span></div>)}</div>}
        </article>

        <article className="result-card">
          <div className="card-title"><BedDouble /><h2>Accommodation</h2></div>
          {(accommodation.options || []).map((option: any, index: number) => (
            <div className="stay" key={index}>
              <div><b>{option.name}</b><strong>{trip.currency} {option.estimated_nightly_price}/night</strong></div>
              <small>{option.suitable_for}</small>
              <div className="pros"><span>+ {option.advantages?.join(" · ")}</span><span>- {option.disadvantages?.join(" · ")}</span></div>
            </div>
          ))}
        </article>

        <article className="result-card wide itinerary">
          <div className="card-title"><CalendarDays /><h2>Daily itinerary</h2></div>
          {(itinerary.days || []).map((day: any) => (
            <div className="day" key={day.day}>
              <div className="day-number">{day.day}</div>
              <div className="day-content">
                <b>{day.date}</b>
                <div className="day-slots"><span><small>Morning</small>{day.morning}</span><span><small>Afternoon</small>{day.afternoon}</span><span><small>Evening</small>{day.evening}</span></div>
              </div>
            </div>
          ))}
        </article>

        <article className="result-card">
          <div className="card-title"><WalletCards /><h2>Budget breakdown</h2></div>
          {budget && (
            <div className="budget-list">
              {[
                ["Accommodation", budget.accommodation],
                ["Transportation", budget.transportation],
                ["Food", budget.food],
                ["Activities", budget.activities],
                ["Other", budget.other],
              ].map(([label, amount]) => <div key={String(label)}><span>{label}</span><b>{trip.currency} {amount}</b></div>)}
              <div className="budget-total"><span>Estimated total</span><b>{trip.currency} {budget.total_estimated}</b></div>
              <small>Budget status: {budget.budget_status?.replace("_", " ")}</small>
            </div>
          )}
        </article>

        <article className="result-card">
          <div className="card-title"><Utensils /><h2>Dining suggestions</h2></div>
          {(plan.restaurants || []).map((restaurant: any, index: number) => (
            <div className="restaurant" key={index}><b>{restaurant.name}</b><span>{restaurant.style}</span></div>
          ))}
        </article>

        <article className="result-card">
          <div className="card-title"><CircleDollarSign /><h2>Save money</h2></div>
          <ul>{(budget.optimization_suggestions || plan.tips || []).map((item: string, index: number) => <li key={index}>{item}</li>)}</ul>
        </article>
      </section>
      <div className="results-actions"><Link className="secondary" to="/trips">My trips</Link><Link className="primary" to="/create">Plan another trip</Link></div>
    </main>
  );
}
