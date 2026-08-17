import pytest
import requests
import uuid

BASE_URL = "http://localhost:8001"

@pytest.fixture(scope="module")
def test_user():
    return {
        "username": f"user_{uuid.uuid4().hex[:6]}",
        "password": "testpassword123"
    }

def test_register_user(test_user):
    """Test that registration returns user info and tokens."""
    response = requests.post(f"{BASE_URL}/auth/register", json=test_user)
    assert response.status_code == 201
    data = response.json()
    assert "access_token" in data
    assert "refresh_token" in data
    assert data["username"] == test_user["username"]
    assert data["token_type"] == "bearer"

def test_login_user(test_user):
    """Test that login returns valid tokens."""
    payload = {
        "username": test_user["username"],
        "password": test_user["password"]
    }
    response = requests.post(f"{BASE_URL}/auth/login", data=payload)
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert "refresh_token" in data
    pytest.access_token = data["access_token"]
    pytest.refresh_token = data["refresh_token"]

def test_get_me():
    """Test retrieving current user profile."""
    headers = {"Authorization": f"Bearer {pytest.access_token}"}
    response = requests.get(f"{BASE_URL}/auth/me", headers=headers)
    assert response.status_code == 200
    assert "username" in response.json()

def test_refresh_token():
    """Test rotating tokens via refresh token."""
    payload = {"refresh_token": pytest.refresh_token}
    response = requests.post(f"{BASE_URL}/auth/refresh", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert "refresh_token" in data
    assert data["refresh_token"] != pytest.refresh_token
    pytest.access_token = data["access_token"] # Update for logout test

def test_logout():
    """Test blacklisting token and clearing sessions."""
    headers = {"Authorization": f"Bearer {pytest.access_token}"}
    response = requests.post(f"{BASE_URL}/auth/logout", headers=headers)
    assert response.status_code == 200
    assert "message" in response.json()

    # Verify access token is now invalid
    response = requests.get(f"{BASE_URL}/auth/me", headers=headers)
    assert response.status_code == 401
