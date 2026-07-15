"""
Populates the DB with a demo rep, a few HCPs, and products so the frontend
has something to search/select against out of the box.

Run with:  python -m scripts.seed_demo_data   (from backend/)
"""
from app.database import Base, SessionLocal, engine
from app.models import HCP, Product, User

DEMO_REP_ID = "11111111-1111-1111-1111-111111111111"


def run():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        if not db.query(User).filter(User.id == DEMO_REP_ID).first():
            db.add(User(id=DEMO_REP_ID, full_name="Alex Rivera", email="alex.rivera@example.com",
                        role="field_rep", territory="Northeast"))

        if db.query(HCP).count() == 0:
            db.add_all([
                HCP(full_name="Dr. Priya Patel", specialty="Cardiology",
                    institution="Boston Heart Institute", tier="A"),
                HCP(full_name="Dr. James Smith", specialty="Neurology",
                    institution="Riverside Medical Center", tier="B"),
                HCP(full_name="Dr. Maria Chen", specialty="Endocrinology",
                    institution="Lakeside Clinic", tier="A"),
            ])

        if db.query(Product).count() == 0:
            db.add_all([
                Product(name="Cardiozin 10mg", category="Cardiology", indication="Hypertension"),
                Product(name="Neurolex XR", category="Neurology", indication="Migraine prevention"),
                Product(name="Glucostat", category="Endocrinology", indication="Type 2 diabetes"),
            ])

        db.commit()
        print("Seed data inserted.")
    finally:
        db.close()


if __name__ == "__main__":
    run()
