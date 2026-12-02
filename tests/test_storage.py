import pytest
import app.storage as storage


@pytest.fixture
def db_path(tmp_path):
    path = str(tmp_path / "test.db")
    storage.init_db(path)
    return path


def test_storage_crud(db_path):
    created = storage.add_target("nginx", "tcp", "127.0.0.1", 80, db_path)
    assert created["name"] == "nginx"
    assert isinstance(created["id"], int)
    assert created["created_at"]
    assert created["port"] == 80
    fetched = storage.get_target(created["id"], db_path)
    assert fetched == created


def test_add_crud_no_port(db_path):
    created = storage.add_target(
        "google", "http", "https://google.com", db_path=db_path
    )
    assert created["name"] == "google"
    assert isinstance(created["id"], int)
    assert created["created_at"]
    assert created["port"] is None
    fetched = storage.get_target(created["id"], db_path)
    assert fetched == created


def test_more_than_one(db_path):
    storage.add_target("nginx", "tcp", "127.0.0.1", 80, db_path)
    storage.add_target("nginx2", "tcp", "127.0.0.1", 80, db_path)
    all_items = storage.list_targets(db_path)
    assert len(all_items) == 2
    assert all_items[0]["id"] < all_items[1]["id"]


def test_is_found(db_path):
    created = storage.add_target("nginx", "tcp", "127.0.0.1", 80, db_path)
    assert storage.get_target(created["id"], db_path) == created


def test_not_found(db_path):
    storage.add_target("nginx", "tcp", "127.0.0.1", 80, db_path)
    assert storage.get_target(999, db_path) is None


def test_delete_target(db_path):
    created = storage.add_target("nginx", "tcp", "127.0.0.1", 80, db_path)
    assert storage.delete_target(created["id"], db_path) is True
    assert storage.get_target(created["id"], db_path) is None


def test_delete_not_exist_target(db_path):
    assert storage.delete_target(1, db_path) is False
