#!/usr/bin/env python3
"""
Wrapper script to run Bedrock test with proper environment setup.
"""

import os
import sys
import subprocess

def main():
    """Run the Bedrock test with proper environment setup."""
    print("🚀 Setting up environment for Bedrock test...")
    
    # Set environment variables
    os.environ['AWS_PROFILE'] = 'rourich'
    os.environ['AWS_DEFAULT_REGION'] = 'us-east-1'
    
    print(f"   AWS_PROFILE: {os.environ['AWS_PROFILE']}")
    print(f"   AWS_DEFAULT_REGION: {os.environ['AWS_DEFAULT_REGION']}")
    
    # Run the test
    print("\n🧪 Running Bedrock workflow test...")
    try:
        # Import and run the test directly to preserve environment
        sys.path.insert(0, '.')
        from test_bedrock_workflow import main as test_main
        
        success = test_main()
        return success
        
    except Exception as e:
        print(f"❌ Test failed: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = main()
    exit(0 if success else 1)