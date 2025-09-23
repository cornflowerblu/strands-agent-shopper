"""
Quick parser to extract HEB cookies from exported JSON file.
"""
import json
import os
from pathlib import Path

def parse_heb_cookies_from_json(json_file_path):
    """Parse HEB cookies from Chrome exported JSON file."""
    
    # Required cookies for HEB Shopping Agent
    required_cookies = ["HEB_AMP_DEVICE_ID", "sst", "JSESSIONID"]
    
    try:
        with open(json_file_path, 'r') as f:
            cookies_data = json.load(f)
        
        print(f"🍪 Parsing cookies from: {json_file_path}")
        
        # Get the cookies array from the JSON
        cookies_array = cookies_data.get('cookies', [])
        print(f"📊 Total cookies found: {len(cookies_array)}")
        
        # Extract cookies by name
        found_cookies = {}
        
        for cookie in cookies_array:
            cookie_name = cookie.get('name', '')
            cookie_value = cookie.get('value', '')
            
            if cookie_name in required_cookies:
                found_cookies[cookie_name] = cookie_value
                print(f"✅ Found: {cookie_name} = {cookie_value[:20]}...")
        
        # Check if we got all required cookies
        missing = [name for name in required_cookies if name not in found_cookies]
        
        if missing:
            print(f"❌ Missing required cookies: {', '.join(missing)}")
            return None
        
        print(f"\n🎉 Success! Found all {len(required_cookies)} required cookies")
        
        # Create cookie string for .env file
        cookie_string = "; ".join([f"{name}={value}" for name, value in found_cookies.items()])
        
        print(f"\n📝 Cookie string for .env file:")
        print(f'HEB_COOKIES="{cookie_string}"')
        
        # Offer to save to .env file
        save_to_env = input("\n💾 Save to .env file? (y/n): ").lower().strip()
        
        if save_to_env == 'y':
            env_path = Path('.env')
            
            # Read existing .env or create new
            env_lines = []
            if env_path.exists():
                with open(env_path, 'r') as f:
                    env_lines = f.readlines()
            
            # Remove any existing HEB_COOKIES line
            env_lines = [line for line in env_lines if not line.startswith('HEB_COOKIES=')]
            
            # Add new HEB_COOKIES line
            env_lines.append(f'HEB_COOKIES="{cookie_string}"\n')
            
            # Write back to .env
            with open(env_path, 'w') as f:
                f.writelines(env_lines)
            
            print(f"✅ Saved cookies to {env_path}")
            print("🚀 Ready to test with real cart operations!")
        
        return found_cookies
        
    except Exception as e:
        print(f"❌ Error parsing JSON file: {e}")
        return None

if __name__ == "__main__":
    # Look for the JSON file - update this path to your downloaded file
    json_file = os.environ["JSON_PATH"]
    
    if not os.path.exists(json_file):
        print(f"❌ File not found: {json_file}")
        print("📁 Please check the file path or update it in the script")
    else:
        cookies = parse_heb_cookies_from_json(json_file)
        
        if cookies:
            print(f"\n✨ All done! You can now run:")
            print(f"   python test_workflow_with_real_cart.py")
            print(f"   python example_workflow_cart_integration.py")