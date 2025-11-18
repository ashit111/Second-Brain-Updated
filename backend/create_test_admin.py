"""
Quick script to create or reset test admin credentials
Run this to create a test super admin account for login testing
"""
import asyncio
from app.core.database import SessionLocal
from app.models.user import User
from app.models.organization import Organization
from app.services.auth_service import AuthService
from passlib.context import CryptContext

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def create_test_superadmin():
    """Create a test super admin with known credentials"""
    db = SessionLocal()
    try:
        # Check if test super admin exists
        test_email = "admin@test.com"
        test_password = "admin123"  # Simple password for testing

        existing_user = db.query(User).filter(User.email == test_email).first()

        if existing_user:
            print(f"✓ Test super admin already exists: {test_email}")
            print(f"  Resetting password to: {test_password}")
            existing_user.hashed_password = pwd_context.hash(test_password)
            db.commit()
            print("✓ Password reset successfully!")
        else:
            print(f"Creating new test super admin...")

            # Get or create test organization
            test_org = db.query(Organization).filter(Organization.slug == "test-admin-org").first()
            if not test_org:
                test_org = Organization(
                    name="Test Admin Organization",
                    slug="test-admin-org",
                    plan="enterprise",
                    is_active=True,
                    max_users=100,
                    max_sops=1000,
                    deployment_mode="online",
                    rag_provider="gemini",
                    vector_store_type="pinecone",
                    llm_provider="claude"
                )
                db.add(test_org)
                db.commit()
                db.refresh(test_org)

            # Create super admin user
            new_admin = User(
                email=test_email,
                full_name="Test Super Admin",
                hashed_password=pwd_context.hash(test_password),
                is_active=True,
                is_verified=True,
                organization_id=test_org.id,
                role="super_admin"
            )
            db.add(new_admin)
            db.commit()
            print(f"✓ Test super admin created successfully!")

        print("\n" + "="*60)
        print("TEST SUPER ADMIN CREDENTIALS")
        print("="*60)
        print(f"Email:    {test_email}")
        print(f"Password: {test_password}")
        print("="*60)
        print("\nYou can now login to the frontend using these credentials.")
        print("Frontend URL: http://localhost:5173")
        print("="*60 + "\n")

    except Exception as e:
        print(f"❌ Error: {str(e)}")
        db.rollback()
    finally:
        db.close()

def list_all_users():
    """List all users in the database"""
    db = SessionLocal()
    try:
        users = db.query(User).all()
        print("\n" + "="*60)
        print("ALL USERS IN DATABASE")
        print("="*60)
        for user in users:
            org = db.query(Organization).filter(Organization.id == user.organization_id).first()
            print(f"\nEmail: {user.email}")
            print(f"  Name: {user.full_name}")
            print(f"  Role: {user.role}")
            print(f"  Active: {user.is_active}")
            print(f"  Org: {org.name if org else 'Unknown'}")
        print("="*60 + "\n")
    finally:
        db.close()

if __name__ == "__main__":
    print("\n🔧 Database User Management Tool\n")
    print("1. Creating/Resetting test super admin...")
    create_test_superadmin()

    print("\n2. Listing all existing users...")
    list_all_users()
