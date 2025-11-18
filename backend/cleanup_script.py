#!/usr/bin/env python3
"""
Comprehensive Codebase Cleanup Script
Removes duplicate files, unnecessary documentation, and fixes common issues
"""
import os
import glob
import shutil
from pathlib import Path

# Base directory
BASE_DIR = Path(__file__).parent

# Files to remove
files_to_remove = [
    # Duplicate health router
    "app/routers/health-Sarthak's MacBook Air.py",
    # Test files in root (keep in tests folder if needed)
    "test_backend.py",
    "test_gemini_upload.py",
    # Migration script (one-time use)
    "migrate_bot_config.py",
    "update_existing_sops.py",
    # Log files
    "backend.log",
]

# Documentation files to move to docs folder
docs_to_organize = []

def remove_file(file_path):
    """Safely remove a file"""
    full_path = BASE_DIR / file_path
    if full_path.exists():
        full_path.unlink()
        print(f"✓ Removed: {file_path}")
        return True
    return False

def main():
    print("=" * 60)
    print("CODEBASE CLEANUP - Backend")
    print("=" * 60)

    removed_count = 0

    # Remove unnecessary files
    print("\n1. Removing unnecessary files...")
    for file_path in files_to_remove:
        if remove_file(file_path):
            removed_count += 1

    # Remove __pycache__ directories
    print("\n2. Cleaning __pycache__ directories...")
    for pycache in glob.glob(str(BASE_DIR / "**/__pycache__"), recursive=True):
        if os.path.exists(pycache):
            shutil.rmtree(pycache)
            print(f"✓ Removed: {pycache}")
            removed_count += 1

    # Remove .pyc files
    print("\n3. Removing .pyc files...")
    for pyc in glob.glob(str(BASE_DIR / "**/*.pyc"), recursive=True):
        if os.path.exists(pyc):
            os.remove(pyc)
            print(f"✓ Removed: {pyc}")
            removed_count += 1

    print("\n" + "=" * 60)
    print(f"✓ Cleanup complete! Removed {removed_count} items")
    print("=" * 60)

if __name__ == "__main__":
    main()
