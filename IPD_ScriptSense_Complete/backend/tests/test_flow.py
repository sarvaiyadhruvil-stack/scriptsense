def auth(client, name, email, role):
    response = client.post("/api/auth/register", json={"name": name, "email": email, "password": "Password@123", "role": role})
    assert response.status_code == 201, response.text
    return {"Authorization": "Bearer " + response.json()["access_token"]}


def test_complete_flow(client):
    teacher = auth(client, "Teacher", "teacher@example.com", "teacher")
    student = auth(client, "Student", "student@example.com", "student")
    course = client.post("/api/courses", json={"name": "Project Lab"}, headers=teacher)
    assert course.status_code == 201, course.text
    course = course.json()
    assert client.post("/api/courses/join", json={"code": course["code"]}, headers=student).status_code == 200
    assignment = client.post(f"/api/courses/{course['id']}/assignments", json={"title": "Reflection", "description": "Describe your work."}, headers=teacher)
    assert assignment.status_code == 201, assignment.text
    paragraph = "I tested each endpoint myself and wrote down the error messages. My first attempt failed because the field name was wrong. I inspected the documentation, corrected the request, and compared the saved rows with the browser response. This took longer than expected, but it helped me understand the connection between the frontend and backend. "
    uploaded = client.post(f"/api/assignments/{assignment.json()['id']}/submissions", files={"file": ("work.txt", (paragraph * 3).encode(), "text/plain")}, headers=student)
    assert uploaded.status_code == 201, uploaded.text
    submission_id = uploaded.json()["submission"]["id"]
    report = client.get(f"/api/submissions/{submission_id}", headers=student)
    assert report.status_code == 200, report.text
    assert report.json()["paragraphs"]
    assert report.json()["submission"]["detector_method"] == "demo_heuristic"
    reviewed = client.post(f"/api/submissions/{submission_id}/review", json={"decision": "no_concern", "comment": "Process explanation is consistent."}, headers=teacher)
    assert reviewed.status_code == 200, reviewed.text
    dashboard = client.get("/api/dashboard", headers=teacher)
    assert dashboard.status_code == 200
    assert dashboard.json()["stats"]["submissions"] == 1
