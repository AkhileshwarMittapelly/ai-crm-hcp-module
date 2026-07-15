import { createAsyncThunk, createSlice } from "@reduxjs/toolkit";
import { createInteraction } from "../api/interactionApi";

const emptyForm = {
  hcp: { id: "11111111-1111-1111-1111-111111111111", full_name: "Dr. Priya Nair", specialty: "Cardiology", institution: "Apollo Hospitals" },
  interaction_type: "in_person_visit",
  occurred_at: "",
  duration_minutes: "",
  location: "",
  key_topics: "",
  discussion_summary: "",
  sentiment: "neutral",
  products: [], // [{ product_id, name, notes, hcp_reaction }]
  samples_distributed: [], // [{ sku, qty }]
  materials_shared: [],
  follow_up_required: false,
  follow_up_notes: "",
  consent_captured: false,
};

export const submitStructuredInteraction = createAsyncThunk(
  "interaction/submitStructured",
  async (_, { getState, rejectWithValue }) => {
    const { form } = getState().interaction;
    if (!form.hcp) return rejectWithValue("Select an HCP before submitting.");
    try {
      return await createInteraction({
        hcp_id: form.hcp.id,
        interaction_type: form.interaction_type,
        occurred_at: new Date(form.occurred_at).toISOString(),
        duration_minutes: form.duration_minutes ? Number(form.duration_minutes) : null,
        location: form.location || null,
        key_topics: form.key_topics || null,
        discussion_summary: form.discussion_summary || null,
        sentiment: form.sentiment,
        samples_distributed: form.samples_distributed,
        materials_shared: form.materials_shared,
        follow_up_required: form.follow_up_required,
        follow_up_notes: form.follow_up_notes || null,
        consent_captured: form.consent_captured,
        products: form.products.map((p) => ({
          product_id: p.product_id,
          notes: p.notes,
          hcp_reaction: p.hcp_reaction,
        })),
      });
    } catch (err) {
      return rejectWithValue(err?.response?.data?.detail ?? "Failed to submit interaction.");
    }
  }
);

const interactionSlice = createSlice({
  name: "interaction",
  initialState: {
    mode: "structured_form", // "structured_form" | "conversational"
    form: emptyForm,
    submitStatus: "idle", // idle | loading | succeeded | failed
    submitError: null,
    lastSubmitted: null,
  },
  reducers: {
    setMode(state, action) {
      state.mode = action.payload;
    },
    updateField(state, action) {
      const { field, value } = action.payload;
      state.form[field] = value;
    },
    setHCP(state, action) {
      state.form.hcp = action.payload;
    },
    addProduct(state, action) {
      state.form.products.push(action.payload);
    },
    updateProduct(state, action) {
      const { index, field, value } = action.payload;
      state.form.products[index][field] = value;
    },
    removeProduct(state, action) {
      state.form.products.splice(action.payload, 1);
    },
    resetForm(state) {
      state.form = emptyForm;
      state.submitStatus = "idle";
      state.submitError = null;
    },
  },
  extraReducers: (builder) => {
    builder
      .addCase(submitStructuredInteraction.pending, (state) => {
        state.submitStatus = "loading";
        state.submitError = null;
      })
      .addCase(submitStructuredInteraction.fulfilled, (state, action) => {
        state.submitStatus = "succeeded";
        state.lastSubmitted = action.payload;
      })
      .addCase(submitStructuredInteraction.rejected, (state, action) => {
        state.submitStatus = "failed";
        state.submitError = action.payload;
      });
  },
});

export const { setMode, updateField, setHCP, addProduct, updateProduct, removeProduct, resetForm } =
  interactionSlice.actions;
export default interactionSlice.reducer;
