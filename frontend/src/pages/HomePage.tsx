import { ArrowRight, BedDouble, Bot, CalendarDays, Globe2, Map, ShieldCheck } from "lucide-react";
import { Link } from "react-router-dom";

export default function HomePage() {
  return (
    <main>
      <section className="hero">
        <div className="hero-copy">
          <span className="eyebrow"><Bot size={15} /> AI-powered journey planning</span>
          <h1>Plan less.<br /><em>Experience more.</em></h1>
          <p>TravelMind coordinates specialist AI agents to shape a personalized itinerary around your time, interests, and budget.</p>
          <Link className="primary" to="/create">Plan my trip <ArrowRight size={18} /></Link>
        </div>
        <div className="hero-art">
          <div className="sun" />
          <div className="mountains" />
          <div className="floating-card card-one"><Map size={18} /><span><b>Smart itinerary</b><small>Designed around you</small></span></div>
          <div className="floating-card card-two"><BedDouble size={18} /><span><b>Stay options</b><small>Matched to your budget</small></span></div>
        </div>
      </section>

      <section className="destinations">
        <div className="section-heading"><div><span>Discover</span><h2>Popular destinations</h2></div></div>
        <div className="destination-grid">
          {[
            ["Rome", "History & culture", "https://images.unsplash.com/photo-1552832230-c0197dd311b5?auto=format&fit=crop&w=900&q=80"],
            ["Kyoto", "Tradition & calm", "https://images.unsplash.com/photo-1493976040374-85c8e12f0c0e?auto=format&fit=crop&w=900&q=80"],
            ["Santorini", "Views & food", "https://images.unsplash.com/photo-1570077188670-e3a8d69ac5ff?auto=format&fit=crop&w=900&q=80"],
          ].map(([name, label, image]) => (
            <Link to="/create" className="destination-card" key={name} style={{ backgroundImage: `linear-gradient(0deg, rgba(8,31,23,.78), transparent 70%), url(${image})` }}>
              <div><small>{label}</small><h3>{name}</h3></div>
            </Link>
          ))}
        </div>
      </section>

      <section className="features">
        <article><CalendarDays /><h3>Day-by-day</h3><p>Realistic itineraries organized around your pace.</p></article>
        <article><Globe2 /><h3>Local insights</h3><p>Culture, neighborhoods, landmarks, and hidden gems.</p></article>
        <article><ShieldCheck /><h3>Budget aware</h3><p>Clear estimates and practical money-saving options.</p></article>
      </section>
    </main>
  );
}
