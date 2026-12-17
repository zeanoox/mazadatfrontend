"""Mock Mazadat API — enough of the real shape to screenshot the client.

Serves the frontend's public/ folder AND /api/* from fixtures, so the whole
redesign can be verified locally without Postgres or the live server.

    python3 -I mockapi.py <frontend-public-dir> [port]
"""
import json
import os
import sys
import time
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

PUBLIC = sys.argv[1] if len(sys.argv) > 1 else "public"
PORT = int(sys.argv[2]) if len(sys.argv) > 2 else 8801

NOW = lambda: int(time.time() * 1000)

CITIES = [
    ("riyadh", "الرياض", 46.68, 24.71, 3, "city_riyadh", "#ffb627", "#ff7a00"),
    ("jeddah", "جدة", 39.19, 21.49, 3, "city_jeddah", "#3fd3ff", "#1f7ae0"),
    ("kuwait", "الكويت", 47.98, 29.38, 4, "city_kuwait", "#7be36b", "#1d9a37"),
    ("doha", "الدوحة", 51.53, 25.29, 4, "city_doha", "#c86bff", "#7a2bd6"),
    ("dubai", "دبي", 55.27, 25.20, 5, "city_dubai", "#35e0cf", "#128f86"),
    ("cairo", "القاهرة", 31.24, 30.04, 5, "city_cairo", "#ffd04d", "#c98b16"),
    ("beirut", "بيروت", 35.50, 33.89, 6, "city_beirut", "#ff7aa8", "#d1306b"),
    ("casablanca", "الدار البيضاء", -7.59, 33.57, 8, "city_casablanca", "#ff6b4a", "#b8321a"),
    ("marrakesh", "مراكش", -7.98, 31.63, 8, "city_kasbah", "#ff9d5c", "#c2500f"),
    ("nouakchott", "نواكشوط", -15.97, 18.08, 9, "city_oasis", "#ffd77a", "#c98b16"),
    ("algiers", "الجزائر", 3.06, 36.75, 9, "city_souk", "#6be0a8", "#13885a"),
    ("tunis", "تونس", 10.17, 36.81, 10, "city_port", "#7ab8ff", "#1f5fd0"),
    ("tripoli", "طرابلس", 13.19, 32.89, 10, "city_kasbah", "#e9a85c", "#9c4a12"),
    ("khartoum", "الخرطوم", 32.53, 15.59, 11, "city_oasis", "#ffcf6b", "#b07a10"),
    ("sanaa", "صنعاء", 44.21, 15.37, 11, "city_souk", "#c89bff", "#6d2fc0"),
    ("muscat", "مسقط", 58.59, 23.59, 12, "city_port", "#5fe0d6", "#0f8f86"),
    ("manama", "المنامة", 50.59, 26.23, 12, "city_port", "#ff8fc0", "#c01f6b"),
    ("baghdad", "بغداد", 44.36, 33.31, 13, "city_souk", "#ffc24d", "#a86a00"),
    ("damascus", "دمشق", 36.29, 33.51, 13, "city_kasbah", "#9fe36b", "#3f8a12"),
    ("amman", "عمّان", 35.93, 31.95, 14, "city_souk", "#ff7a5c", "#b8311a"),
]
UNLOCKED = 5
LOTS = {
    "suitcase": {"ar": "حقيبة سفر مفقودة", "icon": "🧳", "sprite": "suitcase", "slots": [3, 4]},
    "garage": {"ar": "كراج قديم", "icon": "🏚️", "sprite": "garage", "slots": [4, 5]},
    "container": {"ar": "حاوية شحن", "icon": "🚢", "sprite": "container", "slots": [5, 6]},
    "warehouse": {"ar": "مستودع مهجور", "icon": "🏭", "sprite": "warehouse", "slots": [6, 7]},
    "villa": {"ar": "فيلا مهجورة", "icon": "🏰", "sprite": "villa", "slots": [7, 8]},
}
RARITIES = {k: {"ar": a} for k, a in [("junk", "خردة"), ("common", "شائع"), ("uncommon", "غير شائع"),
                                      ("rare", "نادر"), ("epic", "ملحمي"), ("legendary", "أسطوري"),
                                      ("mythical", "خرافي")]}
CATS = {
    "cars": {"ar": "سيارات فاخرة", "icon": "🏎️", "sprite": "sportscar"},
    "gold": {"ar": "ذهب ومجوهرات", "icon": "💍", "sprite": "crown"},
    "watches": {"ar": "ساعات فاخرة", "icon": "⌚", "sprite": "watch"},
    "realestate": {"ar": "عقارات افتراضية", "icon": "🏰", "sprite": "palace"},
    "antiques": {"ar": "تحف نادرة", "icon": "🏺", "sprite": "vase"},
    "art": {"ar": "فن ومقتنيات", "icon": "🖼️", "sprite": "painting"},
    "treasures": {"ar": "كنوز خاصة", "icon": "💎", "sprite": "chest"},
    "misc": {"ar": "أغراض متنوعة", "icon": "📦", "sprite": "toolbox"},
}
ITEMS = [
    (1, "سيارة رياضية الأسطورية", "sportscar", "legendary", "cars", 52000),
    (2, "خاتم ألماس الملكي", "diamondring", "epic", "gold", 18500),
    (3, "تاج مرصع الخرافي", "crown", "mythical", "gold", 125000),
    (4, "ساعة يد سويسرية الذهبية", "watch", "rare", "watches", 7200),
    (5, "مزهرية خزفية المميزة", "vase", "uncommon", "antiques", 2800),
    (6, "لوحة زيتية الكلاسيكية", "painting", "common", "art", 950),
    (7, "قصر الملكي", "palace", "epic", "realestate", 24000),
    (8, "آلة كاتبة", "typewriter", "junk", "misc", 250),
    (9, "صندوق كنز الأسطوري", "chest", "legendary", "treasures", 44000),
    (10, "سيف دمشقي النادر", "sword", "rare", "antiques", 9100),
    (11, "جيتار قديم", "guitar", "junk", "misc", 300),
    (12, "مصباح سحري الملكي", "magiclamp", "epic", "treasures", 21000),
]
VENUES = {
  "land":       {"ar": "أرض فضاء", "sprite": "villa", "cat": None, "cap": 4, "price": 6000, "mult": 1.05, "desc": "أرض مفتوحة تعرض فيها أي قطعة."},
  "jewelry":    {"ar": "متجر مجوهرات", "sprite": "diamondring", "cat": "gold", "cap": 6, "price": 26000, "mult": 1.35, "desc": "واجهة زجاجية تُبرز الذهب."},
  "showroom":   {"ar": "معرض سيارات", "sprite": "sportscar", "cat": "cars", "cap": 5, "price": 42000, "mult": 1.40, "desc": "صالة عرض بإضاءة."},
  "gallery":    {"ar": "صالة عرض فنية", "sprite": "painting", "cat": "art", "cap": 6, "price": 31000, "mult": 1.35, "desc": "جدران بيضاء وإضاءة موجّهة."},
  "museum":     {"ar": "متحف التحف", "sprite": "vase", "cat": "antiques", "cap": 6, "price": 29000, "mult": 1.35, "desc": "خزائن محكمة."},
  "watchvault": {"ar": "خزنة الساعات", "sprite": "watch", "cat": "watches", "cap": 7, "price": 33000, "mult": 1.38, "desc": "خزنة مناخية."},
  "treasury":   {"ar": "خزنة الكنوز", "sprite": "chest", "cat": "treasures", "cap": 5, "price": 62000, "mult": 1.50, "desc": "أعلى زيادة في القيمة."},
  "realty":     {"ar": "مكتب عقارات", "sprite": "palace", "cat": "realestate", "cap": 5, "price": 46000, "mult": 1.42, "desc": "يدير محفظة عقاراتك."},
  "fountain":   {"ar": "نافورة", "sprite": "lmk_fountain", "kind": "landmark", "cap": 0, "price": 18000, "mult": 1, "boost": 0.03, "worth": 9000, "desc": "نافورة تتوسّط ساحة المدينة."},
  "park":       {"ar": "حديقة", "sprite": "lmk_park", "kind": "landmark", "cap": 0, "price": 24000, "mult": 1, "boost": 0.04, "worth": 12000, "desc": "حديقة نخيل تجمّل الحي."},
  "market":     {"ar": "سوق شعبي", "sprite": "lmk_market", "kind": "landmark", "cap": 0, "price": 38000, "mult": 1, "boost": 0.06, "worth": 20000, "desc": "سوق يجذب الزوّار."},
  "monument":   {"ar": "نُصب تذكاري", "sprite": "lmk_monument", "kind": "landmark", "cap": 0, "price": 52000, "mult": 1, "boost": 0.07, "worth": 30000, "desc": "مسلّة تُعلن مكانة مدينتك."},
  "clocktower": {"ar": "برج الساعة", "sprite": "lmk_clocktower", "kind": "landmark", "cap": 0, "price": 74000, "mult": 1, "boost": 0.09, "worth": 44000, "desc": "برج ساعة يُرى من كل حي."},
  "mosque":     {"ar": "مسجد", "sprite": "lmk_mosque", "kind": "landmark", "cap": 0, "price": 96000, "mult": 1, "boost": 0.12, "worth": 60000, "desc": "أعلى زيادة في قيمة المدينة."},
}

BOTS = [("أبو فهد", "char_ghutra", 23), ("نورة", "char_hijab", 17),
        ("المحترف", "char_suit", 52), ("سعود", "char_cap", 9)]


def item(i):
    _id, name, sprite, rar, cat, val = i
    return {"id": _id, "item_id": _id, "name": name, "sprite": sprite, "icon": "🎁",
            "rarity": rar, "category": cat, "value": val, "description": name}


def auction(n, status="open"):
    lt = list(LOTS)[n % 5]
    city = CITIES[n % UNLOCKED]
    prev = [{"sprite": ITEMS[(n + k) % len(ITEMS)][2], "icon": "🎁",
             "rarity": ITEMS[(n + k) % len(ITEMS)][3]} if k % 3 else {"hidden": True}
            for k in range(5)]
    return {"id": "a%d" % n, "lot_type": lt, "location": city[0], "status": status,
            "starts_at": NOW() - 60000, "ends_at": NOW() + 180000 + n * 1000,
            "start_price": 4000, "current_bid": 14500 + n * 500, "increment": 500,
            "est_min": 9000, "est_max": 46000, "bidders": 4 + n, "featured": n == 0,
            "preview": prev, "winner_name": "أبو فهد" if status == "ended" else None,
            "total_value": 38000 if status == "ended" else None}


def stages():
    out = []
    for i, (k, ar, lon, lat, goal, sprite, c1, c2) in enumerate(CITIES):
        out.append({"key": k, "ar": ar, "icon": "🏙️", "sprite": sprite, "lon": lon, "lat": lat,
                    "goal": goal, "index": i + 1, "wins": goal if i < UNLOCKED - 1 else 1,
                    "unlocked": i < UNLOCKED, "stars": (i % 3) + 1 if i < UNLOCKED else 0,
                    "done": i < UNLOCKED - 1, "live": 2 if i < UNLOCKED else 0,
                    "lots": [list(LOTS)[i % 5], list(LOTS)[(i + 1) % 5]], "c1": c1, "c2": c2})
    return out


ME = {"id": "u1", "username": "سلطان", "email": "s@example.com", "avatar": "🧔🏻",
      "sprite": "char_player", "paddle": 207, "xp": 2400, "level": 12, "level_xp": 2000,
      "next_level_xp": 3000, "role": "admin", "balance": 48250, "reserved": 0,
      "available": 48250, "wins": 9, "joined": 23, "collection_value": 96000,
      "daily_available": False, "daily_streak": 3, "last_daily": None,
      "created_at": NOW() - 86400000 * 40}

ROUTES = {}


def route(p):
    def d(f):
        ROUTES[p] = f
        return f
    return d


route("/api/meta")(lambda q: {"lots": LOTS, "stages": stages(), "rarities": RARITIES,
                              "categories": CATS, "venues": VENUES,
                              "conditions": {"damaged": {"ar": "تالفة"}, "good": {"ar": "جيدة"},
                                             "mint": {"ar": "ممتازة"}}})
route("/api/me")(lambda q: ME)
route("/api/map")(lambda q: stages())
route("/api/auctions")(lambda q: {"now": NOW(), "live": [auction(i) for i in range(6)],
                                  "upcoming": [auction(9, "scheduled")],
                                  "ended": [auction(7, "ended")]})
route("/api/items")(lambda q: [item(i) for i in ITEMS])
def _inv():
    out = []
    for n, i in enumerate(ITEMS):
        d = dict(item(i), condition="good", price=1200, acquired_at=NOW(),
                 sold_at=None, auction_id="a1")
        d["base_value"] = d["value"]
        placed = n < 3
        d["plot_id"] = ("p%d" % n) if placed else None
        d["mult"] = 1.4 if placed else 1
        d["value"] = int(d["base_value"] * d["mult"])
        out.append(d)
    return out


route("/api/inventory")(lambda q: _inv())


def _city(q):
    inv = _inv()
    def entry(k, mult):
        return {"inv_id": inv[k]["id"], "name": inv[k]["name"], "sprite": inv[k]["sprite"],
                "icon": "🎁", "rarity": inv[k]["rarity"], "category": inv[k]["category"],
                "base_value": inv[k]["base_value"], "value": int(inv[k]["base_value"] * mult)}
    plots = [
        {"id": "p0", "venue": "showroom", "cap": 5, "mult": 1.40, "price": 42000,
         "bought_at": NOW(), "items": [entry(0, 1.40)]},
        {"id": "p1", "venue": "jewelry", "cap": 6, "mult": 1.35, "price": 26000,
         "bought_at": NOW(), "items": [entry(1, 1.35), entry(2, 1.35)]},
        {"id": "p2", "venue": "land", "cap": 4, "mult": 1.05, "price": 6000,
         "bought_at": NOW(), "items": []},
        {"id": "p3", "venue": "fountain", "cap": 0, "mult": 1, "boost": 0.03,
         "price": 18000, "bought_at": NOW(), "items": []},
        {"id": "p4", "venue": "mosque", "cap": 0, "mult": 1, "boost": 0.12,
         "price": 96000, "bought_at": NOW(), "items": []},
    ]
    owned = {}
    for pl in plots:
        owned[pl["venue"]] = owned.get(pl["venue"], 0) + 1
    shop = [dict(v, key=k, owned=owned.get(k, 0),
                 next_price=int(v["price"] * (1.7 ** owned.get(k, 0))))
            for k, v in VENUES.items()]
    cap = sum(pl["cap"] for pl in plots)
    used = sum(len(pl["items"]) for pl in plots)
    cv = sum(i["value"] for pl in plots for i in pl["items"])
    bv = sum(i["base_value"] for pl in plots for i in pl["items"])
    lmv = sum(VENUES[pl["venue"]].get("worth", 0) for pl in plots)
    boost = sum(pl.get("boost", 0) for pl in plots)
    return {"plots": plots, "shop": shop, "capacity": cap, "used": used,
            "cityValue": cv + lmv, "baseValue": bv, "landmarkValue": lmv,
            "boost": boost, "bonus": cv - bv}


route("/api/city")(_city)
route("/api/history")(lambda q: [{"id": "a1", "lot_type": "container", "location": "dubai",
                                  "item_name": None, "icon": None, "sprite": None,
                                  "status": "ended", "my_bid": 14000, "my_bids": 4,
                                  "won": True, "final_price": 14500, "total_value": 38000}])
route("/api/wallet/transactions")(lambda q: [{"type": "auction_win", "amount": -14500,
                                              "new_balance": 48250, "created_at": NOW()}])
route("/api/friends")(lambda q: [{"username": "نورة", "sprite": "char_hijab", "avatar": "🧕",
                                  "level": 9}])
route("/api/leaderboard")(lambda q: [{"username": n, "sprite": s, "avatar": "🧔", "level": 20 - i,
                                      "score": 50 - i * 7} for i, (n, s, _) in enumerate(BOTS)])
route("/api/shop/packages")(lambda q: [{"name": "كيس عملات", "coins": 5000},
                                       {"name": "صندوق عملات", "coins": 25000},
                                       {"name": "كنز", "coins": 120000}])


class H(SimpleHTTPRequestHandler):
    def __init__(self, *a, **k):
        super().__init__(*a, directory=PUBLIC, **k)

    def log_message(self, *a):
        pass

    def _send(self, obj, code=200):
        b = json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("content-type", "application/json; charset=utf-8")
        self.send_header("access-control-allow-origin", "*")
        self.send_header("content-length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        path = self.path.split("?")[0]
        if path.startswith("/api/"):
            fn = ROUTES.get(path)
            return self._send(fn(self.path) if fn else {"error": "not found"}, 200 if fn else 404)
        return super().do_GET()

    def do_POST(self):
        return self._send({"ok": True, "user": ME})

    do_PATCH = do_POST
    do_DELETE = do_POST


if __name__ == "__main__":
    print("mock api + client on http://localhost:%d" % PORT)
    ThreadingHTTPServer(("127.0.0.1", PORT), H).serve_forever()
