"""
单元测试模块
"""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import app
from app.db import Base, get_db
from app.models import User, Post, Category


# 测试数据库配置
SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:"
engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def override_get_db():
    """覆盖数据库依赖"""
    try:
        db = TestingSessionLocal()
        yield db
    finally:
        db.close()


@pytest.fixture(scope="function")
def db_session():
    """创建测试数据库会话"""
    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()
        Base.metadata.drop_all(bind=engine)


@pytest.fixture(scope="function")
def client(db_session):
    """创建测试客户端"""
    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
def test_user(db_session):
    """创建测试用户"""
    user = User(
        username="testuser",
        email="test@example.com",
        display_name="Test User",
        is_active=True
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user


@pytest.fixture
def test_category(db_session):
    """创建测试分类"""
    category = Category(
        name="技术讨论",
        description="技术交流、问题求助",
        sort_order=1,
        is_active=True
    )
    db_session.add(category)
    db_session.commit()
    db_session.refresh(category)
    return category


@pytest.fixture
def test_post(db_session, test_user, test_category):
    """创建测试帖子"""
    post = Post(
        user_id=test_user.user_id,
        category_id=test_category.category_id,
        title="测试帖子",
        content="这是测试内容",
        content_type="markdown"
    )
    db_session.add(post)
    db_session.commit()
    db_session.refresh(post)
    return post


class TestHealthCheck:
    """健康检查测试"""
    
    def test_health_check(self, client):
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert "version" in data


class TestRoot:
    """根路径测试"""
    
    def test_root(self, client):
        response = client.get("/")
        assert response.status_code == 200
        data = response.json()
        assert "name" in data
        assert "version" in data


class TestPosts:
    """帖子 API 测试"""
    
    def test_create_post_unauthorized(self, client):
        """测试未授权创建帖子"""
        response = client.post(
            "/api/v1/posts",
            json={
                "category_id": 1,
                "title": "测试标题",
                "content": "测试内容"
            }
        )
        assert response.status_code == 401
    
    def test_get_post_list(self, client, test_category, test_post):
        """测试获取帖子列表"""
        response = client.get("/api/v1/posts")
        assert response.status_code == 200
        data = response.json()
        assert data["code"] == 200
        assert "items" in data["data"]
    
    def test_get_categories(self, client, test_category):
        """测试获取分类列表"""
        response = client.get("/api/v1/posts/categories/list")
        assert response.status_code == 200
        data = response.json()
        assert data["code"] == 200
        assert len(data["data"]) >= 1


class TestComments:
    """评论 API 测试"""
    
    def test_create_comment_unauthorized(self, client, test_post):
        """测试未授权创建评论"""
        response = client.post(
            "/api/v1/comments",
            json={
                "post_id": test_post.post_id,
                "content": "测试评论"
            }
        )
        assert response.status_code == 401
    
    def test_get_comments_by_post(self, client, test_post):
        """测试获取帖子评论列表"""
        response = client.get(f"/api/v1/comments/post/{test_post.post_id}")
        assert response.status_code == 200
        data = response.json()
        assert data["code"] == 200
        assert "items" in data["data"]


if __name__ == "__main__":
    pytest.main(["-v", __file__])
