"""
Database initialization script
Run this to create all tables in the database

Usage:
    python scripts/init_db.py
"""
import sys
from pathlib import Path

# Add parent directory to path
sys.path.append(str(Path(__file__).parent.parent))

from app.core.database import init_db

if __name__ == "__main__":
    print("=" * 60)
    print("SOP Builder - Database Initialization")
    print("=" * 60)
    print()
    print("⚠️  WARNING: This will create all tables in the database")
    print("   For production, use Alembic migrations instead")
    print()

    response = input("Do you want to continue? (yes/no): ")

    if response.lower() in ["yes", "y"]:
        print()
        init_db()
        print()
        print("=" * 60)
        print("✅ Database initialization complete!")
        print("=" * 60)
    else:
        print("❌ Aborted")
