#!/usr/bin/env python3
"""DotaGuide: собирает данные для сайта.

static  — герои, способности (русский текст из файлов игры), предметы.
          Источники: odota/dotaconstants и локализация игры (dotabuff/d2vpkr).
stats   — винрейты по рангам, контрпики и популярные предметы с OpenDota.

Запуск: python update.py [static|stats|all]   (по умолчанию all)
"""
import calendar, json, os, re, sys, time, html, urllib.request, urllib.error

ROOT = os.path.dirname(os.path.abspath(__file__))
DOCS = os.path.join(ROOT, "docs", "data")
STATE = os.path.join(ROOT, "state")
CONST = "https://raw.githubusercontent.com/odota/dotaconstants/master/build/"
LOC = "https://raw.githubusercontent.com/dotabuff/d2vpkr/master/dota/resource/localization/"
OD = "https://api.opendota.com/api/"
UA = {"User-Agent": "dotaguide (github.com/cola129/dota2guide)"}

# Основные позиции героев (1 — керри, 2 — мид, 3 — оффлейн, 4 — полусаппорт, 5 — саппорт).
POS = {
 "antimage":[1],"axe":[3],"bane":[5,4],"bloodseeker":[1,3],"crystal_maiden":[5,4],"drow_ranger":[1],
 "earthshaker":[2,4,3],"juggernaut":[1],"mirana":[4,5],"morphling":[1,2],"nevermore":[2,1],"phantom_lancer":[1],
 "puck":[2],"pudge":[4,3,2],"razor":[3,1,2],"sand_king":[3,2],"storm_spirit":[2],"sven":[1],"tiny":[4,2,1],
 "vengefulspirit":[5,4,1],"windrunner":[2,4,3],"zuus":[2,4],"kunkka":[2,3],"lina":[2,1,4],"lion":[5,4],
 "shadow_shaman":[5,4],"slardar":[3,1],"tidehunter":[3],"witch_doctor":[5,4],"lich":[5,4],"riki":[1,2],"enigma":[3,4],
 "tinker":[2,4],"sniper":[2,1],"necrolyte":[3,2],"warlock":[5],"beastmaster":[3,2],"queenofpain":[2],
 "venomancer":[4,5,3],"faceless_void":[1],"skeleton_king":[1,3],"death_prophet":[2,3],"phantom_assassin":[1],
 "pugna":[2,4],"templar_assassin":[2,1],"viper":[2,3],"luna":[1],"dragon_knight":[2,3,1],"dazzle":[5,4],
 "rattletrap":[4,5],"leshrac":[2,3],"furion":[4,1,3],"life_stealer":[1],"dark_seer":[3],"clinkz":[4,1,2],
 "omniknight":[5,3,4],"enchantress":[4,5],"huskar":[2,1],"night_stalker":[3],"broodmother":[3,2],"bounty_hunter":[4],
 "weaver":[4,1],"jakiro":[5,4],"batrider":[3,4,2],"chen":[5],"spectre":[1],"ancient_apparition":[5,4],
 "doom_bringer":[3],"ursa":[1],"spirit_breaker":[4,3],"gyrocopter":[1,4],"alchemist":[1],"invoker":[2],
 "silencer":[5,4],"obsidian_destroyer":[2,1],"lycan":[1,3],"brewmaster":[3],"shadow_demon":[5,4],"lone_druid":[1],
 "chaos_knight":[1,3],"meepo":[2,1],"treant":[5,4],"ogre_magi":[5,4],"undying":[5,4],"rubick":[4,5],
 "disruptor":[5,4],"nyx_assassin":[4],"naga_siren":[1,5],"keeper_of_the_light":[5,4],"wisp":[5],"visage":[2,3],
 "slark":[1],"medusa":[1,2],"troll_warlord":[1],"centaur":[3],"magnataur":[3,2,4],"shredder":[3,2],
 "bristleback":[3,1],"tusk":[4,5],"skywrath_mage":[4,5],"abaddon":[3,5,4],"elder_titan":[5,4],"legion_commander":[3],
 "techies":[4,5],"ember_spirit":[2],"earth_spirit":[4,2],"abyssal_underlord":[3],"terrorblade":[1],"phoenix":[4,5],
 "oracle":[5],"winter_wyvern":[5,4],"arc_warden":[2,1],"monkey_king":[1,2,4],"dark_willow":[4,5],
 "pangolier":[2,3,4],"grimstroke":[5,4],"hoodwink":[4,5],"void_spirit":[2,1],"snapfire":[4,5],"mars":[3],
 "ringmaster":[5,4],"dawnbreaker":[3,5],"marci":[4,1],"primal_beast":[3,2],"muerta":[1,2],"kez":[1,2],
 "bex":[4,5],"largo":[3,5,4],
}
ROLE_RU = {"Carry":"Керри","Support":"Поддержка","Nuker":"Урон","Disabler":"Контроль","Jungler":"Лесник",
 "Durable":"Живучий","Escape":"Побег","Pusher":"Пуш","Initiator":"Инициатор"}
ATTR = {"str":"str","agi":"agi","int":"int","all":"all"}
# Предметы, которые не показываем в сборках середины и конца игры
SKIP_LATE = {"tpscroll","ward_observer","ward_sentry","ward_dispenser","smoke_of_deceit","dust","tango","flask",
 "clarity","enchanted_mango","faerie_fire","blood_grenade","famango","great_famango","greater_famango","cheese",
 "aegis","refresher_shard","bottle"}


# Детали, которые нормально покупать и сами по себе (остальные детали в сборках не показываем)
KEEP_PARTS = {"blink","boots","ghost","magic_stick","quelling_blade","infused_raindrop","gem","aghanims_shard"}


def part_keys(items):
    """Чистые детали: сами ни из чего не собираются, но входят в другой предмет (Ogre Axe, Staff of Wizardry…)."""
    used = {c for it in items.values() for c in it.get("p") or []}
    return {it["k"] for it in items.values() if it["k"] in used and not it.get("p")} - KEEP_PARTS


def get(url, tries=4, binary=False):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=60) as r:
                b = r.read()
                return b if binary else b.decode("utf-8-sig")
        except urllib.error.HTTPError as e:
            if e.code == 429:
                time.sleep(15 * (i + 1)); continue
            if e.code >= 500 and i < tries - 1:
                time.sleep(5 * (i + 1)); continue
            raise
        except Exception:
            if i == tries - 1: raise
            time.sleep(5 * (i + 1))


def get_json(url, **kw):
    return json.loads(get(url, **kw))


def parse_kv(text):
    out = {}
    for m in re.finditer(r'"([^"\n]+)"[ \t]+"((?:[^"\\\n]|\\.)*)"', text):
        out[m.group(1).lower()] = m.group(2).replace('\\"', '"').replace("\\n", "\n")
    return out


def clean(s):
    s = re.sub(r"<br\s*/?>", "\n", s, flags=re.I)
    s = re.sub(r"<h1>(.*?)</h1>", r"\1. ", s, flags=re.I)
    s = re.sub(r"<[^>]+>", "", s)
    s = html.unescape(s)
    return re.sub(r"[ \t]+", " ", s).strip()


def fmt_val(v):
    if isinstance(v, list):
        vals = [str(x) for x in v]
        return vals[0] if len(set(vals)) == 1 else " / ".join(vals)
    return str(v)


def subst(text, attrs, zero_unknown=False):
    """Подставляет числа вида %damage% из данных способности. Неизвестные помечает «?»."""
    def rep(m):
        k = m.group(1).lower()
        if k == "":
            return "%"
        v = attrs.get(k)
        if v is None or (zero_unknown and not re.search(r"[1-9]", fmt_val(v))):
            return "?"
        return fmt_val(v).replace("%", "")
    s = re.sub(r"%([a-zA-Z0-9_]*)%", rep, text)
    s = re.sub(r"\{s:[^}]+\}", "?", s)
    s = re.sub(r"\s*\?\s*(сек\.|ед\.)?", lambda m: " ?" + (" " + m.group(1) if m.group(1) else ""), s)
    s = s.replace("? ?", "?")
    if "?" in s:   # убираем предложения с неизвестными числами
        parts = re.split(r"(?<=[.!])\s+", s)
        keep = [x for x in parts if "?" not in x]
        s = " ".join(keep) if keep else s
    return s


def letter_patch(base):
    """dotaconstants знает только большие патчи (7.42); буквенный (7.42a) берём у Valve."""
    try:
        lst = get_json("https://www.dota2.com/datafeed/patchnoteslist?language=english")
        names = [p.get("patch_name") or p.get("patch_number") or "" for p in lst.get("patches", [])]
        names = [n for n in names if re.fullmatch(r"\d+\.\d+[a-z]?", n) and n.rstrip("abcdefghijklmnopqrstuvwxyz") == base]
        if names:
            return max(names, key=lambda n: (len(n), n))
    except Exception as e:
        print("  буквенный патч не узнал:", e)
    old = load(os.path.join(DOCS, "static.json"), {}).get("patch") or ""
    return old if old.rstrip("abcdefghijklmnopqrstuvwxyz") == base else base


def build_static():
    heroes = get_json(CONST + "heroes.json")
    hab = get_json(CONST + "hero_abilities.json")
    abil = get_json(CONST + "abilities.json")
    items = get_json(CONST + "items.json")
    patch = get_json(CONST + "patch.json")[-1]["name"]
    patch = letter_patch(patch)
    loc_ab = parse_kv(get(LOC + "abilities_russian.txt"))
    loc_d = parse_kv(get(LOC + "dota_russian.txt"))
    aghs = {a["hero_name"]: a for a in get_json(CONST + "aghs_desc.json")}

    out_h = []
    for h in heroes.values():
        npc = h["name"]; short = npc.replace("npc_dota_hero_", "")
        abilities = []
        for ab in hab.get(npc, {}).get("abilities", []):
            a = abil.get(ab)
            if not a or not a.get("dname") or "hidden" in ab or "empty" in ab or ab == "generic_hidden":
                continue
            beh = a.get("behavior") or []
            if (beh == "Hidden" or (isinstance(beh, list) and "Hidden" in beh)) and not a.get("is_innate"):
                continue
            key = "dota_tooltip_ability_" + ab
            desc = loc_ab.get(key + "_description")
            if not desc:
                continue
            attrs = {x["key"].lower(): x["value"] for x in a.get("attrib", []) if "key" in x}
            rows = []
            for x in a.get("attrib", []):
                if x.get("generated") and x["key"] not in ("abilitycastrange",):
                    continue
                hdr = loc_ab.get(key + "_" + x["key"].lower()) or x.get("header") or ""
                hdr = re.sub(r"^[%+$\-\s]+", "", clean(hdr)).rstrip(":")
                val = fmt_val(x["value"])
                if not hdr or not re.search(r"[1-9]", val):
                    continue
                if x["key"] == "abilitycastrange":
                    hdr = "Дальность"
                rows.append([hdr[:1].upper() + hdr[1:].lower(), val])
            d_ru = clean(subst(desc, attrs))
            if "?" in d_ru: d_ru = re.sub(r"\s*\?\s*", " ", d_ru)
            item = {
                "k": ab, "n": a["dname"], "d": d_ru, "r": rows[:7],
                "cd": fmt_val(a["cd"]) if a.get("cd") else "", "mc": fmt_val(a["mc"]) if a.get("mc") else "",
                "dt": {"Magical": "Магический", "Physical": "Физический", "Pure": "Чистый"}.get(fmt_val(a.get("dmg_type") or "").split(" / ")[0], ""),
                "bkb": {"Yes": "да", "No": "нет"}.get(fmt_val(a.get("bkbpierce") or "").split(" / ")[0], ""),
            }
            if a.get("is_innate"): item["inn"] = 1
            if isinstance(beh, str) and beh == "Passive" or (isinstance(beh, list) and "Passive" in beh): item["pas"] = 1
            ag = aghs.get(npc, {})
            for lk, ik, en_name, en_desc in (("_scepter_description", "sc", "scepter_skill_name", "scepter_desc"),
                                              ("_shard_description", "sh", "shard_skill_name", "shard_desc")):
                txt = loc_ab.get(key + lk)
                if not txt: continue
                ru = clean(subst(txt, attrs, zero_unknown=True))
                full = clean(re.sub(r"%[a-zA-Z0-9_]*%|\{s:[^}]+\}", "?", txt))
                if "?" in ru or ru.count(".") < full.count(".") and "?" in clean(subst(txt, attrs, True).replace("?", "?")):
                    pass
                missing = "?" in ru or len(ru) < len(full) * 0.6
                if missing and ag.get(en_name) == a["dname"] and ag.get(en_desc):
                    ru = ag[en_desc].strip()
                elif "?" in ru:
                    ru = re.sub(r"\s*\?\s*%?", " ", ru).strip()
                item[ik] = ru[:1].upper() + ru[1:]
            abilities.append(item)
        # таланты: уровень 1–4 в dotaconstants = 10/15/20/25 уровень героя
        tal = []
        for t in hab.get(npc, {}).get("talents", []):
            en = (abil.get(t["name"]) or {}).get("dname") or ""
            ru = clean(loc_ab.get("dota_tooltip_ability_" + t["name"], ""))
            ph = re.findall(r"\{s:[^}]+\}", ru)
            nums = re.findall(r"\d+(?:\.\d+)?", en)
            if ph and len(ph) == 1 and len(nums) == 1:
                ru = ru.replace(ph[0], nums[0])
            elif ph or not ru:
                ru = en
            if ru:
                tal.append([10 + 5 * (int(t["level"]) - 1), t["name"], ru])
        hype = clean(loc_d.get(npc + "_hype", ""))
        out_h.append({
            "id": h["id"], "k": short, "n": h["localized_name"], "a": ATTR.get(h["primary_attr"], "all"),
            "atk": "Ближний бой" if h["attack_type"] == "Melee" else "Дальний бой",
            "roles": [ROLE_RU.get(r, r) for r in h["roles"]],
            "pos": POS.get(short) or ([1] if "Carry" in h["roles"] else [5, 4] if "Support" in h["roles"] else [3]),
            "hype": hype, "al": h.get("aliases") or [],
            "st": [h["base_str"], h["str_gain"], h["base_agi"], h["agi_gain"], h["base_int"], h["int_gain"]],
            "ms": h["move_speed"], "ar": round(h["base_armor"], 1), "rng": h["attack_range"],
            "hp": h["base_health"], "ab": abilities, "tal": tal,
        })
    out_h.sort(key=lambda x: x["n"])

    out_i = {}
    for k, it in items.items():
        if not it.get("id") or k.startswith("recipe_"):
            continue
        out_i[str(it["id"])] = {"k": k, "n": it.get("dname") or k, "c": it.get("cost") or 0}
        parts = [c for c in it.get("components") or [] if c]
        if parts: out_i[str(it["id"])]["p"] = parts
    data = {"patch": patch, "heroes": out_h, "items": out_i}
    os.makedirs(DOCS, exist_ok=True)
    with open(os.path.join(DOCS, "static.json"), "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
    print(f"static: {len(out_h)} героев, {sum(len(h['ab']) for h in out_h)} способностей, патч {patch}")
    return data


# ---------- статистика ----------
DECAY = 0.96          # каждый запуск старые матчи весят чуть меньше (полураспад ≈ 4 дня при 4 запусках в день)
PAGES = int(os.environ.get("PAGES", "180"))      # страниц по 100 публичных матчей за запуск
ITEM_HEROES = int(os.environ.get("ITEM_HEROES", "32"))


def load(path, default):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default


def team(v):
    if isinstance(v, list):
        return [int(x) for x in v]
    if isinstance(v, str) and v:
        return [int(x) for x in v.split(",") if x.strip()]
    return []


TITAN_CHECK = int(os.environ.get("TITAN_CHECK", "30"))     # сколько игроков проверить на ранг за запуск
TITAN_PLAYERS = int(os.environ.get("TITAN_PLAYERS", "50")) # у скольких Титанов взять матчи за запуск


def collect_titan(st):
    """Винрейты героев на Титане по рейтинговым матчам игроков с рангом Титан (rank_tier 80).
    Каждый матч игрока даёт одного героя; дубли отсекаются по последнему match_id игрока."""
    t = st.setdefault("titan", {"h": {}, "pl": {}, "cand": [], "cand_at": 0, "cur": 0, "ccur": 0})
    calls = 0
    now = int(time.time())
    for k in t["h"]:
        t["h"][k] = [round(x * DECAY, 2) for x in t["h"][k]]

    # кандидаты — раз в сутки: про-игроки, которые играли последние 3 дня
    if now - t.get("cand_at", 0) > 86400 or not t["cand"]:
        pros = get_json(OD + "proPlayers"); calls += 1
        cand = []
        for p in pros:
            lm = p.get("last_match_time") or ""
            try:
                ts = calendar.timegm(time.strptime(lm[:19], "%Y-%m-%dT%H:%M:%S"))
            except Exception:
                continue
            if now - ts < 3 * 86400 and p.get("account_id"):
                cand.append(int(p["account_id"]))
        t["cand"] = sorted(set(cand)); t["cand_at"] = now
        print(f"titan: кандидатов {len(t['cand'])}")

    # проверка ранга: кого не проверяли неделю
    pl = t["pl"]
    todo = [a for a in t["cand"] if now - pl.get(str(a), {}).get("chk", 0) > 7 * 86400][:TITAN_CHECK]
    for a in todo:
        try:
            pr = get_json(OD + f"players/{a}"); calls += 1
        except Exception as e:
            print("titan player", a, e); continue
        rec = pl.setdefault(str(a), {"last": 0})
        rec["rt"] = pr.get("rank_tier") or 0; rec["chk"] = now
        time.sleep(1.1)

    titans = sorted(int(a) for a, r in pl.items() if (r.get("rt") or 0) >= 80 and int(a) in set(t["cand"]))
    got = 0
    if titans:
        cur = t.get("cur", 0) % len(titans)
        for i in range(min(TITAN_PLAYERS, len(titans))):
            a = titans[(cur + i) % len(titans)]
            rec = pl[str(a)]
            try:
                ms = get_json(OD + f"players/{a}/matches?lobby_type=7&date=14"); calls += 1
            except Exception as e:
                print("titan matches", a, e); continue
            last = rec.get("last", 0); newest = last
            for m in ms:
                mid = m.get("match_id") or 0
                newest = max(newest, mid)
                if mid <= last or not m.get("hero_id") or m.get("radiant_win") is None: continue
                if (m.get("duration") or 0) < 900 or (m.get("leaver_status") or 0) != 0: continue
                ar = m.get("average_rank")
                if ar is not None and ar < 70: continue          # явно не титановская игра (смурф/пати с низкими)
                win = (m["player_slot"] < 128) == bool(m["radiant_win"])
                v = t["h"].setdefault(str(m["hero_id"]), [0, 0]); v[0] += 1; v[1] += 1 if win else 0
                got += 1
                t.setdefault("mids", []).append(mid)
            rec["last"] = newest
            time.sleep(1.1)
        t["cur"] = (cur + TITAN_PLAYERS) % len(titans)
    t["mids"] = sorted(set(t.get("mids", [])))[-400:]
    print(f"titan: игроков-Титанов {len(titans)}, новых игр {got}, всего (с затуханием) {round(sum(v[0] for v in t['h'].values()))}")
    return calls


PRO_MATCHES = int(os.environ.get("PRO_MATCHES", "60"))   # про-матчей текущего патча с драфтом за запуск
PRO_TIERS = {"premium", "professional"}                    # какие лиги собираем (premium = Tier 1)
# Tier 1 по названию турнира: метки уровня у OpenDota ненадёжны (DreamLeague S30 там «professional»).
T1_RE = re.compile(r"^\s*(dreamleague season|blast slam|esl one|pgl wallachia|the international|riyadh masters|"
                   r"esports world cup|pari universe|fissure (universe|playground)|betboom dacha|clavision)", re.I)
T1_EXCL = re.compile(r"division 2|qualifier|closed|open quali|академ|academy", re.I)


def is_t1(name, tier=""):
    return bool(name and T1_RE.search(name) and not T1_EXCL.search(name)) or tier == "premium"


T1_KEEP = 8                                                # сколько прошедших Tier 1 турниров хранить для выбора на сайте


def team_positions(players, radiant):
    """Позиция 1–5 каждого героя команды: ядра — 3 игрока с наибольшим GPM (линия решает 1/2/3),
    саппорты — 2 с наименьшим (с керри на линии — 5, на оффлейне — 4)."""
    ps = [p for p in players if (p.get("player_slot", 0) < 128) == radiant and p.get("hero_id")]
    if len(ps) != 5: return {}
    ps.sort(key=lambda p: -(p.get("gold_per_min") or 0))
    cores, sups = ps[:3], ps[3:]
    out = {}
    free = [1, 2, 3]
    for p in cores:
        lr = p.get("lane_role")
        if lr in (1, 2, 3) and lr in free:
            out[p["hero_id"]] = lr; free.remove(lr)
    for p in cores:
        if p["hero_id"] not in out: out[p["hero_id"]] = free.pop(0)
    lr = [p.get("lane_role") for p in sups]
    if lr[0] == 1 and lr[1] != 1 or lr[1] == 3 and lr[0] != 3:
        out[sups[0]["hero_id"]], out[sups[1]["hero_id"]] = 5, 4
    else:                                  # по умолчанию: у кого больше золота — 4-я
        out[sups[0]["hero_id"]], out[sups[1]["hero_id"]] = 4, 5
    return out


ITEM_BACKFILL = int(os.environ.get("ITEM_BACKFILL", "90"))  # всего про-матчей за запуск с учётом добора сборок по старым
PRO_DAYS = 45                                              # окно: последние Tier 1 турниры (как «last 30 days» у d2pt)


def add_skill_build(sk, m, ids, allowed):
    """Добавить порядок прокачки всех игроков матча. Возвращает число сборок."""
    got = 0
    for p in m.get("players") or []:
        arr = p.get("ability_upgrades_arr") or []
        hid = p.get("hero_id")
        if not arr or hid not in allowed or (p.get("leaver_status") or 0) != 0:
            continue
        ups = [(i + 1, ids.get(int(aid))) for i, aid in enumerate(arr[:25])]
        ups = [(l, n) for l, n in ups if n in allowed[hid]]
        if len(ups) < 6:
            continue
        hd = sk["h"].setdefault(str(hid), {"n": 0, "lv": {}})
        hd["n"] += 1; got += 1
        for l, name in ups:
            lv = hd["lv"].setdefault(str(l), {})
            lv[name] = lv.get(name, 0) + 1
    return got


def add_final_items(sk, m, items, parts):
    """Что лежит в инвентаре в конце игры — отдельно у коров («c») и саппортов («s»)."""
    pls = m.get("players") or []
    pos = {**team_positions(pls, True), **team_positions(pls, False)}
    for p in pls:
        hid = p.get("hero_id")
        if hid not in pos or (p.get("leaver_status") or 0) != 0: continue
        have = set()
        for i in range(6):
            it = items.get(str(p.get(f"item_{i}") or 0))
            if it and it["k"] not in SKIP_LATE and it["k"] not in parts and it["c"] >= 500: have.add(it["k"])
        if p.get("aghanims_scepter"): have.add("ultimate_scepter")
        if p.get("aghanims_shard"): have.add("aghanims_shard")
        if not have: continue
        d = sk.setdefault("it", {}).setdefault(f"{hid}:{'c' if pos[hid] <= 3 else 's'}", {"n": 0, "i": {}})
        d["n"] += 1
        for k in have: d["i"][k] = d["i"].get(k, 0) + 1


def ability_maps(static):
    ids = {}
    for k, v in get_json(CONST + "ability_ids.json").items():   # бывают ключи вида "3060,1617"
        for x in str(k).split(","):
            if x.strip().isdigit(): ids[int(x)] = v
    allowed = {h["id"]: {a["k"] for a in h["ab"] if not a.get("inn")} | {t[1] for t in h.get("tal", [])}
               for h in static["heroes"]}
    return ids, allowed


def collect_pro(st, static, maps):
    """Про-матчи за последние PRO_DAYS дней (Tier 1 = premium и проф. лиги отдельно): пики, баны, победы.
    Без затухания — окно скользит, старые матчи выпадают."""
    now = int(time.time())
    start = now - PRO_DAYS * 86400
    pr = st.get("pro")
    if not pr or pr.get("ver") != 2:
        pr = st["pro"] = {"ver": 2, "list": {}, "m": {}, "back": 0, "done_back": False, "tiers": {}, "tiers_at": 0}
    # окно сдвинулось — выкидываем старое; Tier 1 турниры храним (последние T1_KEEP), чтобы их можно было выбрать
    def meta(d, v):
        return (v[0], v[1], v[2]) if d == "list" else (v[2], v[3], v[4])
    last = {}
    for d in ("list", "m"):
        for v in pr[d].values():
            nm, tr, ts = meta(d, v)
            if is_t1(nm, tr): last[nm] = max(last.get(nm, 0), ts or 0)
    keep_t1 = set(sorted(last, key=lambda n: -last[n])[:T1_KEEP])
    for d in ("list", "m"):
        for k in list(pr[d]):
            nm, tr, ts = meta(d, pr[d][k])
            if (ts or 0) < start and not (is_t1(nm, tr) and nm in keep_t1):
                del pr[d][k]
    calls = 0
    if now - pr.get("tiers_at", 0) > 86400 or not pr["tiers"]:
        try:
            lg = get_json(OD + "leagues"); calls += 1
            pr["tiers"] = {str(l["leagueid"]): l.get("tier") or "" for l in lg if l.get("leagueid")}
            pr["tiers_at"] = now
        except Exception as e:
            print("leagues:", e)
    tiers = pr["tiers"]

    def take_rows(rows):
        for r in rows:
            mid = r.get("match_id"); 
            if not mid or (r.get("start_time") or 0) < start: continue
            if (r.get("duration") or 0) < 900: continue
            tier = tiers.get(str(r.get("leagueid"))) or ""
            if tiers and tier not in PRO_TIERS: continue
            pr["list"].setdefault(str(mid), [r.get("league_name") or "", tier, r.get("start_time") or 0])

    # свежие матчи (первая страница) + листание в прошлое до начала патча
    try:
        take_rows(get_json(OD + "proMatches")); calls += 1
    except Exception as e:
        print("proMatches:", e)
    pages = 0
    while not pr["done_back"] and pages < 15:
        url = OD + "proMatches" + (f"?less_than_match_id={pr['back']}" if pr["back"] else "")
        try:
            rows = get_json(url); calls += 1; pages += 1
        except Exception as e:
            print("proMatches back:", e); break
        if not rows: pr["done_back"] = True; break
        take_rows(rows)
        pr["back"] = min(r["match_id"] for r in rows)
        if min((r.get("start_time") or 0) for r in rows) < start: pr["done_back"] = True
        time.sleep(1.1)

    ids, allowed = maps
    sk = st.setdefault("sk", {"seen": [], "q": [], "h": {}})
    seen = set(sk["seen"])
    # сначала Tier 1, внутри — свежие
    need = [m for m in pr["list"] if m not in pr["m"] or (pr["m"][m][0] and len(pr["m"][m]) < 6)]
    todo = sorted((int(m) for m in need),
                  key=lambda m: (not is_t1(*pr["list"][str(m)][:2]), -m))[:PRO_MATCHES]
    builds = 0
    for mid in todo:
        try:
            m = get_json(OD + f"matches/{mid}"); calls += 1
        except Exception as e:
            print("pro match", mid, e); time.sleep(1.1); continue
        pb = m.get("picks_bans") or []
        rw = m.get("radiant_win")
        if rw is None:
            lg = pr["list"].get(str(mid)) or ["", "", 0]
            pr["m"][str(mid)] = [None, None, lg[0], lg[1], lg[2]]; time.sleep(1.1); continue
        picks, bans = [], []
        if pb:
            for x in pb:
                if x.get("is_pick"): picks.append([x["hero_id"], 1 if (x.get("team") == 0) == bool(rw) else 0])
                else: bans.append(x["hero_id"])
        else:
            for p in m.get("players") or []:
                picks.append([p["hero_id"], 1 if (p["player_slot"] < 128) == bool(rw) else 0])
        lg = pr["list"].get(str(mid)) or ["", "", 0]
        pls = m.get("players") or []
        pos = {**team_positions(pls, True), **team_positions(pls, False)}
        pr["m"][str(mid)] = [picks, bans, lg[0], lg[1], lg[2], {str(k): v for k, v in pos.items()}]
        if mid not in seen:
            builds += add_skill_build(sk, m, ids, allowed); seen.add(mid)
            add_final_items(sk, m, static["items"], part_keys(static["items"])); sk.setdefault("itm", []).append(mid)
        time.sleep(1.1)
    # готовые сборки появились позже драфтов — добираем их по уже сохранённым матчам, свежие Tier 1 первыми
    done = set(sk.setdefault("itm", [])); parts = part_keys(static["items"])
    back = sorted((int(k) for k, v in pr["m"].items() if v and v[0] and int(k) not in done),
                  key=lambda k: (not is_t1(*pr["m"][str(k)][2:4]), -k))
    todo_b = back[:max(0, ITEM_BACKFILL - len(todo))]
    for mid in todo_b:
        try:
            m = get_json(OD + f"matches/{mid}"); calls += 1
        except Exception as e:
            print("item backfill", mid, e); time.sleep(1.1); continue
        add_final_items(sk, m, static["items"], parts); sk["itm"].append(mid)
        time.sleep(1.1)
    sk["itm"] = [k for k in sk["itm"] if str(k) in pr["m"]]
    print(f"сборки: добрано {len(todo_b)} матчей, осталось {len(back) - len(todo_b)}")
    sk["seen"] = sorted(seen)[-3000:]
    ok = sum(1 for v in pr["m"].values() if v and v[0])
    t1 = sum(1 for v in pr["m"].values() if v and v[0] and is_t1(v[2], v[3]))
    print(f"pro: за {PRO_DAYS} дн. матчей в списке {len(pr['list'])}, с драфтом {ok} (Tier 1: {t1}), новых {len(todo)}, "
          f"прошлое дочитано: {pr['done_back']}, сборок {builds}")
    return calls


def pro_out(st, t1=False, league=None, since=None):
    """n матчей, {hero: [пики, победы, баны, [пики по позициям 1–5], [победы по позициям]]}, турниры {название: матчей}.
    t1 — только Tier 1; league — один турнир; since — не раньше этого времени."""
    pr = st.get("pro") or {}
    hs, lgs = {}, {}
    n = 0
    for v in (pr.get("m") or {}).values():
        if not v or not v[0]: continue
        if t1 and not is_t1(v[2], v[3]): continue
        if league is not None and v[2] != league: continue
        if since and (v[4] or 0) < since: continue
        n += 1
        lgs[v[2]] = lgs.get(v[2], 0) + 1
        picks, bans = v[0], v[1]
        pos = v[5] if len(v) > 5 else {}
        for hid, win in picks:
            h = hs.setdefault(str(hid), [0, 0, 0, [0] * 5, [0] * 5]); h[0] += 1; h[1] += win
            ps = pos.get(str(hid))
            if ps: h[3][ps - 1] += 1; h[4][ps - 1] += win
        for hid in bans:
            h = hs.setdefault(str(hid), [0, 0, 0, [0] * 5, [0] * 5]); h[2] += 1
    return n, hs, lgs


def pro_tours(st):
    """Список Tier 1 турниров (новые первыми) с данными по героям — для выбора на сайте."""
    pr = st.get("pro") or {}
    span = {}
    for v in (pr.get("m") or {}).values():
        if not v or not v[0] or not is_t1(v[2], v[3]): continue
        a, b = span.get(v[2], (v[4], v[4]))
        span[v[2]] = (min(a, v[4]), max(b, v[4]))
    out = []
    for nm in sorted(span, key=lambda n: -span[n][1]):
        n, hs, _ = pro_out(st, league=nm)
        out.append({"name": nm.strip(), "n": n, "from": span[nm][0], "to": span[nm][1], "h": hs})
    return out


SKILL_MATCHES = int(os.environ.get("SKILL_MATCHES", "20"))  # про- и титановских матчей с прокачкой за запуск
SKILL_RARE = int(os.environ.get("SKILL_RARE", "45"))        # + матчей с героями, у которых мало сборок
SKILL_TARGET = 25                                           # сколько сборок героя считаем достаточным


def collect_skills(st, static, pub_cand=(), maps=None):
    """Порядок прокачки и таланты: из про-матчей и матчей Титанов (в каждом — 10 героев).
    ability_upgrades_arr есть в /matches даже у неразобранных матчей."""
    sk = st.setdefault("sk", {"seen": [], "q": [], "h": {}})
    calls = 0
    for hd in sk["h"].values():
        hd["n"] = round(hd["n"] * DECAY, 2)
        for lv in hd["lv"].values():
            for k in list(lv):
                lv[k] = round(lv[k] * DECAY, 2)
                if lv[k] < 0.05: del lv[k]
    for d in sk.get("it", {}).values():
        d["n"] = round(d["n"] * DECAY, 2)
        d["i"] = {k: round(v * DECAY, 2) for k, v in d["i"].items() if v * DECAY >= 0.05}
    parts = part_keys(static["items"])
    ids, allowed = maps
    seen = set(sk["seen"])
    pro = []        # про-матчи теперь обрабатывает collect_pro
    tit = list(reversed(st.get("titan", {}).get("mids", [])))
    q = [m for m in sk["q"] + pro + tit if m not in seen]
    q = list(dict.fromkeys(q))
    # поровну про и титанов, свежие первыми
    pro_q = [m for m in q if m in set(pro) or m in set(sk["q"])]
    tit_q = [m for m in q if m not in set(pro_q)]
    take = []
    while len(take) < SKILL_MATCHES and (pro_q or tit_q):
        if pro_q: take.append(pro_q.pop(0))
        if tit_q and len(take) < SKILL_MATCHES: take.append(tit_q.pop(0))
    # добор: матчи из публичного потока с героями, у которых мало сборок (сначала самые высокие ранги)
    need = {h["id"]: max(0, SKILL_TARGET - (sk["h"].get(str(h["id"]), {}).get("n") or 0)) for h in static["heroes"]}
    extra = []
    for rk, mid, heroes in sorted(pub_cand, key=lambda x: -x[0]):
        if len(extra) >= SKILL_RARE or rk < 50: break
        if mid in seen or mid in take: continue
        hit = [hid for hid in heroes if need.get(hid, 0) > 0]
        if hit:
            extra.append(mid)
            for hid in heroes: need[hid] = max(0, need.get(hid, 0) - 1)
    # мало свежих кандидатов — листаем публичные матчи высоких рангов дальше в прошлое
    pages = 0
    while len(extra) < SKILL_RARE and pages < 8 and any(v > 0 for v in need.values()):
        back = sk.get("back") or 0
        url = OD + "publicMatches?min_rank=60" + (f"&less_than_match_id={back}" if back else "")
        try:
            rows = get_json(url); calls += 1; pages += 1
        except Exception as e:
            print("publicMatches back:", e); break
        if not rows: sk["back"] = 0; break
        for r in rows:
            mid = r.get("match_id") or 0
            if mid in seen or mid in take or mid in extra or (r.get("duration") or 0) < 900: continue
            heroes = team(r.get("radiant_team")) + team(r.get("dire_team"))
            if len(heroes) != 10: continue
            if any(need.get(hid, 0) > 0 for hid in heroes):
                extra.append(mid)
                for hid in heroes: need[hid] = max(0, need.get(hid, 0) - 1)
                if len(extra) >= SKILL_RARE: break
        sk["back"] = min(r.get("match_id") or 0 for r in rows)
        time.sleep(1.1)
    take += extra
    got = 0
    for mid in take:
        seen.add(mid)
        try:
            m = get_json(OD + f"matches/{mid}"); calls += 1
        except Exception as e:
            print("match", mid, e); time.sleep(1.1); continue
        if (m.get("duration") or 0) < 900:
            time.sleep(1.1); continue
        got += add_skill_build(sk, m, ids, allowed)
        add_final_items(sk, m, static["items"], parts)
        time.sleep(1.1)
    sk["q"] = (pro_q + tit_q)[:300]
    sk["seen"] = sorted(seen)[-3000:]
    few = sum(1 for h in static["heroes"] if (sk["h"].get(str(h["id"]), {}).get("n") or 0) < 3)
    print(f"skills: матчей {len(take)} (из них добор редких {len(extra)}), сборок героев {got}, героев без данных {few}")
    return calls


def skills_out(st, static):
    """Для сайта: самый частый выбор на каждом уровне и доли талантов."""
    out = {}
    tal_names = {h["id"]: {t[1] for t in h.get("tal", [])} for h in static["heroes"]}
    for hid, hd in st.get("sk", {}).get("h", {}).items():
        if hd["n"] < 1: continue
        seq, tal = [], {}
        for lvl in range(1, 26):
            lv = hd["lv"].get(str(lvl), {})
            abil = {k: v for k, v in lv.items() if k not in tal_names.get(int(hid), ())}
            for k, v in lv.items():
                if k in tal_names.get(int(hid), ()): tal[k] = tal.get(k, 0) + v
            tot = sum(lv.values()); ts = tot - sum(abil.values())
            if abil and max(abil.values()) > ts:
                k, v = max(abil.items(), key=lambda x: x[1])
                seq.append([k, round(v / tot * 100)])
            elif ts > 0:
                seq.append(["T", round(ts / tot * 100)])     # на этом уровне обычно берут талант
            else:
                seq.append(None)
        out[hid] = {"n": round(hd["n"]), "seq": seq, "tal": {k: round(v, 1) for k, v in tal.items()}}
    return out


def final_out(st, static):
    """{hero: {c|s: [игр, [[id предмета, % игр], …]]}}"""
    kid = {it["k"]: int(i) for i, it in static["items"].items()}
    out = {}
    for key, d in st.get("sk", {}).get("it", {}).items():
        if d["n"] < 8: continue
        hid, side = key.split(":")
        top = sorted(((k, v) for k, v in d["i"].items() if k in kid), key=lambda x: -x[1])[:10]
        out.setdefault(hid, {})[side] = [round(d["n"]), [[kid[k], round(v / d["n"] * 100)] for k, v in top if v / d["n"] >= .08]]
    return out


def fetch_timings(hid, kid):
    """Винрейт по времени покупки: {id предмета: [[минута, игр, винрейт], …]} — сценарии OpenDota."""
    out = {}
    for r in get_json(OD + f"scenarios/itemTimings?hero_id={hid}"):
        i = kid.get(r.get("item")); g = int(r.get("games") or 0)
        if not i or g < 40: continue
        out.setdefault(str(i), []).append([round(int(r["time"]) / 60, 1), g, round(int(r.get("wins") or 0) / g * 100, 1)])
    return {i: sorted(v) for i, v in out.items() if len(v) >= 2}


def build_stats(static):
    os.makedirs(STATE, exist_ok=True)
    st_path = os.path.join(STATE, "matchups.json")
    st = load(st_path, {"last_id": 0, "n": 0, "h": {}, "m": {}, "items": {}, "item_cursor": 0})
    calls = 0

    # 1) Винрейты по рангам
    try:
        hs = get_json(OD + "heroStats"); calls += 1
    except Exception as e:      # OpenDota иногда отвечает 5xx — берём винрейты из прошлого обновления
        print("heroStats error, оставляю прошлые винрейты:", e); hs = []
    brackets = {}
    if not hs:
        brackets = load(os.path.join(DOCS, "stats.json"), {}).get("heroes", {})
    for h in hs:
        row = []
        for b in range(1, 9):
            row.append([h.get(f"{b}_pick") or 0, h.get(f"{b}_win") or 0])
        brackets[str(h["id"])] = {"b": row, "pp": h.get("pro_pick") or 0, "pw": h.get("pro_win") or 0,
                                  "pb": h.get("pro_ban") or 0}

    # 2) Публичные матчи → кто против кого
    for k in st["h"]:
        st["h"][k] = [round(x * DECAY, 2) for x in st["h"][k]]
    for k in list(st["m"]):
        g, w = st["m"][k]; g *= DECAY; w *= DECAY
        if g < 0.5: del st["m"][k]
        else: st["m"][k] = [round(g, 2), round(w, 2)]
    st["n"] = round(st["n"] * DECAY, 1)

    prev_last = st.get("last_id", 0); newest = prev_last; less = None; got = 0
    pub_cand = []      # (ранг, match_id, герои) — для добора прокачки редких героев
    for page in range(PAGES):
        url = OD + "publicMatches" + (f"?less_than_match_id={less}" if less else "")
        try:
            rows = get_json(url); calls += 1
        except Exception as e:
            print("publicMatches error:", e); break
        if not rows: break
        stop = False
        for r in rows:
            mid = r.get("match_id") or 0
            newest = max(newest, mid)
            if mid <= prev_last:
                stop = True; continue
            rad, dire = team(r.get("radiant_team")), team(r.get("dire_team"))
            if len(rad) != 5 or len(dire) != 5 or r.get("radiant_win") is None:
                continue
            if (r.get("duration") or 0) < 900:      # меньше 15 минут — скорее всего ливер
                continue
            rw = bool(r["radiant_win"]); got += 1
            pub_cand.append((r.get("avg_rank_tier") or 0, mid, rad + dire))
            for side, win in ((rad, rw), (dire, not rw)):
                for hid in side:
                    v = st["h"].setdefault(str(hid), [0, 0]); v[0] += 1; v[1] += 1 if win else 0
            for a in rad:
                for b in dire:
                    x, y = (a, b) if a < b else (b, a)
                    k = f"{x},{y}"; v = st["m"].setdefault(k, [0, 0]); v[0] += 1
                    a_won = rw
                    if (x == a and a_won) or (x == b and not a_won):
                        v[1] += 1
        less = min(r.get("match_id") or less for r in rows)
        if stop: break
        time.sleep(1.1)
    st["last_id"] = newest; st["n"] = round(st["n"] + got, 1)
    print(f"публичных матчей за запуск: {got}, всего (с затуханием): {st['n']}")

    # 2б) Титан. В heroStats у OpenDota по Титану нули, а в publicMatches матчей Титана нет.
    #     Поэтому берём игроков с рангом Титан (из списка про-игроков OpenDota) и их рейтинговые матчи.
    try:
        calls += collect_titan(st)
    except Exception as e:
        print("titan error:", e)
    tit = st.get("titan", {}).get("h", {})
    if sum(v[0] for v in tit.values()) >= 300 and not any(b["b"][7][0] for b in brackets.values()):
        for hid, b in brackets.items():
            g, w = tit.get(hid, [0, 0])
            b["b"][7] = [int(round(g)), int(round(w))]

    # 2в) Про-сцена текущего патча (пики/баны/победы) и порядок прокачки
    maps = ability_maps(static)
    try:
        calls += collect_pro(st, static, maps)
    except Exception as e:
        print("pro error:", e)
    since = int(time.time()) - PRO_DAYS * 86400
    pn, phs, plg = pro_out(st, True, since=since)   # Tier 1 за 45 дней — основной режим про-сцены
    an, ahs, alg = pro_out(st, since=since)         # все про-турниры (Tier 1 + Tier 2)
    tours = pro_tours(st)
    if pn >= 30:            # набралось — заменяем данные OpenDota heroStats на свои
        for hid, b in brackets.items():
            b["pp"], b["pw"], b["pb"] = phs.get(hid, [0, 0, 0])[:3]
    try:
        calls += collect_skills(st, static, pub_cand, maps)
    except Exception as e:
        print("skills error:", e)

    # 3) Популярные предметы — по кругу, часть героев за запуск
    ids = [h["id"] for h in static["heroes"]]
    items_map = static["items"]
    parts = part_keys(items_map)
    kid = {it["k"]: int(i) for i, it in items_map.items()}
    full = st.get("items_v") != 2          # поменялся формат — один раз обновляем всех героев сразу
    cnt_h = len(ids) if full else ITEM_HEROES
    fails = 0
    cur = st.get("item_cursor", 0) % len(ids)
    for i in range(cnt_h):
        hid = ids[(cur + i) % len(ids)]
        try:
            ip = get_json(OD + f"heroes/{hid}/itemPopularity"); calls += 1
        except Exception as e:
            print("itemPopularity", hid, e); fails += 1; continue
        rec = {}
        for stage, key in (("start_game_items", "s"), ("early_game_items", "e"), ("mid_game_items", "m"), ("late_game_items", "l")):
            d = ip.get(stage) or {}
            lst = []
            for iid, cnt in sorted(d.items(), key=lambda x: -x[1]):
                it = items_map.get(str(iid))
                if not it or it["k"] in parts and key != "s": continue
                if key in ("m", "l") and (it["k"] in SKIP_LATE or it["c"] < 500): continue
                if key == "e" and it["k"] in SKIP_LATE: continue
                lst.append([int(iid), cnt])
                if len(lst) >= (8 if key == "s" else 6): break
            rec[key] = lst
        st["items"][str(hid)] = rec
        time.sleep(1.1)
        try:
            st.setdefault("tim", {})[str(hid)] = fetch_timings(hid, kid); calls += 1
        except Exception as e:
            print("itemTimings", hid, e)
        time.sleep(1.1)
    st["item_cursor"] = (cur + cnt_h) % len(ids)
    if fails < 10: st["items_v"] = 2
    print(f"items: героев обновлено {cnt_h - fails}, с таймингами {sum(1 for v in st.get('tim', {}).values() if v)}")

    with open(st_path, "w", encoding="utf-8") as f:
        json.dump(st, f, separators=(",", ":"))

    # 4) Итог для сайта: преимущество героя против каждого врага
    base = {}
    for k, (g, w) in st["h"].items():
        base[k] = w / g if g else 0.5
    adv = {}   # adv[a][b] = насколько a выигрывает чаще против b, чем обычно (в п.п.)
    for k, (g, w) in st["m"].items():
        if g < 25: continue
        x, y = k.split(",")
        wr_x = w / g
        # поправка на силу обоих героев
        dx = (wr_x - base.get(x, .5)) - ((1 - wr_x) - base.get(y, .5))
        dx = dx / 2 * 100 * g / (g + 60)       # мало игр в паре — цифра ужимается к нулю
        adv.setdefault(x, {})[y] = [round(dx, 2), int(g)]
        adv.setdefault(y, {})[x] = [round(-dx, 2), int(g)]
    out = {"at": int(time.time()), "matches": int(st["n"]), "heroes": brackets,
           "pub": {k: [int(g), round(w / g * 100, 2) if g else 0] for k, (g, w) in st["h"].items()},
           "adv": adv, "items": st["items"], "fin": final_out(st, static), "tim": st.get("tim", {}), "sk": skills_out(st, static),
           "pro": {"n": pn, "an": an, "days": PRO_DAYS,
                   "lg": sorted(plg.items(), key=lambda x: -x[1])[:6],
                   "alg": sorted(alg.items(), key=lambda x: -x[1])[:10],
                   "t1h": phs, "ah": ahs, "tours": tours}, "calls": calls}
    with open(os.path.join(DOCS, "stats.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, separators=(",", ":"))
    print(f"stats: запросов к OpenDota {calls}, пар героев с данными {sum(len(v) for v in adv.values())//2}")


TEAMS_TOP = 30


def build_teams():
    """Топ-30 активных про-команд по рейтингу OpenDota и их текущие составы. Раз в сутки."""
    path = os.path.join(DOCS, "teams.json")
    old = load(path, {})
    now = int(time.time())
    if now - old.get("at", 0) < 20 * 3600:
        print("teams: свежие, пропускаю"); return
    teams = get_json(OD + "teams")
    # только команды, игравшие последние 60 дней
    act = [t for t in teams if t.get("team_id") and t.get("name") and now - (t.get("last_match_time") or 0) < 60 * 86400]
    act.sort(key=lambda t: -(t.get("rating") or 0))
    pros = {}
    try:
        for p in get_json(OD + "proPlayers"):
            pros[p.get("account_id")] = p
    except Exception as e:
        print("teams proPlayers:", e)
    out = []
    for i, t in enumerate(act[:TEAMS_TOP]):
        # состав и позиции — по последним 3 официальным матчам: пятёрка из последнего, позиция — чаще всего
        roster = []
        try:
            ms = get_json(OD + f"teams/{t['team_id']}/matches")
            ms.sort(key=lambda m: -(m.get("start_time") or 0))
            votes, five = {}, []
            for k, mm in enumerate(ms[:3]):
                try:
                    m = get_json(OD + f"matches/{mm['match_id']}")
                except Exception as e:
                    print("team match", mm.get("match_id"), e); continue
                rad = m.get("radiant_team_id") == t["team_id"]
                side = [p for p in m.get("players") or [] if (p.get("player_slot", 0) < 128) == rad]
                pos = team_positions(m.get("players") or [], rad)
                for p in side:
                    a = p.get("account_id")
                    if a and pos.get(p.get("hero_id")):
                        v = votes.setdefault(a, {}); v[pos[p["hero_id"]]] = v.get(pos[p["hero_id"]], 0) + 1
                if not five and len(side) == 5: five = side
                time.sleep(1.1)
            for x in five:
                a = x.get("account_id"); pp = pros.get(a) or {}
                v = votes.get(a) or {}
                roster.append({"name": pp.get("name") or x.get("name") or x.get("personaname") or "?", "id": a,
                               "cc": (pp.get("country_code") or "").upper(), "role": pp.get("fantasy_role") or 0,
                               "pos": max(v, key=v.get) if v else 0})
            roster.sort(key=lambda r: r["pos"] or 9)
        except Exception as e:
            print("team roster", t["team_id"], e)
        out.append({"r": i + 1, "id": t["team_id"], "name": t["name"], "tag": t.get("tag") or "",
                    "logo": t.get("logo_url") or "", "rating": round(t.get("rating") or 0),
                    "w": t.get("wins") or 0, "l": t.get("losses") or 0, "last": t.get("last_match_time") or 0,
                    "pl": roster})
        time.sleep(1.1)
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"at": now, "teams": out}, f, ensure_ascii=False, separators=(",", ":"))
    print(f"teams: {len(out)} команд, игроков {sum(len(t['pl']) for t in out)}")


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "all"
    static = build_static() if mode in ("static", "all") else load(os.path.join(DOCS, "static.json"), None)
    if mode in ("stats", "all"):
        build_stats(static)
        try:
            build_teams()
        except Exception as e:
            print("teams error:", e)
