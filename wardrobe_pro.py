import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import os, json, shutil, uuid
from PIL import Image, ImageTk, ImageDraw, ImageFilter

DATA_FILE = "wardrobe_data.json"
UPLOAD_DIR = "uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

CATEGORIES = ["上衣", "裙子", "裤子", "短裤", "外套", "配饰", "鞋子", "包包"]
SEASONS = ["春季", "夏季", "秋季", "冬季", "四季"]

# 配色
C = {
    "bg": "#F5F0EB",
    "card": "#FFFFFF",
    "accent": "#D4A574",
    "accent2": "#8B5E3C",
    "text": "#3D2C1E",
    "sub": "#A09080",
    "line": "#E8E0D5",
    "red": "#C0392B",
    "green": "#7D9B76",
}


def make_placeholder(w, h):
    """缺图占位"""
    img = Image.new("RGB", (w, h), "#E8E0D5")
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([20, 20, w - 20, h - 20], radius=15, outline="#C0B5A5", width=2)
    cx, cy = w // 2, h // 2
    r = 25
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline="#C0B5A5", width=2)
    d.line([(cx, cy - r + 5), (cx, cy + r - 5)], fill="#C0B5A5", width=2)
    d.line([(cx - r + 5, cy), (cx + r - 5, cy)], fill="#C0B5A5", width=2)
    return ImageTk.PhotoImage(img)


def make_rounded_rect(w, h, radius, color):
    """生成圆角矩形图片"""
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([0, 0, w, h], radius=radius, fill=color)
    return ImageTk.PhotoImage(img)

class App:
    def __init__(self, root):
        self.root = root
        self.root.title("衣橱管家")
        self.root.geometry("1100x720")
        self.root.minsize(800, 500)
        self.root.configure(bg=C["bg"])

        self.data = self._load()
        self.photos = {}
        self.ph = make_placeholder(180, 220)

        self._build()
        self._show()

    # ---- 数据 ----
    def _load(self):
        try:
            with open(DATA_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except:
            return []

    def _save(self):
        with open(DATA_FILE, "w", encoding="utf-8") as f:
            json.dump(self.data, f, ensure_ascii=False, indent=2)

    # ---- 界面 ----
    def _build(self):
        # 顶部栏
        top = tk.Frame(self.root, bg=C["card"], height=70)
        top.pack(fill=tk.X, side=tk.TOP)
        top.pack_propagate(False)

        inner = tk.Frame(top, bg=C["card"])
        inner.pack(expand=True)

        tk.Label(inner, text="衣橱管家", font=("微软雅黑", 18, "bold"),
                 bg=C["card"], fg=C["accent2"]).pack(side=tk.LEFT, padx=(0, 25))

        for txt, var_name, vals in [
            ("类别", "f_cat", ["全部"] + CATEGORIES),
            ("季节", "f_season", ["全部"] + SEASONS),
        ]:
            tk.Label(inner, text=txt, font=("微软雅黑", 9),
                     bg=C["card"], fg=C["sub"]).pack(side=tk.LEFT, padx=(10, 4))
            cb = ttk.Combobox(inner, values=vals, state="readonly", width=6)
            cb.current(0)
            cb.pack(side=tk.LEFT)
            cb.bind("<<ComboboxSelected>>", lambda e: self._show())
            setattr(self, var_name, cb)

        tk.Button(inner, text="＋ 添加", command=self._add,
                  bg=C["accent"], fg="white", font=("微软雅黑", 10, "bold"),
                  relief="flat", cursor="hand2", padx=18, pady=6,
                  activebackground=C["accent2"]).pack(side=tk.LEFT, padx=(20, 0))

        # 分隔线
        tk.Frame(self.root, bg=C["line"], height=1).pack(fill=tk.X)

        # 滚动展示区
        wrap = tk.Frame(self.root, bg=C["bg"])
        wrap.pack(fill=tk.BOTH, expand=True)

        self.canvas = tk.Canvas(wrap, bg=C["bg"], highlightthickness=0)
        sb = ttk.Scrollbar(wrap, orient=tk.VERTICAL, command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=sb.set)
        sb.pack(side=tk.RIGHT, fill=tk.Y)
        self.canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        self.grid = tk.Frame(self.canvas, bg=C["bg"])
        self.canvas.create_window((0, 0), window=self.grid, anchor="nw")
        self.grid.bind("<Configure>", lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.bind("<Configure>", lambda e: self.canvas.itemconfig(self.canvas.find_all()[0], width=e.width))

        # 鼠标滚轮
        self.canvas.bind("<Enter>", lambda e: self.canvas.bind_all("<MouseWheel>",
                            lambda ev: self.canvas.yview_scroll(int(-ev.delta / 60), "units")))
        self.canvas.bind("<Leave>", lambda e: self.canvas.unbind_all("<MouseWheel>"))

        # 底栏
        self.status = tk.Label(self.root, text="", font=("微软雅黑", 8),
                               bg=C["bg"], fg=C["sub"], anchor="w", padx=15)
        self.status.pack(fill=tk.X, side=tk.BOTTOM)

    # ---- 展示 ----
    def _show(self):
        for w in self.grid.winfo_children():
            w.destroy()

        items = list(self.data)

        cat = self.f_cat.get()
        season = self.f_season.get()
        if cat != "全部":
            items = [i for i in items if i.get("category") == cat]
        if season != "全部":
            items = [i for i in items if i.get("season") == season]

        self.status.configure(text=f"  共 {len(items)} 件")

        if not items:
            tk.Label(self.grid, text="还没有衣物，点击「＋ 添加」吧",
                     font=("微软雅黑", 14), bg=C["bg"], fg=C["sub"]).pack(expand=True, pady=80)
            return

        w = self.canvas.winfo_width() or 900
        cols = max(1, w // 240)
        for i, item in enumerate(items):
            self._card(item, i // cols, i % cols)
            for c in range(cols):
                self.grid.columnconfigure(c, weight=1)

    def _card(self, item, r, c):
        card = tk.Frame(self.grid, bg=C["card"], bd=0,
                        highlightbackground=C["line"], highlightthickness=1)
        card.grid(row=r, column=c, padx=12, pady=12, sticky="nsew")

        # 图片
        path = os.path.join(UPLOAD_DIR, item.get("image", ""))
        try:
            img = Image.open(path)
            img.thumbnail((200, 240), Image.LANCZOS)
            photo = ImageTk.PhotoImage(img)
            self.photos[item["id"]] = photo
            tk.Label(card, image=photo, bg=C["card"]).pack(padx=1, pady=(1, 0))
        except:
            tk.Label(card, image=self.ph, bg=C["card"]).pack(padx=1, pady=(1, 0))

        # 信息
        tk.Label(card, text=item.get("name", ""), font=("微软雅黑", 10, "bold"),
                 bg=C["card"], fg=C["text"], anchor="w").pack(fill=tk.X, padx=12, pady=(8, 0))

        brand = item.get("brand", "")
        if brand:
            tk.Label(card, text=brand, font=("微软雅黑", 8),
                     bg=C["card"], fg=C["accent2"], anchor="w").pack(fill=tk.X, padx=12)

        tk.Label(card, text=f"{item.get('category','')} · {item.get('season','')}",
                 font=("微软雅黑", 8), bg=C["card"], fg=C["sub"], anchor="w").pack(fill=tk.X, padx=12)

        # 按钮
        btns = tk.Frame(card, bg=C["card"])
        btns.pack(fill=tk.X, padx=8, pady=8)
        tk.Button(btns, text="编辑", command=lambda i=item: self._edit(i),
                  bg=C["card"], fg=C["accent2"], bd=0, cursor="hand2",
                  font=("微软雅黑", 9), activebackground=C["bg"]).pack(side=tk.LEFT)
        tk.Button(btns, text="删除", command=lambda i=item["id"]: self._del(i),
                  bg=C["card"], fg=C["red"], bd=0, cursor="hand2",
                  font=("微软雅黑", 9), activebackground=C["bg"]).pack(side=tk.RIGHT)

        # 悬停
        card.bind("<Enter>", lambda e, c=card: c.configure(highlightbackground=C["accent"]))
        card.bind("<Leave>", lambda e, c=card: c.configure(highlightbackground=C["line"]))

    # ---- 添加 ----
    def _add(self):
        dlg = tk.Toplevel(self.root)
        dlg.title("添加衣物")
        dlg.geometry("380x430")
        dlg.resizable(False, False)
        dlg.configure(bg=C["card"])
        dlg.transient(self.root)
        dlg.grab_set()

        tk.Frame(dlg, bg=C["accent"], height=44).pack(fill=tk.X)
        tk.Label(dlg, text="添加新衣物", font=("微软雅黑", 13, "bold"),
                 bg=C["accent"], fg="white").place(relx=0.5, rely=0.05, anchor="n")

        f = tk.Frame(dlg, bg=C["card"], padx=25, pady=15)
        f.pack(fill=tk.BOTH, expand=True)
        f.columnconfigure(1, weight=1)

        rows = [
            ("名称 *", "e_name", "entry"),
            ("品牌", "e_brand", "entry"),
            ("类别", "e_cat", "combo"),
            ("季节", "e_season", "combo"),
        ]
        for idx, (label, attr, kind) in enumerate(rows):
            tk.Label(f, text=label, font=("微软雅黑", 9), bg=C["card"], fg=C["text"],
                     anchor="w").grid(row=idx, column=0, sticky="w", pady=(10, 3))
            if kind == "entry":
                w = tk.Entry(f, font=("微软雅黑", 10), relief="solid", bd=1)
                w.grid(row=idx, column=1, sticky="ew", ipady=4, pady=(10, 3))
            else:
                vals = CATEGORIES if "cat" in attr else SEASONS
                w = ttk.Combobox(f, values=vals, state="readonly", font=("微软雅黑", 10))
                w.current(0)
                w.grid(row=idx, column=1, sticky="ew", ipady=2, pady=(10, 3))
            setattr(dlg, attr, w)

        # 图片选择
        tk.Label(f, text="图片", font=("微软雅黑", 9), bg=C["card"], fg=C["text"],
                 anchor="w").grid(row=len(rows), column=0, sticky="w", pady=(10, 3))
        img_row = tk.Frame(f, bg=C["card"])
        img_row.grid(row=len(rows), column=1, sticky="ew", pady=(10, 3))
        dlg.img_path = tk.StringVar()
        dlg.img_label = tk.Label(img_row, text="未选择", font=("微软雅黑", 8),
                                  bg=C["card"], fg=C["sub"])
        dlg.img_label.pack(side=tk.LEFT, padx=8)

        def pick():
            p = filedialog.askopenfilename(filetypes=[("图片", "*.png;*.jpg;*.jpeg")])
            if p:
                dlg.img_path.set(p)
                dlg.img_label.configure(text=os.path.basename(p), fg=C["green"])

        tk.Button(img_row, text="选择图片", command=pick, bg=C["accent"], fg="white",
                  relief="flat", cursor="hand2", font=("微软雅黑", 9)).pack(side=tk.LEFT)

        # 按钮
        bf = tk.Frame(dlg, bg=C["card"], padx=25, pady=15)
        bf.pack(fill=tk.X)
        tk.Button(bf, text="取消", command=dlg.destroy, bg=C["line"], fg=C["text"],
                  relief="flat", cursor="hand2", font=("微软雅黑", 9), padx=18, pady=5).pack(side=tk.RIGHT, padx=6)
        tk.Button(bf, text="确认添", command=lambda: self._do_add(dlg),
                  bg=C["accent"], fg="white", relief="flat", cursor="hand2",
                  font=("微软雅黑", 9, "bold"), padx=18, pady=5).pack(side=tk.RIGHT)

    def _do_add(self, dlg):
        name = dlg.e_name.get().strip()
        img_path = dlg.img_path.get()
        if not name:
            messagebox.showwarning("提示", "请输入名称", parent=dlg)
            return
        if not img_path:
            messagebox.showwarning("提示", "请选择图片", parent=dlg)
            return

        ext = os.path.splitext(img_path)[1]
        fname = f"{uuid.uuid4()}{ext}"
        shutil.copy(img_path, os.path.join(UPLOAD_DIR, fname))

        self.data.append({
            "id": str(uuid.uuid4()),
            "name": name,
            "brand": dlg.e_brand.get().strip(),
            "category": dlg.e_cat.get(),
            "season": dlg.e_season.get(),
            "image": fname,
        })
        self._save()
        self._show()
        dlg.destroy()

    # ---- 编辑 ----
    def _edit(self, item):
        dlg = tk.Toplevel(self.root)
        dlg.title("编辑衣物")
        dlg.geometry("380x380")
        dlg.resizable(False, False)
        dlg.configure(bg=C["card"])
        dlg.transient(self.root)
        dlg.grab_set()

        tk.Frame(dlg, bg=C["accent"], height=44).pack(fill=tk.X)
        tk.Label(dlg, text=f"编辑 - {item['name']}", font=("微软雅黑", 13, "bold"),
                 bg=C["accent"], fg="white").place(relx=0.5, rely=0.05, anchor="n")

        f = tk.Frame(dlg, bg=C["card"], padx=25, pady=15)
        f.pack(fill=tk.BOTH, expand=True)
        f.columnconfigure(1, weight=1)

        fields = [
            ("名称", item.get("name", "")),
            ("品牌", item.get("brand", "")),
        ]
        entries = {}
        for idx, (label, val) in enumerate(fields):
            tk.Label(f, text=label, font=("微软雅黑", 9), bg=C["card"],
                     fg=C["text"]).grid(row=idx, column=0, sticky="w", pady=(10, 3))
            e = tk.Entry(f, font=("微软雅黑", 10), relief="solid", bd=1)
            e.insert(0, val)
            e.grid(row=idx, column=1, sticky="ew", ipady=4, pady=(10, 3))
            entries[label] = e

        for idx, (label, attr, vals) in enumerate([
            ("类别", "category", CATEGORIES),
            ("季节", "season", SEASONS),
        ], start=2):
            tk.Label(f, text=label, font=("微软雅黑", 9), bg=C["card"],
                     fg=C["text"]).grid(row=idx, column=0, sticky="w", pady=(10, 3))
            cb = ttk.Combobox(f, values=vals, state="readonly", font=("微软雅黑", 10))
            cb.set(item.get(attr, vals[0]))
            cb.grid(row=idx, column=1, sticky="ew", ipady=2, pady=(10, 3))
            entries[attr] = cb

        def save():
            n = entries["名称"].get().strip()
            if not n:
                messagebox.showwarning("提示", "请输入名称", parent=dlg)
                return
            item["name"] = n
            item["brand"] = entries["品牌"].get().strip()
            item["category"] = entries["category"].get()
            item["season"] = entries["season"].get()
            self._save()
            self._show()
            dlg.destroy()

        bf = tk.Frame(dlg, bg=C["card"], padx=25, pady=15)
        bf.pack(fill=tk.X)
        tk.Button(bf, text="取消", command=dlg.destroy, bg=C["line"], fg=C["text"],
                  relief="flat", cursor="hand2", font=("微软雅黑", 9), padx=18, pady=5).pack(side=tk.RIGHT, padx=6)
        tk.Button(bf, text="保存", command=save, bg=C["accent"], fg="white",
                  relief="flat", cursor="hand2", font=("微软雅黑", 9, "bold"),
                  padx=18, pady=5).pack(side=tk.RIGHT)

    # ---- 删除 ----
    def _del(self, item_id):
        item = next((i for i in self.data if i["id"] == item_id), None)
        if not item:
            return
        if messagebox.askyesno("确认", f"确定删除「{item['name']}」吗？"):
            p = os.path.join(UPLOAD_DIR, item.get("image", ""))
            if os.path.exists(p):
                os.remove(p)
            self.data.remove(item)
            self._save()
            self._show()


if __name__ == "__main__":
    root = tk.Tk()
    App(root)
    root.mainloop()
