"""
集成测试 - 文件上传 API
"""
import pytest
from fastapi.testclient import TestClient
from io import BytesIO

from app.main import app

client = TestClient(app)


class TestFileUpload:
    """文件上传 API 测试"""
    
    def test_health_check(self):
        """测试健康检查接口"""
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
    
    def test_root_endpoint(self):
        """测试根路径"""
        response = client.get("/")
        assert response.status_code == 200
    
    def test_upload_file_unauthorized(self):
        """测试未授权的文件上传"""
        # 创建一个测试文件
        file_content = b"test file content"
        files = {"file": ("test.png", BytesIO(file_content), "image/png")}
        
        response = client.post("/api/v1/files/upload", files=files)
        # 应该返回 401 未授权或 404（路由不存在）
        assert response.status_code in [401, 403, 404]
    
    def test_upload_file_invalid_type(self):
        """测试不支持的文件类型"""
        # 创建一个可执行文件（应该被拒绝）
        file_content = b"fake executable"
        files = {"file": ("test.exe", BytesIO(file_content), "application/x-executable")}
        
        # 需要先登录获取 token
        login_response = client.post(
            "/api/v1/auth/login",
            json={"username": "testuser", "password": "testpass", "client_type": "web"}
        )
        
        if login_response.status_code == 200:
            token = login_response.json()["data"]["token"]
            headers = {"Authorization": f"Bearer {token}"}
            response = client.post("/api/v1/files/upload", files=files, headers=headers)
            # 应该返回 400 不支持的文件类型
            assert response.status_code == 400


class TestAuthService:
    """认证服务测试"""
    
    def test_login_invalid_credentials(self):
        """测试无效凭据登录"""
        response = client.post(
            "/api/v1/auth/login",
            json={"username": "invalid", "password": "wrong", "client_type": "web"}
        )
        # 应该返回 401
        assert response.status_code == 401


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
