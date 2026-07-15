import axios from "axios";

// In a real deployment the rep's id would come from an auth token/session.
// For this reference build we stub it as a fixed demo user header.
const DEMO_REP_ID = "11111111-1111-1111-1111-111111111111";

export const apiClient = axios.create({
  baseURL: "/api/v1",
  headers: {
    "Content-Type": "application/json",
    "X-User-Id": DEMO_REP_ID,
  },
});
