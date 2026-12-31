"""Products, bills, service history and PDF reports. Every query checks the owner."""
import uuid
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import FileResponse, Response
from ..database import UPLOADS, get_db
from ..models import Product, Service, expiry, with_status
from ..reports import build_report
from .auth import current_user

router = APIRouter(prefix="/api", tags=["products"])
TYPES = {"pdf": (b"%PDF", "application/pdf"), "png": (b"\x89PNG", "image/png"),
         "jpg": (b"\xff\xd8\xff", "image/jpeg"), "jpeg": (b"\xff\xd8\xff", "image/jpeg")}
MAX_SIZE = 5 * 1024 * 1024

def owned(db, pid, user):
    row = db.execute("SELECT * FROM products WHERE id=? AND user_id=?", (pid, user["id"])).fetchone()
    if not row:
        raise HTTPException(404, "Product not found")
    return with_status(row)

def rows(db, sql, *args):
    return [dict(r) for r in db.execute(sql, args)]

def values(data: Product):
    d = data.model_dump(mode="json")
    d["expiry_date"] = expiry(data.purchase_date, data.duration, data.unit).isoformat()
    return d

@router.get("/products")
def list_products(user=Depends(current_user), db=Depends(get_db)):
    return [with_status(r) for r in db.execute(
        "SELECT * FROM products WHERE user_id=? ORDER BY id DESC", (user["id"],))]

@router.post("/products", status_code=201)
def add_product(data: Product, user=Depends(current_user), db=Depends(get_db)):
    d = {**values(data), "user_id": user["id"]}
    cur = db.execute(f"INSERT INTO products({','.join(d)}) VALUES({','.join('?' * len(d))})", list(d.values()))
    return {"id": cur.lastrowid, "expiry_date": d["expiry_date"]}

@router.get("/products/{pid}")
def get_product(pid: int, user=Depends(current_user), db=Depends(get_db)):
    p = owned(db, pid, user)
    p["documents"] = rows(db, "SELECT id,filename FROM documents WHERE product_id=?", pid)
    p["services"] = rows(db, "SELECT * FROM services WHERE product_id=? ORDER BY service_date DESC", pid)
    return p

@router.put("/products/{pid}")
def edit_product(pid: int, data: Product, user=Depends(current_user), db=Depends(get_db)):
    owned(db, pid, user)
    d = values(data)
    db.execute(f"UPDATE products SET {','.join(k + '=?' for k in d)} WHERE id=?", [*d.values(), pid])
    return {"message": "Product updated"}

@router.delete("/products/{pid}")
def delete_product(pid: int, user=Depends(current_user), db=Depends(get_db)):
    owned(db, pid, user)
    for doc in rows(db, "SELECT stored FROM documents WHERE product_id=?", pid):
        (UPLOADS / doc["stored"]).unlink(missing_ok=True)
    db.execute("DELETE FROM products WHERE id=?", (pid,))
    return {"message": "Product deleted"}

@router.post("/products/{pid}/documents", status_code=201)
def upload(pid: int, file: UploadFile = File(...), user=Depends(current_user), db=Depends(get_db)):
    owned(db, pid, user)
    ext = (file.filename or "").rsplit(".", 1)[-1].lower()
    content = file.file.read(MAX_SIZE + 1)
    if ext not in TYPES or not content.startswith(TYPES[ext][0]):
        raise HTTPException(400, "Only real PDF, JPG or PNG files are allowed")
    if len(content) > MAX_SIZE:
        raise HTTPException(400, "File must be 5 MB or smaller")
    stored = f"{user['id']}_{uuid.uuid4().hex}.{ext}"   # never trust the uploaded name
    (UPLOADS / stored).write_bytes(content)
    db.execute("INSERT INTO documents(product_id,filename,stored,mime) VALUES(?,?,?,?)",
               (pid, file.filename[-100:], stored, TYPES[ext][1]))
    return {"message": "Bill uploaded"}

def owned_doc(db, did, user):
    row = db.execute("SELECT d.* FROM documents d JOIN products p ON p.id=d.product_id "
                     "WHERE d.id=? AND p.user_id=?", (did, user["id"])).fetchone()
    if not row:
        raise HTTPException(404, "File not found")
    return row

@router.get("/documents/{did}")
def get_document(did: int, download: bool = False, user=Depends(current_user), db=Depends(get_db)):
    doc = owned_doc(db, did, user)
    path = UPLOADS / doc["stored"]
    if not path.is_file():
        raise HTTPException(404, "File not found")
    return FileResponse(path, media_type=doc["mime"], filename=doc["filename"],
                        content_disposition_type="attachment" if download else "inline")

@router.delete("/documents/{did}")
def delete_document(did: int, user=Depends(current_user), db=Depends(get_db)):
    (UPLOADS / owned_doc(db, did, user)["stored"]).unlink(missing_ok=True)
    db.execute("DELETE FROM documents WHERE id=?", (did,))
    return {"message": "File deleted"}

@router.post("/products/{pid}/services", status_code=201)
def add_service(pid: int, data: Service, user=Depends(current_user), db=Depends(get_db)):
    owned(db, pid, user)
    d = {**data.model_dump(mode="json"), "product_id": pid}
    db.execute(f"INSERT INTO services({','.join(d)}) VALUES({','.join('?' * len(d))})", list(d.values()))
    return {"message": "Service record added"}

@router.put("/products/{pid}/services/{sid}")
def edit_service(pid: int, sid: int, data: Service, user=Depends(current_user), db=Depends(get_db)):
    owned(db, pid, user)
    d = data.model_dump(mode="json")
    cur = db.execute(f"UPDATE services SET {','.join(k + '=?' for k in d)} WHERE id=? AND product_id=?",
                     [*d.values(), sid, pid])
    if not cur.rowcount:
        raise HTTPException(404, "Record not found")
    return {"message": "Service record updated"}

@router.delete("/products/{pid}/services/{sid}")
def delete_service(pid: int, sid: int, user=Depends(current_user), db=Depends(get_db)):
    owned(db, pid, user)
    cur = db.execute("DELETE FROM services WHERE id=? AND product_id=?", (sid, pid))
    if not cur.rowcount:
        raise HTTPException(404, "Record not found")
    return {"message": "Service record deleted"}

@router.get("/reports")
def report(product_id: int = None, user=Depends(current_user), db=Depends(get_db)):
    items = [owned(db, product_id, user)] if product_id else list_products(user, db)
    for p in items:
        p["services"] = rows(db, "SELECT * FROM services WHERE product_id=? ORDER BY service_date", p["id"])
    return Response(build_report(user["name"], items), media_type="application/pdf",
                    headers={"Content-Disposition": 'attachment; filename="warranty_report.pdf"'})
