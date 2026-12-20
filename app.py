import os, math, uuid, requests, pymysql
from datetime import date, timedelta
from flask import Flask, render_template, request, jsonify, session, redirect, url_for
from werkzeug.security import generate_password_hash, check_password_hash
from optimizer import optimize

app = Flask(__name__)

def query(sql, args=()):
    con = pymysql.connect(
    host=os.getenv("DB_HOST", "localhost"),
    port=int(os.getenv("DB_PORT", "3306")),
    user=os.getenv("DB_USER", "root"),
    password=os.getenv("DB_PASS", ""),
    database=os.getenv("DB_NAME", "tour"),
    autocommit=True,
    cursorclass=pymysql.cursors.DictCursor
)
    try:
        with con.cursor() as c:
            c.execute(sql, args)
            return c.fetchall()
    finally:
        con.close()

def km(a, b):
    p, q = math.radians(a["lat"]), math.radians(b["lat"])
    h = math.sin((q - p) / 2) ** 2 + math.cos(p) * math.cos(q) * math.sin(math.radians(b["lon"] - a["lon"]) / 2) ** 2
    return 12742 * math.asin(math.sqrt(h))

def matrix(pts, mode):
    if mode != "walk":
        try:
            coords = ";".join(f'{p["lon"]},{p["lat"]}' for p in pts)
            r = requests.get(f"https://router.project-osrm.org/table/v1/driving/{coords}", timeout=8)
            return [[s / 60 for s in row] for row in r.json()["durations"]], "road data, without live traffic"
        except Exception:
            pass
    speed = 5 if mode == "walk" else 25
    return [[km(a, b) * 1.3 / speed * 60 for b in pts] for a in pts], "estimated from distance"

app.config["TEMPLATES_AUTO_RELOAD"] = True
app.config["SEND_FILE_MAX_AGE_DEFAULT"] = 0
app.config["MAX_CONTENT_LENGTH"] = 3 * 1024 * 1024
UPLOADS = os.path.join(app.root_path, "static", "uploads")
_ready = False

def ensure_reviews():
    global _ready
    if not _ready:
        query("CREATE TABLE IF NOT EXISTS reviews(id INT AUTO_INCREMENT PRIMARY KEY, place_id INT NOT NULL, username VARCHAR(40) NOT NULL, rating TINYINT NOT NULL, comment VARCHAR(500), recommend TINYINT NOT NULL DEFAULT 1, photo VARCHAR(80), created TIMESTAMP DEFAULT CURRENT_TIMESTAMP, UNIQUE KEY one_each(place_id, username))")
        _ready = True

def image_ext(head):
    if head.startswith(b"\xff\xd8\xff"): return ".jpg"
    if head.startswith(b"\x89PNG"): return ".png"
    if head[:4] == b"RIFF" and head[8:12] == b"WEBP": return ".webp"

@app.get("/stats/<city>")
def stats(city):
    ensure_reviews()
    out = {str(r["place_id"]): {"avg": float(r["avg"]), "n": r["n"], "rec": int(r["rec"]), "photo": None} for r in query(
        "SELECT r.place_id, ROUND(AVG(r.rating),1) AS avg, COUNT(*) AS n, ROUND(100*AVG(r.recommend)) AS rec FROM reviews r JOIN places p ON p.id=r.place_id WHERE p.city=%s GROUP BY r.place_id", (city,))}
    for r in query("SELECT r.place_id, r.photo FROM reviews r JOIN places p ON p.id=r.place_id WHERE p.city=%s AND r.photo IS NOT NULL ORDER BY r.id", (city,)):
        out[str(r["place_id"])]["photo"] = r["photo"]
    return jsonify(out)

@app.get("/city-reviews/<city>")
def city_reviews(city):
    ensure_reviews()
    return jsonify(query("SELECT p.name AS place, r.username, r.rating, r.comment, r.photo FROM reviews r JOIN places p ON p.id=r.place_id WHERE p.city=%s ORDER BY r.id DESC LIMIT 6", (city,)))

@app.get("/reviews/<int:pid>")
def reviews(pid):
    ensure_reviews()
    return jsonify(query("SELECT username, rating, comment, recommend, photo FROM reviews WHERE place_id=%s ORDER BY id DESC LIMIT 20", (pid,)))

@app.post("/review")
def review():
    ensure_reviews()
    try:
        pid, rating = int(request.form["place_id"]), int(request.form["rating"])
    except (KeyError, ValueError):
        return jsonify(error="Choose a rating."), 400
    if not 1 <= rating <= 5 or not query("SELECT 1 FROM places WHERE id=%s", (pid,)):
        return jsonify(error="Invalid review."), 400
    photo = None
    file = request.files.get("photo")
    if file and file.filename:
        data = file.read()
        ext = image_ext(data[:16])
        if not ext:
            return jsonify(error="Please upload a JPG, PNG or WebP photo."), 400
        os.makedirs(UPLOADS, exist_ok=True)
        photo = uuid.uuid4().hex + ext
        with open(os.path.join(UPLOADS, photo), "wb") as fh:
            fh.write(data)
    query("INSERT INTO reviews(place_id,username,rating,comment,recommend,photo) VALUES(%s,%s,%s,%s,%s,%s) ON DUPLICATE KEY UPDATE rating=VALUES(rating), comment=VALUES(comment), recommend=VALUES(recommend), photo=COALESCE(VALUES(photo),photo)",
          (pid, session["user"], rating, request.form.get("comment", "")[:500], 1 if request.form.get("recommend") == "1" else 0, photo))
    return jsonify(ok=True)

app.secret_key = os.getenv("SECRET_KEY") or os.urandom(24)

@app.before_request
def require_login():
    if request.endpoint not in ("welcome", "login", "static") and "user" not in session:
        return redirect(url_for("login"))

@app.route("/login", methods=["GET", "POST"])
def login():
    error = ""
    if request.method == "POST":
        query("CREATE TABLE IF NOT EXISTS users(name VARCHAR(40) PRIMARY KEY, password VARCHAR(255) NOT NULL)")
        name, pw = request.form["name"].strip(), request.form["password"]
        found = query("SELECT * FROM users WHERE name=%s", (name,))
        if request.form["action"] == "register":
            if found or not 3 <= len(name) <= 40 or len(pw) < 6:
                error = "Pick an unused username (3+ letters) and a password of 6+ characters."
            else:
                query("INSERT INTO users VALUES(%s,%s)", (name, generate_password_hash(pw)))
                session["user"] = name
        elif found and check_password_hash(found[0]["password"], pw):
            session["user"] = name
        else:
            error = "Wrong username or password. New here? Create an account."
        if not error:
            return redirect(url_for("home"))
    return render_template("login.html", error=error)

@app.get("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

@app.get("/")
def welcome():
    return render_template("welcome.html")

@app.get("/cities")
def home():
    cities = query("SELECT city, COUNT(*) AS n FROM places WHERE category<>'start' GROUP BY city ORDER BY city")
    ensure_reviews()
    rv = {r["city"]: r for r in query("SELECT p.city, ROUND(AVG(r.rating),1) AS avg, COUNT(*) AS n FROM reviews r JOIN places p ON p.id=r.place_id GROUP BY p.city")}
    return render_template("cities.html", cities=cities, user=session["user"], rv=rv)

@app.get("/city/<city>")
def planner(city):
    groups = {}
    for p in query("SELECT * FROM places WHERE city=%s ORDER BY category,name", (city,)):
        groups.setdefault(p["category"], []).append(p)
    starts = groups.pop("start", [])
    if not starts:
        return redirect(url_for("home"))
    return render_template("index.html", starts=starts, groups=groups, city=city,
                           cities=query("SELECT DISTINCT city FROM places ORDER BY city"))

@app.context_processor
def nav():
    return {"nav_cities": lambda: query("SELECT DISTINCT city FROM places ORDER BY city")}

@app.get("/result")
def result():
    return render_template("result.html")

@app.get("/trips")
def trips():
    return jsonify(query("SELECT route,total_min FROM trips ORDER BY id DESC LIMIT 50"))

@app.post("/plan")
def plan():
    d = request.get_json()
    try:
        ids = list(dict.fromkeys(int(i) for i in d["places"]))
        hours = float(d["hours"])
        h, m = map(int, d["begin"].split(":"))
        rows = {r["id"]: r for r in query("SELECT * FROM places")}
        chosen_rows = [rows[i] for i in ids]
        c = d.get("custom")
        base = {"id": 0, "name": str(c["name"])[:60], "lat": float(c["lat"]), "lon": float(c["lon"]), "visit_min": 0,
                "category": "start", "city": chosen_rows[0]["city"]} if c else rows[int(d["start"])]
        pts = [base] + chosen_rows
    except (KeyError, ValueError, TypeError, IndexError):
        return jsonify(error="Check your start time, hours and places."), 400
    if not 1 <= len(ids) <= 12 or not 0 < hours <= 16:
        return jsonify(error="Choose 1 to 12 places and 1 to 16 hours."), 400
    if len({p["city"] for p in pts}) > 1:
        return jsonify(error="Choose places from one city at a time."), 400
    t, source = buffered(pts, d)
    lunch = 45 if d.get("lunch") and h < 14 and h + hours > 13 else 0
    hours -= lunch / 60
    back = bool(d["back"])
    score = [15 if p["category"] in d["interests"] else 10 for p in pts[1:]]
    order, total = optimize(t, [p["visit_min"] for p in pts[1:]], score, hours * 60, back)
    try:
        days = int(d["days"])
        first = date.fromisoformat(d["date"])
    except (KeyError, ValueError):
        return jsonify(error="Choose a start date and number of days."), 400
    if not 1 <= days <= 7:
        return jsonify(error="Choose 1 to 7 days."), 400
    plan_days, left = schedule(pts, t, score, hours, back, days)
    stretched = False
    if not left:
        new = stretch(pts, hours, days)
        if new:
            p2, l2 = schedule(new, t, score, hours, back, days)
            if not l2:
                pts, plan_days, stretched = new, p2, True
    tips = []
    if stretched:
        tips.append("You have extra days, so visit times were extended, most for museums and historical sites, least for nature spots.")
    if left:
        full, never = schedule(pts, t, score, hours, back, 12)
        if never:
            tips.append("Some places cannot fit in one day. Increase hours per day, or remove: " + ", ".join(pts[i]["name"] for i in never) + ".")
        else:
            tips.append(f"Plan {len(full)} days, or increase your hours per day, to cover every place.")
    elif len(plan_days) < days:
        tips.append(f"Everything fits in {len(plan_days)} day(s), so you have spare time for more places or rest.")
    if not plan_days:
        return jsonify(error=" ".join(tips)), 400
    result = timetable(pts, t, plan_days, h * 60 + m, first, back, lunch)
    options = []
    spare = len(plan_days) < days or hours * 60 - plan_days[-1][1] >= 90
    if not left and spare:
        extra = [r for r in rows.values() if r["city"] == pts[0]["city"] and r["category"] != "start" and r["id"] not in ids]
        extra.sort(key=lambda r: (not r.get("famous"), r["category"] not in d["interests"]))
        for name, pool in (("With famous places", [r for r in extra if r.get("famous")]), ("With more places", extra)):
            add = pool[:12 - len(ids)]
            if not add:
                continue
            more = pts + add
            t2, _ = buffered(more, d)
            score2 = [1000 if i < len(pts) else 30 if r.get("famous") else 10 for i, r in enumerate(more) if i]
            days2, _ = schedule(more, t2, score2, hours, back, days)
            names = [more[i]["name"] for order, _ in days2 for i in order if i >= len(pts)]
            if names and names not in [o["added"] for o in options]:
                options.append({"name": name, "added": names, "days": timetable(more, t2, days2, h * 60 + m, first, back, lunch)})
    route = " | ".join(" > ".join([pts[0]["name"]] + [s["name"] for s in day["stops"]]) for day in result)
    query("INSERT INTO trips(route,total_min) VALUES(%s,%s)", (route, sum(day["total"] for day in result)))
    return jsonify(options=options, days=result, tips=tips, start=pts[0], source=source, skipped=[pts[i]["name"] for i in left])

def buffered(pts, d):
    t, source = matrix(pts, d["mode"])
    if d.get("traffic") and d["mode"] != "walk":
        t, source = [[x * 1.25 for x in row] for row in t], source + " plus a 25% traffic buffer"
    return t, source

def timetable(pts, t, plan_days, begin, first, back, lunch):
    clock = lambda x: f"{int(x // 60) % 24:02d}:{int(x % 60):02d}"
    result = []
    for n, (order, total) in enumerate(plan_days):
        now, prev, stops, ate = begin, 0, [], False
        for i in order + ([0] if back else []):
            p, travel = pts[i], t[prev][i]
            arrive = now + travel
            now = arrive + p["visit_min"]
            stops.append({**p, "km": round(km(pts[prev], p) * 1.3, 1), "travel": round(travel), "arrive": clock(arrive), "leave": clock(now)})
            if lunch and not ate and now >= 720:
                now, ate, stops[-1]["lunch"] = now + lunch, True, True
            prev = i
        result.append({"date": (first + timedelta(days=n)).strftime("%a, %d %b"), "total": round(total + (lunch if ate else 0)), "stops": stops})
    return result

def stretch(pts, hours, days):
    """Spread spare time over places by significance: museums most, nature least."""
    free = days * hours * 60 * 0.85 - sum(p["visit_min"] for p in pts[1:]) - 40 * (len(pts) - 1)
    if free < 60:
        return None
    weight = {"museum": 3, "historical": 2, "shopping": 1.5, "religious": 1, "nature": 0.7}
    cap = {"museum": 360, "historical": 240, "shopping": 180, "religious": 120, "nature": 150}
    new = [dict(p) for p in pts]
    for _ in range(40):
        room = [i for i in range(1, len(new)) if new[i]["visit_min"] < min(max(cap.get(new[i]["category"], 120), pts[i]["visit_min"]), hours * 60 - 60)]
        if not room or free < 15:
            break
        total, used = sum(weight.get(new[i]["category"], 1) for i in room), 0
        for i in room:
            limit = min(max(cap.get(new[i]["category"], 120), pts[i]["visit_min"]), hours * 60 - 60)
            add = min(free * weight.get(new[i]["category"], 1) / total, limit - new[i]["visit_min"])
            new[i]["visit_min"] += add
            used += add
        free -= used
    for p in new[1:]:
        p["visit_min"] = int(round(p["visit_min"] / 15) * 15)
    return new

def schedule(pts, t, score, hours, back, days):
    """Fill one day at a time with the DP, then plan the remaining places."""
    left, plan_days = list(range(1, len(pts))), []
    while left and len(plan_days) < days:
        idx = [0] + left
        order, total = optimize([[t[a][b] for b in idx] for a in idx], [pts[i]["visit_min"] for i in left],
                                [score[i - 1] for i in left], hours * 60, back)
        if not order:
            break
        chosen = [left[o] for o in order]
        plan_days.append((chosen, total))
        left = [i for i in left if i not in chosen]
    return plan_days, left

if __name__ == "__main__":
    app.run(host=os.getenv("HOST", "127.0.0.1"), debug=False)
