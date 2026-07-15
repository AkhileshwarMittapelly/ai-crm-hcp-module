import { createAsyncThunk, createSlice } from "@reduxjs/toolkit";
import { createChatSession, sendChatMessage, submitDraftInteraction } from "../api/interactionApi";

export const startChatSession = createAsyncThunk("chat/start", async (hcpId) => {
  return await createChatSession(hcpId);
});

export const sendMessage = createAsyncThunk(
  "chat/sendMessage",
  async ({ sessionId, content }, { rejectWithValue }) => {
    try {
      return await sendChatMessage(sessionId, content);
    } catch (err) {
      return rejectWithValue(err?.response?.data?.detail ?? "Message failed to send.");
    }
  }
);

export const confirmDraft = createAsyncThunk("chat/confirmDraft", async (interactionId) => {
  return await submitDraftInteraction(interactionId);
});

const chatSlice = createSlice({
  name: "chat",
  initialState: {
    sessionId: null,
    messages: [], // { role, content }
    extractedFields: {},
    missingFields: [],
    isComplete: false,
    draftInteraction: null,
    status: "idle", // idle | loading | error
    error: null,
    confirmStatus: "idle",
  },
  reducers: {
    resetChat(state) {
      Object.assign(state, {
        sessionId: null,
        messages: [],
        extractedFields: {},
        missingFields: [],
        isComplete: false,
        draftInteraction: null,
        status: "idle",
        error: null,
        confirmStatus: "idle",
      });
    },
  },
  extraReducers: (builder) => {
    builder
      .addCase(startChatSession.fulfilled, (state, action) => {
        state.sessionId = action.payload.session_id;
        state.messages = [{ role: "assistant", content: action.payload.assistant_message }];
      })
      .addCase(sendMessage.pending, (state, action) => {
        state.status = "loading";
        state.error = null;
        state.messages.push({ role: "user", content: action.meta.arg.content });
      })
      .addCase(sendMessage.fulfilled, (state, action) => {
        state.status = "idle";
        state.messages.push({ role: "assistant", content: action.payload.assistant_message });
        state.extractedFields = action.payload.extracted_fields;
        state.missingFields = action.payload.missing_fields;
        state.isComplete = action.payload.is_complete;
        state.draftInteraction = action.payload.draft_interaction;
      })
      .addCase(sendMessage.rejected, (state, action) => {
        state.status = "error";
        state.error = action.payload;
      })
      .addCase(confirmDraft.pending, (state) => {
        state.confirmStatus = "loading";
      })
      .addCase(confirmDraft.fulfilled, (state, action) => {
        state.confirmStatus = "succeeded";
        state.draftInteraction = action.payload;
      });
  },
});

export const { resetChat } = chatSlice.actions;
export default chatSlice.reducer;
