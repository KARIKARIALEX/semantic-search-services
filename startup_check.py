#!/usr/bin/env python3
"""
Startup check script to verify all dependencies and configurations.
Run this before starting the main application to catch issues early.
"""

import sys
import os
import importlib

def check_imports():
    """Check if all required modules can be imported."""
    print("🔍 Checking imports...")
    
    required_modules = [
        "fastapi",
        "uvicorn", 
        "pymongo",
        "motor",
        "openai",
        "numpy",
        "faiss",
        "pydantic"
    ]
    
    optional_modules = [
        "telegram"
    ]
    
    failed_imports = []
    
    # Check required modules
    for module in required_modules:
        try:
            importlib.import_module(module)
            print(f"  ✅ {module}")
        except ImportError as e:
            print(f"  ❌ {module}: {e}")
            failed_imports.append(module)
    
    # Check optional modules
    for module in optional_modules:
        try:
            importlib.import_module(module)
            print(f"  ✅ {module} (optional)")
        except ImportError as e:
            print(f"  ⚠️  {module} (optional): {e}")
    
    return failed_imports

def check_environment():
    """Check environment variables."""
    print("\n🌍 Checking environment...")
    
    required_env = [
        "MONGODB_URL",
        "OPENAI_API_KEY"
    ]
    
    optional_env = [
        "PORT",
        "APP_NAME",
        "APP_VERSION"
    ]
    
    missing_env = []
    
    for env_var in required_env:
        if os.getenv(env_var):
            print(f"  ✅ {env_var}")
        else:
            print(f"  ❌ {env_var} (required)")
            missing_env.append(env_var)
    
    for env_var in optional_env:
        if os.getenv(env_var):
            print(f"  ✅ {env_var}")
        else:
            print(f"  ⚠️  {env_var} (optional)")
    
    return missing_env

def check_app_imports():
    """Check if the app modules can be imported."""
    print("\n📦 Checking app modules...")
    
    app_modules = [
        "app.core.config",
        "app.services.database", 
        "app.services.rag",
        "app.api.v1.router"
    ]
    
    failed_app_imports = []
    
    for module in app_modules:
        try:
            importlib.import_module(module)
            print(f"  ✅ {module}")
        except ImportError as e:
            print(f"  ❌ {module}: {e}")
            failed_app_imports.append(module)
    
    return failed_app_imports

def main():
    """Run all checks."""
    print("🚀 Semantic Search Services - Startup Check")
    print("=" * 50)
    
    # Run checks
    failed_imports = check_imports()
    missing_env = check_environment()
    failed_app_imports = check_app_imports()
    
    # Summary
    print("\n📊 Summary:")
    
    if not failed_imports and not missing_env and not failed_app_imports:
        print("  🎉 All checks passed! Ready to start.")
        return 0
    else:
        print("  ❌ Issues found:")
        if failed_imports:
            print(f"    - Missing required modules: {', '.join(failed_imports)}")
        if missing_env:
            print(f"    - Missing environment variables: {', '.join(missing_env)}")
        if failed_app_imports:
            print(f"    - Failed app imports: {', '.join(failed_app_imports)}")
        
        print("\n💡 To fix:")
        if failed_imports:
            print("    pip install -r requirements.txt")
        if missing_env:
            print("    Set the required environment variables")
        if failed_app_imports:
            print("    Check your app module structure")
        
        return 1

if __name__ == "__main__":
    sys.exit(main())
