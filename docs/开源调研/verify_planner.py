import os, re, sys, tempfile
sys.path.insert(0, r"D:\职业规划\开源调研_学情提醒\repos\smart_study_planner_designed")
import app as planner

tmp = tempfile.TemporaryDirectory()
planner.DB_PATH = os.path.join(tmp.name, "verify.db")
planner.init_db()
planner.app.config["TESTING"] = True
c = planner.app.test_client()

def csrf(path):
    html = c.get(path).get_data(as_text=True)
    m = re.search(r'name="csrf_token" value="([^"]+)"', html)
    return m.group(1)

r = c.post("/register", data={
    "name": "Demo", "email": "demo@example.com",
    "password": "Passw0rd1", "confirm": "Passw0rd1",
    "csrf_token": csrf("/register")}, follow_redirects=True)
print("register:", r.status_code, "Welcome" in r.get_data(as_text=True))
r = c.post("/subjects/new", data={
    "name": "数学", "color": "#4f46e5", "csrf_token": csrf("/subjects/new")},
    follow_redirects=True)
print("add subject:", r.status_code)
for path in ("/dashboard", "/reports", "/deadlines", "/schedule"):
    r = c.get(path)
    print(path, r.status_code, len(r.get_data()))
tmp.cleanup()
