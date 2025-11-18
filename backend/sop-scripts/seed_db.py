"""
Database seeding script
Creates sample data for development and testing

Usage:
    python scripts/seed_db.py
"""
import sys
from pathlib import Path
from datetime import datetime

# Add parent directory to path
sys.path.append(str(Path(__file__).parent.parent))

from app.core.database import SessionLocal, init_db
from app.models import User, Organization, Team, SOP
from passlib.context import CryptContext

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def seed_database():
    """Seed database with sample data"""
    db = SessionLocal()

    try:
        print("Seeding database...")

        # Create organization
        org = Organization(
            name="Rezo.ai",
            slug="rezo-ai",
            email="info@rezo.ai",
            plan="enterprise",
            is_active=True,
            max_users=100,
            max_sops=1000,
        )
        db.add(org)
        db.commit()
        db.refresh(org)
        print(f"✅ Created organization: {org.name}")

        # Create teams
        eng_team = Team(
            name="Engineering",
            description="Engineering team SOPs",
            organization_id=org.id,
        )
        sales_team = Team(
            name="Sales",
            description="Sales team SOPs",
            organization_id=org.id,
        )
        db.add_all([eng_team, sales_team])
        db.commit()
        db.refresh(eng_team)
        db.refresh(sales_team)
        print(f"✅ Created teams: {eng_team.name}, {sales_team.name}")

        # Create admin user
        admin = User(
            email="admin@rezo.ai",
            full_name="Admin User",
            hashed_password=pwd_context.hash("admin123"),
            is_active=True,
            is_verified=True,
            organization_id=org.id,
            team_id=eng_team.id,
            role="admin",
        )
        db.add(admin)
        db.commit()
        db.refresh(admin)
        print(f"✅ Created admin user: {admin.email}")

        # Create sample SOP
        sample_sop = SOP(
            title="How to Deploy with Docker",
            description="Step-by-step guide for deploying applications using Docker",
            content="<h1>Docker Deployment Guide</h1><p>This is a sample SOP...</p>",
            organization_id=org.id,
            team_id=eng_team.id,
            creator_id=admin.id,
            status="published",
            quality_score=0.92,
            quality_scores={
                "overall": 0.92,
                "completeness": {"score": 0.90, "weight": 0.30},
                "clarity": {"score": 0.95, "weight": 0.25},
                "actionability": {"score": 0.88, "weight": 0.20},
                "structure": {"score": 0.93, "weight": 0.15},
                "grammar": {"score": 0.94, "weight": 0.10},
            },
            passed_quality_check=True,
            metadata={
                "team": "Engineering",
                "category": "Deployment",
                "keywords": ["docker", "deployment", "containers"],
                "version": "1.0",
                "access_level": "team",
            },
            input_method="text",
            word_count=500,
            estimated_chunks=1,
        )
        db.add(sample_sop)
        db.commit()
        db.refresh(sample_sop)
        print(f"✅ Created sample SOP: {sample_sop.title}")

        print()
        print("=" * 60)
        print("✅ Database seeding complete!")
        print()
        print("Sample credentials:")
        print(f"  Email: admin@rezo.ai")
        print(f"  Password: admin123")
        print("=" * 60)

    except Exception as e:
        print(f"❌ Error seeding database: {e}")
        db.rollback()
    finally:
        db.close()


if __name__ == "__main__":
    print("=" * 60)
    print("SOP Builder - Database Seeding")
    print("=" * 60)
    print()

    # First initialize database
    print("Initializing database...")
    init_db()
    print()

    # Then seed with sample data
    seed_database()
