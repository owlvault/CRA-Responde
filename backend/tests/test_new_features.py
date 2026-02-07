"""
Test suite for SIRP-Aseo new features:
1. Human vs AI Comparison endpoint
2. Notifications system
3. Export metrics to Excel
4. Service Worker (frontend check)
"""
import pytest
import requests
import os

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

class TestAuthentication:
    """Authentication tests for getting tokens"""
    
    @pytest.fixture(scope="class")
    def admin_token(self):
        """Get admin token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": "admin@sirp-aseo.com",
            "password": "admin123"
        })
        assert response.status_code == 200, f"Admin login failed: {response.text}"
        return response.json()['access_token']
    
    @pytest.fixture(scope="class")
    def validator_token(self):
        """Get validator token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": "validador@sirp-aseo.com",
            "password": "val123"
        })
        assert response.status_code == 200, f"Validator login failed: {response.text}"
        return response.json()['access_token']
    
    def test_admin_login(self, admin_token):
        """Test admin login returns valid token"""
        assert admin_token is not None
        assert len(admin_token) > 0
        print("✅ Admin login successful")
    
    def test_validator_login(self, validator_token):
        """Test validator login returns valid token"""
        assert validator_token is not None
        assert len(validator_token) > 0
        print("✅ Validator login successful")


class TestHumanVsAIComparison:
    """Tests for GET /api/comparison/human-vs-ai endpoint"""
    
    @pytest.fixture(scope="class")
    def admin_token(self):
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": "admin@sirp-aseo.com",
            "password": "admin123"
        })
        return response.json()['access_token']
    
    @pytest.fixture(scope="class")
    def validator_token(self):
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": "validador@sirp-aseo.com",
            "password": "val123"
        })
        return response.json()['access_token']
    
    def test_comparison_endpoint_exists(self, admin_token):
        """Test that comparison endpoint exists and returns data"""
        response = requests.get(
            f"{BASE_URL}/api/comparison/human-vs-ai",
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        data = response.json()
        
        # Verify response structure
        assert "scatter_data" in data, "Response should contain scatter_data"
        assert "statistics" in data, "Response should contain statistics"
        assert "outliers" in data, "Response should contain outliers"
        assert "by_iteration" in data, "Response should contain by_iteration"
        print("✅ GET /api/comparison/human-vs-ai returns correct structure")
    
    def test_comparison_statistics_structure(self, admin_token):
        """Test that statistics have correct fields"""
        response = requests.get(
            f"{BASE_URL}/api/comparison/human-vs-ai",
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        data = response.json()
        stats = data.get("statistics", {})
        
        # Check statistics fields
        expected_fields = ["total_compared", "correlation", "agreement_rate", "avg_discrepancy"]
        for field in expected_fields:
            assert field in stats, f"Statistics should contain {field}"
        print("✅ Statistics structure is correct")
    
    def test_comparison_requires_auth(self):
        """Test that comparison endpoint requires authentication"""
        response = requests.get(f"{BASE_URL}/api/comparison/human-vs-ai")
        assert response.status_code in [401, 403], f"Expected 401/403, got {response.status_code}"
        print("✅ Comparison endpoint requires authentication")
    
    def test_validator_can_access_comparison(self, validator_token):
        """Test that validators can also access comparison data"""
        response = requests.get(
            f"{BASE_URL}/api/comparison/human-vs-ai",
            headers={"Authorization": f"Bearer {validator_token}"}
        )
        assert response.status_code == 200, f"Validator should access comparison: {response.text}"
        print("✅ Validator can access comparison endpoint")


class TestNotifications:
    """Tests for notifications system"""
    
    @pytest.fixture(scope="class")
    def admin_token(self):
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": "admin@sirp-aseo.com",
            "password": "admin123"
        })
        return response.json()['access_token']
    
    @pytest.fixture(scope="class")
    def validator_token(self):
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": "validador@sirp-aseo.com",
            "password": "val123"
        })
        return response.json()['access_token']
    
    def test_get_notifications_endpoint(self, admin_token):
        """Test GET /api/notifications returns list"""
        response = requests.get(
            f"{BASE_URL}/api/notifications",
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        data = response.json()
        
        # Verify response structure
        assert "notifications" in data, "Response should contain notifications list"
        assert "unread_count" in data, "Response should contain unread_count"
        assert isinstance(data["notifications"], list), "notifications should be a list"
        assert isinstance(data["unread_count"], int), "unread_count should be an integer"
        print("✅ GET /api/notifications returns correct structure")
    
    def test_notifications_requires_auth(self):
        """Test that notifications endpoint requires authentication"""
        response = requests.get(f"{BASE_URL}/api/notifications")
        assert response.status_code in [401, 403], f"Expected 401/403, got {response.status_code}"
        print("✅ Notifications endpoint requires authentication")
    
    def test_mark_notification_read_endpoint_exists(self, admin_token):
        """Test PUT /api/notifications/{id}/read endpoint exists"""
        # Try with a fake ID - should return 404 or similar, not 405 (method not allowed)
        response = requests.put(
            f"{BASE_URL}/api/notifications/fake-id-12345/read",
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        # Should be 404 (not found) or 200 (if somehow exists), not 405 (method not allowed)
        assert response.status_code in [200, 404], f"Expected 200/404, got {response.status_code}: {response.text}"
        print("✅ PUT /api/notifications/{id}/read endpoint exists")
    
    def test_mark_all_notifications_read_endpoint(self, admin_token):
        """Test PUT /api/notifications/read-all endpoint"""
        response = requests.put(
            f"{BASE_URL}/api/notifications/read-all",
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        data = response.json()
        assert "message" in data or "marked_count" in data, "Response should contain message or marked_count"
        print("✅ PUT /api/notifications/read-all works correctly")
    
    def test_validator_can_access_notifications(self, validator_token):
        """Test that validators can access their notifications"""
        response = requests.get(
            f"{BASE_URL}/api/notifications",
            headers={"Authorization": f"Bearer {validator_token}"}
        )
        assert response.status_code == 200, f"Validator should access notifications: {response.text}"
        print("✅ Validator can access notifications")


class TestExportMetricsExcel:
    """Tests for GET /api/export/metrics/excel endpoint"""
    
    @pytest.fixture(scope="class")
    def admin_token(self):
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": "admin@sirp-aseo.com",
            "password": "admin123"
        })
        return response.json()['access_token']
    
    @pytest.fixture(scope="class")
    def validator_token(self):
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": "validador@sirp-aseo.com",
            "password": "val123"
        })
        return response.json()['access_token']
    
    def test_export_metrics_excel_endpoint(self, admin_token):
        """Test GET /api/export/metrics/excel returns Excel file"""
        response = requests.get(
            f"{BASE_URL}/api/export/metrics/excel",
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        # Check content type is Excel
        content_type = response.headers.get('content-type', '')
        assert 'spreadsheet' in content_type or 'excel' in content_type or 'octet-stream' in content_type, \
            f"Expected Excel content type, got: {content_type}"
        
        # Check content disposition header for filename
        content_disp = response.headers.get('content-disposition', '')
        assert '.xlsx' in content_disp or len(response.content) > 0, \
            "Response should be an Excel file"
        
        print("✅ GET /api/export/metrics/excel returns Excel file")
    
    def test_export_metrics_requires_admin(self, validator_token):
        """Test that export metrics requires admin role"""
        response = requests.get(
            f"{BASE_URL}/api/export/metrics/excel",
            headers={"Authorization": f"Bearer {validator_token}"}
        )
        assert response.status_code == 403, f"Expected 403 for validator, got {response.status_code}"
        print("✅ Export metrics requires admin role")
    
    def test_export_metrics_requires_auth(self):
        """Test that export metrics requires authentication"""
        response = requests.get(f"{BASE_URL}/api/export/metrics/excel")
        assert response.status_code in [401, 403], f"Expected 401/403, got {response.status_code}"
        print("✅ Export metrics requires authentication")


class TestServiceWorker:
    """Tests for Service Worker availability"""
    
    def test_service_worker_file_exists(self):
        """Test that service-worker.js is accessible"""
        response = requests.get(f"{BASE_URL}/service-worker.js")
        # Service worker should be served from frontend, not backend API
        # It might return 404 from backend, but should be accessible from frontend
        print(f"Service worker response status: {response.status_code}")
        # This is informational - the actual SW is served by frontend
        print("ℹ️ Service Worker file check (served by frontend, not backend)")


class TestAutoAssignWithNotifications:
    """Tests for auto-assign with notifications feature"""
    
    @pytest.fixture(scope="class")
    def admin_token(self):
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": "admin@sirp-aseo.com",
            "password": "admin123"
        })
        return response.json()['access_token']
    
    def test_auto_assign_endpoint_exists(self, admin_token):
        """Test that auto-assign endpoint exists"""
        # Try with iteration 0 (likely no petitions)
        response = requests.post(
            f"{BASE_URL}/api/users/auto-assign-iteration/0",
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        # Should return 400 (no petitions) or 200 (success), not 404 (not found)
        assert response.status_code in [200, 400], f"Expected 200/400, got {response.status_code}: {response.text}"
        print("✅ Auto-assign endpoint exists")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
