# Movie Catalogue API

A small Python API project: a movie catalogue, users, watchlists, two roles (admin and user),
rules (watchlist limit, no duplicates) and data saved in JSON files.

## Run
    pip install -r requirements.txt
    uvicorn main:app --reload
Open http://127.0.0.1:8000/docs

The first start creates `movies.json`, `users.json` and `watchlist.json` next to `main.py`.
**Clean start:** stop the server, delete those three files, start the server.

## Roles
Send a header `X-Role: admin` or `X-Role: user` (in /docs, type it into the `x-role` box).
No header or an unknown role gives 401; a known role that is not allowed gives 403.
`GET /health`, `GET /movies` and `GET /movies/{id}` need no role.
The role header is a placeholder for real login/security, so it is not secure on its own.

## Endpoints (15 in total)
| Method | Path | Role | Notes |
|---|---|---|---|
| GET | `/health` | | server check |
| GET | `/movies` | user, admin | filters: `?genre=`, `?title=` (partial match), `?language=`, `?duration=`, `?min_rating=` |
| GET | `/movies/{id}` | user, admin | |
| POST | `/movies` | admin | |
| PATCH | `/movies/{id}` | admin | send only the fields to change |
| DELETE | `/movies/{id}` | admin | |
| GET | `/users` | admin | |
| POST | `/users` | user, admin | sign up |
| GET | `/users/{id}` | user, admin | |
| PATCH | `/users/{id}` | user, admin | change name and/or email |
| DELETE | `/users/{id}` | admin | also removes that user's watchlist items |
| GET | `/users/{id}/watchlist` | user, admin | |
| GET | `/watchlist` | admin | body: `user_id`, `movie_id` |
| POST | `/watchlist` | user, admin | body: `user_id`, `movie_id` |
| DELETE | `/watchlist/movie/{movie_id}` | admin | |
| DELETE | `/watchlist/{item_id}` | user, admin | |
| GET | `/stats` | admin | totals, movies per genre, average rating, most watchlisted movie |

## Rules
A user keeps at most 5 movies on their watchlist. 
The same movie cannot be on one user's watchlist twice.
No two movies with the same title and year (title is case-insensitive). 
No two users with the same email.
No deleting a movie that is on any watchlist. 
Broken rules give 409; invalid input gives 422; missing items give 404.
(Constants at the top of `main.py`.)

## Testing
1. Clean start (see above).
2. In /docs, try the happy path (add a user, add movies to their watchlist, view stats),
   then try to break each rule above and check you get the right error code.
3. Or run the automatic checks (needs a clean start): `python check_judge.py`
   (optional argument: server URL, e.g. `python check_judge.py http://127.0.0.1:8010`)
4. Restart test by hand: stop the server, start it, check `GET /movies` and `GET /users/1/watchlist` still show your data.

## Files
- `main.py` - the whole API, five sections: settings, storage, models, helpers, endpoints
- `check_movie_catalogue.py` - automatic test checklist
- `requirements.txt`, `.gitignore`