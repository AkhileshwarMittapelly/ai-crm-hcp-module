"""
One-off seed script: inserts a single demo HCP row so the frontend's
placeholder hcp_id has a matching record to resolve against.
"""
from app.database import SessionLocal, Base, engine
from app.models import HCP

Base.metadata.create_all(bind=engine)

DEMO_HCP_ID = "11111111-1111-1111-1111-111111111111"

db = SessionLocal()
try:
    existing = db.query(HCP).filter(HCP.id == DEMO_HCP_ID).first()
    if existing:
        print("Demo HCP already exists:", existing.full_name)
    else:
        hcp = HCP(id=DEMO_HCP_ID, full_name="Dr. Priya Nair")
        db.add(hcp)
        db.commit()
        print("Seeded demo HCP:", hcp.id)
finally:
    db.close()