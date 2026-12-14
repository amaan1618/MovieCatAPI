"""
Movie Catalogue (FastAPI)
Run:  pip install -r requirements.txt
      uvicorn main:app --reload     # then open http://127.0.0.1:8000/docs
Roles are sent in the X-Role header: "admin" or "user".
"""
import json
import os
from typing import Optional

from fastapi import FastAPI, Header, HTTPException, Query, Response
from pydantic import BaseModel, Field

app = FastAPI(title="Movie Catalogue")

# ============================================================
# 1 · SETTINGS
# ============================================================
MAX_WATCHLIST = 5          # a user can keep at most 5 movies on the watchlist
VALID_ROLES = ("admin", "user")

# ============================================================
# 2 · STORAGE  (3 JSON files, created on first start)
# ============================================================
MOVIES_FILE = "movies.json"
USERS_FILE = "users.json"
WATCH_FILE = "watchlist.json"

STARTER_MOVIES = [
    {"id": 1, "title": "Inception", "year": 2010, "genre": "sci-fi", "duration": 148, "language": "English", "rating": 8.8},
    {"id": 2, "title": "3 Idiots", "year": 2009, "genre": "comedy", "duration": 170, "language": "Hindi", "rating": 8.4},
    {"id": 3, "title": "The Shawshank Redemption", "year": 1994, "genre": "drama", "duration": 142, "language": "English", "rating": 9.3},
    {"id": 4, "title": "Interstellar", "year": 2014, "genre": "sci-fi", "duration": 169, "language": "English", "rating": 8.7},
    {"id": 5, "title": "Kantara", "year": 2022, "genre": "action", "duration": 148, "language": "Kannada", "rating": 8.2},
    {"id": 6, "title": "Kal Ho Naa Ho", "year": 2003, "genre": "romance", "duration": 186, "language": "Hindi", "rating": 7.9},
    {"id": 7, "title": "The Dark Knight", "year": 2008, "genre": "action", "duration": 152, "language": "English", "rating": 9.0},
    {"id": 8, "title": "Paddington 2", "year": 2017, "genre": "comedy", "duration": 103, "language": "English", "rating": 7.8},
]
STARTER_USERS = [
    {"id": 1, "name": "Asha Rao", "email": "asha@example.com"},
    {"id": 2, "name": "Ravi Kumar", "email": "ravi@example.com"},
]
STARTER_WATCHLIST = [
    {"id": 1, "user_id": 1, "movie_id": 1},
    {"id": 2, "user_id": 1, "movie_id": 2},
    {"id": 3, "user_id": 1, "movie_id": 3},
]

def save_data(path, data):
    with open(path, "w") as f:
        json.dump(data, f, indent=2)


def load_data(path, starter):
    """First start: create the file with starter data. Otherwise read it.
    A missing/damaged file must not crash the server -> we fall back to starter data."""
    if not os.path.exists(path):
        save_data(path, starter)
        return list(starter)
    try:
        with open(path) as f:
            return json.load(f)
    except (json.JSONDecodeError, OSError):
        save_data(path, starter)
        return list(starter)


movies = load_data(MOVIES_FILE, STARTER_MOVIES)
users = load_data(USERS_FILE, STARTER_USERS)
watchlist = load_data(WATCH_FILE, STARTER_WATCHLIST)      #items: {id, user_id, movie_id}

# ============================================================
# 3 · MODELS  (In = callers send, Out = our reply)
# ============================================================
class MovieIn(BaseModel):
    title: str = Field(..., min_length=1, max_length=100)
    year: int = Field(..., ge=1888, le=2100)
    genre: str = Field(..., min_length=1)
    duration: int = Field(..., gt=0, le=600)        # minutes
    language: str = Field(..., min_length=1)
    rating: float = Field(0, ge=0, le=10)


class MovieUpdate(BaseModel):                        # every field optional for PATCH
    title: Optional[str] = Field(None, min_length=1, max_length=100)
    year: Optional[int] = Field(None, ge=1888, le=2100)
    genre: Optional[str] = Field(None, min_length=1)
    duration: Optional[int] = Field(None, gt=0, le=600)
    language: Optional[str] = Field(None, min_length=1)
    rating: Optional[float] = Field(None, ge=0, le=10)


class MovieOut(MovieIn):
    id: int


class UserIn(BaseModel):
    name: str = Field(..., min_length=2, max_length=60)
    email: str = Field(..., pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

class UserUpdate(BaseModel):    # every field optional for PATCH
    name: Optional[str] = Field(None, min_length=2, max_length=60)
    email: Optional[str] = Field(None, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

class UserOut(UserIn):
    id: int


class WatchIn(BaseModel):
    user_id: int = Field(..., gt=0)
    movie_id: int = Field(..., gt=0)


class WatchOut(WatchIn):
    id: int


# ============================================================
# 4 · HELPERS
# ============================================================
def check_role(x_role, allowed):
    #401 -> don't know you
    #403 -> know you, but not allowed
    if x_role is None or x_role not in VALID_ROLES:
        raise HTTPException(status_code=401, detail="Unknown role (X-Role header missing or invalid)")
    if x_role not in allowed:
        raise HTTPException(status_code=403, detail=f"The role '{x_role}' is not allowed to do this")


def next_id(items):
    return max((i["id"] for i in items), default=0) + 1 #logic for assigning unique id, pick max out of all present ids and add 1


def find_movie(movie_id):
    for m in movies: #iterate through all movies and check if the id matches, if yes return the movie object, else raise 404
        if m["id"] == movie_id:
            return m
    raise HTTPException(status_code=404, detail="Movie not found")


def find_user(user_id):
    for u in users: #iterate through all users and check if the id matches, if yes return the user object, else raise 404
        if u["id"] == user_id:
            return u
    raise HTTPException(status_code=404, detail="User not found")


def find_watch_item(item_id):
    for w in watchlist: #iterate through all watchlist items and check if the id matches, if yes return the watchlist item object, else raise 404
        if w["id"] == item_id:
            return w
    raise HTTPException(status_code=404, detail="Watchlist item not found")

# ============================================================
# 5 · ENDPOINTS
# ============================================================

# ---------- Catalogue ----------
@app.get("/health")
def health():
    return {"status": "ok"}

@app.get("/movies", response_model=list[MovieOut])
def list_movies(
    genre: Optional[str] = None,
    title: Optional[str] = None,
    min_rating: float = Query(0, ge=0, le=10),
    language: Optional[str] = None,
    duration: Optional[int] = Query(None, gt=0),  # max duration in minutes
    x_role: Optional[str] = Header(None),
):
    check_role(x_role, ["user", "admin"])
    results = []
    for m in movies:
        if title is not None and title.lower() not in m["title"].lower():  # partial, case-insensitive
            continue
        if genre is not None and m["genre"].lower() != genre.lower():
            continue
        if language is not None and m["language"].lower() != language.lower():
            continue
        if duration is not None and m["duration"] > duration:  # "at most N minutes"
            continue
        if m["rating"] < min_rating:
            continue
        results.append(m)
    return results

@app.get("/movies/{movie_id}", response_model=MovieOut)
def get_movie(movie_id: int, x_role: Optional[str] = Header(None)):
    check_role(x_role, ["user","admin"])
    return find_movie(movie_id)

@app.post("/movies", response_model=MovieOut, status_code=201)
def add_movie(body: MovieIn, x_role: Optional[str] = Header(None)):
    check_role(x_role, ["admin"])
    for m in movies:
        if m["title"].lower() == body.title.lower() and m["year"] == body.year: #checking unique title and release date pair, ex Dune(1984) and Dune(2021)
            raise HTTPException(status_code=409, detail="This movie already exists") #raising 409 since duplicate is found

    movie = {"id": next_id(movies)} #assigning id
    movie.update(body.model_dump()) #updating the movie object with the data from the request body
    movies.append(movie)
    save_data(MOVIES_FILE, movies) #appended data to movies and saving to the file to permanently store it
    return movie


@app.patch("/movies/{movie_id}", response_model=MovieOut)
def update_movie(movie_id: int, body: MovieUpdate, x_role: Optional[str] = Header(None)):
    check_role(x_role, ["admin"])
    movie = find_movie(movie_id) #returns the movie object, if not found raises exception 404

    changes = {k: v for k, v in body.model_dump(exclude_unset=True).items() if v is not None} #exclude_unset=True only includes the fields in which changes are being made ie what the user gave, the comprehension only takes those items which are not None
    new_title = changes.get("title", movie["title"]) #get title after update (if not in changes then it remains as the previous one)
    new_year = changes.get("year", movie["year"]) #get year after update (if not changes then it remains as the previous one)

    for m in movies:
        if m["id"] != movie_id and m["title"].lower() == new_title.lower() and m["year"] == new_year: #m["id"] != movie_id ensures we don't check against the same movie we're updating, the rest check if the updated changes conflict with any present movie
            raise HTTPException(status_code=409, detail="Another movie has this title and year")

    movie.update(changes) #overwrites movie with common fields in changes
    save_data(MOVIES_FILE, movies)
    return movie


@app.delete("/movies/{movie_id}", status_code=204)
def delete_movie(movie_id: int, x_role: Optional[str] = Header(None)):
    check_role(x_role, ["admin"])
    movie = find_movie(movie_id)
    for item in watchlist:
        if item["movie_id"] == movie_id:
            raise HTTPException(
                status_code=409,
                detail="Cannot delete a movie that is on a watchlist"
            )
    movies.remove(movie)
    save_data(MOVIES_FILE, movies)
    return Response(status_code=204)

# ---------- Users + Watchlist ----------
@app.get("/users/{user_id}/watchlist", response_model=list[WatchOut])
def user_watchlist(user_id: int, x_role: Optional[str] = Header(None)):
    check_role(x_role, ["user", "admin"])
    find_user(user_id)
    return [w for w in watchlist if w["user_id"] == user_id]

# Get all users (only admins are allowed to access this endpoint)
@app.get("/users", response_model=list[UserOut])
def list_users(x_role: Optional[str] = Header(None)):
    check_role(x_role, ["admin"])  # Check if the user is an admin (401 if missing, 403 if unauthorized)
    return users  # Return the list of all registered users


# Add a new user (sign up)
@app.post("/users", response_model=UserOut, status_code=201)
def add_user(body: UserIn, x_role: Optional[str] = Header(None)):
    check_role(x_role, ["user", "admin"])
    # Check whether a user with the same email already exists (case-insensitive)
    if any(u["email"].lower() == body.email.lower() for u in users):
        raise HTTPException(
            status_code=409,
            detail="This email is already registered"
        )  # Return 409 Conflict if the email is already registered
    # Create a new user with a unique ID and the validated input data
    user = {"id": next_id(users), **body.model_dump()}  # UserIn handles validation (422 if invalid)
    users.append(user)  # Add the new user to the users list
    save_data(USERS_FILE, users)  # Save the updated users list to the data file
    return user  # Return the newly created user (201 Created)

# View a user's profile
@app.get("/users/{user_id}", response_model=UserOut)
def get_user(user_id: int, x_role: Optional[str] = Header(None)):
    check_role(x_role, ["user", "admin"])
    return find_user(user_id)  # 404 if not found


# Edit a user's name / email
@app.patch("/users/{user_id}", response_model=UserOut)
def update_user(user_id: int, body: UserUpdate, x_role: Optional[str] = Header(None)):
    check_role(x_role, ["user", "admin"])
    user = find_user(user_id)
    changes = {k: v for k, v in body.model_dump(exclude_unset=True).items() if v is not None}  # only fields the client sent, with None values ignored
    new_email = changes.get("email", user["email"])
    if any(u["id"] != user_id and u["email"].lower() == new_email.lower() for u in users):
        raise HTTPException(status_code=409, detail="This email is already registered")
    user.update(changes)
    save_data(USERS_FILE, users)
    return user


# Delete a user (their watchlist items go with it)
@app.delete("/users/{user_id}", status_code=204)
def delete_user(user_id: int, x_role: Optional[str] = Header(None)):
    check_role(x_role, ["admin"])
    user = find_user(user_id)
    watchlist[:] = [w for w in watchlist if w["user_id"] != user_id]  # [:] edits the same list in place
    users.remove(user)
    save_data(WATCH_FILE, watchlist)
    save_data(USERS_FILE, users)
    return Response(status_code=204)

@app.get("/watchlist", response_model=list[WatchOut])
def get_watchlists(user_id: Optional[int] = None, movie_id: Optional[int] = None, x_role: Optional[str] = Header(None)):
    check_role(x_role,["admin"])
    result = []
    for i in watchlist:
        if user_id is not None and i["user_id"] != user_id:
            continue
        if movie_id is not None and i["movie_id"] != movie_id:
            continue
        result.append(i)
    return result

@app.post("/watchlist", response_model=WatchOut, status_code=201)
def add_to_watchlist(body: WatchIn, x_role: Optional[str] = Header(None)):
    check_role(x_role, ["user", "admin"])
    find_user(body.user_id)
    find_movie(body.movie_id)

    # count this user's movies and see if the movie is already there
    count = 0
    already_added = False
    for w in watchlist:
        if w["user_id"] == body.user_id:
            count = count + 1
            if w["movie_id"] == body.movie_id:
                already_added = True

    # duplicate is checked first, then the limit
    if already_added:
        raise HTTPException(status_code=409, detail="Already on this watchlist")

    # 5th movie is allowed (count = 4), 6th is refused (count = 5)
    if count >= MAX_WATCHLIST:
        raise HTTPException(status_code=409, detail="Watchlist is full (max 5)")
    item = {"id": next_id(watchlist), "user_id": body.user_id, "movie_id": body.movie_id}
    watchlist.append(item)
    save_data(WATCH_FILE, watchlist)
    return item


#delete all instances of watchlist with this movie
@app.delete("/watchlist/movie/{movie_id}", status_code=204)
def remove_movie_from_watchlist(movie_id: int, x_role: Optional[str] = Header(None)):
    check_role(x_role, ["admin"])
    movie = find_movie(movie_id)
    watchlist[:] = [w for w in watchlist if w["movie_id"]!=movie_id]
    save_data(WATCH_FILE, watchlist)
    return Response(status_code=204)

@app.delete("/watchlist/{item_id}", status_code=204)
def remove_from_watchlist(item_id: int, x_role: Optional[str] = Header(None)):
    check_role(x_role, ["user", "admin"])
    item = find_watch_item(item_id)   # gives 404 if not found
    watchlist.remove(item)
    save_data(WATCH_FILE, watchlist)
    return Response(status_code=204)

# ---------- Report ----------
@app.get("/stats")
def stats(x_role: Optional[str] = Header(None)):
    check_role(x_role, ["admin"])
    per_genre = {}
    per_language = {}
    for m in movies:
        per_genre[m["genre"]] = per_genre.get(m["genre"], 0) + 1 #starts genre counting dict to count movies in all genres
        per_language[m["language"]] = per_language.get(m["language"], 0) + 1 #starts language counting dict to count movies in all languages
    counts = {}
    for w in watchlist:
        counts[w["movie_id"]] = counts.get(w["movie_id"], 0) + 1 #counts how many times a movie appears in all users watchlist w={id,user_id,movie_id}
    top = max(counts, key=counts.get, default = None) #get the most watchlisted movie, None if no such movie exists
    avg = round(sum(m["rating"] for m in movies) / len(movies), 2) if movies else 0 #ternary operator to make sure if movies is empty make avg 0 instead of raising error
    return {
        "total_movies": len(movies),
        "total_users": len(users),
        "total_watchlist_items": len(watchlist),
        "movies_per_genre": per_genre,
        "movies_per_language": per_language,
        "average_rating": avg,
        "most_watchlisted_movie_id": top,
    }