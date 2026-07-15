import { apiClient } from "./client";

export async function searchHCPs(query) {
  const { data } = await apiClient.get("/hcps", { params: { q: query } });
  return data;
}

export async function createInteraction(payload) {
  const { data } = await apiClient.post("/interactions", payload);
  return data;
}

export async function submitDraftInteraction(interactionId) {
  const { data } = await apiClient.patch(`/interactions/${interactionId}/submit`);
  return data;
}

export async function createChatSession(hcpId) {
  const { data } = await apiClient.post("/chat/sessions", { hcp_id: hcpId ?? null });
  return data;
}

export async function sendChatMessage(sessionId, content) {
  const { data } = await apiClient.post(`/chat/sessions/${sessionId}/messages`, { content });
  return data;
}
