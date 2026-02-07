"""
Authentication and User Management Tests for SIRP-Aseo
Tests login, logout, user creation, role-based access control
"""
import pytest
import requests
import os

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Test credentials
ADMIN_EMAIL = "admin@sirp-aseo.com"
ADMIN_PASSWORD = "admin123"
VALIDATOR_EMAIL = "validador@sirp-aseo.com"
VALIDATOR_PASSWORD = "val123"


@pytest.fixture(scope="module")
def api_client():
    """Shared requests session"""
    session = requests.Session()
    session.headers.update({"Content-Type": "application/json"})
    return session


@pytest.fixture(scope="module")
def admin_token(api_client):
    """Get admin authentication token"""
    response = api_client.post(f"{BASE_URL}/api/auth/login", json={
        "email": ADMIN_EMAIL,
        "password": ADMIN_PASSWORD
    })
    if response.status_code == 200:
        return response.json().get("access_token")
    pytest.skip("Admin authentication failed - skipping authenticated tests")


@pytest.fixture(scope="module")
def validator_token(api_client):
    """Get validator authentication token"""
    response = api_client.post(f"{BASE_URL}/api/auth/login", json={
        "email": VALIDATOR_EMAIL,
        "password": VALIDATOR_PASSWORD
    })
    if response.status_code == 200:
        return response.json().get("access_token")
    pytest.skip("Validator authentication failed - skipping validator tests")


@pytest.fixture
def admin_client(api_client, admin_token):
    """Session with admin auth header"""
    api_client.headers.update({"Authorization": f"Bearer {admin_token}"})
    return api_client


@pytest.fixture
def validator_client(api_client, validator_token):
    """Session with validator auth header"""
    api_client.headers.update({"Authorization": f"Bearer {validator_token}"})
    return api_client


class TestHealthCheck:
    """Basic health check tests"""
    
    def test_health_endpoint(self, api_client):
        """Test /api/health returns healthy status"""
        response = api_client.get(f"{BASE_URL}/api/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert "timestamp" in data


class TestAdminLogin:
    """Admin login tests"""
    
    def test_admin_login_success(self, api_client):
        """Test admin can login with valid credentials"""
        response = api_client.post(f"{BASE_URL}/api/auth/login", json={
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD
        })
        assert response.status_code == 200
        data = response.json()
        
        # Verify token structure
        assert "access_token" in data
        assert "token_type" in data
        assert data["token_type"] == "bearer"
        
        # Verify user data
        assert "user" in data
        user = data["user"]
        assert user["email"] == ADMIN_EMAIL
        assert user["role"] == "admin"
        assert user["is_active"] == True
        assert "id" in user
        assert "name" in user
    
    def test_admin_login_invalid_password(self, api_client):
        """Test admin login fails with wrong password"""
        response = api_client.post(f"{BASE_URL}/api/auth/login", json={
            "email": ADMIN_EMAIL,
            "password": "wrongpassword"
        })
        assert response.status_code == 401
        data = response.json()
        assert "detail" in data
        assert "incorrecto" in data["detail"].lower() or "incorrect" in data["detail"].lower()


class TestValidatorLogin:
    """Validator login tests"""
    
    def test_validator_login_success(self, api_client):
        """Test validator can login with valid credentials"""
        response = api_client.post(f"{BASE_URL}/api/auth/login", json={
            "email": VALIDATOR_EMAIL,
            "password": VALIDATOR_PASSWORD
        })
        assert response.status_code == 200
        data = response.json()
        
        # Verify token structure
        assert "access_token" in data
        assert "token_type" in data
        
        # Verify user data
        user = data["user"]
        assert user["email"] == VALIDATOR_EMAIL
        assert user["role"] == "validator"
        assert user["is_active"] == True
    
    def test_validator_login_invalid_password(self, api_client):
        """Test validator login fails with wrong password"""
        response = api_client.post(f"{BASE_URL}/api/auth/login", json={
            "email": VALIDATOR_EMAIL,
            "password": "wrongpassword"
        })
        assert response.status_code == 401


class TestInvalidLogin:
    """Invalid login tests"""
    
    def test_login_nonexistent_user(self, api_client):
        """Test login fails for non-existent user"""
        response = api_client.post(f"{BASE_URL}/api/auth/login", json={
            "email": "nonexistent@test.com",
            "password": "anypassword"
        })
        assert response.status_code == 401
        data = response.json()
        assert "detail" in data
    
    def test_login_empty_credentials(self, api_client):
        """Test login fails with empty credentials"""
        response = api_client.post(f"{BASE_URL}/api/auth/login", json={
            "email": "",
            "password": ""
        })
        assert response.status_code in [401, 422]  # Either unauthorized or validation error


class TestAuthMe:
    """Test /api/auth/me endpoint"""
    
    def test_auth_me_admin(self, api_client, admin_token):
        """Test /api/auth/me returns admin user info"""
        response = api_client.get(
            f"{BASE_URL}/api/auth/me",
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        
        assert data["email"] == ADMIN_EMAIL
        assert data["role"] == "admin"
        assert data["is_active"] == True
        assert "id" in data
        assert "name" in data
        assert "assigned_petitions_count" in data
    
    def test_auth_me_validator(self, api_client, validator_token):
        """Test /api/auth/me returns validator user info"""
        response = api_client.get(
            f"{BASE_URL}/api/auth/me",
            headers={"Authorization": f"Bearer {validator_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        
        assert data["email"] == VALIDATOR_EMAIL
        assert data["role"] == "validator"
    
    def test_auth_me_no_token(self, api_client):
        """Test /api/auth/me fails without token"""
        response = api_client.get(f"{BASE_URL}/api/auth/me")
        assert response.status_code in [401, 403]
    
    def test_auth_me_invalid_token(self, api_client):
        """Test /api/auth/me fails with invalid token"""
        response = api_client.get(
            f"{BASE_URL}/api/auth/me",
            headers={"Authorization": "Bearer invalid_token_here"}
        )
        assert response.status_code == 401


class TestUserManagement:
    """User management tests (admin only)"""
    
    def test_list_users_admin(self, api_client, admin_token):
        """Test admin can list all users"""
        response = api_client.get(
            f"{BASE_URL}/api/users",
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        
        assert isinstance(data, list)
        assert len(data) >= 2  # At least admin and validator
        
        # Verify user structure
        for user in data:
            assert "id" in user
            assert "email" in user
            assert "name" in user
            assert "role" in user
            assert "is_active" in user
    
    def test_list_users_validator_forbidden(self, api_client, validator_token):
        """Test validator cannot list users"""
        response = api_client.get(
            f"{BASE_URL}/api/users",
            headers={"Authorization": f"Bearer {validator_token}"}
        )
        assert response.status_code == 403
        data = response.json()
        assert "detail" in data
        assert "administrador" in data["detail"].lower() or "admin" in data["detail"].lower()
    
    def test_create_user_admin(self, api_client, admin_token):
        """Test admin can create new user"""
        import uuid
        test_email = f"TEST_user_{uuid.uuid4().hex[:8]}@test.com"
        
        response = api_client.post(
            f"{BASE_URL}/api/auth/register",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={
                "email": test_email,
                "password": "testpass123",
                "name": "Test User",
                "role": "validator"
            }
        )
        assert response.status_code == 200
        data = response.json()
        
        assert data["email"] == test_email.lower()
        assert data["role"] == "validator"
        assert data["is_active"] == True
        
        # Cleanup - delete the test user
        user_id = data["id"]
        api_client.delete(
            f"{BASE_URL}/api/users/{user_id}",
            headers={"Authorization": f"Bearer {admin_token}"}
        )
    
    def test_create_user_validator_forbidden(self, api_client, validator_token):
        """Test validator cannot create users"""
        response = api_client.post(
            f"{BASE_URL}/api/auth/register",
            headers={"Authorization": f"Bearer {validator_token}"},
            json={
                "email": "newuser@test.com",
                "password": "testpass123",
                "name": "New User",
                "role": "validator"
            }
        )
        assert response.status_code == 403


class TestToggleUserActive:
    """Test user activation/deactivation"""
    
    def test_toggle_user_active(self, api_client, admin_token):
        """Test admin can toggle user active status"""
        # First create a test user
        import uuid
        test_email = f"TEST_toggle_{uuid.uuid4().hex[:8]}@test.com"
        
        create_response = api_client.post(
            f"{BASE_URL}/api/auth/register",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={
                "email": test_email,
                "password": "testpass123",
                "name": "Toggle Test User",
                "role": "validator"
            }
        )
        assert create_response.status_code == 200
        user_id = create_response.json()["id"]
        
        # Toggle to inactive
        toggle_response = api_client.put(
            f"{BASE_URL}/api/users/{user_id}/toggle-active",
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        assert toggle_response.status_code == 200
        data = toggle_response.json()
        assert data["is_active"] == False
        
        # Toggle back to active
        toggle_response2 = api_client.put(
            f"{BASE_URL}/api/users/{user_id}/toggle-active",
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        assert toggle_response2.status_code == 200
        data2 = toggle_response2.json()
        assert data2["is_active"] == True
        
        # Cleanup
        api_client.delete(
            f"{BASE_URL}/api/users/{user_id}",
            headers={"Authorization": f"Bearer {admin_token}"}
        )


class TestDeleteUser:
    """Test user deletion"""
    
    def test_delete_user_admin(self, api_client, admin_token):
        """Test admin can delete user"""
        # First create a test user
        import uuid
        test_email = f"TEST_delete_{uuid.uuid4().hex[:8]}@test.com"
        
        create_response = api_client.post(
            f"{BASE_URL}/api/auth/register",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={
                "email": test_email,
                "password": "testpass123",
                "name": "Delete Test User",
                "role": "validator"
            }
        )
        assert create_response.status_code == 200
        user_id = create_response.json()["id"]
        
        # Delete the user
        delete_response = api_client.delete(
            f"{BASE_URL}/api/users/{user_id}",
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        assert delete_response.status_code == 200
        
        # Verify user is deleted - list users and check
        list_response = api_client.get(
            f"{BASE_URL}/api/users",
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        users = list_response.json()
        user_ids = [u["id"] for u in users]
        assert user_id not in user_ids


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
