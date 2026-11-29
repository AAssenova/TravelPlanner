import axios from "axios";
import type { AgentStatus, TripRequest, TripSummary } from "./types";

const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || "",
});

export async function createTrip(payload: TripRequest): Promise<TripSummary> {
  const { data } = await api.post("/api/trips", payload);
  return data;
}

export async function getTrips(): Promise<TripSummary[]> {
  const { data } = await api.get("/api/trips");
  return data;
}

export async function getTrip(id: string): Promise<TripSummary> {
  const { data } = await api.get(`/api/trips/${id}`);
  return data;
}

export async function getStatus(id: string): Promise<AgentStatus> {
  const { data } = await api.get(`/api/trips/${id}/status`);
  return data;
}

export async function getResults(id: string): Promise<{ trip: TripSummary; final_plan: any; agent_results: any[] }> {
  const { data } = await api.get(`/api/trips/${id}/results`);
  return data;
}

export async function deleteTrip(id: string): Promise<void> {
  await api.delete(`/api/trips/${id}`);
}
