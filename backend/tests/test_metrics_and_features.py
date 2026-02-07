"""
Test suite for SIRP-Aseo new features:
1. Metrics endpoints for validators
2. AI evaluation endpoint
3. PyMuPDF PDF extraction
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


class TestHealthAndBasics:
    """Basic health check tests"""
    
    def test_health_endpoint(self):
        """Test /api/health returns healthy status"""
        response = requests.get(f"{BASE_URL}/api/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        print("✅ Health endpoint working")


class TestAuthentication:
    """Authentication tests for both admin and validator"""
    
    def test_admin_login(self):
        """Test admin login returns valid token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD
        })
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert data["user"]["role"] == "admin"
        print(f"✅ Admin login successful - role: {data['user']['role']}")
        return data["access_token"]
    
    def test_validator_login(self):
        """Test validator login returns valid token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": VALIDATOR_EMAIL,
            "password": VALIDATOR_PASSWORD
        })
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert data["user"]["role"] == "validator"
        print(f"✅ Validator login successful - role: {data['user']['role']}")
        return data["access_token"]


class TestMetricsEndpoints:
    """Test metrics endpoints for validators"""
    
    @pytest.fixture
    def admin_token(self):
        """Get admin token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD
        })
        return response.json()["access_token"]
    
    @pytest.fixture
    def validator_token(self):
        """Get validator token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": VALIDATOR_EMAIL,
            "password": VALIDATOR_PASSWORD
        })
        return response.json()["access_token"]
    
    def test_admin_can_get_all_validators_metrics(self, admin_token):
        """Test GET /api/metrics/validators - admin only"""
        headers = {"Authorization": f"Bearer {admin_token}"}
        response = requests.get(f"{BASE_URL}/api/metrics/validators", headers=headers)
        
        assert response.status_code == 200
        data = response.json()
        
        # Validate response structure
        assert "validators" in data
        assert "total_validators" in data
        assert "summary" in data
        assert "total_validations" in data["summary"]
        assert "avg_quality" in data["summary"]
        
        print(f"✅ Admin can access all validators metrics")
        print(f"   - Total validators: {data['total_validators']}")
        print(f"   - Total validations: {data['summary']['total_validations']}")
        print(f"   - Avg quality: {data['summary']['avg_quality']}")
    
    def test_validator_cannot_get_all_validators_metrics(self, validator_token):
        """Test GET /api/metrics/validators - validator should get 403"""
        headers = {"Authorization": f"Bearer {validator_token}"}
        response = requests.get(f"{BASE_URL}/api/metrics/validators", headers=headers)
        
        assert response.status_code == 403
        print("✅ Validator correctly denied access to all validators metrics (403)")
    
    def test_admin_can_get_my_performance(self, admin_token):
        """Test GET /api/metrics/my-performance - admin can access"""
        headers = {"Authorization": f"Bearer {admin_token}"}
        response = requests.get(f"{BASE_URL}/api/metrics/my-performance", headers=headers)
        
        assert response.status_code == 200
        data = response.json()
        
        # Validate response structure
        assert "validator_id" in data
        assert "total_validated" in data
        assert "avg_score_given" in data
        assert "score_distribution" in data
        assert "productivity_score" in data
        
        print(f"✅ Admin can access my-performance metrics")
        print(f"   - Total validated: {data['total_validated']}")
        print(f"   - Productivity score: {data['productivity_score']}")
    
    def test_validator_can_get_my_performance(self, validator_token):
        """Test GET /api/metrics/my-performance - validator can access"""
        headers = {"Authorization": f"Bearer {validator_token}"}
        response = requests.get(f"{BASE_URL}/api/metrics/my-performance", headers=headers)
        
        assert response.status_code == 200
        data = response.json()
        
        # Validate response structure
        assert "validator_id" in data
        assert "total_validated" in data
        assert "avg_score_given" in data
        assert "score_distribution" in data
        assert "productivity_score" in data
        assert "validated_by_iteration" in data
        
        print(f"✅ Validator can access my-performance metrics")
        print(f"   - Validator name: {data.get('validator_name', 'N/A')}")
        print(f"   - Total validated: {data['total_validated']}")
        print(f"   - Avg score given: {data['avg_score_given']}")
        print(f"   - Productivity score: {data['productivity_score']}")
    
    def test_unauthenticated_cannot_access_metrics(self):
        """Test metrics endpoints require authentication"""
        # Test validators endpoint
        response = requests.get(f"{BASE_URL}/api/metrics/validators")
        assert response.status_code in [401, 403]
        
        # Test my-performance endpoint
        response = requests.get(f"{BASE_URL}/api/metrics/my-performance")
        assert response.status_code in [401, 403]
        
        print("✅ Unauthenticated users cannot access metrics endpoints")


class TestEvaluateResponseEndpoint:
    """Test AI evaluation endpoint"""
    
    @pytest.fixture
    def admin_token(self):
        """Get admin token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD
        })
        return response.json()["access_token"]
    
    def test_evaluate_response_endpoint_exists(self, admin_token):
        """Test POST /api/evaluate-response endpoint exists"""
        headers = {"Authorization": f"Bearer {admin_token}"}
        
        # Test with non-existent petition ID
        response = requests.post(
            f"{BASE_URL}/api/evaluate-response?petition_id=non-existent-id",
            headers=headers
        )
        
        # Should return 404 for non-existent petition, not 500 or 405
        assert response.status_code == 404
        data = response.json()
        assert "detail" in data
        print(f"✅ Evaluate response endpoint exists and returns 404 for non-existent petition")
    
    def test_evaluate_response_without_petition_id(self, admin_token):
        """Test POST /api/evaluate-response without petition_id"""
        headers = {"Authorization": f"Bearer {admin_token}"}
        
        response = requests.post(
            f"{BASE_URL}/api/evaluate-response",
            headers=headers
        )
        
        # Should return 422 for missing required parameter
        assert response.status_code == 422
        print("✅ Evaluate response endpoint validates required petition_id parameter")


class TestQualityMetricsEndpoint:
    """Test quality metrics endpoint"""
    
    def test_quality_metrics_endpoint(self):
        """Test GET /api/metrics/quality returns quality data"""
        response = requests.get(f"{BASE_URL}/api/metrics/quality")
        
        assert response.status_code == 200
        data = response.json()
        
        # Validate response structure
        assert "total_petitions" in data
        assert "with_response" in data
        assert "with_human_score" in data
        assert "with_ai_score" in data
        assert "approved" in data
        
        print(f"✅ Quality metrics endpoint working")
        print(f"   - Total petitions: {data['total_petitions']}")
        print(f"   - With response: {data['with_response']}")
        print(f"   - With human score: {data['with_human_score']}")
        print(f"   - Approved: {data['approved']}")


class TestPDFExtraction:
    """Test PDF extraction functionality"""
    
    @pytest.fixture
    def admin_token(self):
        """Get admin token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD
        })
        return response.json()["access_token"]
    
    def test_knowledge_upload_endpoint_exists(self, admin_token):
        """Test knowledge upload endpoint exists"""
        headers = {"Authorization": f"Bearer {admin_token}"}
        
        # Test endpoint exists by sending empty request
        response = requests.post(
            f"{BASE_URL}/api/knowledge/upload",
            headers=headers
        )
        
        # Should return 422 (missing file) not 404 or 500
        assert response.status_code == 422
        print("✅ Knowledge upload endpoint exists")
    
    def test_knowledge_list_endpoint(self, admin_token):
        """Test GET /api/knowledge returns list of documents"""
        headers = {"Authorization": f"Bearer {admin_token}"}
        
        response = requests.get(f"{BASE_URL}/api/knowledge", headers=headers)
        
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        print(f"✅ Knowledge list endpoint working - {len(data)} documents")


class TestValidatorCreation:
    """Test validator user creation for metrics testing"""
    
    @pytest.fixture
    def admin_token(self):
        """Get admin token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD
        })
        return response.json()["access_token"]
    
    def test_ensure_validator_exists(self, admin_token):
        """Ensure test validator exists"""
        headers = {"Authorization": f"Bearer {admin_token}"}
        
        # Try to login as validator first
        login_response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": VALIDATOR_EMAIL,
            "password": VALIDATOR_PASSWORD
        })
        
        if login_response.status_code == 200:
            print("✅ Test validator already exists")
            return
        
        # Create validator if doesn't exist
        create_response = requests.post(
            f"{BASE_URL}/api/auth/register",
            headers=headers,
            json={
                "email": VALIDATOR_EMAIL,
                "password": VALIDATOR_PASSWORD,
                "name": "Validador Test",
                "role": "validator"
            }
        )
        
        if create_response.status_code == 200:
            print("✅ Test validator created successfully")
        elif create_response.status_code == 400:
            # Already exists
            print("✅ Test validator already exists (400 response)")
        else:
            print(f"⚠️ Unexpected response creating validator: {create_response.status_code}")


class TestNavigationEndpoints:
    """Test that all navigation-related endpoints work"""
    
    @pytest.fixture
    def admin_token(self):
        """Get admin token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD
        })
        return response.json()["access_token"]
    
    def test_stats_endpoint(self, admin_token):
        """Test /api/stats endpoint"""
        headers = {"Authorization": f"Bearer {admin_token}"}
        response = requests.get(f"{BASE_URL}/api/stats", headers=headers)
        
        assert response.status_code == 200
        data = response.json()
        assert "total_petitions" in data
        assert "status" in data
        print(f"✅ Stats endpoint working - status: {data['status']}")
    
    def test_iterations_endpoint(self, admin_token):
        """Test /api/iterations endpoint"""
        headers = {"Authorization": f"Bearer {admin_token}"}
        response = requests.get(f"{BASE_URL}/api/iterations", headers=headers)
        
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        print(f"✅ Iterations endpoint working - {len(data)} iterations")
    
    def test_config_endpoint(self, admin_token):
        """Test /api/config endpoint"""
        headers = {"Authorization": f"Bearer {admin_token}"}
        response = requests.get(f"{BASE_URL}/api/config", headers=headers)
        
        assert response.status_code == 200
        data = response.json()
        assert "similarity_threshold" in data
        print(f"✅ Config endpoint working")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
