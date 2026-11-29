import { NavLink, Route, Routes } from "react-router-dom";
import { Plane } from "lucide-react";
import HomePage from "./pages/HomePage";
import CreateTripPage from "./pages/CreateTripPage";
import ProgressPage from "./pages/ProgressPage";
import ResultsPage from "./pages/ResultsPage";
import MyTripsPage from "./pages/MyTripsPage";

export default function App() {
  return (
    <>
      <header className="nav">
        <NavLink to="/" className="brand"><span className="brand-mark"><Plane size={20} /></span> TravelMind <b>AI</b></NavLink>
        <nav>
          <NavLink to="/">Home</NavLink>
          <NavLink to="/create">Plan a trip</NavLink>
          <NavLink to="/trips">My trips</NavLink>
        </nav>
      </header>
      <Routes>
        <Route path="/" element={<HomePage />} />
        <Route path="/create" element={<CreateTripPage />} />
        <Route path="/progress/:id" element={<ProgressPage />} />
        <Route path="/results/:id" element={<ResultsPage />} />
        <Route path="/trips" element={<MyTripsPage />} />
      </Routes>
    </>
  );
}
