import asyncio
from collections import Counter
from contextlib import contextmanager
from datetime import datetime, timezone
import io
import json
import os
from pathlib import Path
import sqlite3
from typing import Annotated
import uuid

from fastapi import FastAPI, HTTPException, UploadFile
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles
from PIL import Image, UnidentifiedImageError
from pydantic import BaseModel, Field

from .matematica import analisar, equacao, coeficientes, LABELS
from .pistas import Ollama, apoio, pista_permitida

ROOT = Path(__file__).resolve().parent.parent
MAX_IMAGE = 8*1024*1024
Line = Annotated[str,Field(min_length=1,max_length=300)]


class Lines(BaseModel):
    lines: list[Line] = Field(min_length=2,max_length=20)


class NewSession(Lines):
    consent: bool = False
    source: str = Field(default="manual",max_length=30)


class Hint(BaseModel):
    question: str = Field(default="",max_length=300)


class Consent(BaseModel):
    consent: bool


class Store:
    def __init__(self,path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True,exist_ok=True)
        with self.connect() as db:
            db.execute("CREATE TABLE IF NOT EXISTS sessions (id TEXT PRIMARY KEY, payload TEXT NOT NULL, created TEXT NOT NULL)")

    @contextmanager
    def connect(self):
        db=sqlite3.connect(self.path,timeout=10)
        try:
            with db: yield db
        finally:
            db.close()

    def save(self,session):
        with self.connect() as db:
            db.execute("INSERT INTO sessions VALUES (?,?,?) ON CONFLICT(id) DO UPDATE SET payload=excluded.payload",
                       (session["id"],json.dumps(session,ensure_ascii=False),session["created_at"]))

    def get(self,ident):
        with self.connect() as db:
            row = db.execute("SELECT payload FROM sessions WHERE id=?",(ident,)).fetchone()
        if row is None: raise HTTPException(404,"Esta resolução não foi encontrada.")
        return json.loads(row[0])

    def all(self):
        with self.connect() as db: rows = db.execute("SELECT payload FROM sessions ORDER BY created DESC").fetchall()
        return [json.loads(r[0]) for r in rows]

    def delete(self,ident):
        self.get(ident)
        with self.connect() as db: db.execute("DELETE FROM sessions WHERE id=?",(ident,))


def now(): return datetime.now(timezone.utc).isoformat()


def public(session):
    count = sum(h["attempt"]==len(session["attempts"]) for h in session["hints"])
    return {**session,"hint_available":count<3 and session["analysis"]["status"] in ("break","progress"),
            "hints_this_attempt":count}


def create_app(data_path=None,model=None):
    app = FastAPI(title="Math Trace",version="0.1.0")
    store = Store(data_path or os.getenv("ATLAS_DATA_PATH",str(ROOT/".data"/"atlas.sqlite3")))
    app.state.model = model or Ollama()
    locks = {}

    def lock(ident): return locks.setdefault(ident,asyncio.Lock())

    @app.get("/api/health")
    async def health():
        return {"ok":True,"mode":"local-prototype",**await app.state.model.status()}

    @app.get("/api/example")
    def example():
        return json.loads((ROOT/"dados/exemplo.json").read_text())

    @app.get("/api/example/image")
    def example_image():
        return FileResponse(ROOT/"frontend/public"/example()["image"].lstrip("/"),media_type="image/jpeg")

    @app.post("/api/transcribe")
    async def transcribe(file: UploadFile):
        chunks=[]; size=0
        while chunk := await file.read(65536):
            size+=len(chunk)
            if size>MAX_IMAGE: raise HTTPException(413,"Escolha uma imagem de até 8 MB.")
            chunks.append(chunk)
        image=b"".join(chunks)
        try:
            with Image.open(io.BytesIO(image)) as im:
                if im.format not in ("PNG","JPEG","WEBP") or im.width*im.height>20_000_000:
                    raise ValueError("imagem fora dos limites")
                im.verify()
        except (UnidentifiedImageError,OSError,ValueError,Image.DecompressionBombError):
            raise HTTPException(422,"Use uma foto JPG, PNG ou WebP legível, com até 20 megapixels.")
        try:
            lines=await app.state.model.transcribe(image)
        except Exception:
            raise HTTPException(503,"O leitor de imagens não está disponível agora. Você pode digitar as linhas da resolução e continuar.")
        return {"lines":lines,"source":"ai","description":"Confira cada linha: a leitura pode conter erros."}

    @app.post("/api/sessions")
    def new_session(body:NewSession):
        lines=[s.strip() for s in body.lines]
        analysis=analisar(lines)
        stamp=now()
        session={"id":str(uuid.uuid4()),"lines":lines,"original":lines[0],"source":body.source,
                 "created_at":stamp,"updated_at":stamp,"consent":body.consent,"help_requested":False,
                 "analysis":analysis,"initial_category":analysis.get("category"),"hints":[],
                 "attempts":[{"number":1,"lines":lines,"analysis":analysis,"created_at":stamp}]}
        store.save(session)
        return public(session)

    @app.get("/api/sessions")
    def sessions():
        return [{"id":s["id"],"created_at":s["created_at"],"updated_at":s["updated_at"],
                 "first_line":s["original"],"status":s["analysis"]["status"],"attempt_count":len(s["attempts"])} for s in store.all()]

    @app.get("/api/sessions/{ident}")
    def get_session(ident:str): return public(store.get(ident))

    @app.post("/api/sessions/{ident}/attempts")
    async def attempt(ident:str,body:Lines):
        async with lock(ident):
            session=store.get(ident)
            if len(session["attempts"])>=30: raise HTTPException(409,"Este caderno já tem muitas tentativas. Comece uma nova resolução.")
            lines=[s.strip() for s in body.lines]
            anchor=equacao(session["original"])
            original=session["original"] if anchor is not None and coeficientes(anchor)[0] != 0 else lines[0]
            analysis=analisar(lines,original)
            session.update(lines=lines,original=original,analysis=analysis,updated_at=now())
            session["attempts"].append({"number":len(session["attempts"])+1,"lines":lines,"analysis":analysis,"created_at":now()})
            if not session["initial_category"] and analysis.get("category"): session["initial_category"]=analysis["category"]
            store.save(session)
            return public(session)

    @app.post("/api/sessions/{ident}/hints")
    async def hint(ident:str,body:Hint):
        async with lock(ident):
            session=store.get(ident)
            state=public(session)
            if not state["hint_available"]: raise HTTPException(409,"Revise a leitura ou envie uma nova tentativa antes de pedir outra pista.")
            level=state["hints_this_attempt"]+1
            source="ai"
            reason=None
            try:
                text=await app.state.model.hint(session,level,body.question)
                if not pista_permitida(text):
                    text=apoio(session,level);source="support";reason="filtered"
            except Exception:
                text=apoio(session,level);source="support";reason="unavailable"
            session["hints"].append({"level":level,"attempt":len(session["attempts"]),"text":text.strip(),
                                     "question":body.question,"source":source,"support_reason":reason,"created_at":now()})
            session["updated_at"]=now()
            store.save(session)
            return public(session)

    @app.patch("/api/sessions/{ident}/consent")
    async def consent(ident:str,body:Consent):
        async with lock(ident):
            session=store.get(ident);session["consent"]=body.consent;store.save(session)
            return public(session)

    @app.post("/api/sessions/{ident}/help")
    async def help_request(ident:str):
        async with lock(ident):
            session=store.get(ident);session["help_requested"]=True;store.save(session)
            return public(session)

    @app.delete("/api/sessions/{ident}",status_code=204)
    async def delete(ident:str):
        async with lock(ident): store.delete(ident)
        return Response(status_code=204)

    @app.get("/api/atlas")
    def atlas():
        shared=[s for s in store.all() if s["consent"]]
        counts=Counter(s["initial_category"] or "outro" for s in shared)
        return {"total":len(shared),"solved":sum(s["analysis"]["status"]=="solved" for s in shared),
                "help_requested":sum(s["help_requested"] for s in shared),
                "categories":[{"id":k,"label":LABELS.get(k,"Sem padrão definido"),"count":v} for k,v in counts.most_common()],
                "scope":"Somente contribuições autorizadas neste dispositivo; categorias são hipóteses operacionais."}

    dist=ROOT/"frontend/dist"
    if dist.exists(): app.mount("/",StaticFiles(directory=dist,html=True),name="frontend")
    return app


app=create_app()
