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
                              "categories": CATS,
                              "conditions": {"damaged": {"ar": "تالفة"}, "good": {"ar": "جيدة"},
                                             "mint": {"ar": "ممتازة"}}})
route("/api/me")(lambda q: ME)
route("/api/map")(lambda q: stages())
route("/api/auctions")(lambda q: {"now": NOW(), "live": [auction(i) for i in range(6)],
                                  "upcoming": [auction(9, "scheduled")],
                                  "ended": [auction(7, "ended")]})
route("/api/items")(lambda q: [item(i) for i in ITEMS])
route("/api/inventory")(lambda q: [dict(item(i), condition="good", price=1200,
                                        acquired_at=NOW(), sold_at=None, auction_id="a1")
                                   for i in ITEMS[:8]])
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
