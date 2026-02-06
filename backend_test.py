#!/usr/bin/env python3
"""
SIRP-Aseo Backend API Testing Suite
Tests all backend endpoints for the Sistema Inteligente de Respuesta a Peticiones Ciudadanas
"""

import requests
import json
import sys
import os
from datetime import datetime
from pathlib import Path
import tempfile
import pandas as pd

class SIRPAseoAPITester:
    def __init__(self, base_url="https://metodologia-tarifa.preview.emergentagent.com"):
        self.base_url = base_url
        self.api_base = f"{base_url}/api"
        self.tests_run = 0
        self.tests_passed = 0
        self.failed_tests = []
        self.session = requests.Session()
        self.session.headers.update({'Content-Type': 'application/json'})

    def log_test(self, name, success, details=""):
        """Log test result"""
        self.tests_run += 1
        if success:
            self.tests_passed += 1
            print(f"✅ {name} - PASSED")
        else:
            self.failed_tests.append({"name": name, "details": details})
            print(f"❌ {name} - FAILED: {details}")

    def test_health_check(self):
        """Test GET /api/health"""
        try:
            response = self.session.get(f"{self.api_base}/health")
            success = response.status_code == 200
            if success:
                data = response.json()
                success = "status" in data and data["status"] == "healthy"
            self.log_test("Health Check", success, 
                         f"Status: {response.status_code}, Response: {response.text[:100]}")
            return success
        except Exception as e:
            self.log_test("Health Check", False, str(e))
            return False

    def test_get_config(self):
        """Test GET /api/config"""
        try:
            response = self.session.get(f"{self.api_base}/config")
            success = response.status_code == 200
            if success:
                data = response.json()
                required_fields = ['cost_per_million_input', 'cost_per_million_output', 
                                 'similarity_threshold', 'max_iterations']
                success = all(field in data for field in required_fields)
            self.log_test("Get Configuration", success, 
                         f"Status: {response.status_code}, Response: {response.text[:200]}")
            return success, response.json() if success else {}
        except Exception as e:
            self.log_test("Get Configuration", False, str(e))
            return False, {}

    def test_update_config(self):
        """Test PUT /api/config"""
        try:
            # First get current config
            success, current_config = self.test_get_config()
            if not success:
                return False
            
            # Update with new values
            update_data = {
                "cost_per_million_input": 0.080,
                "similarity_threshold": 0.90
            }
            
            response = self.session.put(f"{self.api_base}/config", json=update_data)
            success = response.status_code == 200
            if success:
                data = response.json()
                success = data.get('cost_per_million_input') == 0.080
            
            self.log_test("Update Configuration", success, 
                         f"Status: {response.status_code}, Response: {response.text[:200]}")
            return success
        except Exception as e:
            self.log_test("Update Configuration", False, str(e))
            return False

    def test_get_state(self):
        """Test GET /api/state"""
        try:
            response = self.session.get(f"{self.api_base}/state")
            success = response.status_code == 200
            if success:
                data = response.json()
                required_fields = ['current_iteration', 'total_petitions', 'status']
                success = all(field in data for field in required_fields)
            self.log_test("Get State", success, 
                         f"Status: {response.status_code}, Response: {response.text[:200]}")
            return success, response.json() if success else {}
        except Exception as e:
            self.log_test("Get State", False, str(e))
            return False, {}

    def test_reset_state(self):
        """Test POST /api/state/reset"""
        try:
            response = self.session.post(f"{self.api_base}/state/reset")
            success = response.status_code == 200
            if success:
                data = response.json()
                success = "message" in data
            self.log_test("Reset State", success, 
                         f"Status: {response.status_code}, Response: {response.text[:200]}")
            return success
        except Exception as e:
            self.log_test("Reset State", False, str(e))
            return False

    def test_upload_excel(self):
        """Test POST /api/upload-excel with sample Excel file"""
        try:
            # Create a sample Excel file
            sample_data = {
                'ID': [1, 2, 3, 4, 5],
                'Fecha': ['2024-01-01', '2024-01-02', '2024-01-03', '2024-01-04', '2024-01-05'],
                'Pregunta': [
                    '¿Cuál es la metodología tarifaria vigente?',
                    '¿Cómo se calcula la tarifa de aseo?',
                    '¿Qué documentos necesito para una petición?',
                    '¿Cuáles son los plazos de respuesta?',
                    '¿Dónde puedo consultar la normatividad?'
                ]
            }
            
            df = pd.DataFrame(sample_data)
            
            # Create temporary Excel file
            with tempfile.NamedTemporaryFile(suffix='.xlsx', delete=False) as tmp_file:
                df.to_excel(tmp_file.name, index=False)
                tmp_file_path = tmp_file.name
            
            try:
                # Upload the file - use requests without session for multipart
                with open(tmp_file_path, 'rb') as f:
                    files = {'file': ('test_petitions.xlsx', f, 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')}
                    response = requests.post(f"{self.api_base}/upload-excel", files=files)
                
                success = response.status_code == 200
                if success:
                    data = response.json()
                    success = "unique_petitions" in data and data["unique_petitions"] > 0
                
                self.log_test("Upload Excel File", success, 
                             f"Status: {response.status_code}, Response: {response.text[:300]}")
                return success, response.json() if success else {}
            finally:
                # Clean up temporary file
                os.unlink(tmp_file_path)
                
        except Exception as e:
            self.log_test("Upload Excel File", False, str(e))
            return False, {}

    def test_get_documents(self):
        """Test GET /api/documents"""
        try:
            response = self.session.get(f"{self.api_base}/documents")
            success = response.status_code == 200
            if success:
                data = response.json()
                success = isinstance(data, list)
            self.log_test("Get Documents", success, 
                         f"Status: {response.status_code}, Documents count: {len(data) if success else 0}")
            return success, response.json() if success else []
        except Exception as e:
            self.log_test("Get Documents", False, str(e))
            return False, []

    def test_upload_document(self):
        """Test POST /api/documents with sample document"""
        try:
            # Create a sample text document
            sample_content = """
            METODOLOGÍA TARIFARIA PARA EL SERVICIO DE ASEO
            
            Artículo 1. Objeto y ámbito de aplicación
            La presente metodología establece los criterios y procedimientos para el cálculo de las tarifas del servicio público de aseo.
            
            Artículo 2. Definiciones
            Para efectos de la presente metodología se adoptan las siguientes definiciones:
            - Tarifa: Precio que debe pagar el usuario por la prestación del servicio de aseo.
            - Costo de prestación: Valor económico de los recursos utilizados en la prestación del servicio.
            """
            
            # Create temporary text file
            with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False, encoding='utf-8') as tmp_file:
                tmp_file.write(sample_content)
                tmp_file_path = tmp_file.name
            
            try:
                # Upload the document - use requests without session for multipart
                with open(tmp_file_path, 'rb') as f:
                    files = {'file': ('metodologia_test.txt', f, 'text/plain')}
                    data = {'doc_type': 'methodology'}
                    response = requests.post(f"{self.api_base}/documents", files=files, data=data)
                
                success = response.status_code == 200
                if success:
                    resp_data = response.json()
                    success = "document_id" in resp_data and "chunks_created" in resp_data
                
                self.log_test("Upload Document", success, 
                             f"Status: {response.status_code}, Response: {response.text[:200]}")
                return success, response.json() if success else {}
            finally:
                # Clean up temporary file
                os.unlink(tmp_file_path)
                
        except Exception as e:
            self.log_test("Upload Document", False, str(e))
            return False, {}

    def test_get_iterations(self):
        """Test GET /api/iterations"""
        try:
            response = self.session.get(f"{self.api_base}/iterations")
            success = response.status_code == 200
            if success:
                data = response.json()
                success = isinstance(data, list)
            self.log_test("Get Iterations", success, 
                         f"Status: {response.status_code}, Iterations count: {len(data) if success else 0}")
            return success, response.json() if success else []
        except Exception as e:
            self.log_test("Get Iterations", False, str(e))
            return False, []

    def test_start_iteration(self):
        """Test POST /api/iterations/start"""
        try:
            response = self.session.post(f"{self.api_base}/iterations/start")
            success = response.status_code in [200, 400]  # 400 might be expected if no petitions
            
            if response.status_code == 200:
                data = response.json()
                success = "iteration_id" in data and "iteration_number" in data
                details = f"Started iteration {data.get('iteration_number', 'N/A')}"
            else:
                # Check if it's an expected error (no petitions to process)
                try:
                    error_data = response.json()
                    if "No hay peticiones pendientes" in error_data.get("detail", ""):
                        success = True
                        details = "Expected: No pending petitions to process"
                    else:
                        details = f"Status: {response.status_code}, Error: {error_data.get('detail', 'Unknown')}"
                except:
                    details = f"Status: {response.status_code}, Response: {response.text[:200]}"
            
            self.log_test("Start Iteration", success, details)
            return success
        except Exception as e:
            self.log_test("Start Iteration", False, str(e))
            return False

    def test_get_stats(self):
        """Test GET /api/stats"""
        try:
            response = self.session.get(f"{self.api_base}/stats")
            success = response.status_code == 200
            if success:
                data = response.json()
                required_fields = ['total_petitions', 'unique_petitions', 'current_iteration', 'status']
                success = all(field in data for field in required_fields)
            self.log_test("Get Statistics", success, 
                         f"Status: {response.status_code}, Response: {response.text[:200]}")
            return success, response.json() if success else {}
        except Exception as e:
            self.log_test("Get Statistics", False, str(e))
            return False, {}

    def test_get_petitions(self):
        """Test GET /api/petitions"""
        try:
            response = self.session.get(f"{self.api_base}/petitions?limit=10")
            success = response.status_code == 200
            if success:
                data = response.json()
                success = "petitions" in data and "total" in data
            self.log_test("Get Petitions", success, 
                         f"Status: {response.status_code}, Response: {response.text[:200]}")
            return success, response.json() if success else {}
        except Exception as e:
            self.log_test("Get Petitions", False, str(e))
            return False, {}

    def run_all_tests(self):
        """Run all backend API tests"""
        print("🚀 Starting SIRP-Aseo Backend API Tests")
        print("=" * 60)
        
        # Basic health and configuration tests
        print("\n📋 Basic API Tests:")
        self.test_health_check()
        self.test_get_config()
        self.test_update_config()
        
        # State management tests
        print("\n🔄 State Management Tests:")
        self.test_get_state()
        self.test_reset_state()
        
        # File upload tests
        print("\n📁 File Upload Tests:")
        upload_success, upload_data = self.test_upload_excel()
        
        # Document management tests
        print("\n📚 Document Management Tests:")
        self.test_get_documents()
        doc_success, doc_data = self.test_upload_document()
        
        # Iteration workflow tests
        print("\n🔄 Iteration Workflow Tests:")
        self.test_get_iterations()
        if upload_success:  # Only try to start iteration if we have petitions
            self.test_start_iteration()
        
        # Statistics and results tests
        print("\n📊 Statistics and Results Tests:")
        self.test_get_stats()
        self.test_get_petitions()
        
        # Print summary
        print("\n" + "=" * 60)
        print(f"📊 Test Summary:")
        print(f"   Total Tests: {self.tests_run}")
        print(f"   Passed: {self.tests_passed}")
        print(f"   Failed: {len(self.failed_tests)}")
        print(f"   Success Rate: {(self.tests_passed/self.tests_run*100):.1f}%")
        
        if self.failed_tests:
            print(f"\n❌ Failed Tests:")
            for test in self.failed_tests:
                print(f"   - {test['name']}: {test['details']}")
        
        return self.tests_passed == self.tests_run

def main():
    """Main test execution"""
    tester = SIRPAseoAPITester()
    success = tester.run_all_tests()
    
    # Return appropriate exit code
    return 0 if success else 1

if __name__ == "__main__":
    sys.exit(main())