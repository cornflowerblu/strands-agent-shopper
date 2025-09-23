#!/usr/bin/env python3
"""
SUPER SIMPLE HEB Cookie Extractor

This is the easiest way to get your HEB cookies for testing.
Just follow the steps below - no complicated JSON copying needed!
"""

import os


def show_simple_instructions():
    """Show the simplest possible instructions."""
    
    print("🍪 SUPER SIMPLE HEB Cookie Extraction")
    print("=" * 50)
    
    print("\n📋 EASY 3-STEP PROCESS:")
    print("\n1️⃣ Log into HEB.com in Chrome")
    print("   - Go to https://www.heb.com")
    print("   - Make sure you're logged in")
    
    print("\n2️⃣ Open Chrome Developer Tools")
    print("   - Press F12 (or Ctrl+Shift+I)")
    print("   - Click the 'Console' tab")
    
    print("\n3️⃣ Copy and paste this ONE LINE:")
    print("   " + "="*60)
    print('   document.cookie')
    print("   " + "="*60)
    print("   - Paste that line into the console")
    print("   - Press Enter")
    print("   - Copy the result (it will be in quotes)")
    
    print("\n4️⃣ Come back here and paste it!")
    

def process_simple_cookies(cookie_string):
    """Process the simple cookie string from Chrome console."""
    
    # Remove quotes if they're there
    cookie_string = cookie_string.strip()
    if cookie_string.startswith('"') and cookie_string.endswith('"'):
        cookie_string = cookie_string[1:-1]
    
    # Parse cookies into a dictionary
    cookies = {}
    for part in cookie_string.split(';'):
        if '=' in part:
            name, value = part.strip().split('=', 1)
            cookies[name] = value
    
    # Check for required cookies
    required = ['HEB_AMP_DEVICE_ID', 'sst', 'JSESSIONID']
    found = {}
    missing = []
    
    print("\n🔍 Checking your cookies...")
    
    for cookie_name in required:
        if cookie_name in cookies:
            found[cookie_name] = cookies[cookie_name]
            print(f"   ✅ Found: {cookie_name}")
        else:
            missing.append(cookie_name)
            print(f"   ❌ Missing: {cookie_name}")
    
    if missing:
        print(f"\n⚠️  You're missing some required cookies: {', '.join(missing)}")
        print("   Make sure you're logged into HEB.com and try again")
        return None
    
    print(f"\n✅ Perfect! Found all required cookies")
    
    # Create the environment variable format
    env_line = f'HEB_COOKIES="{cookie_string}"'
    
    return env_line


def save_to_env(env_line):
    """Save the cookies to .env file."""
    
    try:
        # Read existing .env file
        env_content = ""
        if os.path.exists('.env'):
            with open('.env', 'r') as f:
                lines = f.readlines()
            # Remove any existing HEB_COOKIES line
            lines = [line for line in lines if not line.strip().startswith('HEB_COOKIES=')]
            env_content = ''.join(lines)
        
        # Add the new line
        env_content += env_line + '\n'
        
        # Write it back
        with open('.env', 'w') as f:
            f.write(env_content)
        
        print(f"✅ Saved to .env file!")
        return True
        
    except Exception as e:
        print(f"❌ Couldn't save to .env file: {e}")
        print(f"\n📝 Manual setup - add this line to your .env file:")
        print(f"   {env_line}")
        return False


def main():
    """Main function - super simple process."""
    
    show_simple_instructions()
    
    print(f"\n" + "="*60)
    print("READY? Paste your cookie result here:")
    print("="*60)
    print("(The text that appeared in Chrome console after running: document.cookie)")
    
    try:
        cookie_input = input("\nPaste here: ").strip()
        
        if not cookie_input:
            print("❌ No input provided")
            return 1
        
        # Process the cookies
        env_line = process_simple_cookies(cookie_input)
        
        if not env_line:
            return 1
        
        print(f"\n📄 Your cookies are ready!")
        print(f"   {env_line[:50]}...")
        
        # Ask if they want to save
        save = input(f"\n💾 Save to .env file? (y/N): ").strip().lower()
        
        if save in ['y', 'yes']:
            if save_to_env(env_line):
                print(f"\n🎉 ALL DONE! You can now test with real cart operations:")
                print(f"   python test_workflow_with_real_cart.py")
                print(f"   python example_workflow_cart_integration.py")
            else:
                print(f"\n📝 You'll need to manually add the line to your .env file")
        else:
            print(f"\n📝 Add this line to your .env file:")
            print(f"   {env_line}")
        
        return 0
        
    except KeyboardInterrupt:
        print(f"\n\nCancelled")
        return 1
    except Exception as e:
        print(f"\n❌ Error: {e}")
        return 1


if __name__ == "__main__":
    exit(main())