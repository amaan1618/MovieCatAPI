import sys 
import requests 

BASE = "http://127.0.0.1:8000"          # where your server is running 

passed = 0 
failed = 0 

def check(name, response, expected_status, test=None): 

    """PASS if the status code is the expected one and, when a test is given, 
    the test says True for the reply body (the reply, turned into Python data).""" 

    global passed, failed 
    ok = response.status_code == expected_status 

    if ok and test is not None: 
        try: 
            ok = test(response.json()) 
        except Exception:                # the reply had a different shape than expected 
            ok = False 

    if ok: 
        passed = passed + 1 
        print("PASS  " + name) 

    else: 
        failed = failed + 1 
        print("FAIL  " + name + "  (got " + str(response.status_code) + ", expected " + str(expected_status) + ")  " + response.text[:100]) 


admin = {"X-Role": "admin"}              # one headers dictionary for each role 
user = {"X-Role": "user"} 

MATRIX = {"title": "The Matrix", "year": 1999, "genre": "sci-fi", "duration": 136, "language": "English", "rating": 8.7}

print("checking GET /movies")
# fetching a movie via id
check("fetch movie with id that does not exist", requests.get(BASE + "/movies/999", headers=admin), 404) 
check("fetch movie with id that does exist", requests.get(BASE + "/movies/1", headers=admin), 200, lambda d: d["title"] == "Inception" and d["year"] == 2010)
check("fetch movie with no role", requests.get(BASE + "/movies/2"), 401)

print("checking POST /movies")
# posting a movie
check("post movie with no role", requests.post(BASE + "/movies", json=MATRIX), 401)
check("post movie with user role", requests.post(BASE + "/movies", json=MATRIX, headers=user), 403)
check("post movie with admin role", requests.post(BASE + "/movies", json=MATRIX, headers=admin), 201, lambda d: d["title"] == "The Matrix" and d["year"] == 1999)
check("post movie with same title and year", requests.post(BASE + "/movies", json=MATRIX, headers=admin), 409)

print("checking PATCH /movies")
# patching a movie
check("patch movie with no role", requests.patch(BASE + "/movies/1", json={"rating": 9.0}), 401)
check("patch movie with user role", requests.patch(BASE + "/movies/1", json={"rating": 9.0}, headers=user), 403)
check("patch movie with admin role", requests.patch(BASE + "/movies/1", json={"rating": 9.0}, headers=admin), 200, lambda d: d["rating"] == 9.0)
check("patch movie which does not exist", requests.patch(BASE + "/movies/999", json={"rating": 9.0}, headers=admin), 404)
check("patch movie to have same title and year as another", requests.patch(BASE + "/movies/1", json={"title": "The Matrix", "year": 1999}, headers=admin), 409)

print("checking DELETE /movies")
# deleting a movie
check("delete movie with no role", requests.delete(BASE + "/movies/4"), 401)
check("delete movie with user role", requests.delete(BASE + "/movies/4", headers=user), 403)
check("delete movie which does not exist", requests.delete(BASE + "/movies/420", headers=admin), 404)
check("delete movie included in a watchlist", requests.delete(BASE + "/movies/1", headers=admin), 409)
check("delete movie with admin role", requests.delete(BASE + "/movies/4", headers=admin), 204)

print("\nPassed: " + str(passed) + "   Failed: " + str(failed)) 
sys.exit(1 if failed > 0 else 0)