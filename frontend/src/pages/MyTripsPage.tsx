import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { CalendarDays, MapPin, Trash2 } from "lucide-react";
import { deleteTrip, getTrips } from "../api";
import type { TripSummary } from "../types";

export default function MyTripsPage() {
  const [trips, setTrips] = useState<TripSummary[]>([]);

  const load = () => getTrips().then(setTrips);
  useEffect(() => { load(); }, []);

  const remove = async (id: string) => {
    await deleteTrip(id);
    load();
  };

  return (
    <main className="page-shell trips-page">
      <div className="form-heading"><span className="eyebrow">Saved journeys</span><h1>My trips</h1></div>
      {trips.length === 0 ? (
        <div className="empty"><MapPin size={30} /><h2>No trips yet</h2><p>Start planning your next journey.</p><Link className="primary" to="/create">Plan a trip</Link></div>
      ) : (
        <div className="trip-list">
          {trips.map((trip) => (
            <article key={trip.id} className="trip-row">
              <div className="trip-destination"><span className="trip-pin"><MapPin /></span><div><b>{trip.destination}</b><small><CalendarDays size={13} /> {trip.departure_date} — {trip.return_date}</small></div></div>
              <div className="trip-budget"><small>Budget</small><b>{trip.currency} {trip.budget}</b></div>
              <span className={`status ${trip.status}`}>{trip.status.replace("_", " ")}</span>
              <div className="trip-actions">
                {trip.status === "completed" ? <Link className="secondary" to={`/results/${trip.id}`}>Open</Link> : null}
                {trip.status === "awaiting_review" ? <Link className="secondary" to={`/review/${trip.id}`}>Review draft</Link> : null}
                {trip.status === "planning" ? <Link className="secondary" to={`/progress/${trip.id}`}>View progress</Link> : null}
                <button className="icon-button" aria-label="Delete trip" onClick={() => remove(trip.id)}><Trash2 size={17} /></button>
              </div>
            </article>
          ))}
        </div>
      )}
    </main>
  );
}
