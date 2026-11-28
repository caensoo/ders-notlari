from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
app = FastAPI(title="Ders Notları API")
class NotGirdi(BaseModel):
     baslik: str = Field(min_length=3, max_length=100)
     ders: str
     icerik: str

class DersNotu(NotGirdi):
     id: int
notlar: list[DersNotu] = []

@app.get("/")
def saglik() -> dict:
    return {"durum": "çalışıyor"}

@app.post("/notlar", status_code=201)
def not_ekle(girdi: NotGirdi) -> DersNotu:
     yeni = DersNotu(id=len(notlar) +1, **girdi.model_dump())
     notlar.append(yeni)
     return yeni

@app.get("/notlar")
def notlari_listele(ders: str | None = None) -> list[DersNotu]:
     if ders:
          return[n for n in notlar if n.ders == ders]
     return notlar

@app.get("/notlar/{not_id}")
def not_getir(not_id: int) -> DersNotu:
     for n in notlar:
          if n.id == not_id:
               return n
     raise HTTPException(status_code=404, detail="Not bulunamadı")