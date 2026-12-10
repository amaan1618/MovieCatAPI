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

print("checking GET /movies/{id}")
# fetching a movie via id
check("fetch movie with id that does not exist", requests.get(BASE + "/movies/999", headers=admin), 404)
check("fetch movie with id that does exist", requests.get(BASE + "/movies/1", headers=admin), 200, lambda d: d["title"] == "Inception" and d["year"] == 2010)
check("fetch movie with no role", requests.get(BASE + "/movies/2"), 401)

print("checking GET /movies")
# Checking movie retrieval and genre/rating filters
check("get movies with no role", requests.get(BASE + "/movies"), 401)
check("get movies with user role", requests.get(BASE + "/movies", headers=user), 200)
check("get movies with admin role", requests.get(BASE + "/movies", headers=admin), 200)
check("filter movies by genre", requests.get(BASE + "/movies?genre=sci-fi", headers=user), 200, lambda d: all(m["genre"].lower() == "sci-fi" for m in d))
check("filter movies by minimum rating", requests.get(BASE + "/movies?min_rating=9", headers=user), 200, lambda d: all(m["rating"] >= 9 for m in d))
check("filter movies by genre and minimum rating", requests.get(BASE + "/movies?genre=action&min_rating=8.5", headers=user), 200, lambda d: all(m["genre"].lower() == "action" and m["rating"] >= 8.5 for m in d))
check("filter movies by non-existent genre", requests.get(BASE + "/movies?genre=horror", headers=user), 200, lambda d: d == [])
check("filter movies with invalid minimum rating", requests.get(BASE + "/movies?min_rating=11", headers=user), 422)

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

print("checking POST /users")
# Checking user creation and duplicate email validation
NEW_USER = {"name": "Test User", "email": "test@example.com"}
check("post user with no role", requests.post(BASE + "/users", json=NEW_USER), 401)
check("post user with invalid role", requests.post(BASE + "/users", json=NEW_USER, headers={"X-Role": "guest"}), 401)
check("post user with invalid body", requests.post(BASE + "/users", json={"name": "A", "email": "invalid"}, headers=user), 422)
check("post user with user role", requests.post(BASE + "/users", json=NEW_USER, headers=user), 201, lambda d: d["name"] == "Test User" and d["email"] == "test@example.com")
check("post user with duplicate email", requests.post(BASE + "/users", json=NEW_USER, headers=admin), 409)

print("checking GET /users")
# Checking user retrieval and admin-only access
check("get users with no role", requests.get(BASE + "/users"), 401)
check("get users with invalid role", requests.get(BASE + "/users", headers={"X-Role": "guest"}), 401)
check("get users with user role", requests.get(BASE + "/users", headers=user), 403)
check("get users with admin role", requests.get(BASE + "/users", headers=admin), 200, lambda d: isinstance(d, list) and all("id" in u and "name" in u and "email" in u for u in d))

print("checking GET /health")
check("health check with no role", requests.get(BASE + "/health"), 200, lambda d: d["status"] == "ok")
check("health check with user role", requests.get(BASE + "/health", headers=user), 200, lambda d: d["status"] == "ok")

print("checking GET /users/{id}/watchlist")
check("get watchlist with no role", requests.get(BASE + "/users/1/watchlist"), 401)
check("get watchlist for user that does not exist", requests.get(BASE + "/users/999/watchlist", headers=user), 404)
check("get watchlist with user role", requests.get(BASE + "/users/1/watchlist", headers=user), 200, lambda d: isinstance(d, list) and len(d) == 3)
check("get watchlist with admin role", requests.get(BASE + "/users/2/watchlist", headers=admin), 200, lambda d: d == [])

print("checking PATCH /users/{id}")
check("patch user with no role", requests.patch(BASE + "/users/1", json={"name": "Asha New"}), 401)
check("patch user that does not exist", requests.patch(BASE + "/users/999", json={"name": "Ghost"}, headers=user), 404)
check("patch user with duplicate email", requests.patch(BASE + "/users/1", json={"email": "ravi@example.com"}, headers=user), 409)
check("patch user with user role", requests.patch(BASE + "/users/1", json={"name": "Asha Updated"}, headers=user), 200, lambda d: d["name"] == "Asha Updated")
check("patch user with admin role", requests.patch(BASE + "/users/2", json={"name": "Ravi Updated"}, headers=admin), 200, lambda d: d["name"] == "Ravi Updated")

print("checking POST /watchlist")
# User 1 initially has 3 movies (ids 1, 2, 3) on watchlist
check("add to watchlist with no role", requests.post(BASE + "/watchlist", json={"user_id": 1, "movie_id": 5}), 401)
check("add to watchlist with invalid body", requests.post(BASE + "/watchlist", json={"user_id": -1, "movie_id": 5}, headers=user), 422)
check("add to watchlist for non-existent user", requests.post(BASE + "/watchlist", json={"user_id": 999, "movie_id": 5}, headers=user), 404)
check("add to watchlist for non-existent movie", requests.post(BASE + "/watchlist", json={"user_id": 1, "movie_id": 999}, headers=user), 404)
check("add duplicate movie to watchlist", requests.post(BASE + "/watchlist", json={"user_id": 1, "movie_id": 1}, headers=user), 409)
check("add 4th movie to user 1 watchlist", requests.post(BASE + "/watchlist", json={"user_id": 1, "movie_id": 5}, headers=user), 201, lambda d: d["user_id"] == 1 and d["movie_id"] == 5)
check("add 5th movie to user 1 watchlist", requests.post(BASE + "/watchlist", json={"user_id": 1, "movie_id": 6}, headers=admin), 201, lambda d: d["user_id"] == 1 and d["movie_id"] == 6)
check("add 6th movie when watchlist is full (max 5)", requests.post(BASE + "/watchlist", json={"user_id": 1, "movie_id": 7}, headers=user), 409)

print("checking DELETE /watchlist/{id}")
check("delete watchlist item with no role", requests.delete(BASE + "/watchlist/4"), 401)
check("delete watchlist item that does not exist", requests.delete(BASE + "/watchlist/999", headers=user), 404)
check("delete watchlist item with user role", requests.delete(BASE + "/watchlist/4", headers=user), 204)
check("delete watchlist item with admin role", requests.delete(BASE + "/watchlist/5", headers=admin), 204)

print("checking GET /users/{id}")
check("get user with no role", requests.get(BASE + "/users/1"), 401)
check("get user with user role ", requests.get(BASE + "/users/1", headers=user), 200)
check("get user with admin role ", requests.get(BASE + "/users/1", headers=admin), 200)
check("get user that does not exist", requests.get(BASE + "/users/999", headers=admin), 404)

print("checking DELETE /users/{id}")
check("delete user with no role", requests.delete(BASE + "/users/2"), 401)
check("delete user with user role", requests.delete(BASE + "/users/2", headers=user), 403)
check("delete user that does not exist", requests.delete(BASE + "/users/999", headers=admin), 404)
check("delete user with admin role", requests.delete(BASE + "/users/1", headers=admin), 204)
check("verify deleted user is gone", requests.get(BASE + "/users/1", headers=admin), 404)

print("checking GET /stats")
check("get report with no role", requests.get(BASE + "/stats"), 401)
check("get report with user role", requests.get(BASE + "/stats", headers=user), 403)
check("get report with admin role", requests.get(BASE+"/stats", headers=admin), 200)

print("checking GET /watchlist")
check("get every watchlist with no role", requests.get(BASE + "/watchlist"), 401)
check("get every watchlist with user role", requests.get(BASE + "/watchlist", headers=user), 403)
check("get every watchlist with admin role", requests.get(BASE + "/watchlist",headers=admin), 200)
check("filter watchlists with user_id", requests.get(BASE + "/watchlist?user_id=1", headers=admin),200, lambda d: all(i["user_id"] == 1 for i in d))
check("filter watchlists with movie_id", requests.get(BASE + "/watchlist?movie_id=1",headers=admin), 200, lambda d: all(i["movie_id"] == 1 for i in d))

print("checking DELETE /watchlist/movie/{movie_id}")
# Checking removal of a movie from all watchlists
check("remove movie from watchlist with no role", requests.delete(BASE + "/watchlist/movie/1"), 401)
check("remove movie from watchlist with user role", requests.delete(BASE + "/watchlist/movie/1", headers=user), 403)
check("remove non-existent movie from watchlist", requests.delete(BASE + "/watchlist/movie/999", headers=admin), 404)
check("remove movie from all watchlists with admin role", requests.delete(BASE + "/watchlist/movie/1", headers=admin), 204)
check("verify movie removed from all watchlists", requests.get(BASE + "/watchlist?movie_id=1", headers=admin), 200, lambda d: d == [])

print("\nPassed: " + str(passed) + "   Failed: " + str(failed))
sys.exit(1 if failed > 0 else 0)