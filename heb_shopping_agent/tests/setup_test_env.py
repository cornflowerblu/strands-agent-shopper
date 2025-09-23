#!/usr/bin/env python3
"""
Setup script for testing environment.
Installs required dependencies for testing.
"""

import subprocess
import sys

def install_package(package):
    """Install a Python package using pip."""
    try:
        subprocess.check_call([sys.executable, "-m", "pip", "install", package])
        print(f"✅ Installed {package}")
        return True
    except subprocess.CalledProcessError:
        print(f"❌ Failed to install {package}")
        return False

def main():
    """Install required packages for testing."""
    print("🔧 Setting up test environment...")
    print("=" * 40)
    
    packages = [
        "python-dotenv",  # For .env file support
        "requests",       # For HTTP requests (should already be installed)
        "pydantic",       # For data models (should already be installed)
    ]
    
    success_count = 0
    for package in packages:
        if install_package(package):
            success_count += 1
    
    print("\n📋 Setup Summary:")
    print(f"✅ Successfully installed: {success_count}/{len(packages)} packages")
    
    if success_count == len(packages):
        print("\n🎉 Test environment ready!")
        print("\nNext steps:")
        print("1. Edit .env file and add your HEB cookies")
        print("2. Run: python test_cart_real.py")
    else:
        print("\n⚠️  Some packages failed to install. You may need to install them manually.")

if __name__ == "__main__":
    main()