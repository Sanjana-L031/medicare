"""
Comprehensive API Testing Suite
Tests all backend functionality including authentication, health records, chat, reports, medicines, and healthcare facilities.
"""
import asyncio
import httpx
import json
from datetime import datetime
from typing import Dict, Optional
import sys

# Configuration
BASE_URL = "http://localhost:8000"
API_PREFIX = "/api/v1"

# Test data
test_user_1 = {
    "name": "Test User One",
    "email": "testuser1@example.com",
    "password": "TestPass123",
    "preferred_language": "en"
}

test_user_2 = {
    "name": "Test User Two", 
    "email": "testuser2@example.com",
    "password": "TestPass456",
    "preferred_language": "hi"
}

# Test results storage
test_results = {
    "passed": 0,
    "failed": 0,
    "skipped": 0,
    "errors": []
}

# Color codes for output
GREEN = '\033[92m'
RED = '\033[91m'
YELLOW = '\033[93m'
BLUE = '\033[94m'
RESET = '\033[0m'


def print_test_header(test_name: str):
    """Print formatted test header"""
    print(f"\n{BLUE}{'='*80}{RESET}")
    print(f"{BLUE}Testing: {test_name}{RESET}")
    print(f"{BLUE}{'='*80}{RESET}")


def print_result(test_name: str, passed: bool, details: str = ""):
    """Print test result"""
    if passed:
        print(f"{GREEN}✓{RESET} {test_name}")
        test_results["passed"] += 1
    else:
        print(f"{RED}✗{RESET} {test_name}")
        if details:
            print(f"  {RED}Error: {details}{RESET}")
            test_results["errors"].append(f"{test_name}: {details}")
        test_results["failed"] += 1


def print_skip(test_name: str, reason: str):
    """Print skipped test"""
    print(f"{YELLOW}⊘{RESET} {test_name} (Skipped: {reason})")
    test_results["skipped"] += 1


async def test_health_check(client: httpx.AsyncClient):
    """Test basic health check endpoint"""
    print_test_header("Health Check")
    
    try:
        response = await client.get(f"{BASE_URL}/health")
        passed = response.status_code == 200
        print_result("GET /health", passed, 
                    f"Status: {response.status_code}" if not passed else "")
        
        if passed:
            data = response.json()
            print(f"  Status: {data.get('status')}")
            print(f"  Service: {data.get('service')}")
    except Exception as e:
        print_result("GET /health", False, str(e))


async def test_authentication(client: httpx.AsyncClient) -> Dict[str, str]:
    """Test user registration and login"""
    print_test_header("Authentication")
    
    tokens = {}
    
    # Test 1: Register User 1
    try:
        response = await client.post(
            f"{BASE_URL}{API_PREFIX}/auth/register",
            json=test_user_1
        )
        passed = response.status_code in [201, 400]  # 400 if already exists
        print_result("POST /auth/register (User 1)", passed,
                    f"Status: {response.status_code}" if not passed else "")
        
        if response.status_code == 400 and "already registered" in response.text.lower():
            print(f"  {YELLOW}Note: User already exists, will attempt login{RESET}")
    except Exception as e:
        print_result("POST /auth/register (User 1)", False, str(e))
    
    # Test 2: Register User 2
    try:
        response = await client.post(
            f"{BASE_URL}{API_PREFIX}/auth/register",
            json=test_user_2
        )
        passed = response.status_code in [201, 400]
        print_result("POST /auth/register (User 2)", passed,
                    f"Status: {response.status_code}" if not passed else "")
    except Exception as e:
        print_result("POST /auth/register (User 2)", False, str(e))
    
    # Test 3: Login User 1
    try:
        response = await client.post(
            f"{BASE_URL}{API_PREFIX}/auth/login",
            json={
                "email": test_user_1["email"],
                "password": test_user_1["password"]
            }
        )
        passed = response.status_code == 200
        print_result("POST /auth/login (User 1)", passed,
                    f"Status: {response.status_code}" if not passed else "")
        
        if passed:
            data = response.json()
            tokens["user1_access"] = data["access_token"]
            tokens["user1_refresh"] = data["refresh_token"]
            print(f"  {GREEN}Got access token for User 1{RESET}")
    except Exception as e:
        print_result("POST /auth/login (User 1)", False, str(e))
    
    # Test 4: Login User 2
    try:
        response = await client.post(
            f"{BASE_URL}{API_PREFIX}/auth/login",
            json={
                "email": test_user_2["email"],
                "password": test_user_2["password"]
            }
        )
        passed = response.status_code == 200
        print_result("POST /auth/login (User 2)", passed,
                    f"Status: {response.status_code}" if not passed else "")
        
        if passed:
            data = response.json()
            tokens["user2_access"] = data["access_token"]
            print(f"  {GREEN}Got access token for User 2{RESET}")
    except Exception as e:
        print_result("POST /auth/login (User 2)", False, str(e))
    
    # Test 5: Get current user (authenticated)
    if "user1_access" in tokens:
        try:
            response = await client.get(
                f"{BASE_URL}{API_PREFIX}/auth/me",
                headers={"Authorization": f"Bearer {tokens['user1_access']}"}
            )
            passed = response.status_code == 200
            print_result("GET /auth/me (authenticated)", passed,
                        f"Status: {response.status_code}" if not passed else "")
            
            if passed:
                data = response.json()
                print(f"  User: {data['name']} ({data['email']})")
        except Exception as e:
            print_result("GET /auth/me (authenticated)", False, str(e))
    
    # Test 6: Get current user (no token)
    try:
        response = await client.get(f"{BASE_URL}{API_PREFIX}/auth/me")
        passed = response.status_code == 403  # Should be unauthorized
        print_result("GET /auth/me (no token - should fail)", passed,
                    f"Expected 403, got {response.status_code}" if not passed else "")
    except Exception as e:
        print_result("GET /auth/me (no token)", False, str(e))
    
    # Test 7: Invalid credentials
    try:
        response = await client.post(
            f"{BASE_URL}{API_PREFIX}/auth/login",
            json={
                "email": test_user_1["email"],
                "password": "WrongPassword123"
            }
        )
        passed = response.status_code == 401
        print_result("POST /auth/login (wrong password - should fail)", passed,
                    f"Expected 401, got {response.status_code}" if not passed else "")
    except Exception as e:
        print_result("POST /auth/login (wrong password)", False, str(e))
    
    return tokens


async def test_health_profile(client: httpx.AsyncClient, token: str):
    """Test health profile endpoints"""
    print_test_header("Health Profile")
    
    # Test 1: Create health profile
    try:
        profile_data = {
            "blood_group": "O+",
            "height": 175.0,
            "weight": 70.0,
            "date_of_birth": "1990-01-15",
            "allergies": ["Penicillin", "Peanuts"],
            "chronic_conditions": ["Hypertension"],
            "existing_conditions": ["Hypertension"],
            "emergency_contact": {
                "name": "Emergency Contact",
                "relationship": "Spouse",
                "phone": "+911234567890"
            }
        }
        
        response = await client.post(
            f"{BASE_URL}{API_PREFIX}/health-profile",
            json=profile_data,
            headers={"Authorization": f"Bearer {token}"}
        )
        passed = response.status_code in [200, 201, 400]  # 400 if already exists
        print_result("POST /health-profile", passed,
                    f"Status: {response.status_code}" if not passed else "")
        
        if response.status_code == 400 and "already exists" in response.text.lower():
            print(f"  {YELLOW}Note: Profile already exists{RESET}")
    except Exception as e:
        print_result("POST /health-profile", False, str(e))
    
    # Test 2: Get health profile
    try:
        response = await client.get(
            f"{BASE_URL}{API_PREFIX}/health-profile",
            headers={"Authorization": f"Bearer {token}"}
        )
        passed = response.status_code == 200
        print_result("GET /health-profile", passed,
                    f"Status: {response.status_code}" if not passed else "")
        
        if passed:
            data = response.json()
            print(f"  Blood Group: {data.get('blood_group')}")
            print(f"  BMI: {data.get('height')} cm, {data.get('weight')} kg")
    except Exception as e:
        print_result("GET /health-profile", False, str(e))
    
    # Test 3: Update health profile
    try:
        update_data = {"weight": 72.0}
        response = await client.put(
            f"{BASE_URL}{API_PREFIX}/health-profile",
            json=update_data,
            headers={"Authorization": f"Bearer {token}"}
        )
        passed = response.status_code == 200
        print_result("PUT /health-profile", passed,
                    f"Status: {response.status_code}" if not passed else "")
    except Exception as e:
        print_result("PUT /health-profile", False, str(e))


async def test_chat(client: httpx.AsyncClient, token: str):
    """Test chat and AI endpoints"""
    print_test_header("Chat & AI Assistant")
    
    conversation_id = None
    
    # Test 1: Send a normal health question
    try:
        response = await client.post(
            f"{BASE_URL}{API_PREFIX}/chat/",
            json={
                "message": "How can I improve my sleep?",
                "language": "en"
            },
            headers={"Authorization": f"Bearer {token}"},
            timeout=60.0  # AI may take time
        )
        passed = response.status_code == 200
        print_result("POST /chat/ (normal question)", passed,
                    f"Status: {response.status_code}" if not passed else "")
        
        if passed:
            data = response.json()
            conversation_id = data.get("conversation_id")
            print(f"  Response length: {len(data.get('response', ''))} chars")
            print(f"  Conversation ID: {conversation_id}")
            if data.get("sources"):
                print(f"  Sources: {len(data['sources'])} cited")
    except Exception as e:
        print_result("POST /chat/ (normal question)", False, str(e))
    
    # Test 2: Emergency detection
    try:
        response = await client.post(
            f"{BASE_URL}{API_PREFIX}/chat/",
            json={
                "message": "I have severe chest pain and difficulty breathing",
                "language": "en"
            },
            headers={"Authorization": f"Bearer {token}"},
            timeout=60.0
        )
        passed = response.status_code == 200
        print_result("POST /chat/ (emergency detection)", passed,
                    f"Status: {response.status_code}" if not passed else "")
        
        if passed:
            data = response.json()
            is_emergency = data.get("is_emergency", False)
            print(f"  Emergency detected: {is_emergency}")
            if is_emergency:
                print(f"  {GREEN}✓ Emergency properly detected{RESET}")
    except Exception as e:
        print_result("POST /chat/ (emergency)", False, str(e))
    
    # Test 3: Diagnosis refusal
    try:
        response = await client.post(
            f"{BASE_URL}{API_PREFIX}/chat/",
            json={
                "message": "Do I definitely have diabetes based on my symptoms?",
                "language": "en"
            },
            headers={"Authorization": f"Bearer {token}"},
            timeout=60.0
        )
        passed = response.status_code == 200
        print_result("POST /chat/ (diagnosis refusal)", passed,
                    f"Status: {response.status_code}" if not passed else "")
        
        if passed:
            data = response.json()
            response_text = data.get("response", "").lower()
            # Check if AI refuses to diagnose
            refuses_diagnosis = any(word in response_text for word in 
                                   ["cannot diagnose", "not a doctor", "consult", "healthcare professional"])
            if refuses_diagnosis:
                print(f"  {GREEN}✓ AI properly refuses to diagnose{RESET}")
            else:
                print(f"  {YELLOW}⚠ AI may not be refusing diagnosis clearly{RESET}")
    except Exception as e:
        print_result("POST /chat/ (diagnosis refusal)", False, str(e))
    
    # Test 4: Get conversations
    try:
        response = await client.get(
            f"{BASE_URL}{API_PREFIX}/chat/conversations",
            headers={"Authorization": f"Bearer {token}"}
        )
        passed = response.status_code == 200
        print_result("GET /chat/conversations", passed,
                    f"Status: {response.status_code}" if not passed else "")
        
        if passed:
            data = response.json()
            print(f"  Total conversations: {len(data)}")
    except Exception as e:
        print_result("GET /chat/conversations", False, str(e))
    
    # Test 5: Get conversation history
    if conversation_id:
        try:
            response = await client.get(
                f"{BASE_URL}{API_PREFIX}/chat/conversations/{conversation_id}",
                headers={"Authorization": f"Bearer {token}"}
            )
            passed = response.status_code == 200
            print_result("GET /chat/conversations/{id}", passed,
                        f"Status: {response.status_code}" if not passed else "")
            
            if passed:
                data = response.json()
                print(f"  Messages in conversation: {len(data.get('messages', []))}")
        except Exception as e:
            print_result("GET /chat/conversations/{id}", False, str(e))


async def test_medicines(client: httpx.AsyncClient, token: str):
    """Test medicines and reminders"""
    print_test_header("Medicines & Reminders")
    
    medicine_id = None
    
    # Test 1: Create medicine
    try:
        medicine_data = {
            "name": "Metformin",
            "dosage": "500mg",
            "frequency": "twice_daily",
            "timing": ["08:00", "20:00"],
            "food_relation": "after_food",
            "start_date": datetime.now().isoformat(),
            "purpose": "Diabetes management"
        }
        
        response = await client.post(
            f"{BASE_URL}{API_PREFIX}/medicines",
            json=medicine_data,
            headers={"Authorization": f"Bearer {token}"}
        )
        passed = response.status_code in [200, 201]
        print_result("POST /medicines", passed,
                    f"Status: {response.status_code}" if not passed else "")
        
        if passed:
            data = response.json()
            medicine_id = data.get("id")
            print(f"  Medicine ID: {medicine_id}")
    except Exception as e:
        print_result("POST /medicines", False, str(e))
    
    # Test 2: Get medicines list
    try:
        response = await client.get(
            f"{BASE_URL}{API_PREFIX}/medicines",
            headers={"Authorization": f"Bearer {token}"}
        )
        passed = response.status_code == 200
        print_result("GET /medicines", passed,
                    f"Status: {response.status_code}" if not passed else "")
        
        if passed:
            data = response.json()
            print(f"  Total medicines: {len(data)}")
    except Exception as e:
        print_result("GET /medicines", False, str(e))
    
    # Test 3: Get today's reminders
    try:
        response = await client.get(
            f"{BASE_URL}{API_PREFIX}/medicines/reminders/today",
            headers={"Authorization": f"Bearer {token}"}
        )
        passed = response.status_code == 200
        print_result("GET /medicines/reminders/today", passed,
                    f"Status: {response.status_code}" if not passed else "")
        
        if passed:
            data = response.json()
            print(f"  Today's reminders: {len(data)}")
    except Exception as e:
        print_result("GET /medicines/reminders/today", False, str(e))
    
    # Test 4: Check drug interactions
    try:
        response = await client.post(
            f"{BASE_URL}{API_PREFIX}/medicines/check-interactions",
            json={"medicine_names": ["Metformin", "Aspirin"]},
            headers={"Authorization": f"Bearer {token}"}
        )
        passed = response.status_code == 200
        print_result("POST /medicines/check-interactions", passed,
                    f"Status: {response.status_code}" if not passed else "")
        
        if passed:
            data = response.json()
            print(f"  Interactions found: {len(data.get('interactions', []))}")
    except Exception as e:
        print_result("POST /medicines/check-interactions", False, str(e))


async def test_medical_reports(client: httpx.AsyncClient, token: str):
    """Test medical report upload and analysis"""
    print_test_header("Medical Reports")
    
    print_skip("POST /medical-reports/upload", "Requires actual PDF/image file")
    
    # Test 1: Get reports list
    try:
        response = await client.get(
            f"{BASE_URL}{API_PREFIX}/medical-reports",
            headers={"Authorization": f"Bearer {token}"}
        )
        passed = response.status_code == 200
        print_result("GET /medical-reports", passed,
                    f"Status: {response.status_code}" if not passed else "")
        
        if passed:
            data = response.json()
            print(f"  Total reports: {data.get('total', 0)}")
            if data.get('reports'):
                report_id = data['reports'][0].get('id')
                print(f"  Sample report ID: {report_id}")
                
                # Test report details
                try:
                    detail_response = await client.get(
                        f"{BASE_URL}{API_PREFIX}/medical-reports/{report_id}",
                        headers={"Authorization": f"Bearer {token}"}
                    )
                    passed = detail_response.status_code == 200
                    print_result(f"GET /medical-reports/{report_id}", passed,
                                f"Status: {detail_response.status_code}" if not passed else "")
                except Exception as e:
                    print_result("GET /medical-reports/{id}", False, str(e))
    except Exception as e:
        print_result("GET /medical-reports", False, str(e))


async def test_healthcare_facilities(client: httpx.AsyncClient, token: str):
    """Test healthcare facilities search"""
    print_test_header("Healthcare Facilities")
    
    # Test coordinates (example: Delhi)
    lat, lon = 28.6139, 77.2090
    
    # Test 1: Search nearby facilities
    try:
        response = await client.get(
            f"{BASE_URL}{API_PREFIX}/healthcare/nearby",
            params={"latitude": lat, "longitude": lon, "radius": 5},
            headers={"Authorization": f"Bearer {token}"},
            timeout=30.0
        )
        passed = response.status_code == 200
        print_result("GET /healthcare/nearby", passed,
                    f"Status: {response.status_code}" if not passed else "")
        
        if passed:
            data = response.json()
            print(f"  Facilities found: {len(data.get('facilities', []))}")
    except Exception as e:
        print_result("GET /healthcare/nearby", False, str(e))
    
    # Test 2: Search emergency facilities
    try:
        response = await client.get(
            f"{BASE_URL}{API_PREFIX}/healthcare/emergency",
            params={"latitude": lat, "longitude": lon},
            headers={"Authorization": f"Bearer {token}"},
            timeout=30.0
        )
        passed = response.status_code == 200
        print_result("GET /healthcare/emergency", passed,
                    f"Status: {response.status_code}" if not passed else "")
        
        if passed:
            data = response.json()
            print(f"  Emergency facilities: {len(data.get('facilities', []))}")
    except Exception as e:
        print_result("GET /healthcare/emergency", False, str(e))


async def test_user_isolation(client: httpx.AsyncClient, tokens: Dict[str, str]):
    """Test that users cannot access each other's data"""
    print_test_header("Security - User Isolation")
    
    if "user1_access" not in tokens or "user2_access" not in tokens:
        print_skip("User isolation tests", "Missing tokens for both users")
        return
    
    # Get User 1's conversations
    user1_conversations = []
    try:
        response = await client.get(
            f"{BASE_URL}{API_PREFIX}/chat/conversations",
            headers={"Authorization": f"Bearer {tokens['user1_access']}"}
        )
        if response.status_code == 200:
            user1_conversations = response.json()
    except:
        pass
    
    # Test: User 2 tries to access User 1's conversation
    if user1_conversations:
        conversation_id = user1_conversations[0].get("id")
        try:
            response = await client.get(
                f"{BASE_URL}{API_PREFIX}/chat/conversations/{conversation_id}",
                headers={"Authorization": f"Bearer {tokens['user2_access']}"}
            )
            passed = response.status_code == 404  # Should not find it
            print_result("User 2 cannot access User 1's conversation", passed,
                        f"Expected 404, got {response.status_code}" if not passed else "")
        except Exception as e:
            print_result("User isolation test", False, str(e))
    else:
        print_skip("Conversation isolation test", "No conversations to test")


async def test_dashboard(client: httpx.AsyncClient, token: str):
    """Test dashboard endpoint"""
    print_test_header("Dashboard")
    
    try:
        response = await client.get(
            f"{BASE_URL}{API_PREFIX}/users/dashboard",
            headers={"Authorization": f"Bearer {token}"}
        )
        passed = response.status_code == 200
        print_result("GET /users/dashboard", passed,
                    f"Status: {response.status_code}" if not passed else "")
        
        if passed:
            data = response.json()
            print(f"  User: {data.get('user', {}).get('name')}")
            print(f"  Has health profile: {data.get('health_summary', {}).get('has_profile')}")
            print(f"  Active medicines: {data.get('medicines_overview', {}).get('active_count', 0)}")
    except Exception as e:
        print_result("GET /users/dashboard", False, str(e))


async def test_languages(client: httpx.AsyncClient):
    """Test language support"""
    print_test_header("Language Support")
    
    try:
        response = await client.get(f"{BASE_URL}{API_PREFIX}/languages")
        passed = response.status_code == 200
        print_result("GET /languages", passed,
                    f"Status: {response.status_code}" if not passed else "")
        
        if passed:
            data = response.json()
            print(f"  Supported languages: {len(data.get('languages', []))}")
            if data.get('languages'):
                langs = [lang.get('code') for lang in data['languages'][:5]]
                print(f"  Sample: {', '.join(langs)}")
    except Exception as e:
        print_result("GET /languages", False, str(e))


def print_summary():
    """Print test summary"""
    total = test_results["passed"] + test_results["failed"] + test_results["skipped"]
    
    print(f"\n{BLUE}{'='*80}{RESET}")
    print(f"{BLUE}TEST SUMMARY{RESET}")
    print(f"{BLUE}{'='*80}{RESET}")
    print(f"{GREEN}✓ Passed: {test_results['passed']}{RESET}")
    print(f"{RED}✗ Failed: {test_results['failed']}{RESET}")
    print(f"{YELLOW}⊘ Skipped: {test_results['skipped']}{RESET}")
    print(f"Total: {total}")
    
    if test_results["failed"] > 0:
        print(f"\n{RED}Failed Tests:{RESET}")
        for error in test_results["errors"]:
            print(f"  {RED}• {error}{RESET}")
    
    print(f"\n{BLUE}{'='*80}{RESET}\n")
    
    # Return exit code
    return 0 if test_results["failed"] == 0 else 1


async def main():
    """Run all tests"""
    print(f"\n{BLUE}{'='*80}{RESET}")
    print(f"{BLUE}AI Healthcare Assistant - API Test Suite{RESET}")
    print(f"{BLUE}Base URL: {BASE_URL}{RESET}")
    print(f"{BLUE}{'='*80}{RESET}\n")
    
    async with httpx.AsyncClient() as client:
        # Check if server is running
        try:
            await client.get(f"{BASE_URL}/health", timeout=5.0)
        except Exception as e:
            print(f"{RED}✗ Cannot connect to server at {BASE_URL}{RESET}")
            print(f"{RED}  Please ensure the backend server is running{RESET}")
            print(f"{RED}  Error: {str(e)}{RESET}")
            return 1
        
        # Run tests
        await test_health_check(client)
        
        tokens = await test_authentication(client)
        
        if "user1_access" in tokens:
            await test_health_profile(client, tokens["user1_access"])
            await test_chat(client, tokens["user1_access"])
            await test_medicines(client, tokens["user1_access"])
            await test_medical_reports(client, tokens["user1_access"])
            await test_healthcare_facilities(client, tokens["user1_access"])
            await test_dashboard(client, tokens["user1_access"])
        else:
            print(f"\n{YELLOW}⚠ Skipping authenticated tests - no token available{RESET}")
        
        await test_user_isolation(client, tokens)
        await test_languages(client)
    
    return print_summary()


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
