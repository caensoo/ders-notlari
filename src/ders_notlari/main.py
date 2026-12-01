import hashlib
import os 
from datetime import datetime 
from pathlib import Path

from dotenv import load_dotenv  
from fastapi import FastAPI, HTTPException, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from sqlalchemy import create_engine, text
from sqlalchemy.exc import IntegrityError  


load_dotenv()  
DB_URL = os.environ["DATABASE_URL"].replace("postgresql://", "postgresql+psycopg://", 1) 
engine = create_engine(DB_URL) 
KLASOR = Path("veri/yuklenenler")
KLASOR.mkdir(parents=True, exist_ok=True) 

app = FastAPI(title="Ders Notları API")


class NotGirdi(BaseModel):
    baslik: str = Field(min_length=3, max_length=100)
    ders: str
    icerik: str


class DersNotu(NotGirdi):
    id: int
    olusturma: datetime  


class Dosya(BaseModel):
    id: int
    ad: str
    tur: str | None
    boyut: int
    hash: str
    yuklenme: datetime


@app.get("/")
def saglik() -> dict:
    return {"durum": "çalışıyor"}


@app.post("/notlar", status_code=201)
def not_ekle(girdi: NotGirdi) -> DersNotu:
    with engine.begin() as b: 
        satir = b.execute(
            text("INSERT INTO notlar (baslik, ders, icerik) "
                 "VALUES (:baslik, :ders, :icerik) RETURNING *"),
            girdi.model_dump(),
        ).one()
    return DersNotu(**satir._mapping)

@app.get("/notlar")
def notlari_listele(ders: str | None = None) -> list[DersNotu]:
    sql = "SELECT * FROM notlar"
    parametreler = {}
    if ders:
        sql += " WHERE ders = :ders"
        parametreler["ders"] = ders
    sql += " ORDER BY id"
    with engine.connect() as b:
        satirlar = b.execute(text(sql), parametreler).all()
    return [DersNotu(**s._mapping) for s in satirlar]

@app.get("/notlar/{not_id}")
def not_getir(not_id: int) -> DersNotu:
    with engine.connect() as b:
        satir = b.execute(
            text("SELECT * FROM notlar WHERE id = :id"), {"id": not_id}
        ).first()
    if satir is None:
        raise HTTPException(status_code=404, detail="Not bulunamadı")
    return DersNotu(**satir._mapping)

@app.post("/yukle", status_code=201)
async def dosya_yukle(dosya: UploadFile) -> Dosya:
    veri = await dosya.read()
    ozet = hashlib.sha256(veri).hexdigest()
    try:
        with engine.begin() as b:
            satir = b.execute(
                text("INSERT INTO dosyalar (ad, tur, boyut, hash) "
                     "VALUES (:ad, :tur, :boyut, :hash) RETURNING *"),
                {"ad": dosya.filename, "tur": dosya.content_type,
                 "boyut": len(veri), "hash": ozet},
            ).one()
            (KLASOR / ozet).write_bytes(veri)
    except IntegrityError:
        raise HTTPException(status_code=409, detail="Bu dosya zaten yüklenmiş")
    return Dosya(**satir._mapping)

@app.get("/dosyalar")
def dosyalari_listele() -> list[Dosya]:
    with engine.connect() as b:
        satirlar = b.execute(text("SELECT * FROM dosyalar ORDER BY id")).all()
    return [Dosya(**s._mapping) for s in satirlar]


@app.get("/dosyalar/{dosya_id}/indir")
def dosya_indir(dosya_id: int) -> FileResponse:
    with engine.connect() as b:
        satir = b.execute(
            text("SELECT * FROM dosyalar WHERE id = :id"), {"id": dosya_id}
        ).first()
    if satir is None:
        raise HTTPException(status_code=404, detail="Dosya kaydı bulunamadı")
    yol = KLASOR / satir.hash
    if not yol.exists():
        raise HTTPException(status_code=404, detail="Dosyanın kendisi diskte yok")
    return FileResponse(yol, media_type=satir.tur, filename=satir.ad)