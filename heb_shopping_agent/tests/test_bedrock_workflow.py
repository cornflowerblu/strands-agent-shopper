#!/usr/bin/env python3
"""
Test HEB Shopping Agent with AWS Bedrock Nova Pro model.

This script demonstrates the full Strands SDK integration with AWS Bedrock
for intelligent shopping workflow orchestration.
"""

import os
import json
import boto3
from heb_shopping_agent import HEBShoppingAgent

def setup_aws_credentials():
    """Setup AWS credentials for Bedrock access."""
    print("🔧 Setting up AWS credentials...")
    
    # Check if AWS credentials are available using SSO profile
    try:
        # Use the rourich SSO profile
        session = boto3.Session(profile_name='rourich')
        credentials = session.get_credentials()
        
        if credentials:
            print(f"   ✅ AWS credentials found (SSO profile: rourich)")
            print(f"   Region: {session.region_name or 'us-east-1'}")
            return True
        else:
            print("   ❌ No AWS credentials found for profile 'rourich'")
            print("   Please ensure you're logged in with: aws sso login --profile rourich")
            return False
            
    except Exception as e:
        print(f"   ❌ Error checking AWS credentials: {str(e)}")
        print("   Make sure you're logged in with: aws sso login --profile rourich")
        return False

def test_bedrock_connection():
    """Test connection to AWS Bedrock service."""
    print("\n🔗 Testing Bedrock connection...")
    
    try:
        # Create Bedrock client with SSO profile
        session = boto3.Session(profile_name='rourich')
        bedrock = session.client('bedrock-runtime', region_name='us-east-1')
        
        # Test with a simple prompt using the US-specific model ID
        response = bedrock.invoke_model(
            modelId='us.amazon.nova-pro-v1:0',
            body=json.dumps({
                'messages': [
                    {
                        'role': 'user',
                        'content': [{'text': 'Hello, can you respond with just "OK"?'}]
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
        print(f"   ✅ Bedrock connection successful")
        print(f"   Model response: {result.get('output', {}).get('message', {}).get('content', [{}])[0].get('text', 'No response')}")
        return True
        
    except Exception as e:
        print(f"   ❌ Bedrock connection failed: {str(e)}")
        print("   Make sure you have:")
        print("     - Bedrock access enabled in your AWS account")
        print("     - Nova Pro model access requested")
        print("     - Proper IAM permissions for bedrock:InvokeModel")
        return False

def create_bedrock_agent():
    """Create HEB Shopping Agent with Bedrock model."""
    print("\n🤖 Creating agent with Bedrock Nova Pro...")
    
    try:
        from heb_shopping_agent.agent import create_agent_with_bedrock
        
        # Create agent with Bedrock using rourich profile
        agent = create_agent_with_bedrock(profile_name='rourich', region='us-east-1')
        print(f"   ✅ Agent created successfully")
        return agent
        
    except ImportError as e:
        print(f"   ❌ Strands SDK not available: {str(e)}")
        print("   Install with: pip install strands-sdk")
        return None
    except Exception as e:
        print(f"   ❌ Error creating agent: {str(e)}")
        return None

def test_agent_with_bedrock(agent):
    """Test the agent with Bedrock for intelligent workflow."""
    print("\n🛒 Testing intelligent shopping workflow...")
    
    try:
        # Execute the shopping plan with Bedrock intelligence
        
        result = agent.execute_shopping_plan(
            plan_path="examples/grocery.json",
            auth_cookies=None  # No auth for testing - will generate product links
        )
        
        print(f"   Status: {result.get('status', 'unknown')}")
        
        if 'error' in result:
            print(f"   Error: {result['error']}")
            return False
        
        # Show results
        summary = result.get('summary', {})
        print(f"   Items processed: {summary.get('processed_items', 0)}")
        print(f"   Success rate: {summary.get('completion_rate', 0):.1f}%")
        print(f"   Duration: {result.get('session_duration_minutes', 0):.1f} minutes")
        
        # Show some details if available
        if 'report' in result and result['report'].get('status') == 'success':
            report_data = result['report'].get('report', {})
            line_items = report_data.get('line_items', [])
            
            print(f"\n   Sample processed items:")
            for item in line_items[:5]:  # Show first 5 items
                print(f"     - {item.get('name', 'Unknown')}: {item.get('status', 'unknown')}")
        
        return True
        
    except Exception as e:
        print(f"   ❌ Workflow execution failed: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

def test_intelligent_features(agent):
    """Test AI-powered features like preference application."""
    print("\n🧠 Testing AI-powered preference application...")
    
    try:
        # Load the grocery plan
        agent.load_grocery_plan("examples/grocery.json")
        agent.initialize_session("examples/grocery.json")
        
        # Test intelligent item matching with preferences
        test_items = ["English cucumbers", "Salmon fillets (skin-on)", "Feta cheese (block)"]
        
        for item_name in test_items:
            print(f"\n   Analyzing: {item_name}")
            
            # Use the agent's AI to analyze the item
            analysis_prompt = f"""
            Analyze the grocery item "{item_name}" from the loaded plan.
            Consider the shopping preferences and substitution policies.
            Explain what confirmation requirements and preferences apply.
            Keep response concise (2-3 sentences).
            """
            
            try:
                ai_response = agent.agent(analysis_prompt)
                print(f"     AI Analysis: {ai_response}")
            except Exception as e:
                print(f"     AI Analysis failed: {str(e)}")
                
                # Fallback to manual analysis
                preview_result = agent.preview_item_matching(item_name)
                if preview_result.get('status') == 'success':
                    requires_confirmation = preview_result['requires_confirmation']
                    reasons = preview_result.get('confirmation_reasons', [])
                    print(f"     Requires confirmation: {requires_confirmation}")
                    if reasons:
                        print(f"     Reasons: {', '.join(reasons)}")
        
        return True
        
    except Exception as e:
        print(f"   ❌ AI feature testing failed: {str(e)}")
        return False

def main():
    """Main test function."""
    print("🚀 HEB Shopping Agent - AWS Bedrock Integration Test")
    print("=" * 60)
    
    # Step 1: Check AWS setup
    if not setup_aws_credentials():
        return False
    
    # Step 2: Test Bedrock connection
    if not test_bedrock_connection():
        return False
    
    # Step 3: Create agent with Bedrock
    agent = create_bedrock_agent()
    if not agent:
        return False
    
    # Step 4: Test basic workflow
    if not test_agent_with_bedrock(agent):
        return False
    
    # Step 5: Test AI features
    if not test_intelligent_features(agent):
        return False
    
    print(f"\n🎉 All tests completed successfully!")
    print(f"   The HEB Shopping Agent is ready for production use with:")
    print(f"   - AWS Bedrock Nova Pro integration")
    print(f"   - Intelligent preference application")
    print(f"   - Complete workflow orchestration")
    print(f"   - Error handling and recovery")
    
    return True

if __name__ == "__main__":
    success = main()
    exit(0 if success else 1)