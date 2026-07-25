import os, shutil, uuid, sqlite3, json, threading, requests
from flask import Flask, request, jsonify, render_template, send_from_directory

app = Flask(__name__)
DB_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "wardrobe.db")
UPLOAD_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)

CATEGORIES = ["上衣", "裙子", "裤子", "短裤", "外套", "配饰", "鞋子", "包包"]
SEASONS = ["春季", "夏季", "秋季", "冬季", "四季"]


def init_db():
    with sqlite3.connect(DB_FILE) as conn:
        conn.execute("""CREATE TABLE IF NOT EXISTS clothing (
            id TEXT PRIMARY KEY, name TEXT NOT NULL, brand TEXT DEFAULT '',
            category TEXT DEFAULT '上衣', season TEXT DEFAULT '春季',
            image TEXT DEFAULT '', created_at TEXT DEFAULT (datetime('now','localtime'))
        )""")
        conn.execute("""CREATE TABLE IF NOT EXISTS ai_config (
            key TEXT PRIMARY KEY, value TEXT DEFAULT ''
        )""")


def db_fetch(sql, params=()):
    with sqlite3.connect(DB_FILE) as conn:
        conn.row_factory = sqlite3.Row
        return [dict(r) for r in conn.execute(sql, params).fetchall()]


def db_exec(sql, params=()):
    with sqlite3.connect(DB_FILE) as conn:
        conn.execute(sql, params)


def check_network():
    import socket
    for host in [("114.114.114.114", 53), ("8.8.8.8", 53), ("baidu.com", 80)]:
        try:
            s = socket.create_connection(host, timeout=2)
            s.close()
            return True
        except:
            continue
    return False


init_db()

# ==================== 页面路由 ====================

@app.route('/')
def index():
    return render_template('index.html')


@app.route('/uploads/<filename>')
def uploaded_file(filename):
    return send_from_directory(UPLOAD_DIR, filename)


@app.route('/manifest.json')
def manifest():
    return send_from_directory('static', 'manifest.json')


# ==================== API: 衣物 CRUD ====================

@app.route('/api/items')
def api_items():
    cat = request.args.get('category', '全部')
    season = request.args.get('season', '全部')
    sql = "SELECT * FROM clothing WHERE 1=1"
    params = []
    if cat != '全部':
        sql += " AND category = ?"
        params.append(cat)
    if season != '全部':
        sql += " AND season = ?"
        params.append(season)
    sql += " ORDER BY created_at DESC"
    return jsonify(db_fetch(sql, params))


@app.route('/api/items', methods=['POST'])
def api_add():
    data = request.json
    name = data.get('name', '').strip()
    if not name:
        return jsonify({"error": "名称不能为空"}), 400
    item_id = str(uuid.uuid4())
    db_exec(
        "INSERT INTO clothing (id, name, brand, category, season, image) VALUES (?,?,?,?,?,?)",
        (item_id, name, data.get('brand', '').strip(),
         data.get('category', '上衣'), data.get('season', '春季'),
         data.get('image', '')))
    return jsonify({"id": item_id, "ok": True})


@app.route('/api/items/<item_id>', methods=['PUT'])
def api_update(item_id):
    data = request.json
    name = data.get('name', '').strip()
    if not name:
        return jsonify({"error": "名称不能为空"}), 400
    db_exec(
        "UPDATE clothing SET name=?, brand=?, category=?, season=? WHERE id=?",
        (name, data.get('brand', '').strip(),
         data.get('category', '上衣'), data.get('season', '春季'), item_id))
    return jsonify({"ok": True})


@app.route('/api/items/<item_id>', methods=['DELETE'])
def api_delete(item_id):
    item = db_fetch("SELECT * FROM clothing WHERE id = ?", (item_id,))
    if item:
        img = item[0].get('image', '')
        if img:
            p = os.path.join(UPLOAD_DIR, img)
            if os.path.exists(p):
                os.remove(p)
    db_exec("DELETE FROM clothing WHERE id = ?", (item_id,))
    return jsonify({"ok": True})


# ==================== API: 图片上传 ====================

@app.route('/api/upload', methods=['POST'])
def api_upload():
    if 'file' in request.files:
        f = request.files['file']
        if f.filename:
            ext = os.path.splitext(f.filename)[1] or '.jpg'
            fname = f"{uuid.uuid4()}{ext}"
            f.save(os.path.join(UPLOAD_DIR, fname))
            return jsonify({"filename": fname})
    if 'url' in request.form:
        url = request.form['url'].strip()
        try:
            resp = requests.get(url, timeout=30,
                               headers={"User-Agent": "Mozilla/5.0"})
            if resp.status_code == 200:
                ext = url.split("?")[0].rsplit(".", 1)[-1]
                if ext not in ("png", "jpg", "jpeg", "gif", "webp"):
                    ext = "jpg"
                fname = f"{uuid.uuid4()}.{ext}"
                with open(os.path.join(UPLOAD_DIR, fname), "wb") as fw:
                    fw.write(resp.content)
                return jsonify({"filename": fname})
        except Exception as e:
            return jsonify({"error": str(e)}), 400
    return jsonify({"error": "无文件"}), 400


# ==================== API: AI 配置 ====================

@app.route('/api/config')
def api_get_config():
    rows = db_fetch("SELECT key, value FROM ai_config")
    cfg = {r["key"]: r["value"] for r in rows}
    if not cfg:
        cfg = {"api_base": "https://api.openai.com/v1",
               "api_key": "", "model": "gpt-4o-mini"}
    return jsonify(cfg)


@app.route('/api/config', methods=['POST'])
def api_set_config():
    data = request.json
    for k in ("api_base", "api_key", "model"):
        db_exec("INSERT OR REPLACE INTO ai_config (key, value) VALUES (?, ?)",
                (k, data.get(k, "")))
    return jsonify({"ok": True})


# ==================== API: AI 聊天 ====================

@app.route('/api/chat', methods=['POST'])
def api_chat():
    data = request.json
    user_text = data.get('text', '').strip()
    if not user_text:
        return jsonify({"error": "内容为空"}), 400

    rows = db_fetch("SELECT key, value FROM ai_config")
    cfg = {r["key"]: r["value"] for r in rows}
    if not cfg.get("api_key"):
        return jsonify({"error": "请先设置 API Key"}), 400

    try:
        base = cfg['api_base'].rstrip('/')
        resp = requests.post(
            f"{base}/chat/completions",
            headers={"Authorization": f"Bearer {cfg['api_key']}",
                     "Content-Type": "application/json"},
            json={
                "model": cfg.get("model", "gpt-4o-mini"),
                "messages": [
                    {"role": "system", "content": "你是一个专业的时尚穿搭顾问，回复使用中文，排版清晰，适当使用emoji。"},
                    {"role": "user", "content": user_text},
                ],
                "temperature": 0.8, "max_tokens": 2000,
            }, timeout=60)
        result = resp.json()
        if "choices" in result:
            return jsonify({"reply": result["choices"][0]["message"]["content"]})
        elif "error" in result:
            return jsonify({"error": result["error"].get("message", str(result))}), 500
        else:
            return jsonify({"error": str(result)[:200]}), 500
    except requests.exceptions.Timeout:
        return jsonify({"error": "请求超时"}), 500
    except requests.exceptions.ConnectionError:
        return jsonify({"error": "无法连接 API"}), 500
    except Exception as e:
        return jsonify({"error": str(e)}), 500


# ==================== API: 穿搭建议 ====================

@app.route('/api/outfit', methods=['POST'])
def api_outfit():
    data = request.json
    user_text = data.get('text', '').strip()
    style = data.get('style', '不限')

    items = db_fetch("SELECT * FROM clothing")
    if not items:
        return jsonify({"error": "衣橱里还没有衣物"}), 400

    wardrobe_text = "我的衣橱清单：\n"
    for item in items:
        brand = f"（{item['brand']}）" if item.get("brand") else ""
        wardrobe_text += f"- {item['category']} | {item['name']}{brand} | {item['season']}\n"

    style_hint = f"，风格偏好：{style}" if style != "不限" else ""
    prompt = f"""你是一个专业的时尚穿搭顾问。请根据用户的衣橱和需求，给出穿搭建议。

{wardrobe_text}

用户需求：{user_text}{style_hint}

请按以下格式回复：
1. **推荐穿搭**：从衣橱中选择具体的衣物进行搭配，说明搭配理由
2. **搭配亮点**：这套搭配的亮点在哪里
3. **小贴士**：给出 1-2 条提升穿搭的小建议

注意：只能从衣橱里现有的衣物中选择，如果没有合适的请如实告知。"""

    data = {"text": prompt}
    # 复用聊天接口
    return api_chat_internal(data)


def api_chat_internal(data):
    user_text = data.get('text', '').strip()
    rows = db_fetch("SELECT key, value FROM ai_config")
    cfg = {r["key"]: r["value"] for r in rows}
    if not cfg.get("api_key"):
        return jsonify({"error": "请先设置 API Key"}), 400
    try:
        base = cfg['api_base'].rstrip('/')
        resp = requests.post(
            f"{base}/chat/completions",
            headers={"Authorization": f"Bearer {cfg['api_key']}",
                     "Content-Type": "application/json"},
            json={
                "model": cfg.get("model", "gpt-4o-mini"),
                "messages": [
                    {"role": "system", "content": "你是一个专业的时尚穿搭顾问，回复使用中文，排版清晰，适当使用emoji。"},
                    {"role": "user", "content": user_text},
                ],
                "temperature": 0.8, "max_tokens": 2000,
            }, timeout=60)
        result = resp.json()
        if "choices" in result:
            return jsonify({"reply": result["choices"][0]["message"]["content"]})
        elif "error" in result:
            return jsonify({"error": result["error"].get("message", str(result))}), 500
        else:
            return jsonify({"error": str(result)[:200]}), 500
    except requests.exceptions.Timeout:
        return jsonify({"error": "请求超时"}), 500
    except requests.exceptions.ConnectionError:
        return jsonify({"error": "无法连接 API"}), 500
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/api/network')
def api_network():
    return jsonify({"online": check_network()})


@app.route('/api/export')
def api_export():
    items = db_fetch("SELECT * FROM clothing")
    return jsonify(items)


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
