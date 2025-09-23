#!/usr/bin/env python3
"""
Setup script for AWS Bedrock integration with HEB Shopping Agent.

This script helps configure AWS credentials and Bedrock model access.
"""

import os
import json
import boto3
import subprocess
import sys

def check_aws_cli():
    """Check if AWS CLI is installed."""
    try:
        result = subprocess.run(['aws', '--version'], capture_output=True, text=True)
        print(f"✅ AWS CLI installed: {result.stdout.strip()}")
        return True
    except FileNotFoundError:
        print("❌ AWS CLI not found")
        print("   Install with: pip install awscli")
        return False

def configure_aws_credentials():
    """Help configure AWS credentials."""
    print("\n🔧 AWS Credentials Configuration")
    print("-" * 40)
    
    # Check current credentials with rourich profile
    try:
        # First try the rourich profile
        session = boto3.Session(profile_name='rourich')
        credentials = session.get_credentials()
        
        if credentials:
            print("✅ AWS credentials found using 'rourich' profile")
            print(f"   Access Key: {credentials.access_key[:8]}...")
            print(f"   Region: {session.region_name or 'Not set'}")
            print(f"   Profile: rourich")
            return True
        else:
            print("❌ No credentials found for 'rourich' profile")
    except Exception as e:
        print(f"⚠️  Error with 'rourich' profile: {str(e)}")
        
        # Fallback to default profile
        try:
            session = boto3.Session()
            credentials = session.get_credentials()
            
            if credentials:
                print("✅ AWS credentials found using default profile")
                print(f"   Access Key: {credentials.access_key[:8]}...")
                print(f"   Region: {session.region_name or 'Not set'}")
                return True
            else:
                print("❌ No AWS credentials found")
        except Exception as e:
            print(f"❌ Error checking credentials: {str(e)}")
    
    print("\nTo configure AWS credentials for 'rourich' profile:")
    print("1. If using AWS SSO:")
    print("   aws sso login --profile rourich")
    print("2. If using regular credentials:")
    print("   aws configure --profile rourich")
    print("3. Or set up ~/.aws/credentials with [rourich] section")
    
    choice = input("\nWould you like to try SSO login for rourich profile? (y/n): ").lower()
    if choice == 'y':
        try:
            subprocess.run(['aws', 'sso', 'login', '--profile', 'rourich'], check=True)
            return True
        except subprocess.CalledProcessError:
            print("❌ AWS SSO login failed")
            print("   Try: aws configure --profile rourich")
            return False
    
    return False

def check_bedrock_access():
    """Check Bedrock service access and model availability."""
    print("\n🔗 Checking Bedrock Access")
    print("-" * 40)
    
    try:
        # Create Bedrock client with rourich profile
        session = boto3.Session(profile_name='rourich')
        bedrock = session.client('bedrock', region_name='us-east-1')
        
        # List available models
        response = bedrock.list_foundation_models()
        models = response.get('modelSummaries', [])
        
        # Check for Nova Pro
        nova_models = [m for m in models if 'nova' in m.get('modelId', '').lower()]
        
        if nova_models:
            print("✅ Bedrock access confirmed")
            print("✅ Nova models available:")
            for model in nova_models:
                print(f"   - {model.get('modelId')}")
            return True
        else:
            print("⚠️  Bedrock access confirmed but Nova models not found")
            print("   You may need to request access to Nova models")
            return False
            
    except Exception as e:
        print(f"❌ Bedrock access failed: {str(e)}")
        print("\nPossible issues:")
        print("1. Bedrock service not available in your region")
        print("2. IAM permissions missing for bedrock:ListFoundationModels")
        print("3. Bedrock service not enabled in your account")
        return False

def test_nova_pro():
    """Test Nova Pro model specifically."""
    print("\n🤖 Testing Nova Pro Model")
    print("-" * 40)
    
    try:
        # Create Bedrock runtime client with rourich profile
        session = boto3.Session(profile_name='rourich')
        bedrock_runtime = session.client('bedrock-runtime', region_name='us-east-1')
        
        # Test Nova Pro with a simple request
        response = bedrock_runtime.invoke_model(
            modelId='us.amazon.nova-pro-v1:0',
            body=json.dumps({
                'messages': [
                    {
                        'role': 'user',
                        'content': [{'text': 'Say "Hello from Nova Pro!"'}]
                    }
                ],
                'inferenceConfig': {
                    'temperature': 0.1,
                    'maxTokens': 20
                }
            }),
            contentType='application/json'
        )
        
        result = json.loads(response['body'].read())
        message = result.get('output', {}).get('message', {}).get('content', [{}])[0].get('text', '')
        
        print(f"✅ Nova Pro test successful!")
        print(f"   Response: {message}")
        return True
        
    except Exception as e:
        error_str = str(e)
        print(f"❌ Nova Pro test failed: {error_str}")
        
        if 'ValidationException' in error_str:
            print("   Issue: Model access not granted")
            print("   Solution: Request access to Nova Pro in AWS Bedrock console")
        elif 'AccessDeniedException' in error_str:
            print("   Issue: IAM permissions missing")
            print("   Solution: Add bedrock:InvokeModel permission")
        
        return False

def install_dependencies():
    """Install required Python packages."""
    print("\n📦 Installing Dependencies")
    print("-" * 40)
    
    packages = [
        'boto3',
        'strands-agents',
        'strands-agents-tools'
    ]
    
    for package in packages:
        try:
            print(f"Installing {package}...")
            subprocess.run([sys.executable, '-m', 'pip', 'install', package], 
                         check=True, capture_output=True)
            print(f"✅ {package} installed")
        except subprocess.CalledProcessError as e:
            if package == 'strands-sdk':
                print(f"⚠️  {package} not available (expected for external users)")
                print("   The agent will work without Strands SDK for basic testing")
            else:
                print(f"❌ Failed to install {package}: {e}")
                return False
    
    return True

def create_env_file():
    """Create a .env file with AWS configuration."""
    print("\n📝 Creating Environment Configuration")
    print("-" * 40)
    
    try:
        # Use rourich profile for configuration
        session = boto3.Session(profile_name='rourich')
        region = session.region_name or 'us-east-1'
        
        env_content = f"""# AWS Configuration for HEB Shopping Agent
AWS_PROFILE=rourich
AWS_DEFAULT_REGION={region}
AWS_REGION={region}

# Bedrock Configuration
BEDROCK_MODEL_ID=us.amazon.nova-pro-v1:0
BEDROCK_TEMPERATURE=0.3
BEDROCK_MAX_TOKENS=4000

# HEB Shopping Agent Configuration
HEB_AGENT_LOG_LEVEL=INFO
"""
        
        with open('.env', 'w') as f:
            f.write(env_content)
        
        print("✅ Created .env file with configuration")
        print("   You can modify these settings as needed")
        return True
        
    except Exception as e:
        print(f"❌ Failed to create .env file: {str(e)}")
        return False

def main():
    """Main setup function."""
    print("🚀 HEB Shopping Agent - Bedrock Setup")
    print("=" * 50)
    
    success = True
    
    # Step 1: Check AWS CLI
    if not check_aws_cli():
        success = False
    
    # Step 2: Configure credentials
    if not configure_aws_credentials():
        print("⚠️  Skipping credential configuration")
    
    # Step 3: Install dependencies
    if not install_dependencies():
        success = False
    
    # Step 4: Check Bedrock access
    if not check_bedrock_access():
        success = False
    
    # Step 5: Test Nova Pro
    if not test_nova_pro():
        success = False
    
    # Step 6: Create environment file
    if not create_env_file():
        print("⚠️  Skipping .env file creation")
    
    print(f"\n{'🎉' if success else '⚠️'} Setup {'completed' if success else 'completed with issues'}")
    
    if success:
        print("✅ Ready to run: python test_bedrock_workflow.py")
    else:
        print("❌ Please resolve the issues above before proceeding")
        print("   You can still test basic functionality without Bedrock")
    
    return success

if __name__ == "__main__":
    success = main()
    exit(0 if success else 1)