"""
线上衣橱 — 手机 PWA 版
启动: python wardrobe_ai.py
手机访问: http://你的IP:8000 (扫码即可在手机上打开，支持添加到主屏幕)
"""
import os, uuid, json, hashlib, threading, socket, secrets, time
from pathlib import Path
try:
    from PIL import Image
    HAS_PIL = True
except ImportError:
    HAS_PIL = False
    Image = None

import requests
from fastapi import FastAPI, Request, Form, UploadFile, File, Depends
from fastapi.responses import JSONResponse, HTMLResponse, StreamingResponse, Response
from fastapi.staticfiles import StaticFiles
from starlette.middleware.sessions import SessionMiddleware
from jinja2 import Environment, FileSystemLoader

# ==================== LangChain ====================
try:
    from langchain_openai import ChatOpenAI, OpenAIEmbeddings
    from langchain_core.prompts import ChatPromptTemplate
    from langchain_core.messages import HumanMessage, SystemMessage, AIMessage
    from langchain_core.documents import Document
    from langchain_community.vectorstores import FAISS
    HAS_LANGCHAIN = True
except ImportError:
    HAS_LANGCHAIN = False

# ==================== 配置 ====================
BASE_DIR = Path(__file__).resolve().parent
DB_FILE = str(BASE_DIR / "wardrobe.db")
UPLOAD_DIR = str(BASE_DIR / "uploads")
FAISS_DIR = str(BASE_DIR / "faiss_index")
os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(FAISS_DIR, exist_ok=True)

# 持久会话密钥，重启不会全部掉线，不存在则自动生成保存
SECRET_KEY_PATH = BASE_DIR / ".secret.key"
if SECRET_KEY_PATH.exists():
    SESSION_SECRET = SECRET_KEY_PATH.read_text().strip()
else:
    SESSION_SECRET = secrets.token_hex(32)
    SECRET_KEY_PATH.write_text(SESSION_SECRET)

_jinja_env = Environment(loader=FileSystemLoader(str(BASE_DIR / "templates")), auto_reload=True)

CATEGORIES = ["上衣", "裙子", "裤子", "短裤", "外套", "配饰", "鞋子", "包包"]
SEASONS = ["春季", "夏季", "秋季", "冬季", "四季"]

FASHION_KNOWLEDGE = [
    "夏季穿搭以轻薄透气为主，推荐棉麻、真丝等天然面料，浅色系如白色、米色、浅蓝更能反射阳光保持凉爽。",
    "冬季穿搭讲究层次感，内搭+中层+外套的三明治穿法最实用。羊毛大衣、羽绒服、毛衣是冬季核心单品。",
    "春秋过渡季节适合叠穿，薄外套+内搭的组合灵活应对温差。风衣、牛仔外套、针织开衫是春秋百搭单品。",
    "商务正装要求合身剪裁，西装套装或职业连衣裙，颜色以黑、灰、深蓝为主。",
    "休闲约会推荐柔软面料和柔和色调，连衣裙或针织衫+半身裙营造温柔气质。",
    "运动风格以舒适功能性为主，运动T恤+瑜伽裤，面料选择速干透气材质。",
    "通勤穿搭需兼顾职业感和舒适度，衬衫+西裤或铅笔裙是经典组合。",
    "配饰是点睛之笔，一条丝巾、一条项链都能提升整体造型，全身配饰不宜超过3件。",
    "色彩搭配：同色系显高级，邻近色和谐柔和，对比色显活力，全身主色不超过三个。",
    "梨形身材适合上浅下深、上紧下松，A字裙和阔腿裤能很好修饰下半身。",
    "苹果形身材适合V领拉长颈部，高腰设计打造腰线，避免腰部过紧款式。",
    "H形身材适合通过腰带、褶皱制造腰线，上下同色系搭配拉长身形。",
    "小个子穿搭：高腰设计、短款上衣、同色系搭配都能视觉增高。",
    "重要场合推荐精致连衣裙或套装，面料选择丝绸、蕾丝等高级感材质。",
    "日常休闲以舒适为主，牛仔裤+T恤是经典不过时的组合。",
]

THEMES = {
    "龙猫森林": {
        "bg":"#F5F0E6","card":"#FFFDF7","accent":"#8BA87B","accent2":"#6B8B5E",
        "text":"#4A3F35","sub":"#9B8E7A","line":"#D8CFB8","danger":"#D4887A",
        "success":"#7BAA8B","ai":"#7B9EC8","online":"#8BA87B","offline":"#C4BBA0",
        "ai_light":"#EFF5EB","dialog_bg":"#FFFDF7",
        "sky":"#D4E8F0","sunlight":"#FFF3E0","forest":"#7BAA8B","totoro":"#6B7B6B",
    },
    "千与千寻": {
        "bg":"#FDF4E3","card":"#FFFAF2","accent":"#D4785C","accent2":"#B85A3E",
        "text":"#4A3330","sub":"#A08878","line":"#E8D0B8","danger":"#D4685C",
        "success":"#8BAA7B","ai":"#8B7EC8","online":"#7BA88B","offline":"#C4B0A0",
        "ai_light":"#FEF5EE","dialog_bg":"#FFFAF2",
        "sky":"#F0E8D8","sunlight":"#FFF0D8","forest":"#C4785C","totoro":"#8B6B5B",
    },
    "天空之城": {
        "bg":"#EEF2F5","card":"#FFFFFF","accent":"#8BA0C8","accent2":"#6B80A8",
        "text":"#3A4048","sub":"#9098A0","line":"#D0D8E0","danger":"#C49090",
        "success":"#8BB8A0","ai":"#A0B0D8","online":"#88B0A8","offline":"#B0B8C0",
        "ai_light":"#F0F3F8","dialog_bg":"#FFFFFF",
        "sky":"#E0E8F5","sunlight":"#FFF8F0","forest":"#A0C0B8","totoro":"#788898",
    },
    "魔女宅急便": {
        "bg":"#F2EDE4","card":"#FFFBF5","accent":"#D4886B","accent2":"#C07050",
        "text":"#3D3530","sub":"#8B8070","line":"#D8C8B0","danger":"#C88070",
        "success":"#80A890","ai":"#8090C0","online":"#88A880","offline":"#C0B8A8",
        "ai_light":"#FDF5ED","dialog_bg":"#FFFBF5",
        "sky":"#E0E4F0","sunlight":"#FFF0E0","forest":"#C0A880","totoro":"#8B7860",
    },
}

# ==================== 异常 ====================
class AppError(Exception):
    def __init__(self, msg: str, status: int = 400):
        self.msg = msg; self.status = status

class AuthError(AppError):
    def __init__(self, msg: str = "未登录", status: int = 401):
        super().__init__(msg, status)

# ==================== 限流（内存滑动窗口） ====================
from collections import defaultdict as _dd

_RATE_WINDOW = 60          # 秒
_RATE_GENERAL = 60         # 普通接口 60 次/分钟
_RATE_AI = 10              # AI 接口 10 次/分钟
_rate_buckets: dict[str, list[float]] = _dd(list)

def _rate_check(ip: str, limit: int) -> bool:
    now = time.time()
    bucket = _rate_buckets[ip]
    _rate_buckets[ip] = [t for t in bucket if now - t < _RATE_WINDOW]
    if len(_rate_buckets[ip]) >= limit:
        raise AppError("请求太频繁，请稍后", 429)
    _rate_buckets[ip].append(now)
    return True

# ==================== FastAPI ====================
app = FastAPI(title="线上衣橱", version="3.1")
app.add_middleware(SessionMiddleware, secret_key=SESSION_SECRET)
app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")
app.mount("/uploads", StaticFiles(directory=UPLOAD_DIR), name="uploads")

@app.exception_handler(AppError)
async def _app_err_handler(request: Request, exc: AppError):
    return JSONResponse({"error": exc.msg}, exc.status)

def render_template(name: str, context: dict) -> HTMLResponse:
    template = _jinja_env.get_template(name)
    return HTMLResponse(template.render(**context))

# ==================== 数据库 ====================
import sqlite3 as _sql

def init_db():
    with _sql.connect(DB_FILE) as c:
        # 创建新版多用户表
        c.executescript("""
            CREATE TABLE IF NOT EXISTS clothing (
                id TEXT PRIMARY KEY, username TEXT NOT NULL DEFAULT '', name TEXT NOT NULL, brand TEXT DEFAULT '',
                category TEXT DEFAULT '上衣', season TEXT DEFAULT '春季',
                image TEXT DEFAULT '', wear_count INTEGER DEFAULT 0,
                created_at TEXT DEFAULT (datetime('now','localtime'))
            );
            CREATE TABLE IF NOT EXISTS ai_config (
                key TEXT PRIMARY KEY, value TEXT DEFAULT ''
            );
            CREATE TABLE IF NOT EXISTS users (
                username TEXT PRIMARY KEY, password TEXT NOT NULL,
                role TEXT DEFAULT 'user', created_at TEXT DEFAULT (datetime('now','localtime'))
            );
            CREATE TABLE IF NOT EXISTS settings (
                username TEXT NOT NULL DEFAULT '', key TEXT NOT NULL, value TEXT DEFAULT '',
                UNIQUE(username, key)
            );
            CREATE TABLE IF NOT EXISTS favorites (
                username TEXT NOT NULL DEFAULT '', clothing_id TEXT NOT NULL,
                created_at TEXT DEFAULT (datetime('now','localtime')),
                PRIMARY KEY (username, clothing_id)
            );
            CREATE TABLE IF NOT EXISTS brand_history (
                username TEXT NOT NULL DEFAULT '', brand TEXT NOT NULL,
                created_at TEXT DEFAULT (datetime('now','localtime')),
                UNIQUE(username, brand)
            );
        """)
        # ── 数据库迁移：旧单用户 schema → 新多用户 schema ──
        cols = {r[1] for r in c.execute("PRAGMA table_info(clothing)").fetchall()}
        if 'wear_count' not in cols:
            c.execute("ALTER TABLE clothing ADD COLUMN wear_count INTEGER DEFAULT 0")
        if 'username' not in cols:
            c.execute("ALTER TABLE clothing ADD COLUMN username TEXT NOT NULL DEFAULT 'admin'")
        cols = {r[1] for r in c.execute("PRAGMA table_info(favorites)").fetchall()}
        if 'username' not in cols:
            c.execute("ALTER TABLE favorites ADD COLUMN username TEXT NOT NULL DEFAULT 'admin'")
        # favorites 旧主键是 clothing_id，新版改为 (username, clothing_id)
        r = c.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name='favorites'").fetchone()
        if r and 'PRIMARY KEY (username, clothing_id)' not in r[0]:
            c.execute("CREATE TABLE IF NOT EXISTS favorites_new (username TEXT NOT NULL DEFAULT '', clothing_id TEXT NOT NULL, created_at TEXT DEFAULT (datetime('now','localtime')), PRIMARY KEY (username, clothing_id))")
            for row in c.execute("SELECT username, clothing_id, created_at FROM favorites").fetchall():
                c.execute("INSERT OR REPLACE INTO favorites_new VALUES (?,?,?)", row)
            c.execute("DROP TABLE favorites")
            c.execute("ALTER TABLE favorites_new RENAME TO favorites")
        cols = {r[1] for r in c.execute("PRAGMA table_info(brand_history)").fetchall()}
        if 'username' not in cols:
            c.execute("ALTER TABLE brand_history ADD COLUMN username TEXT NOT NULL DEFAULT 'admin'")
        # settings 表：旧版 (key PK, value) → 新版 (username, key, value)
        r = c.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name='settings'").fetchone()
        if r and 'username' not in r[0]:
            c.execute("ALTER TABLE settings RENAME TO settings_old")
            c.execute("""CREATE TABLE settings (
                username TEXT NOT NULL DEFAULT '', key TEXT NOT NULL, value TEXT DEFAULT '',
                UNIQUE(username, key))""")
            # 迁移旧设置数据
            for row in c.execute("SELECT key, value FROM settings_old").fetchall():
                c.execute("INSERT OR REPLACE INTO settings (username,key,value) VALUES ('admin',?,?)", row)
            c.execute("DROP TABLE settings_old")
        if c.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0:
            c.execute("INSERT INTO users VALUES ('admin',?,'admin',datetime('now','localtime'))",
                      (hash_password("admin123"),))
            c.execute("INSERT INTO users VALUES ('user',?,'user',datetime('now','localtime'))",
                      (hash_password("123456"),))

def db(sql, params=(), fetch=True):
    with _sql.connect(DB_FILE) as conn:
        conn.row_factory = _sql.Row
        cur = conn.execute(sql, params)
        return [dict(r) for r in cur.fetchall()] if fetch else None

def db_exec(sql, params=()):
    with _sql.connect(DB_FILE) as conn:
        conn.execute(sql, params)

init_db()

# ==================== 图片压缩工具 ====================
def compress_image(filepath: str, max_w=1200, quality=75):
    if not HAS_PIL: return
    # 懒加载 rembg（首次用才导入，避免启动卡住）
    _rmbg = None
    if not hasattr(compress_image, '_rmbg_tried'):
        compress_image._rmbg_tried = True
        try:
            from rembg import remove as _r
            _rmbg = _r
        except: pass
    try:
        if _rmbg:
            with open(filepath, 'rb') as f:
                img_data = _rmbg(f.read())
            with open(filepath, 'wb') as f:
                f.write(img_data)
        im = Image.open(filepath)
        w, h = im.size
        if w > max_w:
            scale = max_w / w
            im = im.resize((int(w*scale), int(h*scale)), Image.Resampling.LANCZOS)
        im.save(filepath, quality=quality, optimize=True)
    except Exception as e:
        print("压缩跳过:", e)

# ==================== 密码工具 ====================
def hash_password(password: str) -> str:
    """PBKDF2-SHA256 + 随机盐 → 'pbkdf2$salt$hash'"""
    salt = secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 100000)
    return f"pbkdf2${salt}${dk.hex()}"

def verify_password(password: str, stored: str) -> tuple[bool, str | None]:
    """验密码，旧 SHA256 格式通过后返回新哈希用于升级"""
    if not stored:
        return False, None
    if stored.startswith("pbkdf2$"):
        _, salt, dk_hex = stored.split("$")
        dk = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 100000)
        return dk.hex() == dk_hex, None
    # 兼容旧 SHA256 格式
    if stored == hashlib.sha256(password.encode()).hexdigest():
        return True, hash_password(password)  # 返回升级后哈希
    return False, None

# ==================== 认证 ====================
def get_user(request: Request):
    u = request.session.get("user")
    if not u: raise AuthError("未登录", 401)
    # 普通端点限流
    if request.client and request.client.host:
        _rate_check(request.client.host, _RATE_GENERAL)
    return u

def require_admin(user=Depends(get_user)):
    if user["role"] != "admin":
        raise AuthError("仅管理员可操作", 403)
    return user

def _ai_rate(request: Request):
    if request.client and request.client.host:
        _rate_check(request.client.host, _RATE_AI)

# ==================== 页面 ====================
@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    user = request.session.get("user")
    if not user:
        return render_template("login.html", {
            "request": request, "colors": THEMES["龙猫森林"]
        })
    uname = user["username"]
    theme_name = "龙猫森林"
    r = db("SELECT value FROM settings WHERE username=? AND key='theme'", (uname,))
    if r: theme_name = r[0]["value"]
    return render_template("index.html", {
        "request": request, "user": user, "theme": theme_name,
        "colors": THEMES.get(theme_name, THEMES["龙猫森林"]),
        "themes": list(THEMES.keys()),
        "categories": CATEGORIES, "seasons": SEASONS,
        "has_langchain": HAS_LANGCHAIN,
    })

# ==================== 认证 API ====================
@app.post("/api/login")
async def login(request: Request):
    data = await request.json()
    u, p = data.get("username","").strip(), data.get("password","").strip()
    if not u or not p: raise AppError("请输入用户名和密码")
    row = db("SELECT username, password, role FROM users WHERE username=?", (u,))
    if not row: raise AuthError("用户名或密码错误", 401)
    ok, new_hash = verify_password(p, row[0]["password"])
    if not ok: raise AuthError("用户名或密码错误", 401)
    if new_hash:
        db_exec("UPDATE users SET password=? WHERE username=?", (new_hash, u))
    request.session["user"] = {"username": row[0]["username"], "role": row[0]["role"]}
    return {"ok": True, "user": request.session["user"]}

@app.post("/api/register")
async def register(request: Request):
    data = await request.json()
    u, p = data.get("username","").strip(), data.get("password","").strip()
    if not u or not p: raise AppError("请输入用户名和密码")
    if len(p) < 4: raise AppError("密码至少4位")
    if db("SELECT * FROM users WHERE username=?", (u,)): raise AppError("用户名已存在")
    pw = hash_password(p)
    db_exec("INSERT INTO users (username,password,role) VALUES (?,?,?)", (u, pw, "user"))
    return {"ok": True, "msg": "注册成功"}

@app.post("/api/logout")
async def logout(request: Request):
    request.session.clear()
    return {"ok": True}

@app.get("/api/me")
async def me(user=Depends(get_user)):
    return user

# ==================== 衣物 CRUD ====================
@app.get("/api/items")
async def items(user=Depends(get_user), category: str = "全部", season: str = "全部"):
    uname = user["username"]
    sql, params = "SELECT * FROM clothing WHERE username=?", [uname]
    if category != "全部": sql += " AND category = ?"; params.append(category)
    if season != "全部": sql += " AND season = ?"; params.append(season)
    sql += " ORDER BY created_at DESC"
    return db(sql, params)

@app.post("/api/items")
async def add_item(data: dict, user=Depends(get_user)):
    uname = user["username"]
    name = data.get("name","").strip()
    if not name: raise AppError("名称不能为空")
    iid = str(uuid.uuid4())
    image = data.get("image","")
    if image and (image.startswith("http://") or image.startswith("https://")):
        try:
            r = requests.get(image.strip(), timeout=30, headers={"User-Agent":"Mozilla/5.0"})
            if r.status_code == 200 and int(r.headers.get("Content-Length",0)) < MAX_UPLOAD_MB * 1024 * 1024:
                ext = image.split("?")[0].rsplit(".",1)[-1].lower()
                if ext not in ("png","jpg","jpeg","gif","webp"): ext = "jpg"
                fname = f"{uuid.uuid4()}.{ext}"
                save_path = os.path.join(UPLOAD_DIR, fname)
                with open(save_path, "wb") as f: f.write(r.content)
                compress_image(save_path)
                image = fname
        except Exception as e:
            print(f"[图片下载] add_item 失败: {data.get('image','')[:80]} | {e}")
    brand = data.get("brand","").strip()
    db_exec("""INSERT INTO clothing (id,username,name,brand,category,season,image)
               VALUES (?,?,?,?,?,?,?)""",
            (iid, uname, name, brand,
             data.get("category","上衣"), data.get("season","春季"), image))
    record_brand(uname, brand)
    _rebuild_async()
    return {"ok": True, "id": iid}

@app.post("/api/items/batch-delete")
async def batch_delete(data: dict, user=Depends(get_user)):
    uname = user["username"]
    ids = data.get("ids", [])
    if not ids: raise AppError("请选择衣物")
    for iid in ids:
        row = db("SELECT * FROM clothing WHERE id=? AND username=?", (iid, uname))
        if row:
            img = row[0].get("image","")
            if img:
                p = os.path.join(UPLOAD_DIR, img)
                if os.path.exists(p): os.remove(p)
        db_exec("DELETE FROM clothing WHERE id=? AND username=?", (iid, uname))
    _rebuild_async()
    return {"ok": True, "deleted": len(ids)}

@app.get("/api/items/search")
async def search_items(q: str = "", user=Depends(get_user)):
    uname = user["username"]
    if not q.strip(): return db("SELECT * FROM clothing WHERE username=? ORDER BY created_at DESC", (uname,))
    kw = f"%{q.strip()}%"
    return db("""SELECT * FROM clothing WHERE username=? AND
                 (name LIKE ? OR brand LIKE ? OR category LIKE ?)
                 ORDER BY created_at DESC""",
              (uname, kw, kw, kw))

@app.put("/api/items/{iid}")
async def update_item(iid: str, data: dict, user=Depends(get_user)):
    uname = user["username"]
    name = data.get("name","").strip()
    if not name: raise AppError("名称不能为空")
    # 获取旧数据以便清理旧图片
    old = db("SELECT image FROM clothing WHERE id=? AND username=?", (iid, uname))
    old_img = old[0].get("image","") if old else ""
    image = data.get("image","")
    if image and (image.startswith("http://") or image.startswith("https://")):
        try:
            r = requests.get(image.strip(), timeout=30, headers={"User-Agent":"Mozilla/5.0"})
            if r.status_code == 200 and int(r.headers.get("Content-Length",0)) < MAX_UPLOAD_MB * 1024 * 1024:
                ext = image.split("?")[0].rsplit(".",1)[-1].lower()
                if ext not in ("png","jpg","jpeg","gif","webp"): ext = "jpg"
                fname = f"{uuid.uuid4()}.{ext}"
                save_path = os.path.join(UPLOAD_DIR, fname)
                with open(save_path, "wb") as f: f.write(r.content)
                compress_image(save_path)
                image = fname
                # 清理旧本地图片
                if old_img and not old_img.startswith("http"):
                    p = os.path.join(UPLOAD_DIR, old_img)
                    if os.path.exists(p): os.remove(p)
        except Exception as e:
            print(f"[图片下载] update_item 失败: {data.get('image','')[:80]} | {e}")
    brand = data.get("brand","").strip()
    db_exec("""UPDATE clothing SET name=?,brand=?,category=?,season=?,image=?
               WHERE id=? AND username=?""",
            (name, brand, data.get("category","上衣"), data.get("season","春季"), image, iid, uname))
    record_brand(uname, brand)
    _rebuild_async()
    return {"ok": True}

@app.delete("/api/items/{iid}")
async def delete_item(iid: str, user=Depends(get_user)):
    uname = user["username"]
    row = db("SELECT * FROM clothing WHERE id=? AND username=?", (iid, uname))
    if row:
        img = row[0].get("image","")
        if img:
            p = os.path.join(UPLOAD_DIR, img)
            if os.path.exists(p): os.remove(p)
    db_exec("DELETE FROM clothing WHERE id=? AND username=?", (iid, uname))
    _rebuild_async()
    return {"ok": True}

# ==================== 品牌历史 ====================
def record_brand(username: str, brand: str):
    b = brand.strip()
    if b:
        db_exec("""INSERT OR REPLACE INTO brand_history (username,brand,created_at)
                   VALUES (?,?,datetime('now','localtime'))""", (username, b))

@app.get("/api/brands")
async def get_brands(user=Depends(get_user)):
    uname = user["username"]
    return db("SELECT brand FROM brand_history WHERE username=? ORDER BY created_at DESC", (uname,))

# ==================== 收藏 ====================
@app.get("/api/favorites")
async def get_favs(user=Depends(get_user)):
    uname = user["username"]
    rows = db("""SELECT c.* FROM clothing c
                 INNER JOIN favorites f ON c.id = f.clothing_id
                 WHERE c.username=? AND f.username=?
                 ORDER BY f.created_at DESC""", (uname, uname))
    return {"items": rows}

@app.get("/api/favorites/ids")
async def get_fav_ids(user=Depends(get_user)):
    uname = user["username"]
    rows = db("SELECT clothing_id FROM favorites WHERE username=?", (uname,))
    return {"ids": [r["clothing_id"] for r in rows]}

@app.post("/api/favorites/toggle/{iid}")
async def toggle_fav(iid: str, user=Depends(get_user)):
    uname = user["username"]
    ex = db("SELECT * FROM favorites WHERE clothing_id=? AND username=?", (iid, uname))
    if ex:
        db_exec("DELETE FROM favorites WHERE clothing_id=? AND username=?", (iid, uname))
        new_state = False
    else:
        db_exec("INSERT INTO favorites (clothing_id,username) VALUES (?,?)", (iid, uname))
        new_state = True
    return {"ok": True, "favorited": new_state}

@app.get("/api/stats")
async def wardrobe_stats(user=Depends(get_user)):
    uname = user["username"]
    items = db("SELECT * FROM clothing WHERE username=?", (uname,))
    cats = {}
    seasons = {}
    most_worn = None
    for item in items:
        cats[item["category"]] = cats.get(item["category"], 0) + 1
        seasons[item["season"]] = seasons.get(item["season"], 0) + 1
        wc = item.get("wear_count", 0)
        if not most_worn or wc > most_worn.get("wear_count", 0):
            most_worn = {"name": item["name"], "category": item["category"], "wear_count": wc}
    return {"total": len(items), "categories": cats, "seasons": seasons, "most_worn": most_worn}

# ==================== 上传 ====================
ALLOWED_EXT = {".png",".jpg",".jpeg",".gif",".webp"}
MAX_UPLOAD_MB = 10

@app.post("/api/upload")
async def upload(file: UploadFile = File(None), url: str = Form(None), user=Depends(get_user)):
    if file and file.filename:
        ext = os.path.splitext(file.filename)[1].lower() or ".jpg"
        if ext not in ALLOWED_EXT:
            raise AppError("仅支持 jpg/png/gif/webp")
        data = await file.read()
        if len(data) > MAX_UPLOAD_MB * 1024 * 1024:
            raise AppError(f"图片不能超过{MAX_UPLOAD_MB}MB")
        fname = f"{uuid.uuid4()}{ext}"
        save_path = os.path.join(UPLOAD_DIR, fname)
        with open(save_path, "wb") as f:
            f.write(data)
        compress_image(save_path)
        return {"filename": fname}
    if url:
        try:
            r = requests.get(url.strip(), timeout=30, headers={"User-Agent":"Mozilla/5.0"})
            if r.status_code == 200:
                ext = url.split("?")[0].rsplit(".",1)[-1].lower()
                if ext not in ("png","jpg","jpeg","gif","webp"): ext = "jpg"
                fname = f"{uuid.uuid4()}.{ext}"
                save_path = os.path.join(UPLOAD_DIR, fname)
                with open(save_path, "wb") as f: f.write(r.content)
                compress_image(save_path)
                return {"filename": fname}
        except Exception as e:
            raise AppError(f"下载图片失败: {str(e)[:100]}")
    raise AppError("请选择文件或输入图片网址")

# ==================== AI全局配置（admin共用） ====================
@app.get("/api/config")
async def get_config(user=Depends(get_user)):
    r = db("SELECT key, value FROM ai_config")
    cfg = {x["key"]: x["value"] for x in r}
    if not cfg: cfg = {"api_base":"https://api.openai.com/v1","api_key":"","model":"gpt-4o-mini"}
    return cfg

@app.post("/api/config")
async def set_config(data: dict, user=Depends(require_admin)):
    for k in ("api_base","api_key","model"):
        db_exec("INSERT OR REPLACE INTO ai_config (key,value) VALUES (?,?)", (k, data.get(k,"")))
    return {"ok": True}

# ==================== 天气（wttr.in 免费接口） ====================
@app.get("/api/weather")
async def get_weather(city: str = "北京"):
    import urllib.parse
    try:
        q = urllib.parse.quote(city.strip())
        r = requests.get(f"http://wttr.in/{q}?format=j1", timeout=5)
        d = r.json()
        c = d["current_condition"][0]
        return {
            "city": city.strip(),
            "temp": c["temp_C"],
            "desc": c["weatherDesc"][0]["value"],
            "feels": c.get("FeelsLikeC", c["temp_C"]),
            "humidity": c["humidity"],
            "text": f'{city.strip()} {c["weatherDesc"][0]["value"]} {c["temp_C"]}°C 体感{c.get("FeelsLikeC",c["temp_C"])}°C 湿度{c["humidity"]}%'
        }
    except: return {"error": "天气查询失败"}
# ==================== 主题（用户独立） ====================
@app.get("/api/themes")
async def get_themes(user=Depends(get_user)):
    uname = user["username"]
    r = db("SELECT value FROM settings WHERE username=? AND key='theme'", (uname,))
    return {"themes": list(THEMES.keys()), "current": r[0]["value"] if r else "龙猫森林"}

@app.post("/api/theme")
async def set_theme(request: Request, user=Depends(get_user)):
    uname = user["username"]
    data = await request.json()
    name = data.get("theme","龙猫森林")
    if name in THEMES:
        db_exec("""INSERT OR REPLACE INTO settings (username,key,value)
                   VALUES (?,'theme',?)""", (uname, name))
        return {"ok": True, "theme": name, "colors": THEMES[name]}
    raise AppError("无效主题")

# ==================== 网络 ====================
def check_net():
    for h in [("114.114.114.114",53), ("8.8.8.8",53)]:
        try:
            s = socket.create_connection(h, timeout=2); s.close(); return True
        except: continue
    return False

@app.get("/api/network")
async def network():
    return {"online": check_net()}

# ==================== 导出/导入（当前用户数据） ====================
@app.get("/api/export")
async def export_data(user=Depends(get_user)):
    uname = user["username"]
    return db("SELECT id,name,brand,category,season,image FROM clothing WHERE username=?", (uname,))

@app.post("/api/import")
async def import_data(request: Request, user=Depends(get_user)):
    uname = user["username"]
    items = await request.json()
    if isinstance(items, list):
        for item in items:
            iid = item.get("id", str(uuid.uuid4()))
            db_exec("""INSERT OR REPLACE INTO clothing
                       (id,username,name,brand,category,season,image)
                       VALUES (?,?,?,?,?,?,?)""",
                    (iid, uname, item.get("name",""),
                     item.get("brand",""), item.get("category","上衣"),
                     item.get("season","春季"), item.get("image","")))
        _rebuild_async()
        return {"ok": True, "count": len(items)}
    raise AppError("格式错误，请选择 JSON 文件")

# ==================== RAG 向量检索 ====================
_vs = None

def _get_embeddings():
    r = db("SELECT key,value FROM ai_config")
    cfg = {x["key"]:x["value"] for x in r}
    return OpenAIEmbeddings(
        base_url=cfg.get("api_base","https://api.openai.com/v1").rstrip('/'),
        api_key=cfg.get("api_key",""), model="text-embedding-3-small")

def _get_docs():
    docs = []
    for item in db("SELECT * FROM clothing ORDER BY created_at DESC"):
        c = f"{item['category']} - {item['name']}"
        if item.get("brand"): c += f" - {item['brand']}"
        c += f" - 适合{item['season']}"
        docs.append(Document(page_content=c, metadata={
            "id":item["id"],"name":item["name"],"category":item["category"],
            "season":item["season"],"brand":item.get("brand",""),"type":"clothing","user":item["username"]}))
    for i, tip in enumerate(FASHION_KNOWLEDGE):
        docs.append(Document(page_content=tip, metadata={"type":"knowledge","id":f"tip_{i}"}))
    return docs

def _build_vs():
    global _vs
    if not HAS_LANGCHAIN: return
    try:
        docs = _get_docs()
        if not docs: _vs = None; return
        _vs = FAISS.from_documents(docs, _get_embeddings())
        _vs.save_local(FAISS_DIR)
    except Exception as e:
        print(f"RAG构建失败: {e}"); _vs = None

def _load_vs():
    global _vs
    if not HAS_LANGCHAIN: return
    try:
        idx_path = os.path.join(FAISS_DIR, "index.faiss")
        if os.path.exists(idx_path):
            _vs = FAISS.load_local(FAISS_DIR, _get_embeddings(), allow_dangerous_deserialization=True)
        else: _build_vs()
    except Exception as e:
        print(f"RAG加载失败: {e}"); _vs = None

def _rebuild_async():
    threading.Thread(target=_build_vs, daemon=True).start()

@app.post("/api/rebuild-index")
async def rebuild(user=Depends(get_user)):
    _rebuild_async()
    return {"ok": True, "msg": "后台重建中"}

def _rag_search(query: str, k=5, username: str = ""):
    if not _vs: return [], []
    try:
        results = _vs.similarity_search_with_score(query, k=max(k*4, 20))
    except: return [], []
    items, know = [], []
    for doc, _ in results:
        if doc.metadata.get("type") == "knowledge":
            if len(know) < 5: know.append(doc.page_content)
        elif doc.metadata.get("user") == username:
            if len(items) < k: items.append(doc.metadata)
        if len(items) >= k and len(know) >= 5:
            break
    return items, know

# ==================== AI 调用 ====================
def _get_cfg():
    r = db("SELECT key,value FROM ai_config")
    return {x["key"]:x["value"] for x in r}

def _call_llm(messages):
    if not HAS_LANGCHAIN:
        return "ERROR:请安装 pip install langchain langchain-openai langchain-core langchain-community faiss-cpu pillow"
    try:
        cfg = _get_cfg()
        chat = ChatOpenAI(
            base_url=cfg.get("api_base","").rstrip('/'),
            api_key=cfg.get("api_key",""), model=cfg.get("model","gpt-4o-mini"),
            temperature=0.8, max_tokens=2000, timeout=60)
        return chat.invoke(messages).content
    except Exception as e:
        return f"ERROR:{str(e)[:200]}"

# ==================== AI 问答 ====================
@app.post("/api/chat")
async def chat_api(request: Request, data: dict, user=Depends(get_user)):
    _ai_rate(request)
    text = data.get("text","").strip()
    if not text: raise AppError("内容为空")
    if not _get_cfg().get("api_key"):
        raise AppError("请先在设置中配置 API Key")

    items, know = _rag_search(text, username=user["username"])
    ctx = []
    if items:
        ctx.append("衣橱相关：\n"+"\n".join(
            f"- {i['category']} | {i['name']} | {i['season']}" for i in items))
    if know:
        ctx.append("时尚知识：\n"+"\n".join(f"· {k}" for k in know))

    sys = "你是专业时尚穿搭顾问，回复中文，排版清晰。"
    if ctx: sys += "\n\n" + "\n\n".join(ctx)

    reply = _call_llm([SystemMessage(content=sys), HumanMessage(content=text)])
    if reply.startswith("ERROR:"): raise AppError(reply[6:], 500)
    return {"reply": reply}

@app.post("/api/chat/stream")
async def chat_stream(request: Request, data: dict, user=Depends(get_user)):
    _ai_rate(request)
    text = data.get("text","").strip()
    if not text: raise AppError("内容为空")
    cfg = _get_cfg()
    if not cfg.get("api_key"):
        raise AppError("请先配置 API Key")

    items, know = _rag_search(text, username=user["username"])
    ctx = []
    if items:
        ctx.append("衣橱相关：\n"+"\n".join(
            f"- {i['category']} | {i['name']} | {i['season']}" for i in items))
    if know:
        ctx.append("时尚知识：\n"+"\n".join(f"· {k}" for k in know))
    sys = "你是专业时尚穿搭顾问，回复中文，排版清晰。"
    if ctx: sys += "\n\n" + "\n\n".join(ctx)

    async def gen():
        try:
            chat = ChatOpenAI(
                base_url=cfg["api_base"].rstrip('/'), api_key=cfg["api_key"],
                model=cfg.get("model","gpt-4o-mini"),
                temperature=0.8, max_tokens=2000, timeout=60, streaming=True)
            for chunk in chat.stream([SystemMessage(content=sys), HumanMessage(content=text)]):
                if chunk.content:
                    yield f"data: {json.dumps({'c': chunk.content})}\n\n"
            yield "data: [DONE]\n\n"
        except Exception as e:
            yield f"data: {json.dumps({'e': str(e)[:200]})}\n\n"

    return StreamingResponse(gen(), media_type="text/event-stream")

# ==================== 穿搭建议 ====================
@app.post("/api/outfit")
async def outfit_api(request: Request, data: dict, user=Depends(get_user)):
    _ai_rate(request)
    uname = user["username"]
    text = data.get("text","").strip()
    style = data.get("style","不限")
    items_all = db("SELECT * FROM clothing WHERE username=?", (uname,))
    if not items_all: raise AppError("衣橱还没有衣物")
    if not _get_cfg().get("api_key"):
        raise AppError("请先配置 API Key")

    query = f"{text} {style}"
    rag_items, know = _rag_search(query, k=8, username=uname)

    if rag_items:
        w = "根据需求检索到的衣橱物品：\n"
        for i in rag_items:
            b = f"（{i['brand']}）" if i.get("brand") else ""
            w += f"- {i['category']} | {i['name']}{b} | {i['season']}\n"
    else:
        w = "衣橱清单：\n"
        for i in items_all:
            b = f"（{i['brand']}）" if i.get("brand") else ""
            w += f"- {i['category']} | {i['name']}{b} | {i['season']}\n"

    kt = ""
    if know: kt = "\n时尚知识参考：\n" + "\n".join(f"· {k}" for k in know)
    sh = f"，风格偏好：{style}" if style != "不限" else ""
    wh = f"\n\n当前天气：{data.get('weather','')}" if data.get("weather","").strip() else ""

    prompt = ChatPromptTemplate.from_messages([
        ("system", "你是专业时尚穿搭顾问。根据衣橱清单和当前天气给出搭配建议。\n格式：\n1. 推荐穿搭（具体搭配+理由）\n2. 搭配亮点\n3. 小贴士"),
        ("human", "{wardrobe}{knowledge}{weather}\n需求：{text}{style}")
    ])
    msgs = prompt.format_messages(wardrobe=w, knowledge=kt, weather=wh, text=text, style=sh)
    reply = _call_llm(msgs)
    if reply.startswith("ERROR:"): raise AppError(reply[6:], 500)
    # RAG 匹配到的衣物穿着次数 +1
    if rag_items:
        for item in rag_items:
            db_exec("UPDATE clothing SET wear_count = wear_count + 1 WHERE id=?", (item["id"],))
    return {"reply": reply}

# ==================== 启动 ====================
from contextlib import asynccontextmanager

@asynccontextmanager
async def lifespan(app: FastAPI):
    _load_vs()
    yield

app.router.lifespan_context = lifespan

if __name__ == "__main__":
    import sys, uvicorn
    if sys.platform == "win32":
        import io
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    print("\n  [线上衣橱 v3.1 | PWA多用户版]")
    print("  ---------------------------------")
    print("  本机访问: http://localhost:8000")
    print("  手机访问: http://你的IP:8000")
    print("  默认账号: admin / admin123 ; user / 123456")
    print("  添加到手机主屏幕即可像 App 一样使用\n")
    uvicorn.run(app, host="0.0.0.0", port=8000, log_level="info")