"""Registration, login, logout and profile."""
import hashlib, hmac, secrets
from datetime import datetime, timedelta, timezone
from fastapi import APIRouter, Cookie, Depends, HTTPException, Response
from ..database import get_db
from ..models import Login, Register, Profile

router = APIRouter(prefix="/api", tags=["auth"])

def hash_password(password, salt=None):
    salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 600_000)
    return f"{salt}${digest.hex()}"

def verify(password, stored):
    return hmac.compare_digest(hash_password(password, stored.split("$")[0]), stored)

def current_user(ww_session: str = Cookie(None), db=Depends(get_db)):
    row = db.execute("SELECT u.* FROM users u JOIN sessions s ON s.user_id=u.id "
                     "WHERE s.token=? AND s.expires>?",
                     (ww_session, datetime.now(timezone.utc).isoformat())).fetchone()
    if not row:
        raise HTTPException(401, "Please log in")
    return dict(row)

def start_session(db, response, user_id):
    token = secrets.token_urlsafe(32)
    expires = datetime.now(timezone.utc) + timedelta(days=7)
    db.execute("INSERT INTO sessions VALUES(?,?,?)", (token, expires.isoformat(), user_id))
    response.set_cookie("ww_session", token, httponly=True, samesite="strict", max_age=604800)

@router.post("/register", status_code=201)
def register(data: Register, response: Response, db=Depends(get_db)):
    email = data.email.lower()
    if db.execute("SELECT 1 FROM users WHERE email=?", (email,)).fetchone():
        raise HTTPException(409, "An account with this email already exists")
    cur = db.execute("INSERT INTO users(name,email,password_hash) VALUES(?,?,?)",
                     (data.name, email, hash_password(data.password)))
    start_session(db, response, cur.lastrowid)
    return {"message": "Account created"}

@router.post("/login")
def login(data: Login, response: Response, db=Depends(get_db)):
    user = db.execute("SELECT * FROM users WHERE email=?", (data.email.lower(),)).fetchone()
    if not user or not verify(data.password, user["password_hash"]):
        raise HTTPException(401, "Wrong email or password")
    start_session(db, response, user["id"])
    return {"message": "Logged in"}

@router.post("/logout")
def logout(response: Response, ww_session: str = Cookie(None), db=Depends(get_db)):
    db.execute("DELETE FROM sessions WHERE token=?", (ww_session,))
    response.delete_cookie("ww_session")
    return {"message": "Logged out"}

@router.get("/me")
def me(user=Depends(current_user)):
    return {"name": user["name"], "email": user["email"]}

@router.put("/me")
def update_me(data: Profile, user=Depends(current_user), db=Depends(get_db)):
    password_hash = user["password_hash"]
    if data.new_password:
        if len(data.new_password) < 8 or not verify(data.current_password, password_hash):
            raise HTTPException(400, "Check current password; new one needs 8+ characters")
        password_hash = hash_password(data.new_password)
    db.execute("UPDATE users SET name=?, password_hash=? WHERE id=?",
               (data.name, password_hash, user["id"]))
    return {"message": "Profile saved"}
