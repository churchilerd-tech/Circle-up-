def test_root_endpoint(client):
    response = client.get("/")
    assert response.status_code == 200
    assert isinstance(response.json(), dict)
def test_my_groups_requires_authentication(client):
    response = client.get("/my-groups")
    assert response.status_code == 401
def test_create_group_requires_authentication(client):
    response = client.post(
        "/create-group",
        json={
            "group_name": "Test Group",
            "created_by": 1,
            "max_members": 10,
            "allow_member_invites": True,
            "allow_member_leave": True,
            "allow_member_edit_details": True
        }
    )
    assert response.status_code == 401
