export interface TripRequest {
  destination: string;
  departure_date: string;
  return_date: string;
  travelers: number;
  budget: number;
  currency: string;
  interests: string[];
  accommodation_preference?: string;
  travel_style?: string;
  dietary_preferences?: string;
  transportation_preferences?: string;
  additional_instructions?: string;
}

export interface TripSummary {
  id: string;
  destination: string;
  departure_date: string;
  return_date: string;
  travelers: number;
  budget: number;
  currency: string;
  status: string;
  created_at: string;
}

export interface AgentStatus {
  trip_id: string;
  status: string;
  agents: Record<string, string>;
  error?: string;
}
