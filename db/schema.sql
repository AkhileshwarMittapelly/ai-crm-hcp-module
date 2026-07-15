-- Reference schema (Postgres dialect). SQLAlchemy's Base.metadata.create_all()
-- generates this automatically on backend startup; this file is provided for
-- manual review / MySQL adaptation (swap UUID -> CHAR(36), TIMESTAMPTZ -> DATETIME).

CREATE TABLE users (
    id UUID PRIMARY KEY,
    full_name VARCHAR(120) NOT NULL,
    email VARCHAR(160) UNIQUE NOT NULL,
    role VARCHAR(60) DEFAULT 'field_rep',
    territory VARCHAR(120),
    created_at TIMESTAMPTZ DEFAULT now()
);

CREATE TABLE hcps (
    id UUID PRIMARY KEY,
    full_name VARCHAR(160) NOT NULL,
    npi_number VARCHAR(20) UNIQUE,
    specialty VARCHAR(120),
    institution VARCHAR(200),
    tier VARCHAR(20),
    email VARCHAR(160),
    phone VARCHAR(40),
    preferred_channel VARCHAR(40),
    created_at TIMESTAMPTZ DEFAULT now()
);

CREATE TABLE products (
    id UUID PRIMARY KEY,
    name VARCHAR(160) UNIQUE NOT NULL,
    category VARCHAR(80),
    indication VARCHAR(160)
);

CREATE TABLE interactions (
    id UUID PRIMARY KEY,
    hcp_id UUID REFERENCES hcps(id),
    rep_id UUID NOT NULL REFERENCES users(id),
    log_mode VARCHAR(20) NOT NULL,
    interaction_type VARCHAR(30) NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'draft',
    occurred_at TIMESTAMPTZ NOT NULL,
    duration_minutes INTEGER,
    location VARCHAR(200),
    key_topics TEXT,
    discussion_summary TEXT,
    sentiment VARCHAR(20),
    samples_distributed TEXT,
    materials_shared TEXT,
    follow_up_required BOOLEAN DEFAULT FALSE,
    follow_up_notes TEXT,
    next_best_action TEXT,
    consent_captured BOOLEAN DEFAULT FALSE,
    compliance_flag BOOLEAN DEFAULT FALSE,
    compliance_notes TEXT,
    raw_transcript TEXT,
    ai_confidence FLOAT,
    created_at TIMESTAMPTZ DEFAULT now(),
    updated_at TIMESTAMPTZ DEFAULT now()
);

CREATE TABLE interaction_products (
    id UUID PRIMARY KEY,
    interaction_id UUID NOT NULL REFERENCES interactions(id),
    product_id UUID NOT NULL REFERENCES products(id),
    notes TEXT,
    hcp_reaction VARCHAR(20)
);

CREATE TABLE chat_sessions (
    id UUID PRIMARY KEY,
    rep_id UUID NOT NULL REFERENCES users(id),
    hcp_id UUID REFERENCES hcps(id),
    interaction_id UUID REFERENCES interactions(id),
    is_complete BOOLEAN DEFAULT FALSE,
    extracted_state TEXT,
    created_at TIMESTAMPTZ DEFAULT now()
);

CREATE TABLE chat_messages (
    id UUID PRIMARY KEY,
    session_id UUID NOT NULL REFERENCES chat_sessions(id),
    role VARCHAR(20) NOT NULL,
    content TEXT NOT NULL,
    created_at TIMESTAMPTZ DEFAULT now()
);

-- Seed a couple of sample HCPs / products for local testing
INSERT INTO products (id, name, category, indication) VALUES
  (gen_random_uuid(), 'Cardiozin 10mg', 'Cardiology', 'Hypertension'),
  (gen_random_uuid(), 'Neurolex XR', 'Neurology', 'Migraine prevention');
