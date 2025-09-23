#!/usr/bin/env python3
"""
Fix SSO token issues for AWS Bedrock integration.

This script helps resolve common SSO token problems.
"""

import subprocess
import sys
import os

def check_sso_status():
    """Check current SSO login status."""
    print("🔍 Checking AWS SSO status...")
    
    try:
        # Check if we can list identities (requires valid SSO token)
        result = subprocess.run([
            'aws', 'sts', 'get-caller-identity', '--profile', 'rourich'
        ], capture_output=True, text=True)
        
        if result.returncode == 0:
            print("✅ SSO token is valid")
            print(f"   Identity: {result.stdout.strip()}")
            return True
        else:
            print("❌ SSO token is invalid or expired")
            print(f"   Error: {result.stderr.strip()}")
            return False
            
    except Exception as e:
        print(f"❌ Error checking SSO status: {str(e)}")
        return False

def refresh_sso_token():
    """Refresh the SSO token."""
    print("\n🔄 Refreshing SSO token...")
    
    try:
        # Run SSO login
        result = subprocess.run([
            'aws', 'sso', 'login', '--profile', 'rourich'
        ], check=True)
        
        print("✅ SSO login completed")
        return True
        
    except subprocess.CalledProcessError as e:
        print(f"❌ SSO login failed: {e}")
        return False
    except Exception as e:
        print(f"❌ Error during SSO login: {str(e)}")
        return False

def set_environment_variables():
    """Set environment variables to ensure proper profile usage."""
    print("\n🔧 Setting environment variables...")
    
    os.environ['AWS_PROFILE'] = 'rourich'
    os.environ['AWS_DEFAULT_REGION'] = 'us-east-1'
    
    print("✅ Environment variables set:")
    print(f"   AWS_PROFILE={os.environ.get('AWS_PROFILE')}")
    print(f"   AWS_DEFAULT_REGION={os.environ.get('AWS_DEFAULT_REGION')}")

def test_bedrock_access():
    """Test Bedrock access with current credentials."""
    print("\n🧪 Testing Bedrock access...")
    
    try:
        import boto3
        import json
        
        # Create session with rourich profile
        session = boto3.Session(profile_name='rourich')
        bedrock = session.client('bedrock-runtime', region_name='us-east-1')
        
        # Simple test call
        response = bedrock.invoke_model(
            modelId='us.amazon.nova-pro-v1:0',
            body=json.dumps({
                'messages': [
                    {
                        'role': 'user',
                        'content': [{'text': 'Say "Test successful"'}]
                    }
                ],
                'inferenceConfig': {
                    'temperature': 0.1,
                    'maxTokens': 10
                }
            }),
            contentType='application/json'
        )
        
        result = json.loads(response['body'].read())
        message = result.get('output', {}).get('message', {}).get('content', [{}])[0].get('text', '')
        
        print(f"✅ Bedrock test successful!")
        print(f"   Response: {message}")
        return True
        
    except Exception as e:
        print(f"❌ Bedrock test failed: {str(e)}")
        return False

def main():
    """Main fix function."""
    print("🔧 AWS SSO Token Fix Utility")
    print("=" * 40)
    
    # Step 1: Check current status
    if check_sso_status():
        print("\n✅ SSO token is already valid!")
    else:
        # Step 2: Refresh token
        if not refresh_sso_token():
            print("\n❌ Failed to refresh SSO token")
            print("Manual steps:")
            print("1. Run: aws sso login --profile rourich")
            print("2. Complete the browser authentication")
            print("3. Try running the test again")
            return False
        
        # Step 3: Verify token works
        if not check_sso_status():
            print("\n❌ SSO token still not working after refresh")
            return False
    
    # Step 4: Set environment variables
    set_environment_variables()
    
    # Step 5: Test Bedrock access
    if not test_bedrock_access():
        print("\n❌ Bedrock access still not working")
        print("Possible issues:")
        print("- Bedrock service not enabled in your account")
        print("- Nova Pro model access not granted")
        print("- IAM permissions missing")
        return False
    
    print("\n🎉 All checks passed!")
    print("✅ Ready to run: python test_bedrock_workflow.py")
    
    return True

if __name__ == "__main__":
    success = main()
    exit(0 if success else 1)