# This script tests the registration endpoint of your backend API.
# Required pip install: httpx python-dotenv

import os
import getpass
import httpx
from dotenv import load_dotenv

def main():
    """
    A simple CLI tool to test user registration via the backend API.
    """
    load_dotenv(override=True)
    
    # The backend is expected to be running locally on port 8000
    base_url = os.getenv("API_BASE_URL", "http://127.0.0.1:8000")
    register_url = f"{base_url}/auth/register"

    print("--- Backend API Registration Tester ---")
    
    # 1. Prompt for user details based on the UserCreate schema
    username = input("Enter username (3-50 characters): ")
    email = input("Enter email: ")
    try:
        password = getpass.getpass("Enter password (min 8 characters, will be hidden): ")
    except Exception as error:
        print(f"ERROR: Could not read password: {error}")
        return

    if not all([username, email, password]):
        print("❌ Error: Username, email, and password cannot be empty.")
        return

    # 2. Construct the request payload
    user_data = {
        "username": username,
        "email": email,
        "password": password
    }

    print(f"\nAttempting to register user via: {register_url}...")

    try:
        # 3. Make the POST request to the backend endpoint
        with httpx.Client() as client:
            response = client.post(register_url, json=user_data)

        print("\n--- Result ---")
        
        # 4. Check the response and provide feedback
        if response.status_code == 201: # status.HTTP_201_CREATED
            response_data = response.json()
            print(f"✅ Success! Registration successful.")
            print(f"   Message: {response_data.get('message')}")
            print(f"   User ID: {response_data.get('user_id')}")
        else:
            print(f"❌ Error during registration (HTTP {response.status_code}):")
            try:
                # Try to print the JSON error response from FastAPI
                error_details = response.json()
                print(f"   Response: {error_details}")
            except Exception:
                # Fallback if the response is not JSON
                print(f"   Response: {response.text}")

    except httpx.ConnectError as e:
        print("\n--- Result ---")
        print(f"❌ Connection Error: Could not connect to the backend at {base_url}.")
        print("   Please ensure your FastAPI backend server is running.")
    except Exception as e:
        print("\n--- Result ---")
        print(f"❌ An unexpected error occurred: {e}")


if __name__ == "__main__":
    main()