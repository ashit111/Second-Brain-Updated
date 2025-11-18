"""
User Management API endpoints for RBAC
Super Admin can create Admins
Admin can create Users
"""
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File
from sqlalchemy.orm import Session
from typing import List
import pandas as pd
import io

from app.core.database import get_db
from app.core.deps import get_current_user, get_organization_context
from app.models.user import User
from app.schemas.user_management import (
    CreateAdminRequest,
    CreateUserRequest,
    UserListResponse,
    UsersListResponse
)
from app.core.security import get_password_hash

router = APIRouter()


def require_super_admin(current_user: User = Depends(get_current_user)):
    """Dependency to ensure user is super admin"""
    if current_user.role != "super_admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only Super Admin can perform this action"
        )
    return current_user


def require_admin(current_user: User = Depends(get_current_user)):
    """Dependency to ensure user is admin or super admin"""
    if current_user.role not in ["admin", "super_admin"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only Admin or Super Admin can perform this action"
        )
    return current_user


@router.post("/create-admin", response_model=UserListResponse, status_code=status.HTTP_201_CREATED)
def create_admin(
    admin_data: CreateAdminRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_super_admin)
):
    """
    Super Admin creates an Admin user for a company

    Only Super Admin can create Admin users.
    Admin will have full access to their organization's SOPs.
    """
    # Check if email already exists
    existing_user = db.query(User).filter(User.email == admin_data.email).first()
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )

    # Create admin user
    new_admin = User(
        email=admin_data.email,
        full_name=admin_data.full_name,
        hashed_password=get_password_hash(admin_data.password),
        is_active=True,
        is_verified=True,
        organization_id=admin_data.organization_id,
        role="admin"
    )

    db.add(new_admin)
    db.commit()
    db.refresh(new_admin)

    return new_admin


@router.post("/create-user", response_model=UserListResponse, status_code=status.HTTP_201_CREATED)
def create_user(
    user_data: CreateUserRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
    organization_id: int = Depends(get_organization_context)
):
    """
    Admin creates a User for their company

    Only Admin can create User accounts.
    User will have access only to Knowledge Bot page.
    Super Admin can pass X-Organization-ID to create user for specific organization.
    """
    # Check if email already exists
    existing_user = db.query(User).filter(User.email == user_data.email).first()
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )

    # Create regular user in the specified organization
    new_user = User(
        email=user_data.email,
        full_name=user_data.full_name,
        mobile_number=user_data.mobile_number,
        hashed_password=get_password_hash(user_data.password),
        is_active=True,
        is_verified=True,
        organization_id=organization_id,
        role="user"
    )

    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    return new_user


@router.get("/list-users", response_model=UsersListResponse)
def list_users(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
    organization_id: int = Depends(get_organization_context)
):
    """
    List all users

    - Super Admin can pass X-Organization-ID to see users for a specific organization
    - Admin sees only users from their organization
    """
    # Filter users by organization context
    users = db.query(User).filter(
        User.organization_id == organization_id
    ).all()

    # Convert User ORM objects to UserListResponse schema
    user_responses = [
        UserListResponse(
            id=user.id,
            email=user.email,
            full_name=user.full_name,
            mobile_number=user.mobile_number,
            role=user.role,
            is_active=user.is_active,
            organization_id=user.organization_id,
            created_at=user.created_at
        )
        for user in users
    ]

    return UsersListResponse(
        total=len(users),
        users=user_responses
    )


@router.get("/list-admins", response_model=UsersListResponse)
def list_admins(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_super_admin)
):
    """
    List all admin users across all organizations

    Only Super Admin can access this endpoint.
    """
    admins = db.query(User).filter(User.role == "admin").all()

    # Convert User ORM objects to UserListResponse schema
    admin_responses = [
        UserListResponse(
            id=admin.id,
            email=admin.email,
            full_name=admin.full_name,
            mobile_number=admin.mobile_number,
            role=admin.role,
            is_active=admin.is_active,
            organization_id=admin.organization_id,
            created_at=admin.created_at
        )
        for admin in admins
    ]

    return UsersListResponse(
        total=len(admins),
        users=admin_responses
    )


@router.delete("/delete-user/{user_id}", status_code=status.HTTP_200_OK)
def delete_user(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin)
):
    """
    Delete a user

    - Admin can delete users from their organization
    - Super Admin can delete any user
    """
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )

    # Check permissions
    if current_user.role == "admin" and user.organization_id != current_user.organization_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only delete users from your organization"
        )

    # Prevent deleting super admin
    if user.role == "super_admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Cannot delete Super Admin"
        )

    db.delete(user)
    db.commit()

    return {"message": "User deleted successfully", "user_id": user_id}


@router.patch("/toggle-user-status/{user_id}", response_model=UserListResponse)
def toggle_user_status(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin)
):
    """
    Activate/Deactivate a user

    - Admin can toggle users from their organization
    - Super Admin can toggle any user
    """
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )

    # Check permissions
    if current_user.role == "admin" and user.organization_id != current_user.organization_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only manage users from your organization"
        )

    # Prevent deactivating super admin
    if user.role == "super_admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Cannot deactivate Super Admin"
        )

    user.is_active = not user.is_active
    db.commit()
    db.refresh(user)

    return user


@router.post("/bulk-upload", status_code=status.HTTP_201_CREATED)
async def bulk_upload_users(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
    organization_id: int = Depends(get_organization_context)
):
    """
    Bulk upload users from .xlsx or .csv file

    Admin can bulk upload users for their organization.
    Super Admin can pass X-Organization-ID header to upload users for a specific organization.

    Expected columns: full_name, email, mobile_number (optional), password
    """
    # Validate file type
    if not file.filename:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No file provided"
        )

    file_ext = file.filename.split('.')[-1].lower()
    if file_ext not in ['xlsx', 'csv']:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only .xlsx and .csv files are supported"
        )

    try:
        # Read file content
        contents = await file.read()

        # Parse file based on type
        if file_ext == 'csv':
            df = pd.read_csv(io.BytesIO(contents))
        else:  # xlsx
            df = pd.read_excel(io.BytesIO(contents), engine='openpyxl')

        # Validate required columns
        required_columns = ['full_name', 'email', 'password']
        missing_columns = [col for col in required_columns if col not in df.columns]
        if missing_columns:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Missing required columns: {', '.join(missing_columns)}"
            )

        # Process each row
        created_users = []
        errors = []

        for index, row in df.iterrows():
            try:
                # Skip empty rows
                if pd.isna(row['email']) or pd.isna(row['password']) or pd.isna(row['full_name']):
                    errors.append({
                        "row": index + 2,  # +2 because index starts at 0 and we have header
                        "error": "Missing required fields"
                    })
                    continue

                # Validate password length
                password = str(row['password']).strip()
                if len(password) < 8:
                    errors.append({
                        "row": index + 2,
                        "email": str(row['email']),
                        "error": "Password must be at least 8 characters"
                    })
                    continue

                # Check if email already exists
                email = str(row['email']).strip()
                existing_user = db.query(User).filter(User.email == email).first()
                if existing_user:
                    errors.append({
                        "row": index + 2,
                        "email": email,
                        "error": "Email already exists"
                    })
                    continue

                # Get mobile number if provided
                mobile_number = None
                if 'mobile_number' in df.columns and not pd.isna(row['mobile_number']):
                    mobile_number = str(row['mobile_number']).strip()

                # Create user
                new_user = User(
                    email=email,
                    full_name=str(row['full_name']).strip(),
                    mobile_number=mobile_number,
                    hashed_password=get_password_hash(password),
                    is_active=True,
                    is_verified=True,
                    organization_id=organization_id,
                    role="user"
                )

                db.add(new_user)
                created_users.append({
                    "email": email,
                    "full_name": str(row['full_name']).strip()
                })

            except Exception as e:
                errors.append({
                    "row": index + 2,
                    "email": str(row.get('email', 'N/A')),
                    "error": str(e)
                })

        # Commit all successful creations
        db.commit()

        return {
            "message": f"Successfully created {len(created_users)} users",
            "created_count": len(created_users),
            "error_count": len(errors),
            "created_users": created_users,
            "errors": errors if errors else None
        }

    except pd.errors.EmptyDataError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File is empty"
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to process file: {str(e)}"
        )
