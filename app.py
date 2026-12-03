# -*- coding: utf-8 -*-
"""
КОМПИЛЯТОР ПЛАТФОРМЫ ВЕГАН-КАФЕ «МИР МИР» (app.py — Релиз v1.3)
- Живая лента категорий: минималистичные стрелки ‹ ›, плавная динамика заливки и кивок раз в 6 сек.
- Авто-импорт, EXIF-поворот, сжатие и авто-кроп новых фото из папки 'new photos 4 add/'.
- Живой счётчик корзины с количеством и суммой во всех панелях.
- Полные посты ВК (full_text + photos[]) прямо на сайте: ховер-превью на ПК + модалка чтения.
- Без логотипа vv@code8; Шестерёнка видна по умолчанию, скрывается кнопкой в админке
  с подсказкой '?' (разблокировка: 3 клика по логотипу + пароль 'mirmirforever').
"""
import os
import sys
import re
import json
import shutil
import subprocess
import traceback
import importlib
from datetime import datetime
import requests

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
os.chdir(BASE_DIR)

PARENT_DIR = os.path.abspath(os.path.join(BASE_DIR, ".."))
DEFAULT_MIRMIR_ROOT = os.path.expanduser("~/Documents/mirmir")
if os.path.exists(os.path.join(PARENT_DIR, ".git")):
    ROOT_REPO_DIR = PARENT_DIR
elif os.path.exists(os.path.join(DEFAULT_MIRMIR_ROOT, ".git")):
    ROOT_REPO_DIR = DEFAULT_MIRMIR_ROOT
else:
    ROOT_REPO_DIR = BASE_DIR

LOGS_DIR = os.path.join(BASE_DIR, "logs")
os.makedirs(LOGS_DIR, exist_ok=True)

VK_PUBLIC_URL = "https://vk.com/mirmir.cafe"
NTFY_SYNC_TOPIC = "mirmir_tz_sync_nn45_v10"
OLD_DIRS_TO_CHECK = [DEFAULT_MIRMIR_ROOT, PARENT_DIR]

NEW_PHOTOS_SPECS = [
    ("1000042214.jpg", "cafe_shelf_interior.jpg", 0.0),
    ("1000042215.jpg", "cafe_arch_corridor.jpg", 0.0),
    ("1000042216.jpg", "cafe_community_board.jpg", 0.0),
    ("1000042217.jpg", "cafe_shop_corner.jpg", 0.0),
    ("1000042218.jpg", "cafe_shop_microgreens.jpg", 0.16),
]

MASTER_TASKS_DEFAULT = [
    {"id": "t_1", "date": "30.11.2026 12:00", "title": "1. Модульная сборка платформы (menu_data.py + template.html + app.py) и деплой на GitHub Pages", "done": True, "comment": "Чистый релиз v1.x, автоматическая синхронизация с репозиторием."},
    {"id": "t_2", "date": "02.12.2026 13:00", "title": "2. Первый экран: расширенный слайдер зала, 3D-карусель меню и карточки сезонных спешлов", "done": True, "comment": "Добавлены новые фото интерьера/магазина/доски, сброс таймеров и пауза при наведении."},
    {"id": "t_3", "date": "02.12.2026 13:00", "title": "3. Адаптивная шапка, живая лента категорий (‹ › + дыхание + кивок 6 сек) и шрифт без засечек", "done": True, "comment": "Plus Jakarta Sans, динамичная заливка категорий и живой счётчик корзины с суммой."},
    {"id": "t_4", "date": "30.11.2026 12:00", "title": "4. Живая Яндекс.Карта с зелёной меткой без рекламы и стеклянные кнопки навигации", "done": True, "comment": "Открытая карта на мобильном, ориентиры проезда и кнопка скрытия плашек."},
    {"id": "t_5", "date": "02.12.2026 13:00", "title": "5. Электронное меню, Боул, Магазин с реальным фото лавки и синхронная корзина", "done": True, "comment": "Счётчик позиций + итоговая сумма, чистый лайтбокс, одиночный тост и Escape."},
    {"id": "t_6", "date": "02.12.2026 13:00", "title": "6. Лента новостей ВК с чтением полных постов прямо на сайте (ховер на ПК + модалка)", "done": True, "comment": "Сохранение полного текста и всех фото поста, автоскролл, стрелки и «Новые»."},
    {"id": "t_7", "date": "02.12.2026 13:00", "title": "7. Панель управления (Шестерёнка): на виду по умолчанию, скрытие кнопкой + пароль", "done": True, "comment": "Подсказка '?' рядом с кнопкой, возврат по 3 кликам по логотипу + 'mirmirforever'."},
    {"id": "t_8", "date": "30.11.2026 12:00", "title": "8. Автономный Конструктор окон и фото (live_constructor.py)", "done": True, "comment": "Скрыт по умолчанию, включается из Шестерёнки, не перекрывает модалки."},
    {"id": "t_9", "date": "30.11.2026 12:00", "title": "9. Синхронизация задач (tz_mirmir.json ↔ ntfy.sh) и интеграция с vision_parser.py", "done": True, "comment": "Подхват утверждённых фото из approved_menu_photos.json и ведение логов."},
    {"id": "t_10", "date": "02.12.2026 13:00", "title": "10. Релиз v1.3: живая лента, полные новости, сжатие новых фото, фикс корзины и чистый футер", "done": True, "comment": "Убрано стороннее лого, внедрены все свежие фото и UX-доработки."}
]


def write_file_log(event_text):
    now_s = datetime.now().strftime("%d.%m.%Y %H:%M:%S")
    day_s = datetime.now().strftime("%Y%m%d")
    line = f"[{now_s}] {event_text}"
    print(line)
    for fn in (f"logs_{day_s}.txt", "logs_latest.txt"):
        try:
            with open(os.path.join(LOGS_DIR, fn), "a", encoding="utf-8") as lf:
                lf.write(line + "\n")
        except Exception:
            pass


def sanitize_text(txt):
    if not isinstance(txt, str):
        return txt
    replacements = [
        ("Комментарий Милорда / Что не так", "Комментарий / Примечание"),
        ("Комментарий Милорда", "Комментарий"),
        ("Реестр Задач Милорда", "Реестр задач проекта"),
        ("заданиями Милорда", "задачами проекта"),
        ("от Милорда", "администратора"),
        ("По поручению Милорда", "По плану разработки"),
        ("Милорд", "Администратор"),
        ("читаь все новости на VK", "ВК"),
    ]
    for old_s, new_s in replacements:
        txt = txt.replace(old_s, new_s)
    return txt


def is_junk_image_name(fn):
    low = fn.lower()
    if low in ("macro_mushrooms_raw.jpg", "macro_rice_noodles.jpg"):
        return True
    if low.startswith(("ai_v", "ingr_")):
        return True
    if low.startswith("ymap_org_") and low not in ("ymap_org_0.jpg", "ymap_org_1.jpg"):
        return True
    if low.startswith("yorg_") and low not in ("yorg_0.jpg", "yorg_1.jpg"):
        return True
    return False


def import_new_cafe_photos():
    """Находит 'new photos 4 add/', сжимает фото до 1400px, обрезает палец на 1000042218 и кладёт в img/."""
    os.makedirs("img", exist_ok=True)
    src_folder = None
    for base in [BASE_DIR, PARENT_DIR, DEFAULT_MIRMIR_ROOT]:
        cand = os.path.join(base, "new photos 4 add")
        if os.path.isdir(cand):
            src_folder = cand
            break

    pil_ok = False
    try:
        from PIL import Image, ImageOps
        pil_ok = True
    except ImportError:
        pass

    if src_folder:
        for src_name, dst_name, crop_bottom in NEW_PHOTOS_SPECS:
            src_p = os.path.join(src_folder, src_name)
            dst_p = os.path.join(BASE_DIR, "img", dst_name)
            if not os.path.isfile(src_p):
                continue
            if os.path.isfile(dst_p) and os.path.getsize(dst_p) > 10000:
                continue
            try:
                old_kb = round(os.path.getsize(src_p) / 1024)
                if pil_ok:
                    with Image.open(src_p) as im:
                        im = ImageOps.exif_transpose(im)
                        if im.mode not in ("RGB", "L"):
                            im = im.convert("RGB")
                        if crop_bottom > 0:
                            w, h = im.size
                            im = im.crop((0, 0, w, int(h * (1.0 - crop_bottom))))
                        resamp = Image.Resampling.LANCZOS if hasattr(Image, "Resampling") else Image.LANCZOS
                        im.thumbnail((1400, 1400), resamp)
                        im.save(dst_p, "JPEG", quality=84, optimize=True)
                    new_kb = round(os.path.getsize(dst_p) / 1024)
                    crop_note = " (с обрезкой низа -16%)" if crop_bottom > 0 else ""
                    write_file_log(f"[PHOTO] {src_name} -> img/{dst_name}{crop_note}: {old_kb} КБ -> {new_kb} КБ")
                else:
                    shutil.copy2(src_p, dst_p)
                    write_file_log(f"[WARN] Pillow не установлен (pip install pillow) — {src_name} скопирован без сжатия ({old_kb} КБ)")
            except Exception as e:
                write_file_log(f"[WARN] Не удалось обработать {src_name}: {e}")

    extra = {}
    key_map = {
        "shelf": "img/cafe_shelf_interior.jpg",
        "corridor": "img/cafe_arch_corridor.jpg",
        "board": "img/cafe_community_board.jpg",
        "shop_corner": "img/cafe_shop_corner.jpg",
        "shop_microgreens": "img/cafe_shop_microgreens.jpg",
    }
    for k, rel_p in key_map.items():
        if os.path.isfile(os.path.join(BASE_DIR, rel_p)):
            extra[k] = rel_p
    return extra


def prepare_and_clean_assets():
    """Мигрирует ассеты и удаляет невеганские/чужие кадры из img/."""
    os.makedirs("img", exist_ok=True)
    for old_d in OLD_DIRS_TO_CHECK:
        if not os.path.exists(old_d) or os.path.abspath(old_d) == BASE_DIR:
            continue
        for fname in ["vk key.txt", "goog api k.txt", "cache_posts.json", "tz_mirmir.json", "MASTER_PROMPT_MIRMIR.txt"]:
            src_f, dst_f = os.path.join(old_d, fname), os.path.join(BASE_DIR, fname)
            if os.path.exists(src_f) and not os.path.exists(dst_f):
                try:
                    shutil.copy2(src_f, dst_f)
                except Exception:
                    pass
        old_img = os.path.join(old_d, "img")
        if os.path.exists(old_img):
            for fn in os.listdir(old_img):
                if fn.lower().endswith((".jpg", ".jpeg", ".png", ".webp")) and not is_junk_image_name(fn):
                    s_f, d_f = os.path.join(old_img, fn), os.path.join(BASE_DIR, "img", fn)
                    if not os.path.exists(d_f) or os.path.getsize(d_f) < 1000:
                        try:
                            shutil.copy2(s_f, d_f)
                        except Exception:
                            pass

    for t_dir in [BASE_DIR, ROOT_REPO_DIR]:
        img_d = os.path.join(t_dir, "img")
        if not os.path.exists(img_d):
            continue
        for fn in list(os.listdir(img_d)):
            if is_junk_image_name(fn):
                try:
                    os.remove(os.path.join(img_d, fn))
                except Exception:
                    pass


def migrate_legacy_logs_to_clean_v1():
    """Однократно переносит дорелизные логи v3/v4/v5 в архив, сохраняя ветку v1.x."""
    need_reset_history = False
    if os.path.exists("build_history.json"):
        try:
            raw_hist = open("build_history.json", "r", encoding="utf-8").read()
            if any(marker in raw_hist for marker in ["v4.", "v5.", "v3.", "Argon", "Милорд"]):
                need_reset_history = True
        except Exception:
            need_reset_history = True

    if need_reset_history:
        try:
            shutil.copy2("build_history.json", os.path.join(LOGS_DIR, "archive_pre_v1_build_history.json"))
            os.remove("build_history.json")
        except Exception:
            pass
        try:
            open("run_counter.txt", "w", encoding="utf-8").write("0")
        except Exception:
            pass
        latest_log_p = os.path.join(LOGS_DIR, "logs_latest.txt")
        if os.path.exists(latest_log_p):
            try:
                shutil.move(latest_log_p, os.path.join(LOGS_DIR, "archive_pre_v1_logs_latest.txt"))
            except Exception:
                pass

    if os.path.exists("tz_mirmir.json"):
        try:
            tz_raw = open("tz_mirmir.json", "r", encoding="utf-8").read()
            if any(m in tz_raw for m in ["Аудит Claude", "v4.", "v5.", "v3.", "Милорд"]):
                shutil.copy2("tz_mirmir.json", os.path.join(LOGS_DIR, "archive_pre_v1_tz.json"))
                old_tz = json.loads(tz_raw)
                clean_tz = {
                    "version": "1.3",
                    "tasks": [dict(t) for t in MASTER_TASKS_DEFAULT],
                    "dishes": old_tz.get("dishes", {}) if isinstance(old_tz, dict) else {},
                    "custom_dishes": old_tz.get("custom_dishes", []) if isinstance(old_tz, dict) else [],
                    "dish_edits": old_tz.get("dish_edits", {}) if isinstance(old_tz, dict) else {}
                }
                json.dump(clean_tz, open("tz_mirmir.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
        except Exception:
            pass


def is_pinned_menu_post(text_str, is_pinned_flag=0):
    low = (text_str or "").lower()
    return ("прикрепляю наше актуальное меню" in low) or ("актуальное меню" in low) or bool(is_pinned_flag and "меню" in low)


def fetch_vk_wall_posts():
    vk_token = os.environ.get("VK_TOKEN") or (
        open("vk key.txt", "r", encoding="utf-8").read().strip() if os.path.exists("vk key.txt") else ""
    )
    fallbacks = [
        p for p in ["img/vk_5122_0.jpg", "img/vk_5068_0.jpg", "img/vk_5128_1.jpg", "img/vk_5134_0.jpg"]
        if os.path.exists(p)
    ] or ["img/ymap_org_0.jpg"]
    posts_out = []

    if vk_token:
        try:
            r = requests.get(
                "https://api.vk.com/method/wall.get",
                params={"domain": "mirmir.cafe", "count": 20, "access_token": vk_token, "v": "5.199"},
                timeout=8
            )
            for it in r.json().get("response", {}).get("items", []):
                txt = (it.get("text") or "").strip()
                if len(txt) < 15 or is_pinned_menu_post(txt, it.get("is_pinned", 0)):
                    continue
                post_id = it.get("id")
                owner_id = it.get("owner_id")
                dt_str = datetime.fromtimestamp(it.get("date", 0)).strftime("%d.%m.%Y")
                likes = it.get("likes", {}).get("count", 25)

                img_urls = []
                for att in it.get("attachments", []):
                    if att.get("type") == "photo" and att.get("photo", {}).get("sizes"):
                        u = sorted(att["photo"]["sizes"], key=lambda s: s.get("width", 0), reverse=True)[0].get("url", "")
                        if u:
                            img_urls.append(u)
                    elif att.get("type") == "video" and att.get("video", {}).get("image") and not img_urls:
                        u = sorted(att["video"]["image"], key=lambda s: s.get("width", 0), reverse=True)[0].get("url", "")
                        if u:
                            img_urls.append(u)
                    if len(img_urls) >= 4:
                        break

                photos_local = []
                for p_idx, img_url in enumerate(img_urls):
                    fp = os.path.join("img", f"vk_{post_id}_{p_idx}.jpg")
                    if not os.path.exists(fp) or os.path.getsize(fp) < 4000:
                        try:
                            ir = requests.get(img_url, timeout=8)
                            if ir.status_code == 200 and len(ir.content) > 4000:
                                open(fp, "wb").write(ir.content)
                        except Exception:
                            pass
                    if os.path.exists(fp) and os.path.getsize(fp) > 4000:
                        photos_local.append(f"img/vk_{post_id}_{p_idx}.jpg")

                if not photos_local:
                    photos_local = [fallbacks[len(posts_out) % len(fallbacks)]]

                first_line = txt.split("\n")[0].strip()
                vk_link = (
                    f"https://vk.com/mirmir.cafe?w=wall{owner_id}_{post_id}"
                    if (owner_id and str(owner_id) != "-191992548" and post_id)
                    else VK_PUBLIC_URL
                )
                posts_out.append({
                    "id": post_id,
                    "date": dt_str,
                    "likes": likes,
                    "title": first_line[:74],
                    "text": txt[:260],
                    "full_text": txt[:4000],
                    "photo": photos_local[0],
                    "photos": photos_local,
                    "vk_url": vk_link
                })
                if len(posts_out) >= 12:
                    break
            if posts_out:
                json.dump(posts_out, open("cache_posts.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
                return posts_out
        except Exception as e:
            write_file_log(f"[WARN] Ошибка запроса VK API: {e}")

    if os.path.exists("cache_posts.json"):
        try:
            cached = [
                p for p in json.load(open("cache_posts.json", "r", encoding="utf-8"))
                if not is_pinned_menu_post((p.get("title") or "") + " " + (p.get("text") or ""))
            ]
            for i, p in enumerate(cached):
                if "-191992548" in str(p.get("vk_url", "")):
                    p["vk_url"] = VK_PUBLIC_URL
                if not p.get("photo") or not os.path.exists(p["photo"]):
                    p["photo"] = fallbacks[i % len(fallbacks)]
                if not p.get("full_text"):
                    p["full_text"] = p.get("text") or ""
                if not p.get("photos"):
                    p["photos"] = [p["photo"]]
            return cached[:12]
        except Exception:
            pass
    return []


def fetch_ntfy_tasks_updates():
    """Забирает последние пользовательские правки задач из канала ntfy.sh."""
    latest_tasks = []
    latest_ts = 0
    try:
        url = f"https://ntfy.sh/{NTFY_SYNC_TOPIC}/json?poll=1"
        r = requests.get(url, timeout=5)
        if r.status_code == 200 and r.text.strip():
            for line in r.text.splitlines():
                line = line.strip()
                if not line:
                    continue
                try:
                    outer = json.loads(line)
                    msg_raw = outer.get("message", "")
                    if not msg_raw or "tz_tasks_sync" not in msg_raw:
                        continue
                    inner = json.loads(msg_raw)
                    ts_val = int(inner.get("ts", 0))
                    if isinstance(inner.get("tasks"), list) and ts_val >= latest_ts:
                        latest_ts = ts_val
                        latest_tasks = inner["tasks"]
                except Exception:
                    continue
    except Exception:
        pass
    return latest_tasks


def sync_tz_and_build_logs():
    tz_data = {"version": "1.3", "tasks": [], "dishes": {}, "custom_dishes": [], "dish_edits": {}}
    if os.path.exists("tz_mirmir.json"):
        try:
            loaded = json.load(open("tz_mirmir.json", "r", encoding="utf-8"))
            if isinstance(loaded, dict):
                tz_data.update(loaded)
        except Exception:
            pass

    by_id = {str(t["id"]): t for t in tz_data.get("tasks", []) if isinstance(t, dict) and t.get("id")}

    ntfy_tasks = fetch_ntfy_tasks_updates()
    if ntfy_tasks:
        write_file_log(f"[SYNC] Получено записей задач из ntfy.sh: {len(ntfy_tasks)}")
        for nt in ntfy_tasks:
            if not isinstance(nt, dict) or not nt.get("id"):
                continue
            nid = str(nt["id"])
            old_t = by_id.get(nid, {})
            if nt.get("userEdited") or nid.startswith("t_u_") or not old_t:
                by_id[nid] = nt

    merged = []
    for d_t in MASTER_TASKS_DEFAULT:
        tid = d_t["id"]
        if tid in by_id:
            old = by_id.pop(tid)
            user_edited = bool(old.get("userEdited"))
            merged.append({
                "id": tid,
                "date": old.get("date") if user_edited else d_t["date"],
                "title": sanitize_text(d_t["title"]),
                "done": bool(old.get("done", d_t["done"])) if user_edited else d_t["done"],
                "comment": sanitize_text(old.get("comment")) if (user_edited and old.get("comment")) else d_t["comment"],
                "userEdited": user_edited,
                "updatedTs": int(old.get("updatedTs", 0))
            })
        else:
            merged.append(dict(d_t))

    custom_user_tasks = []
    for k, v in by_id.items():
        if str(k).startswith("t_u_") and len(str(v.get("title", ""))) > 2:
            v["title"] = sanitize_text(v.get("title", ""))
            v["comment"] = sanitize_text(v.get("comment", ""))
            custom_user_tasks.append(v)

    tz_data["version"] = "1.3"
    tz_data["tasks"] = custom_user_tasks + merged
    json.dump(tz_data, open("tz_mirmir.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)

    cnt = 1
    if os.path.exists("run_counter.txt"):
        try:
            cnt = int(open("run_counter.txt", "r", encoding="utf-8").read().strip()) + 1
        except Exception:
            cnt = 1
    open("run_counter.txt", "w", encoding="utf-8").write(str(cnt))

    logs = json.load(open("build_history.json", "r", encoding="utf-8")) if os.path.exists("build_history.json") else []
    now_str = datetime.now().strftime("%d.%m.%Y %H:%M")
    logs.insert(0, {
        "version": f"Релиз v1.3 • Сборка #{cnt}",
        "timestamp": now_str,
        "model": "Релиз v1.3: живая лента категорий, полные новости, новые фото зала, корзина с суммой",
        "status": "Убрано стороннее лого, добавлен пароль скрытия Шестерёнки, сжаты 5 новых фото, починен счётчик+сумма корзины и чтение постов ВК.",
        "stats": f"Дата сборки: {now_str}"
    })
    json.dump(logs[:40], open("build_history.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    return tz_data, logs[:40], cnt


def load_approved_vision_overrides():
    """Подхватывает утверждённые фото блюд из approved_menu_photos.json (vision_parser)."""
    overrides = {}
    for d in [BASE_DIR, PARENT_DIR, os.path.join(PARENT_DIR, "vision_sandbox")]:
        ap = os.path.join(d, "approved_menu_photos.json")
        if os.path.exists(ap):
            try:
                data = json.load(open(ap, "r", encoding="utf-8"))
                if isinstance(data, dict):
                    for dish_nm, info in data.items():
                        ph = info.get("approved_photo") or info.get("original_photo")
                        if ph and os.path.exists(os.path.join(BASE_DIR, ph)):
                            overrides[dish_nm] = ph
            except Exception:
                pass
    return overrides


def upgrade_template_html_in_place(tpl_html):
    tpl_html = sanitize_text(tpl_html)
    tpl_html = tpl_html.replace("🔍 Лупа", "🔍").replace("Лупа 🔍", "🔍")
    tpl_html = tpl_html.replace('imgEl.style.objectFit = "cover";', '// objectFit управляется Ambient Backdrop')

    if 'name="robots"' not in tpl_html:
        tpl_html = tpl_html.replace("<head>", '<head>\n  <meta name="robots" content="noindex, nofollow">', 1)

    for vname in [
        "hubActiveTab", "hubDishCategoryFilter", "hubDishSearchQuery",
        "selectedAiEnginePerDish", "pendingDishCandidates", "currentMenuCategory", "currentNewsPage"
    ]:
        tpl_html = re.sub(rf"\blet\s+{vname}\b", f"var {vname}", tpl_html)

    anchor_pos = tpl_html.find('a.download = "MASTER_PROMPT_MIRMIR.txt";')
    if anchor_pos != -1:
        brace_pos = tpl_html.find("}", anchor_pos)
        if brace_pos != -1:
            tpl_html = tpl_html[: brace_pos + 1] + "\n"

    v13_js = r"""
    // === КЛИЕНТСКОЕ ЯДРО ПЛАТФОРМЫ «МИР МИР» (Релиз v1.3) ===
    const NTFY_SYNC_URL = "https://ntfy.sh/mirmir_tz_sync_nn45_v10";
    const LS_ADMIN_HIDDEN = "mirmir_admin_hidden_v13";
    const ADMIN_UNLOCK_PASS = "mirmirforever";

    window.hubActiveTab = window.hubActiveTab || "dishes72";
    window.hubDishCategoryFilter = window.hubDishCategoryFilter || "Все";
    window.hubDishSearchQuery = window.hubDishSearchQuery || "";
    window.selectedAiEnginePerDish = window.selectedAiEnginePerDish || {};
    window.pendingDishCandidates = window.pendingDishCandidates || {};
    window.customPromptsPerDish = window.customPromptsPerDish || {};
    window.dishVariantStep = window.dishVariantStep || {};
    window.dishDiagLogs = window.dishDiagLogs || {};
    window.dishAddPanelOpen = Boolean(window.dishAddPanelOpen);
    window.editingDishIdx = null;
    window._renderedNewsPosts = [];

    if (typeof window.esc !== "function") {
      window.esc = function(s) {
        return String(s || "")
          .replace(/&/g, "&amp;")
          .replace(/</g, "&lt;")
          .replace(/>/g, "&gt;")
          .replace(/"/g, "&quot;");
      };
    }

    function escJs(s) {
      return String(s || "")
        .replace(/\\/g, "\\\\")
        .replace(/'/g, "\\'")
        .replace(/"/g, "&quot;")
        .replace(/\r?\n/g, " ");
    }

    // Минимальный тактильный отклик на Android
    window.hapticTick = function(ms) {
      try {
        if (navigator && typeof navigator.vibrate === "function") {
          navigator.vibrate(ms || 10);
        }
      } catch (e) {}
    };

    // Одиночный чистый тост без наслоения
    let _singleToastTimer = null;
    window.showToast = function(msg) {
      document.querySelectorAll("#toast, .toast-item").forEach(el => {
        el.style.display = "none";
      });
      let el = document.getElementById("mirmir-single-toast");
      if (!el) {
        el = document.createElement("div");
        el.id = "mirmir-single-toast";
        el.className = "fixed bottom-5 left-1/2 -translate-x-1/2 z-[280] pointer-events-none px-4 py-2 rounded-full bg-[#1B2616]/95 backdrop-blur-md text-[#F2B880] border border-[#D48238]/80 text-xs font-semibold shadow-2xl transition-all duration-200 max-w-[90vw] truncate";
        el.style.opacity = "0";
        el.style.transform = "translate(-50%, 10px)";
        document.body.appendChild(el);
      }
      el.textContent = String(msg || "");
      el.style.opacity = "1";
      el.style.transform = "translate(-50%, 0px)";
      if (_singleToastTimer) clearTimeout(_singleToastTimer);
      _singleToastTimer = setTimeout(() => {
        el.style.opacity = "0";
        el.style.transform = "translate(-50%, 10px)";
      }, 2200);
    };

    // Живой расчёт позиций и суммы корзины напрямую из массива cart
    let _lastKnownCartQty = -1;
    function computeCartMetrics() {
      let arr = null;
      try { if (typeof cart !== "undefined" && Array.isArray(cart)) arr = cart; } catch (e) {}
      if (!arr && Array.isArray(window.cart)) arr = window.cart;
      if (!arr) {
        try {
          const raw = localStorage.getItem("mirmir_cart") || localStorage.getItem("cart");
          const parsed = raw ? JSON.parse(raw) : null;
          if (Array.isArray(parsed)) arr = parsed;
        } catch (e) {}
      }
      if (arr) {
        let qty = 0, sum = 0;
        arr.forEach(it => {
          if (!it) return;
          const q = Number(it.qty ?? it.count ?? it.quantity ?? 1) || 1;
          const p = Number(it.price ?? 0) || 0;
          qty += q;
          sum += q * p;
        });
        return { qty, sum };
      }
      const origEl = document.getElementById("cart-badge") || document.getElementById("cart-count");
      const qty = origEl ? (parseInt(origEl.textContent.trim(), 10) || 0) : 0;
      const totEl = document.getElementById("cart-total") || document.getElementById("cart-sum");
      const sum = totEl ? (parseInt(totEl.textContent.replace(/[^\d]/g, ""), 10) || 0) : 0;
      return { qty, sum };
    }

    window.syncMainCartBadge = function(allowPulse) {
      const { qty, sum } = computeCartMetrics();
      const fmtSum = sum > 0 ? sum.toLocaleString("ru-RU") + " ₽" : "";
      const pillText = qty > 0 ? (fmtSum ? (qty + " · " + fmtSum) : String(qty)) : "0";

      const mainCnt = document.getElementById("v10-main-cart-count");
      const floatBtn = document.getElementById("v10-floating-cart");
      const floatCnt = document.getElementById("v10-float-cart-count");
      const menuModalCnt = document.getElementById("v11-menu-cart-count");

      if (mainCnt) mainCnt.textContent = pillText;
      if (floatCnt) floatCnt.textContent = pillText;
      if (menuModalCnt) menuModalCnt.textContent = pillText;

      if (allowPulse && _lastKnownCartQty !== -1 && qty > _lastKnownCartQty) {
        [mainCnt, menuModalCnt, floatCnt].forEach(el => {
          if (!el) return;
          el.classList.remove("v13-cart-pop");
          void el.offsetWidth;
          el.classList.add("v13-cart-pop");
        });
      }
      _lastKnownCartQty = qty;

      if (floatBtn) {
        const hasItems = qty > 0;
        floatBtn.classList.toggle("hidden", !hasItems);
        floatBtn.classList.toggle("flex", hasItems);
      }
    };

    // Обёртки всех функций изменения корзины (чтобы бейдж обновлялся мгновенно)
    function hookCartFunctions() {
      ["addToCart", "removeFromCart", "changeQty", "updateCartQty", "updateCart", "renderCart", "clearCart", "addBowlToCart", "addShopItemToCart", "addShopToCart"].forEach(fnName => {
        const orig = window[fnName];
        if (typeof orig === "function" && !orig._v13CartHooked) {
          const wrapped = function() {
            if (fnName.startsWith("add")) window.hapticTick(12);
            const res = orig.apply(this, arguments);
            setTimeout(() => window.syncMainCartBadge(fnName.startsWith("add")), 20);
            return res;
          };
          wrapped._v13CartHooked = true;
          window[fnName] = wrapped;
        }
      });
      if (typeof window.toggleCart === "function" && !window.toggleCart._v13Wrapped) {
        const _origToggleCart = window.toggleCart;
        window.toggleCart = function() {
          window.hapticTick(8);
          return _origToggleCart.apply(this, arguments);
        };
        window.toggleCart._v13Wrapped = true;
      }
    }

    // Шестерёнка (⚙️): ВИДНА по умолчанию; скрывается кнопкой в админке,
    // возвращается по 3 кликам по логотипу + пароль 'mirmirforever'
    window.isAdminHidden = function() {
      try {
        if (window.location.search.includes("admin=1")) {
          localStorage.removeItem(LS_ADMIN_HIDDEN);
          return false;
        }
        return localStorage.getItem(LS_ADMIN_HIDDEN) === "1";
      } catch (e) {
        return false;
      }
    };

    window.applyAdminGearVisibility = function() {
      const hidden = window.isAdminHidden();
      document.querySelectorAll("footer button").forEach(btn => {
        const oc = btn.getAttribute("onclick") || "";
        if (oc.includes("openUnifiedSystemHub") || btn.textContent.includes("⚙")) {
          btn.style.display = hidden ? "none" : "inline-flex";
        }
      });
    };

    window.hideAdminGearWithLock = function() {
      try { localStorage.setItem(LS_ADMIN_HIDDEN, "1"); } catch (e) {}
      if (window.setLcEnabledInHub) window.setLcEnabledInHub(false);
      window.closeUnifiedSystemHub();
      window.applyAdminGearVisibility();
      window.showToast("🔒 Шестерёнка скрыта (возврат: 3 клика по логотипу + пароль)");
    };

    let _logoTapCount = 0;
    let _logoTapTimer = null;
    window.registerLogoAdminTap = function() {
      if (!window.isAdminHidden()) return;
      _logoTapCount++;
      if (_logoTapTimer) clearTimeout(_logoTapTimer);
      _logoTapTimer = setTimeout(() => { _logoTapCount = 0; }, 2500);
      if (_logoTapCount >= 3) {
        _logoTapCount = 0;
        window.hapticTick(15);
        const entered = prompt("Введите пароль для возврата панели администратора:");
        if (entered === null) return;
        if (entered.trim() === ADMIN_UNLOCK_PASS) {
          try { localStorage.removeItem(LS_ADMIN_HIDDEN); } catch (e) {}
          window.applyAdminGearVisibility();
          window.showToast("🔓 Шестерёнка (⚙️) возвращена в подвал!");
        } else {
          window.showToast("❌ Неверный пароль");
        }
      }
    };

    // Сжатие фото с ПК через Canvas
    window.compressImageFileToDataUrl = function(file, maxSide, quality, onDone) {
      if (!file) return;
      const reader = new FileReader();
      reader.onload = function(ev) {
        const img = new Image();
        img.onload = function() {
          const canvas = document.createElement("canvas");
          let w = img.width, h = img.height;
          const limit = maxSide || 850;
          if (w > limit || h > limit) {
            if (w > h) { h = Math.round(h * limit / w); w = limit; }
            else { w = Math.round(w * limit / h); h = limit; }
          }
          canvas.width = w;
          canvas.height = h;
          canvas.getContext("2d").drawImage(img, 0, 0, w, h);
          try { onDone(canvas.toDataURL("image/jpeg", quality || 0.84)); }
          catch (e) { onDone(ev.target.result); }
        };
        img.onerror = function() { window.showToast("❌ Не удалось прочитать изображение"); };
        img.src = ev.target.result;
      };
      reader.readAsDataURL(file);
    };

    const VERIFIED_CATEGORY_PHOTOS = {
      "Сезонные спешлы от Шефа": "img/vk_5085_1.jpg",
      "Супы": "img/macro_tomyum_bowl.jpg",
      "Боулы и Омлеты": "img/vk_5128_1.jpg",
      "Салаты": "img/macro_caesar_romaine.jpg",
      "Лапша": "img/vk_5094_0.jpg",
      "Бургеры и Из печи": "img/macro_vegan_burger.jpg",
      "Десерты без сахара": "img/vk_5069_0.jpg",
      "Барное меню: Смузи и Кофе": "img/macro_strawberry_banana.jpg",
      "Чайная карта": "img/vk_5122_0.jpg",
      "Дополнительно": "img/vk_5121_0.jpg"
    };

    // 1. Умный режим фото без обрезки (Ambient Blur Backdrop)
    window.applyNoCropAmbientPhotos = function() {
      if (!document.getElementById("mirmir-nocrop-ambient-css")) {
        const st = document.createElement("style");
        st.id = "mirmir-nocrop-ambient-css";
        st.textContent = `
          .mirmir-nocrop-wrap {
            position: relative !important;
            overflow: hidden !important;
            background-color: #1D2918 !important;
          }
          .mirmir-nocrop-bg {
            position: absolute !important;
            inset: -16px !important;
            background-size: cover !important;
            background-position: center !important;
            filter: blur(18px) brightness(0.72) saturate(1.3) !important;
            transform: scale(1.14) !important;
            z-index: 0 !important;
            pointer-events: none !important;
            transition: background-image 0.3s ease !important;
          }
          body:not(.mirmir-crop-cover-mode) .mirmir-nocrop-wrap > img {
            position: relative !important;
            z-index: 1 !important;
            object-fit: contain !important;
            width: 100% !important;
            height: 100% !important;
            max-width: 100% !important;
            max-height: 100% !important;
            filter: drop-shadow(0 6px 16px rgba(0, 0, 0, 0.42));
          }
          body.mirmir-crop-cover-mode .mirmir-nocrop-wrap > img {
            position: relative !important;
            z-index: 1 !important;
            object-fit: cover !important;
          }
          .mirmir-nocrop-wrap > *:not(.mirmir-nocrop-bg):not(img) { z-index: 5; }
          img[src*="pollinations.ai"] {
            object-fit: cover !important;
            object-position: center 15% !important;
            transform: scale(1.14) !important;
          }
        `;
        document.head.appendChild(st);
      }

      const imgs = document.querySelectorAll(
        "#hero-interior-slide-img, #hero-specials-3rows .zoom-card img, " +
        "#posts-grid article img, #cat-showcase-grid .zoom-card img, " +
        "#menu-dishes-grid .zoom-card img, #cafe-shop-grid .zoom-card img"
      );
      imgs.forEach(im => {
        const wrap = im.parentElement;
        if (!wrap) return;
        wrap.classList.add("mirmir-nocrop-wrap");
        let bg = wrap.querySelector(".mirmir-nocrop-bg");
        if (!bg) {
          bg = document.createElement("div");
          bg.className = "mirmir-nocrop-bg";
          wrap.insertBefore(bg, wrap.firstChild);
        }
        const src = im.getAttribute("src") || im.src || "";
        if (src) bg.style.backgroundImage = 'url("' + src.replace(/"/g, '\\"') + '")';
        if (!im.dataset.ambientHooked) {
          im.dataset.ambientHooked = "1";
          im.addEventListener("load", function() {
            const s = this.getAttribute("src") || this.src || "";
            const b = this.parentElement ? this.parentElement.querySelector(".mirmir-nocrop-bg") : null;
            if (b && s) b.style.backgroundImage = 'url("' + s.replace(/"/g, '\\"') + '")';
          });
        }
      });
    };

    // 2. Хранение правок блюд, отключение и удаление
    window.getDishEditsMap = function() {
      try { return JSON.parse(localStorage.getItem("mirmir_dish_edits_v10") || "{}"); } catch (e) { return {}; }
    };
    window.saveDishEditsMap = function(map) {
      try {
        localStorage.setItem("mirmir_dish_edits_v10", JSON.stringify(map));
        return true;
      } catch (e) {
        alert("Память браузера переполнена для сохранения большого фото. Выберите фото меньшего размера или ссылку.");
        return false;
      }
    };
    window.getDisabledDishesMap = function() {
      try { return JSON.parse(localStorage.getItem("mirmir_disabled_dishes_v1") || "{}"); } catch (e) { return {}; }
    };
    window.isDishDisabled = function(name) {
      return Boolean(window.getDisabledDishesMap()[name]);
    };
    window.toggleDishDisabled = function(idx) {
      const d = DATA.menu[idx];
      if (!d) return;
      const map = window.getDisabledDishesMap();
      if (map[d.name]) delete map[d.name]; else map[d.name] = true;
      try { localStorage.setItem("mirmir_disabled_dishes_v1", JSON.stringify(map)); } catch (e) {}
      window.renderUnifiedSystemHub();
      window.renderDishes();
      window.renderHeroRightColumn();
    };
    window.getDeletedDishesMap = function() {
      try { return JSON.parse(localStorage.getItem("mirmir_deleted_dishes_v1") || "{}"); } catch (e) { return {}; }
    };
    window.deleteDishTripleConfirm = function(idx) {
      const d = DATA.menu[idx];
      if (!d) return;
      if (!confirm("Подтверждение 1 из 3:\nУдалить блюдо «" + d.name + "»?")) return;
      if (!confirm("Подтверждение 2 из 3:\nВы уверены, что хотите удалить «" + d.name + "»?")) return;
      if (!confirm("Подтверждение 3 из 3:\nОкончательно удалить «" + d.name + "» из меню?")) return;
      const map = window.getDeletedDishesMap();
      map[d.name] = true;
      try { localStorage.setItem("mirmir_deleted_dishes_v1", JSON.stringify(map)); } catch (e) {}
      DATA.menu.splice(idx, 1);
      window.renderUnifiedSystemHub();
      window.renderDishes();
      window.renderHeroRightColumn();
      window.renderCategoryShowcaseAndRail();
    };
    window.restoreAllDeletedDishes = function() {
      if (!confirm("Восстановить все ранее удалённые блюда?")) return;
      try { localStorage.removeItem("mirmir_deleted_dishes_v1"); } catch (e) {}
      location.reload();
    };

    function loadCustomAddedDishes() {
      try { return JSON.parse(localStorage.getItem("mirmir_custom_dishes_v1") || "[]"); } catch (e) { return []; }
    }
    function syncMenuWithCustomAndDeleted() {
      if (!DATA.menu) DATA.menu = [];
      loadCustomAddedDishes().forEach(cd => {
        if (cd && cd.name && !DATA.menu.some(m => m.id === cd.id || m.name === cd.name)) {
          DATA.menu.unshift(cd);
        }
      });
      const delMap = window.getDeletedDishesMap();
      DATA.menu = DATA.menu.filter(d => !delMap[d.name]);

      const edits = window.getDishEditsMap();
      DATA.menu.forEach(d => {
        const key = d.id || d.name;
        const ed = edits[key] || edits[d.name];
        if (ed) {
          if (ed.name) d.name = ed.name;
          if (ed.category) d.category = ed.category;
          if (ed.weight !== undefined) d.weight = ed.weight;
          if (ed.desc !== undefined) d.desc = ed.desc;
          if (ed.price !== undefined && !isNaN(Number(ed.price))) {
            const np = Number(ed.price);
            d.price = np;
            if (d.sizes && d.sizes.length) d.sizes[0].price = np;
          }
          if (ed.photo) {
            d.photo = ed.photo;
            d.photo_type = "real";
            d.is_manual_override = true;
          }
        }
        const ph = String(d.photo || "");
        if (ph.includes("macro_mushrooms_raw") || ph.includes("macro_rice_noodles") || ph.includes("ai_v") || ph.includes("ingr_")) {
          d.photo = VERIFIED_CATEGORY_PHOTOS[d.category] || "img/vk_5128_1.jpg";
        }
      });
    }

    // 3. Чистый лайтбокс (центрированный заголовок, Escape)
    window.closeSuperZoom = function() {
      const lb = document.getElementById("super-zoom-lightbox");
      if (lb) {
        lb.classList.add("hidden");
        lb.classList.remove("flex");
      }
    };

    window.openSuperZoom = function(src, title) {
      if (!src) return;
      try { history.pushState({ guard: "zoom" }, ""); } catch (e) {}
      let lb = document.getElementById("super-zoom-lightbox");
      if (!lb) {
        lb = document.createElement("div");
        lb.id = "super-zoom-lightbox";
        document.body.appendChild(lb);
      }
      lb.className = "fixed inset-0 z-[260] bg-black/88 backdrop-blur-md flex flex-col items-center justify-center p-4";
      lb.onclick = function(ev) { if (ev.target === lb) window.closeSuperZoom(); };
      lb.innerHTML =
        '<div class="relative max-w-4xl w-full flex flex-col items-center gap-3" onclick="event.stopPropagation()">' +
          '<div class="relative w-full flex items-center justify-center px-11 min-h-[36px]">' +
            '<h3 class="text-center text-base sm:text-xl font-semibold text-[#F2B880] leading-snug">' + esc(title || "Фотография") + '</h3>' +
            '<button type="button" onclick="window.closeSuperZoom()" title="Закрыть (Esc)" class="absolute right-0 top-1/2 -translate-y-1/2 w-9 h-9 rounded-full bg-white/15 hover:bg-[#D48238] text-white border border-white/25 flex items-center justify-center text-base font-bold cursor-pointer transition">✕</button>' +
          '</div>' +
          '<div class="relative flex items-center justify-center max-w-full">' +
            '<img src="' + esc(src) + '" alt="' + esc(title || "") + '" class="max-h-[76vh] max-w-[92vw] rounded-2xl object-contain shadow-2xl border border-white/15 bg-black/40">' +
          '</div>' +
          '<div class="px-3.5 py-1 rounded-full bg-black/60 text-stone-300 border border-white/10 text-[11px] font-medium">🍽️ Подача блюд может отличаться от фотографии</div>' +
        '</div>';
    };

    // 4. Расширенный слайдер интерьера (+ новые фото зала, магазина и доски) и управляемые таймеры
    let _interiorTimer = null, _interiorPaused = false;
    let _carousel3DTimer = null, _carousel3DPaused = false;
    let _specialsTimer = null, _specialsPaused = false;

    window.getInteriorSlidesList = function() {
      const ex = (DATA && DATA.extra_photos) ? DATA.extra_photos : {};
      const slides = [
        { src: "img/ymap_org_0.jpg", title: "🏛️ Исторический кирпичный свод и уютный зал", tag: "Интерьер зала" },
        { src: "img/ymap_org_1.jpg", title: "🕊️ Фирменная кованая вывеска с белой Голубкой мира", tag: "Экстерьер у входа" },
        { src: "img/vk_5068_0.jpg", title: "🛋️ Изумрудный велюровый диван, живой кирпич и картины", tag: "Атмосфера «Мир Мир»" }
      ];
      if (ex.shelf) slides.push({ src: ex.shelf, title: "🪴 Уютный уголок с поющей чашей, пледами и зеленью", tag: "Детали зала" });
      if (ex.corridor) slides.push({ src: ex.corridor, title: "🕯️ Арочный проход в старинной кирпичной кладке", tag: "Исторический зал" });
      if (ex.shop_corner) slides.push({ src: ex.shop_corner, title: "🛍️ Живой магазинчик: домашний тофу, хлеб и микрозелень", tag: "Магазинчик кафе" });
      if (ex.board) slides.push({ src: ex.board, title: "🎨 Стена друзей, рисунков и творчества гостей «Мир Мир»", tag: "Комьюнити" });
      slides.push({ src: "img/vk_5122_0.jpg", title: "🍵 Вечерние чаепития при свечах и редкий китайский чай", tag: "Чайная культура" });
      slides.push({ src: "img/vk_5134_0.jpg", title: "🌿 Уютное зелёное пространство для встреч и общения", tag: "Интерьер кафе" });
      return slides;
    };

    const _baseRenderInterior = window.renderInteriorSlideState;
    window.renderInteriorSlideState = function() {
      if (_baseRenderInterior) _baseRenderInterior();
      const imgEl = document.getElementById("hero-interior-slide-img");
      if (imgEl && imgEl.parentElement) {
        imgEl.parentElement.style.height = "300px";
        imgEl.parentElement.style.minHeight = "300px";
        const slides = window.getInteriorSlidesList();
        const safeIdx = (typeof curInteriorSlide !== "undefined" ? curInteriorSlide : 0) % slides.length;
        const activeSlide = slides[safeIdx] || slides[0];
        const bgDiv = imgEl.parentElement.querySelector(".mirmir-nocrop-bg");
        if (bgDiv && activeSlide) {
          bgDiv.style.backgroundImage = 'url("' + activeSlide.src + '")';
        }
        setTimeout(() => { window.applyNoCropAmbientPhotos(); }, 120);
      }
    };

    window.resetInteriorTimer = function() {
      if (_interiorTimer) clearInterval(_interiorTimer);
      _interiorTimer = setInterval(() => {
        if (!_interiorPaused) window.stepInteriorSlide(1, true);
      }, 4800);
    };

    if (typeof window.stepInteriorSlide === "function" && !window.stepInteriorSlide._v13Managed) {
      const _origStepInterior = window.stepInteriorSlide;
      window.stepInteriorSlide = function(delta, isAuto) {
        _origStepInterior(delta);
        window.renderInteriorSlideState();
        if (!isAuto) {
          window.hapticTick(8);
          window.resetInteriorTimer();
        }
      };
      window.stepInteriorSlide._v13Managed = true;
    }

    window.reset3DTimer = function() {
      if (_carousel3DTimer) clearInterval(_carousel3DTimer);
      _carousel3DTimer = setInterval(() => {
        if (!_carousel3DPaused) window.step3DCarousel(1, true);
      }, 5000);
    };

    if (typeof window.step3DCarousel === "function" && !window.step3DCarousel._v13Managed) {
      const _origStep3D = window.step3DCarousel;
      window.step3DCarousel = function(delta, isAuto) {
        _origStep3D(delta);
        if (!isAuto) {
          window.hapticTick(8);
          window.reset3DTimer();
        }
      };
      window.step3DCarousel._v13Managed = true;
    }

    window.resetSpecialsTimer = function() {
      if (_specialsTimer) clearInterval(_specialsTimer);
      _specialsTimer = setInterval(() => {
        if (!_specialsPaused) window.stepRightSpecialsPair(1, true);
      }, 5400);
    };

    function bindHoverPauseHandlers() {
      const intImg = document.getElementById("hero-interior-slide-img");
      const intWrap = intImg ? intImg.parentElement : null;
      if (intWrap && !intWrap.dataset.v13HoverBound) {
        intWrap.dataset.v13HoverBound = "1";
        intWrap.addEventListener("mouseenter", () => { _interiorPaused = true; });
        intWrap.addEventListener("mouseleave", () => { _interiorPaused = false; });
        intWrap.addEventListener("touchstart", () => { _interiorPaused = true; }, { passive: true });
        intWrap.addEventListener("touchend", () => { setTimeout(() => { _interiorPaused = false; }, 2000); }, { passive: true });
      }

      const stage3d = document.getElementById("stage-3d-box");
      const stageWrap = stage3d ? (stage3d.parentElement || stage3d) : null;
      if (stageWrap && !stageWrap.dataset.v13HoverBound) {
        stageWrap.dataset.v13HoverBound = "1";
        stageWrap.addEventListener("mouseenter", () => { _carousel3DPaused = true; });
        stageWrap.addEventListener("mouseleave", () => { _carousel3DPaused = false; });
        stageWrap.addEventListener("touchstart", () => { _carousel3DPaused = true; }, { passive: true });
        stageWrap.addEventListener("touchend", () => { setTimeout(() => { _carousel3DPaused = false; }, 2000); }, { passive: true });
      }

      if (stage3d && !stage3d.dataset.v13ZoomBound) {
        stage3d.dataset.v13ZoomBound = "1";
        stage3d.classList.add("overflow-hidden", "mb-3", "rounded-2xl");
        stage3d.addEventListener("click", function(ev) {
          if (ev.target.closest("button")) return;
          const img = ev.target.tagName === "IMG" ? ev.target : (ev.target.closest("[onclick]") ? ev.target.closest("[onclick]").querySelector("img") : null);
          if (img && img.getAttribute("src")) {
            ev.preventDefault();
            ev.stopPropagation();
            window.hapticTick(8);
            window.openSuperZoom(img.getAttribute("src"), "Бланк меню зала «Мир Мир»");
          }
        }, true);

        if (!document.getElementById("v12-3d-open-menu-bar")) {
          const bar = document.createElement("div");
          bar.id = "v12-3d-open-menu-bar";
          bar.className = "relative z-20 flex items-center justify-between gap-2 pt-2 pb-1 px-1.5 border-t border-white/10";
          bar.innerHTML =
            '<span class="text-[11px] text-stone-200 font-medium leading-tight">Нажмите на лист для увеличения</span>' +
            '<button type="button" onclick="window.hapticTick(10);openMenu(\'Все\')" class="px-3 py-1.5 rounded-lg bg-[#D48238] hover:opacity-95 text-white text-[11px] font-bold cursor-pointer transition whitespace-nowrap flex-shrink-0 shadow">📖 Всё меню</button>';
          stage3d.insertAdjacentElement("afterend", bar);
        }
      }

      const spRows = document.getElementById("hero-specials-3rows");
      const spWrap = spRows ? spRows.parentElement : null;
      if (spWrap && !spWrap.dataset.v13HoverBound) {
        spWrap.dataset.v13HoverBound = "1";
        spWrap.addEventListener("mouseenter", () => { _specialsPaused = true; });
        spWrap.addEventListener("mouseleave", () => { _specialsPaused = false; });
        spWrap.addEventListener("touchstart", () => { _specialsPaused = true; }, { passive: true });
        spWrap.addEventListener("touchend", () => { setTimeout(() => { _specialsPaused = false; }, 2200); }, { passive: true });
      }
    }

    // 5. Живая лента категорий (стрелки ‹ › + динамическая заливка + кивок каждые 6 сек)
    let _catsHover = false;
    let _catsManualPauseUntil = 0;
    let _catsAutoNudging = false;
    let _catsNudgeTimer = null;

    window.updateCatsScrollHints = function() {
      const rail = document.getElementById("v10-quick-cats-strip");
      const btnL = document.getElementById("v13-cats-left");
      const btnR = document.getElementById("v13-cats-right");
      if (!rail || !btnL || !btnR) return;
      const maxS = rail.scrollWidth - rail.clientWidth;
      const canL = rail.scrollLeft > 8;
      const canR = maxS - rail.scrollLeft > 8;
      btnL.style.opacity = canL ? "1" : "0";
      btnL.style.pointerEvents = canL ? "auto" : "none";
      btnR.style.opacity = canR ? "1" : "0";
      btnR.style.pointerEvents = canR ? "auto" : "none";
    };

    window.scrollCatsStrip = function(dir) {
      const rail = document.getElementById("v10-quick-cats-strip");
      if (!rail) return;
      window.hapticTick(8);
      _catsManualPauseUntil = Date.now() + 8000;
      rail.scrollBy({ left: dir * 210, behavior: "smooth" });
      setTimeout(window.updateCatsScrollHints, 320);
    };

    function startCatsIdleNudge() {
      if (_catsNudgeTimer) clearInterval(_catsNudgeTimer);
      _catsNudgeTimer = setInterval(() => {
        const rail = document.getElementById("v10-quick-cats-strip");
        if (!rail || _catsHover || Date.now() < _catsManualPauseUntil) return;
        const maxS = rail.scrollWidth - rail.clientWidth;
        if (maxS < 16) return;
        const delta = (rail.scrollLeft < maxS - 28) ? 26 : -26;
        _catsAutoNudging = true;
        rail.scrollBy({ left: delta, behavior: "smooth" });
        setTimeout(() => {
          if (!_catsHover && Date.now() >= _catsManualPauseUntil) {
            rail.scrollBy({ left: -delta, behavior: "smooth" });
          }
          setTimeout(() => {
            _catsAutoNudging = false;
            window.updateCatsScrollHints();
          }, 420);
        }, 680);
      }, 6000);
    }

    window.renderCategoryShowcaseAndRail = function() {
      syncMenuWithCustomAndDeleted();
      const cats = Array.from(new Set((DATA.menu || []).map(d => d.category)));
      const rail = document.getElementById("v10-quick-cats-strip");
      if (rail) {
        rail.innerHTML =
          '<button type="button" onclick="window.hapticTick(8);openMenu(\'Все\')" class="h-8 px-3 rounded-full bg-[#2E3D28] text-[#F2B880] text-xs font-semibold whitespace-nowrap inline-flex items-center flex-shrink-0 cursor-pointer shadow-xs">📖 Все блюда (' + DATA.menu.length + ')</button>' +
          cats.map((c, idxC) =>
            '<button type="button" onclick="window.hapticTick(8);openMenu(\'' + escJs(c) + '\')" style="animation-delay:' + ((idxC % 6) * 0.35).toFixed(2) + 's" class="mirmir-cat-pill-dyn h-8 px-3 rounded-full text-[#2E3D28] border text-xs font-semibold whitespace-nowrap inline-flex items-center flex-shrink-0 cursor-pointer transition">' + esc(c) + '</button>'
          ).join("");

        if (!rail.dataset.v13Bound) {
          rail.dataset.v13Bound = "1";
          rail.addEventListener("mouseenter", () => { _catsHover = true; });
          rail.addEventListener("mouseleave", () => { _catsHover = false; });
          rail.addEventListener("touchstart", () => { _catsHover = true; _catsManualPauseUntil = Date.now() + 8000; }, { passive: true });
          rail.addEventListener("touchend", () => { setTimeout(() => { _catsHover = false; }, 1500); }, { passive: true });
          rail.addEventListener("scroll", () => {
            if (!_catsAutoNudging) _catsManualPauseUntil = Date.now() + 7000;
            window.updateCatsScrollHints();
          }, { passive: true });
          window.addEventListener("resize", window.updateCatsScrollHints);
        }
        setTimeout(window.updateCatsScrollHints, 120);
        startCatsIdleNudge();
      }

      const grid = document.getElementById("cat-showcase-grid");
      if (grid) {
        grid.className = "grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4 mt-3";
        grid.innerHTML = cats.filter(c => c !== "Дополнительно").slice(0, 9).map(c => {
          const items = DATA.menu.filter(d => d.category === c);
          const photo = VERIFIED_CATEGORY_PHOTOS[c] || (items[0] ? items[0].photo : "img/vk_5085_1.jpg");
          return '<div onclick="window.hapticTick(8);openMenu(\'' + escJs(c) + '\')" class="zoom-card bg-[#FFFDF9] rounded-3xl p-3 border border-[#556432]/25 shadow-sm flex flex-col justify-between gap-2.5 cursor-pointer">' +
            '<div class="relative h-44 rounded-2xl overflow-hidden bg-[#1D2918]">' +
              '<img src="' + esc(photo) + '" alt="' + esc(c) + '" class="w-full h-full">' +
              '<div class="absolute inset-0 bg-gradient-to-t from-black/80 via-black/15 to-transparent pointer-events-none"></div>' +
              '<div class="absolute bottom-2.5 left-3 right-3 flex items-end justify-between gap-2 pointer-events-none">' +
                '<h3 class="text-lg font-bold text-white leading-tight">' + esc(c) + '</h3>' +
                '<span class="px-2 py-0.5 rounded-full bg-[#D48238] text-white text-[10px] font-bold whitespace-nowrap">' + items.length + ' поз.</span>' +
              '</div>' +
            '</div>' +
            '<button type="button" class="w-full py-2 rounded-xl bg-[#556432] hover:bg-[#2E3D28] text-white font-semibold text-xs cursor-pointer transition">📖 Открыть раздел</button>' +
          '</div>';
        }).join("");
      }
      window.applyNoCropAmbientPhotos();
    };

    // 6. Правая колонка Hero: 3D-карусель + 2 карточки сезонных спешлов
    window.rightSpecialsPairIdx = 0;
    window.stepRightSpecialsPair = function(delta, isAuto) {
      const specials = (DATA.menu || []).filter(d => d.category === "Сезонные спешлы от Шефа");
      const maxPairs = Math.max(1, Math.ceil(specials.length / 2));
      window.rightSpecialsPairIdx = (window.rightSpecialsPairIdx + delta + maxPairs) % maxPairs;
      window.renderRightTwoPictureFields();
      if (!isAuto) {
        window.hapticTick(8);
        window.resetSpecialsTimer();
      }
    };

    window.renderRightTwoPictureFields = function() {
      const rowsBox = document.getElementById("hero-specials-3rows");
      if (!rowsBox) return;
      const boxWrapper = rowsBox.parentElement;
      if (boxWrapper) {
        const hdr = boxWrapper.querySelector(".flex.items-center.justify-between");
        if (hdr) {
          hdr.innerHTML =
            '<div class="flex items-center gap-1.5 min-w-0">' +
              '<span class="text-[10px] sm:text-[11px] font-bold uppercase tracking-wider text-[#F2B880] truncate">🔥 Сезонные спешлы</span>' +
              '<button type="button" onclick="stepRightSpecialsPair(-1)" class="w-6 h-6 rounded-full bg-white/15 hover:bg-[#D48238] text-white text-[10px] font-bold flex-shrink-0 cursor-pointer">◀</button>' +
              '<button type="button" onclick="stepRightSpecialsPair(1)" class="w-6 h-6 rounded-full bg-white/15 hover:bg-[#D48238] text-white text-[10px] font-bold flex-shrink-0 cursor-pointer">▶</button>' +
            '</div>' +
            '<button type="button" onclick="window.hapticTick(8);openMenu(\'Сезонные спешлы от Шефа\')" class="text-[11px] font-bold text-amber-300 hover:underline whitespace-nowrap flex-shrink-0 cursor-pointer">Все ➔</button>';
        }
      }
      const specials = (DATA.menu || []).filter(d => d.category === "Сезонные спешлы от Шефа");
      const start = (window.rightSpecialsPairIdx * 2) % Math.max(1, specials.length);
      const pair = [specials[start], specials[(start + 1) % specials.length]].filter(Boolean);

      rowsBox.innerHTML = '<div class="grid grid-cols-1 sm:grid-cols-2 gap-2.5">' + pair.map(d => {
        const idx = DATA.menu.indexOf(d);
        const pr = d.sizes ? d.sizes[0].price : d.price;
        return '<div onclick="openMenu(\'Сезонные спешлы от Шефа\')" class="zoom-card bg-[#FDF8F2] text-stone-900 rounded-2xl p-2.5 flex flex-col justify-between gap-2 cursor-pointer shadow-lg border-2 border-[#F2B880]/70">' +
          '<div class="relative h-32 sm:h-36 w-full rounded-xl overflow-hidden bg-[#1D2918]">' +
            '<img src="' + esc(d.photo) + '" onclick="event.stopPropagation();openSuperZoom(this.src, \'' + escJs(d.name) + '\')" class="w-full h-full cursor-zoom-in">' +
            '<span class="absolute top-1.5 left-1.5 px-2 py-0.5 rounded-md bg-black/75 text-[#F2B880] text-[9px] font-bold">' + esc(d.weight || "Хит шефа") + '</span>' +
            '<button type="button" title="Увеличить" onclick="event.stopPropagation();openSuperZoom(\'' + escJs(d.photo) + '\', \'' + escJs(d.name) + '\')" class="absolute bottom-1.5 right-1.5 w-7 h-7 rounded-full bg-black/75 hover:bg-[#D48238] text-white text-xs flex items-center justify-center cursor-pointer shadow">🔍</button>' +
          '</div>' +
          '<div class="space-y-1">' +
            '<div class="font-semibold text-sm text-[#2E3D28] leading-tight line-clamp-2">' + esc(d.name) + '</div>' +
            '<div class="flex items-center justify-between pt-1 border-t border-stone-200/80">' +
              '<strong class="text-sm font-bold text-[#D48238]">' + pr + ' ₽</strong>' +
              '<button type="button" onclick="event.stopPropagation();addToCart(' + idx + ',0)" class="px-2.5 py-1 rounded-lg bg-[#556432] hover:bg-[#2E3D28] text-white text-[10px] font-bold cursor-pointer shadow">+ В заказ</button>' +
            '</div>' +
          '</div>' +
        '</div>';
      }).join("") + '</div>';
      window.applyNoCropAmbientPhotos();
    };

    const _baseRenderHeroRight = window.renderHeroRightColumn;
    window.renderHeroRightColumn = function() {
      if (_baseRenderHeroRight) _baseRenderHeroRight();
      window.renderRightTwoPictureFields();
      const stage3d = document.getElementById("stage-3d-box");
      if (stage3d) {
        stage3d.style.height = "265px";
        stage3d.querySelectorAll("div, span").forEach(el => {
          if ((el.textContent || "").includes("Страница")) el.style.fontSize = "11px";
        });
      }
      bindHoverPauseHandlers();
    };

    // 7. Чистая живая Яндекс.Карта
    window.mapOverlaysVisible = true;
    window.toggleMapOverlays = function() {
      window.hapticTick(8);
      window.mapOverlaysVisible = !window.mapOverlaysVisible;
      const topInfo = document.getElementById("mirmir-map-top-info");
      const botCard = document.getElementById("mirmir-map-bottom-overlay");
      const btn = document.getElementById("mirmir-map-toggle-btn");
      if (topInfo) topInfo.classList.toggle("hidden", !window.mapOverlaysVisible);
      if (botCard) botCard.classList.toggle("hidden", !window.mapOverlaysVisible);
      if (btn) btn.textContent = window.mapOverlaysVisible ? "👁️ Скрыть" : "ℹ️ Инфо";
    };

    window.buildLiveMapWithOverlaysHtml = function() {
      return [
        '<div id="mirmir-live-map-wrap" class="lg:col-span-7 lg:col-start-6 lg:row-start-1 lg:row-span-2 rounded-2xl overflow-hidden border border-[#F2B880]/40 bg-[#1B2616]/85 relative shadow-2xl flex flex-col">',
        '  <div class="relative w-full h-[250px] sm:h-[300px] lg:h-full lg:min-h-[410px] overflow-hidden bg-[#162012]">',
        '    <iframe',
        '      src="https://yandex.ru/map-widget/v1/?ll=43.990383%2C56.322355&z=17&pt=43.990383,56.322355,pm2gnm"',
        '      class="absolute top-0 left-0 w-full h-[calc(100%+125px)] border-0 z-0"',
        '      allowfullscreen loading="lazy" title="Карта проезда Мир Мир Ильинская 45">',
        '    </iframe>',
        '    <div class="absolute top-2.5 left-2.5 right-2.5 z-10 pointer-events-none flex items-start justify-between gap-2">',
        '      <div id="mirmir-map-top-info" class="pointer-events-auto bg-[#1B2616]/85 backdrop-blur-md border border-[#F2B880]/45 rounded-xl px-2.5 py-1.5 shadow-xl max-w-[68%] sm:max-w-[74%]">',
        '        <div class="flex items-center gap-1.5 flex-wrap">',
        '          <span class="px-1.5 py-0.5 rounded-full bg-[#556432]/90 text-[#FFFDF9] text-[8px] sm:text-[9px] font-bold uppercase tracking-wider">🗺️ На карте</span>',
        '          <span class="hidden sm:inline text-[10px] font-mono text-[#F2B880] font-semibold">56.322355, 43.990383</span>',
        '        </div>',
        '        <div class="text-sm sm:text-base font-bold text-white leading-tight mt-0.5 truncate">ул. Ильинская, 45</div>',
        '        <div class="hidden sm:block text-[10px] text-stone-200">5 минут пешком от ул. Большой Покровской</div>',
        '      </div>',
        '      <div class="pointer-events-auto flex items-center gap-1.5 flex-shrink-0">',
        '        <button id="mirmir-map-toggle-btn" type="button" onclick="window.toggleMapOverlays()"',
        '          class="px-2.5 py-1.5 rounded-xl bg-[#1B2616]/85 hover:bg-[#D48238]/90 backdrop-blur-md text-[#F2B880] hover:text-white border border-[#F2B880]/45 text-[10px] font-bold cursor-pointer shadow-lg transition whitespace-nowrap">',
        '          👁️ Скрыть',
        '        </button>',
        '        <div class="w-9 h-9 rounded-full flex-shrink-0 shadow-lg hidden sm:block" data-dove-holder></div>',
        '      </div>',
        '    </div>',
        '  </div>',
        '  <div id="mirmir-map-bottom-overlay" class="relative lg:absolute lg:bottom-0 lg:left-0 lg:right-0 z-10 pointer-events-auto bg-[#1B2616]/92 lg:bg-[#1B2616]/85 backdrop-blur-md border-t border-white/15 p-2.5 sm:p-3 space-y-2">',
        '    <div class="grid grid-cols-1 sm:grid-cols-3 gap-1.5 text-[10px] sm:text-[11px] leading-snug">',
        '      <div class="bg-white/5 rounded-lg px-2.5 py-1.5 border border-white/10">',
        '        <span class="text-[#F2B880] font-bold sm:block">🚶 Пешком: </span>',
        '        <span class="text-stone-200">5 мин от Б. Покровской и м. Горьковская.</span>',
        '      </div>',
        '      <div class="bg-white/5 rounded-lg px-2.5 py-1.5 border border-white/10">',
        '        <span class="text-[#F2B880] font-bold sm:block">🏛️ Вход: </span>',
        '        <span class="text-stone-200">дом № 45, кованая вывеска с голубкой.</span>',
        '      </div>',
        '      <div class="bg-white/5 rounded-lg px-2.5 py-1.5 border border-white/10">',
        '        <span class="text-[#F2B880] font-bold sm:block">🅿️ Парковка: </span>',
        '        <span class="text-stone-200">карманы вдоль Ильинской и Сергиевской.</span>',
        '      </div>',
        '    </div>',
        '    <div class="grid grid-cols-2 sm:flex sm:items-center sm:justify-between gap-2">',
        '      <div class="col-span-2 grid grid-cols-2 sm:flex items-center gap-1.5">',
        '        <a href="https://yandex.ru/maps/org/mir_mir/7309581265/" target="_blank" class="py-1.5 px-3 rounded-xl bg-[#D48238]/85 hover:bg-[#D48238] backdrop-blur-sm border border-[#F2B880]/40 text-white font-bold text-[11px] text-center whitespace-nowrap shadow cursor-pointer transition">🗺️ Карты ↗</a>',
        '        <a href="https://yandex.ru/maps/?rtext=~56.322355,43.990383&rtt=auto" target="_blank" class="py-1.5 px-3 rounded-xl bg-white/10 hover:bg-[#556432]/90 backdrop-blur-sm border border-white/20 text-[#FFFDF9] font-bold text-[11px] text-center whitespace-nowrap cursor-pointer transition">🧭 Маршрут ↗</a>',
        '      </div>',
        '      <span class="text-[10px] text-stone-300/80 font-medium hidden lg:inline">«Скрыть» открывает всю карту</span>',
        '    </div>',
        '  </div>',
        '</div>'
      ].join("");
    };

    // 8. Гротескные стили, живая лента категорий, баннеры Магазина/Радио, чистый футер
    function injectAtmosphereModalBanners() {
      const ex = (DATA && DATA.extra_photos) ? DATA.extra_photos : {};
      const shopGrid = document.getElementById("cafe-shop-grid");
      if (shopGrid && ex.shop_corner && !document.getElementById("v13-shop-banner")) {
        const bn = document.createElement("div");
        bn.id = "v13-shop-banner";
        bn.className = "mb-3 rounded-2xl overflow-hidden border border-[#556432]/30 bg-[#1F2B1A] grid grid-cols-1 sm:grid-cols-12 items-stretch shadow-sm";
        bn.innerHTML =
          '<div class="sm:col-span-7 relative h-36 sm:h-40 overflow-hidden bg-[#1D2918]">' +
            '<img src="' + esc(ex.shop_corner) + '" onclick="openSuperZoom(this.src, \'Живой магазинчик кафе Мир Мир\')" class="w-full h-full object-cover cursor-zoom-in">' +
          '</div>' +
          '<div class="sm:col-span-5 p-3 sm:p-4 text-[#FFFDF9] flex flex-col justify-center gap-1.5">' +
            '<span class="text-[10px] font-bold uppercase tracking-wider text-[#F2B880]">🛍️ Живая витрина в зале</span>' +
            '<div class="text-sm sm:text-base font-bold leading-snug">Домашний тофу, крафтовый хлеб, ореховое молоко и микрозелень</div>' +
            (ex.shop_microgreens ? '<button type="button" onclick="openSuperZoom(\'' + escJs(ex.shop_microgreens) + '\', \'Полки с чаем, урбечем и микрозеленью\')" class="self-start mt-1 px-2.5 py-1 rounded-lg bg-white/10 hover:bg-[#D48238] text-[#F2B880] hover:text-white text-[10px] font-bold cursor-pointer transition">📸 Посмотреть полки крупно</button>' : '') +
          '</div>';
        shopGrid.parentElement.insertBefore(bn, shopGrid);
      }

      const radioModal = document.getElementById("radio-selector-modal");
      const radioCard = radioModal ? radioModal.firstElementChild : null;
      if (radioCard && ex.shelf && !document.getElementById("v13-radio-banner")) {
        const hdr = radioCard.firstElementChild;
        if (hdr) {
          const rb = document.createElement("div");
          rb.id = "v13-radio-banner";
          rb.className = "mx-4 mt-3 rounded-2xl overflow-hidden h-28 relative border border-[#556432]/25";
          rb.innerHTML =
            '<img src="' + esc(ex.shelf) + '" class="w-full h-full object-cover">' +
            '<div class="absolute inset-0 bg-gradient-to-t from-black/75 via-black/20 to-transparent flex items-end p-2.5">' +
              '<span class="text-[11px] font-semibold text-[#F2B880]">🎶 Атмосфера зала «Мир Мир» для спокойного чаепития</span>' +
            '</div>';
          hdr.insertAdjacentElement("afterend", rb);
        }
      }
    }

    function applyV13CleanLayout() {
      if (!document.getElementById("mirmir-v13-styles")) {
        const st = document.createElement("style");
        st.id = "mirmir-v13-styles";
        st.textContent = `
          html, body { min-height: auto !important; height: auto !important; }
          body, h1, h2, h3, h4, h5, h6, .font-serif {
            font-family: 'Plus Jakarta Sans', system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif !important;
          }
          h1, h2, h3, h4, .font-serif {
            letter-spacing: -0.02em;
            font-weight: 700 !important;
          }
          header { display: none !important; }
          main.max-w-7xl, footer.max-w-7xl { max-width: 1320px !important; width: 100% !important; }
          main.max-w-7xl { padding-top: 12px !important; padding-bottom: 28px !important; }
          #hero-work-badges, #hero-work-badge { display: none !important; }
          #cart-modal, #cart-drawer { z-index: 210 !important; }

          body.hub-modal-open #lc-main-toggle-fab { display: none !important; }

          /* Плавная динамическая заливка кнопок категорий */
          @keyframes mirmirCatBreathe {
            0%, 100% { background-color: #FFFFFF; border-color: #D6D3D1; }
            50% { background-color: #EBF4E3; border-color: #A5BD93; }
          }
          .mirmir-cat-pill-dyn {
            background-color: #FFFFFF;
            border-color: #D6D3D1;
            animation: mirmirCatBreathe 5.6s ease-in-out infinite;
          }
          .mirmir-cat-pill-dyn:hover {
            animation: none !important;
            background-color: #FEF3C7 !important;
            border-color: #D48238 !important;
          }

          /* Микро-импульс счётчика корзины */
          @keyframes v13CartPop {
            0% { transform: scale(1); }
            45% { transform: scale(1.22); }
            100% { transform: scale(1); }
          }
          .v13-cart-pop { animation: v13CartPop 0.28s ease; }

          /* Защита шапок модалок от наезда ✕ */
          #menu-modal > div > div:first-child,
          #cafe-shop-modal > div > div:first-child,
          #unified-system-hub > div > div:first-child {
            padding-right: 52px !important;
            flex-shrink: 0 !important;
          }

          #menu-cat-tabs {
            flex-shrink: 0 !important;
            min-height: 46px !important;
            display: flex !important;
            align-items: center !important;
          }

          @media (max-width: 640px) {
            #unified-system-hub > div > div:first-child {
              padding: 10px 48px 10px 12px !important;
              gap: 8px !important;
            }
            #unified-system-hub > div > div:first-child h2,
            #unified-system-hub > div > div:first-child h3 {
              font-size: 15px !important;
              line-height: 1.2 !important;
            }
            #unified-system-hub > div > div:first-child p,
            #unified-system-hub > div > div:first-child [class*="uppercase"] {
              display: none !important;
            }
            #cafe-shop-modal > div > div:first-child {
              padding: 12px 50px 12px 14px !important;
            }
            #cafe-shop-modal > div > div:first-child h2,
            #cafe-shop-modal > div > div:first-child h3 {
              font-size: 18px !important;
              line-height: 1.2 !important;
            }
          }

          #hub-top-tabs, #unified-hub-tabs {
            display: flex !important;
            flex-wrap: nowrap !important;
            overflow-x: auto !important;
            gap: 6px !important;
            padding-bottom: 2px !important;
            -webkit-overflow-scrolling: touch;
          }
          #hub-top-tabs > button, #unified-hub-tabs > button {
            white-space: nowrap !important;
            flex-shrink: 0 !important;
          }

          #bowl-modal button, #bowl-modal label {
            min-height: 36px;
            display: inline-flex;
            align-items: center;
            justify-content: center;
            line-height: 1.2 !important;
          }

          body:not(.disable-card-zoom) .zoom-card {
            transition: transform 0.22s ease, box-shadow 0.22s ease !important;
          }
          body:not(.disable-card-zoom) .zoom-card:hover {
            transform: translateY(-3px) !important;
            box-shadow: 0 12px 24px rgba(0, 0, 0, 0.14) !important;
          }
          .v10-top-right-close {
            position: absolute !important; top: 10px !important; right: 10px !important; z-index: 95 !important;
            width: 34px !important; height: 34px !important; border-radius: 9999px !important;
            background: rgba(20, 28, 17, 0.92) !important; color: #FFFDF9 !important;
            border: 1.5px solid rgba(242, 184, 128, 0.7) !important;
            display: inline-flex !important; align-items: center !important; justify-content: center !important;
            font-size: 16px !important; font-weight: 700 !important; cursor: pointer !important;
          }
          .v10-top-right-close:hover { background: #D48238 !important; color: #fff !important; }
        `;
        document.head.appendChild(st);
      }

      const mainEl = document.querySelector("main");
      if (mainEl && !document.getElementById("v10-main-topbar")) {
        const hr = new Date().getHours();
        const isOpen = hr >= 12 && hr < 21;
        const statusHtml = isOpen
          ? '<span class="px-2 py-0.5 rounded-full bg-emerald-700 text-white text-[10px] font-bold whitespace-nowrap">🟢 До 21:00</span>'
          : '<span class="px-2 py-0.5 rounded-full bg-rose-700 text-white text-[10px] font-bold whitespace-nowrap">🔴 До 12:00</span>';

        const topBar = document.createElement("section");
        topBar.id = "v10-main-topbar";
        topBar.className = "bg-[#FFFDF9]/95 backdrop-blur-sm rounded-2xl sm:rounded-3xl p-2.5 sm:p-4 border border-[#556432]/25 shadow-sm space-y-2 mb-3";
        topBar.innerHTML =
          '<div class="flex flex-col lg:flex-row lg:items-center lg:justify-between gap-2">' +
            '<div class="flex items-center gap-2 min-w-0">' +
              '<div class="w-9 h-9 sm:w-11 sm:h-11 rounded-full flex-shrink-0 shadow-xs cursor-pointer" data-dove-holder></div>' +
              '<div class="min-w-0 flex-1 space-y-0.5">' +
                '<div class="flex items-baseline flex-wrap gap-x-2">' +
                  '<span class="text-xl sm:text-2xl font-bold text-[#1F2B1A] leading-none tracking-tight">Мир Мир</span>' +
                  '<a href="https://yandex.ru/maps/org/mir_mir/7309581265/" target="_blank" class="text-[11px] sm:text-xs font-semibold text-[#556432] hover:underline whitespace-nowrap">📍 Ильинская, 45</a>' +
                '</div>' +
                '<div class="flex items-center flex-wrap gap-1">' +
                  statusHtml +
                  '<span class="px-2 py-0.5 rounded-full bg-[#D48238]/90 text-white text-[10px] font-bold whitespace-nowrap">🔥 −30% (12–16)</span>' +
                '</div>' +
              '</div>' +
            '</div>' +
            '<div class="flex items-center gap-1.5 sm:gap-2 w-full lg:w-auto">' +
              '<button type="button" onclick="window.hapticTick(8);openMenu(\'Все\')" class="flex-1 lg:flex-none py-1.5 sm:py-2 px-2 sm:px-4 rounded-xl bg-[#D48238] hover:opacity-95 text-white font-bold text-[11px] sm:text-sm flex items-center justify-center gap-1 cursor-pointer shadow-xs transition whitespace-nowrap">' +
                '<span>📖</span><span><span class="hidden sm:inline">Открыть </span>Меню (' + DATA.menu.length + ')</span>' +
              '</button>' +
              '<button type="button" onclick="window.hapticTick(8);openCafeShopModal()" class="flex-1 lg:flex-none py-1.5 sm:py-2 px-2 sm:px-3.5 rounded-xl bg-[#556432]/90 hover:bg-[#2E3D28] text-white font-bold text-[11px] sm:text-sm flex items-center justify-center gap-1 cursor-pointer transition whitespace-nowrap">' +
                '<span>🛍️</span><span>Магазин<span class="hidden sm:inline"> кафе</span></span>' +
              '</button>' +
              '<button type="button" onclick="toggleCart()" class="flex-shrink-0 py-1.5 sm:py-2 px-2.5 sm:px-3.5 rounded-xl bg-[#2E3D28]/95 hover:bg-black text-[#F2B880] font-bold text-[11px] sm:text-sm flex items-center justify-center gap-1.5 cursor-pointer transition whitespace-nowrap">' +
                '<span>🛒</span><span class="hidden sm:inline">Корзина</span><span id="v10-main-cart-count" class="px-1.5 py-0.5 rounded-full bg-[#D48238] text-white text-[10px] leading-none font-bold">0</span>' +
              '</button>' +
            '</div>' +
          '</div>' +
          '<div id="v13-cats-shell" class="relative pt-1.5 border-t border-stone-200/70">' +
            '<button id="v13-cats-left" type="button" onclick="window.scrollCatsStrip(-1)" aria-label="Влево" ' +
              'class="absolute left-0 top-1.5 bottom-0 z-10 w-7 flex items-center justify-start pl-0.5 bg-gradient-to-r from-[#FFFDF9] via-[#FFFDF9]/90 to-transparent text-[#556432] hover:text-[#2E3D28] text-lg font-light transition-opacity duration-200 cursor-pointer" style="opacity:0;pointer-events:none;">‹</button>' +
            '<div id="v10-quick-cats-strip" class="flex items-center gap-1.5 overflow-x-auto no-scrollbar px-0.5 scroll-smooth"></div>' +
            '<button id="v13-cats-right" type="button" onclick="window.scrollCatsStrip(1)" aria-label="Вправо" ' +
              'class="absolute right-0 top-1.5 bottom-0 z-10 w-7 flex items-center justify-end pr-0.5 bg-gradient-to-l from-[#FFFDF9] via-[#FFFDF9]/90 to-transparent text-[#556432] hover:text-[#2E3D28] text-lg font-light transition-opacity duration-200 cursor-pointer" style="opacity:0;pointer-events:none;">›</button>' +
          '</div>';
        mainEl.insertBefore(topBar, mainEl.firstChild);
      }

      if (!document.getElementById("v10-floating-cart")) {
        const fl = document.createElement("button");
        fl.id = "v10-floating-cart";
        fl.type = "button";
        fl.setAttribute("onclick", "toggleCart()");
        fl.className = "hidden fixed bottom-4 left-4 z-[195] py-2.5 px-4 rounded-full bg-[#2E3D28]/95 backdrop-blur-md text-[#F2B880] border-2 border-[#F2B880]/60 font-bold text-xs items-center gap-2 shadow-2xl cursor-pointer";
        fl.innerHTML = '<span>🛒 Корзина</span><span id="v10-float-cart-count" class="px-2 py-0.5 rounded-full bg-[#D48238] text-white font-bold">0</span>';
        document.body.appendChild(fl);
      }

      const menuSearchInp = document.getElementById("menu-search-inp");
      if (menuSearchInp && menuSearchInp.parentElement && !document.getElementById("v11-menu-modal-cart-btn")) {
        const p = menuSearchInp.parentElement;
        p.classList.add("flex", "items-center", "gap-2");
        const cBtn = document.createElement("button");
        cBtn.id = "v11-menu-modal-cart-btn";
        cBtn.type = "button";
        cBtn.setAttribute("onclick", "toggleCart()");
        cBtn.className = "h-9 px-3 rounded-xl bg-[#D48238] hover:opacity-95 text-white font-bold text-xs inline-flex items-center gap-1.5 whitespace-nowrap cursor-pointer shadow flex-shrink-0";
        cBtn.innerHTML = '<span>🛒</span><span class="hidden sm:inline">Корзина</span><span id="v11-menu-cart-count" class="px-1.5 py-0.5 rounded-full bg-[#1F2B1A] text-[#F2B880] text-[10px] leading-none font-bold">0</span>';
        p.insertBefore(cBtn, menuSearchInp);
      }

      const shopModal = document.getElementById("cafe-shop-modal");
      if (shopModal) {
        shopModal.querySelectorAll("p, span").forEach(el => {
          if ((el.textContent || "").includes("Ильинская, 45")) el.style.whiteSpace = "nowrap";
        });
      }

      const heroLeft = document.getElementById("hero-left-col");
      if (heroLeft) {
        heroLeft.querySelectorAll("div").forEach(el => {
          const oc = el.getAttribute("onclick") || "";
          const txt = el.textContent || "";
          if ((oc.includes("Сезонные спешлы") || txt.includes("Смотреть 9 блюд")) && !el.querySelector("#hero-interior-slide-img")) {
            el.style.setProperty("display", "none", "important");
          }
        });
        heroLeft.querySelectorAll(".grid").forEach(g => {
          if (g.textContent.includes("Чай 300") && g.textContent.includes("Десерты без сахара")) {
            g.className = "relative z-10 grid grid-cols-1 sm:grid-cols-3 gap-2.5";
            Array.from(g.children).forEach(ch => {
              if ((ch.getAttribute("onclick") || "").includes("openBowlBuilder") || ch.textContent.includes("Собрать свой Боул")) {
                ch.style.setProperty("display", "none", "important");
              }
            });
          }
        });
      }

      document.querySelectorAll("main section").forEach(sec => {
        if (sec.id === "v10-main-topbar" || sec.id === "news-section-wrap") return;
        if (sec.querySelector("#hero-left-col, #hero-interior-slide-img, #stage-3d-box")) return;
        if (sec.textContent.includes("Нижний Новгород, ул. Ильинская, 45") && !sec.dataset.v13MapRebuilt) {
          sec.dataset.v13MapRebuilt = "1";
          const taxiUrl = "https://3.redirect.appmetrica.yandex.com/route?end-lat=56.322355&end-lon=43.990383&appmetrica_tracking_id=1178268795219780156";
          sec.className = "bg-[#23311E] text-[#FFFDF9] rounded-[28px] sm:rounded-[32px] p-4 sm:p-7 border-2 border-[#F2B880]/35 shadow-xl grid grid-cols-1 lg:grid-cols-12 gap-4 lg:gap-6 items-stretch mt-4 mb-4";
          sec.innerHTML =
            '<div class="lg:col-span-5 lg:col-start-1 lg:row-start-1 space-y-2.5">' +
              '<span class="inline-block px-2.5 py-0.5 rounded-full bg-white/10 text-[#F2B880] text-[10px] font-bold uppercase tracking-widest">📍 Ждём вас каждый день</span>' +
              '<h2 class="text-2xl sm:text-3xl font-bold text-white leading-tight">Нижний Новгород, ул. Ильинская, 45</h2>' +
              '<p class="text-xs sm:text-sm text-stone-200/90 leading-relaxed">Ежедневно с 12:00 до 21:00. По будням с 12:00 до 16:00 скидка −30% на Комбо-Ланч (Суп + Основное + Напиток).</p>' +
              '<div class="pt-0.5"><a href="tel:+79200282858" class="inline-flex items-center gap-1.5 text-sm sm:text-base font-bold text-[#F2B880] hover:underline">📞 +7 (920) 028-28-58</a></div>' +
            '</div>' +
            window.buildLiveMapWithOverlaysHtml() +
            '<div class="lg:col-span-5 lg:col-start-1 lg:row-start-2 lg:self-end pt-3 lg:pt-4 border-t border-white/15 space-y-2">' +
              '<div class="grid grid-cols-4 gap-1.5 sm:gap-2">' +
                '<button type="button" onclick="window.hapticTick(8);openBookTableModal()" class="py-2 px-1.5 rounded-xl bg-white/10 hover:bg-[#D48238]/85 backdrop-blur-md text-[#FFFDF9]/95 font-semibold text-[10px] sm:text-xs flex flex-col sm:flex-row items-center justify-center gap-0.5 sm:gap-1 cursor-pointer transition border border-white/15"><span>🪑</span><span>Бронь</span></button>' +
                '<a href="' + taxiUrl + '" target="_blank" class="py-2 px-1.5 rounded-xl bg-white/10 hover:bg-[#D48238]/85 backdrop-blur-md text-[#F2B880] hover:text-white font-semibold text-[10px] sm:text-xs flex flex-col sm:flex-row items-center justify-center gap-0.5 sm:gap-1 transition border border-white/15"><span>🚕</span><span>Такси</span></a>' +
                '<button type="button" onclick="window.hapticTick(8);openDeliveryModal()" class="py-2 px-1.5 rounded-xl bg-white/10 hover:bg-[#D48238]/85 backdrop-blur-md text-[#FFFDF9]/95 font-semibold text-[10px] sm:text-xs flex flex-col sm:flex-row items-center justify-center gap-0.5 sm:gap-1 cursor-pointer transition border border-white/15"><span>🛵</span><span>Доставка</span></button>' +
                '<button type="button" onclick="window.hapticTick(8);openRadioSelectorModal()" class="py-2 px-1.5 rounded-xl bg-white/10 hover:bg-[#D48238]/85 backdrop-blur-md text-[#FFFDF9]/95 font-semibold text-[10px] sm:text-xs flex flex-col sm:flex-row items-center justify-center gap-0.5 sm:gap-1 cursor-pointer transition border border-white/15"><span>📻</span><span>Радио</span></button>' +
              '</div>' +
              '<div class="grid grid-cols-3 gap-1.5">' +
                '<button disabled class="py-1 px-1.5 rounded-lg bg-white/5 text-white/50 font-semibold text-[9px] uppercase cursor-not-allowed border border-white/10 truncate" title="Раздел скоро откроется">👥 Команда</button>' +
                '<button disabled class="py-1 px-1.5 rounded-lg bg-white/5 text-white/50 font-semibold text-[9px] uppercase cursor-not-allowed border border-white/10 truncate" title="Раздел скоро откроется">🏛️ История</button>' +
                '<button disabled class="py-1 px-1.5 rounded-lg bg-white/5 text-white/50 font-semibold text-[9px] uppercase cursor-not-allowed border border-white/10 truncate" title="Раздел скоро откроется">🌿 Ценности</button>' +
              '</div>' +
            '</div>';
        }
      });

      // Подвязываем 3 клика на все логотипы (для возврата скрытой Шестерёнки с паролем)
      document.querySelectorAll("[data-dove-holder]").forEach(el => {
        if (!el.innerHTML.trim() && typeof SIGN_DOVE_SVG !== "undefined") el.innerHTML = SIGN_DOVE_SVG;
        if (!el.dataset.v13TapBound) {
          el.dataset.v13TapBound = "1";
          el.addEventListener("click", () => window.registerLogoAdminTap());
        }
      });

      window.applyAdminGearVisibility();
      injectAtmosphereModalBanners();

      [
        { id: "menu-modal", fn: "closeMenu()" },
        { id: "unified-system-hub", fn: "closeUnifiedSystemHub()" },
        { id: "bowl-modal", fn: "closeBowlBuilder()" },
        { id: "cafe-shop-modal", fn: "closeCafeShopModal()" },
        { id: "book-table-modal", fn: "closeBookTableModal()" },
        { id: "delivery-modal", fn: "document.getElementById('delivery-modal').classList.add('hidden')" },
        { id: "radio-selector-modal", fn: "document.getElementById('radio-selector-modal').classList.add('hidden')" },
        { id: "ready-gallery-popup", fn: "closeReadyGalleryPopup()" },
        { id: "master-prompt-modal", fn: "closeMasterPromptModal()" }
      ].forEach(cfg => {
        const m = document.getElementById(cfg.id);
        const card = m ? m.firstElementChild : null;
        if (!card) return;
        card.style.position = "relative";
        card.querySelectorAll("button").forEach(b => {
          if (b.textContent.trim() === "✕" && !b.classList.contains("v10-top-right-close")) b.style.display = "none";
        });
        if (!card.querySelector(".v10-top-right-close")) {
          const btn = document.createElement("button");
          btn.className = "v10-top-right-close";
          btn.setAttribute("onclick", cfg.fn);
          btn.innerHTML = "✕";
          card.appendChild(btn);
        }
      });
    }

    // 9. Лента новостей ВК + полное чтение поста прямо на сайте (ховер-превью на ПК + модалка)
    const NEWS_FALLBACKS = ["img/vk_5122_0.jpg", "img/vk_5068_0.jpg", "img/vk_5128_1.jpg", "img/vk_5134_0.jpg"];
    window.newsAutoScrollPaused = false;
    window.newsManualPauseUntil = 0;
    window.newsAutoScrollStarted = false;

    let _newsHoverOpenTimer = null;
    let _newsHoverCloseTimer = null;

    window.closeNewsHoverPop = function() {
      const pop = document.getElementById("mirmir-news-hover-pop");
      if (pop) pop.classList.add("hidden");
      window.newsAutoScrollPaused = false;
    };

    window.scheduleNewsHoverPop = function(ev, postIdx, cardEl) {
      if (!window.matchMedia || !window.matchMedia("(hover: hover) and (pointer: fine)").matches || window.innerWidth < 1024) return;
      if (_newsHoverCloseTimer) { clearTimeout(_newsHoverCloseTimer); _newsHoverCloseTimer = null; }
      if (_newsHoverOpenTimer) clearTimeout(_newsHoverOpenTimer);
      _newsHoverOpenTimer = setTimeout(() => {
        const p = window._renderedNewsPosts[postIdx];
        if (!p) return;
        let pop = document.getElementById("mirmir-news-hover-pop");
        if (!pop) {
          pop = document.createElement("div");
          pop.id = "mirmir-news-hover-pop";
          pop.className = "hidden fixed z-[240] w-[460px] max-w-[92vw] max-h-[72vh] overflow-y-auto bg-[#FFFDF9] rounded-3xl p-4 border-2 border-[#D48238] shadow-2xl space-y-2.5";
          pop.addEventListener("mouseenter", () => {
            if (_newsHoverCloseTimer) { clearTimeout(_newsHoverCloseTimer); _newsHoverCloseTimer = null; }
            window.newsAutoScrollPaused = true;
          });
          pop.addEventListener("mouseleave", () => {
            _newsHoverCloseTimer = setTimeout(window.closeNewsHoverPop, 180);
          });
          document.body.appendChild(pop);
        }
        const safeUrl = (p.vk_url && !p.vk_url.includes("-191992548")) ? p.vk_url : "https://vk.com/mirmir.cafe";
        const fullTxt = p.full_text || p.text || "";
        pop.innerHTML =
          '<div class="flex items-center justify-between gap-2 text-[11px] font-bold text-[#D48238]">' +
            '<span>📅 ' + esc(p.date || "Новость") + '</span>' +
            '<div class="flex items-center gap-2"><span>❤️ ' + esc(p.likes || 25) + '</span>' +
            '<button type="button" onclick="window.closeNewsHoverPop()" class="w-6 h-6 rounded-full bg-stone-200 hover:bg-[#D48238] hover:text-white text-stone-700 text-xs font-bold cursor-pointer">✕</button></div>' +
          '</div>' +
          '<h4 class="text-base font-bold text-[#1F2B1A] leading-snug">' + esc(p.title || "Новость «Мир Мир»") + '</h4>' +
          '<p class="text-xs sm:text-[13px] text-stone-800 leading-relaxed whitespace-pre-line">' + esc(fullTxt) + '</p>' +
          '<div class="pt-2 border-t border-stone-200 flex items-center justify-between gap-2">' +
            '<button type="button" onclick="window.closeNewsHoverPop();window.openNewsReaderModal(' + postIdx + ')" class="px-3 py-1.5 rounded-xl bg-[#2E3D28] hover:bg-[#D48238] text-[#F2B880] hover:text-white text-xs font-bold cursor-pointer transition">📖 Открыть пост с фото</button>' +
            '<a href="' + esc(safeUrl) + '" target="_blank" class="px-3 py-1.5 rounded-xl bg-[#0077FF] hover:bg-[#0055CC] text-white text-xs font-bold shadow">ВК ↗</a>' +
          '</div>';

        const r = cardEl.getBoundingClientRect();
        const popW = 460;
        let left = r.left + (r.width - popW) / 2;
        left = Math.max(16, Math.min(window.innerWidth - popW - 16, left));
        let top = r.top - 16;
        if (top + 380 > window.innerHeight) top = Math.max(16, window.innerHeight - 400);
        if (top < 16) top = 16;

        pop.style.left = Math.round(left) + "px";
        pop.style.top = Math.round(top) + "px";
        pop.classList.remove("hidden");
        window.newsAutoScrollPaused = true;
      }, 420);
    };

    window.cancelNewsHoverPop = function() {
      if (_newsHoverOpenTimer) { clearTimeout(_newsHoverOpenTimer); _newsHoverOpenTimer = null; }
      _newsHoverCloseTimer = setTimeout(window.closeNewsHoverPop, 180);
    };

    window.closeNewsReaderModal = function() {
      const m = document.getElementById("mirmir-news-reader-modal");
      if (m) { m.classList.add("hidden"); m.classList.remove("flex"); }
    };

    window.openNewsReaderModal = function(postIdx) {
      const p = window._renderedNewsPosts[postIdx];
      if (!p) return;
      window.closeNewsHoverPop();
      window.hapticTick(8);
      try { history.pushState({ guard: "news_reader" }, ""); } catch (e) {}

      let m = document.getElementById("mirmir-news-reader-modal");
      if (!m) {
        m = document.createElement("div");
        m.id = "mirmir-news-reader-modal";
        m.className = "fixed inset-0 z-[250] bg-black/80 backdrop-blur-md hidden items-center justify-center p-3 sm:p-5";
        m.addEventListener("click", ev => { if (ev.target === m) window.closeNewsReaderModal(); });
        document.body.appendChild(m);
      }
      const safeUrl = (p.vk_url && !p.vk_url.includes("-191992548")) ? p.vk_url : "https://vk.com/mirmir.cafe";
      const photos = (Array.isArray(p.photos) && p.photos.length) ? p.photos : [p.photo || NEWS_FALLBACKS[0]];
      const fullTxt = p.full_text || p.text || "";

      m.innerHTML =
        '<div class="relative bg-[#FFFDF9] rounded-3xl max-w-2xl w-full max-h-[88vh] flex flex-col overflow-hidden border-2 border-[#D48238] shadow-2xl" onclick="event.stopPropagation()">' +
          '<div class="bg-[#2E3D28] text-[#FFFDF9] px-5 py-3.5 pr-14 flex items-center justify-between gap-2 flex-shrink-0">' +
            '<div class="flex items-center gap-2 text-xs font-bold text-[#F2B880]"><span>📅 ' + esc(p.date || "Новость") + '</span><span>•</span><span>❤️ ' + esc(p.likes || 25) + '</span></div>' +
            '<button type="button" onclick="window.closeNewsReaderModal()" class="v10-top-right-close">✕</button>' +
          '</div>' +
          '<div class="p-4 sm:p-6 overflow-y-auto space-y-4">' +
            '<h3 class="text-xl sm:text-2xl font-bold text-[#1F2B1A] leading-snug">' + esc(p.title || "Новость «Мир Мир»") + '</h3>' +
            '<div class="grid ' + (photos.length > 1 ? 'grid-cols-2' : 'grid-cols-1') + ' gap-2.5">' +
              photos.map(ph =>
                '<div class="relative rounded-2xl overflow-hidden bg-[#1D2918] ' + (photos.length > 1 ? 'h-44' : 'h-64 sm:h-72') + '">' +
                  '<img src="' + esc(ph) + '" onclick="openSuperZoom(this.src, \'' + escJs(p.title) + '\')" class="w-full h-full object-contain cursor-zoom-in">' +
                '</div>'
              ).join("") +
            '</div>' +
            '<div class="text-sm text-stone-800 leading-relaxed whitespace-pre-line">' + esc(fullTxt) + '</div>' +
          '</div>' +
          '<div class="px-5 py-3 bg-[#F6EFE6] border-t border-stone-200 flex items-center justify-between gap-2 flex-shrink-0">' +
            '<span class="text-[11px] font-medium text-stone-500">Сообщество vk.com/mirmir.cafe</span>' +
            '<a href="' + esc(safeUrl) + '" target="_blank" class="px-4 py-2 rounded-xl bg-[#0077FF] hover:bg-[#0055CC] text-white text-xs font-bold shadow transition">Открыть пост в ВК ↗</a>' +
          '</div>' +
        '</div>';

      m.classList.remove("hidden");
      m.classList.add("flex");
    };

    window.scrollNewsManual = function(delta) {
      const grid = document.getElementById("posts-grid");
      if (!grid) return;
      window.hapticTick(8);
      window.newsManualPauseUntil = Date.now() + 3500;
      grid.scrollBy({ left: delta * 340, behavior: "smooth" });
    };
    window.scrollToLatestNews = function() {
      const grid = document.getElementById("posts-grid");
      if (!grid) return;
      window.hapticTick(8);
      window.newsManualPauseUntil = Date.now() + 3500;
      grid.scrollTo({ left: 0, behavior: "smooth" });
    };
    window.stepNewsPage = window.scrollNewsManual;

    function startNewsTicker() {
      if (window.newsAutoScrollStarted) return;
      window.newsAutoScrollStarted = true;
      function tick() {
        const g = document.getElementById("posts-grid");
        if (g && !window.newsAutoScrollPaused && Date.now() > window.newsManualPauseUntil) {
          g.scrollLeft += 0.5;
          if (g.scrollLeft >= g.scrollWidth / 2) g.scrollLeft = 0;
        }
        requestAnimationFrame(tick);
      }
      requestAnimationFrame(tick);
    }

    window.renderNewsPosts = function() {
      const grid = document.getElementById("posts-grid");
      if (!grid) return;
      const posts = (DATA.posts || []).filter(p => {
        const t = ((p.title || "") + " " + (p.text || "")).toLowerCase();
        return !t.includes("прикрепляю наше актуальное меню") && !t.includes("актуальное меню");
      });
      window._renderedNewsPosts = posts;
      if (!posts.length) return;

      const newsSec = document.getElementById("news-section-wrap") || grid.closest("section");
      if (newsSec) {
        const hdr = newsSec.firstElementChild;
        if (hdr && !document.getElementById("v12-news-controls")) {
          hdr.classList.add("flex", "flex-col", "sm:flex-row", "sm:items-center", "justify-between", "gap-2");
          hdr.querySelectorAll("button").forEach(b => { b.style.display = "none"; });
          const ctrl = document.createElement("div");
          ctrl.id = "v12-news-controls";
          ctrl.className = "flex items-center gap-1.5 self-start sm:self-auto flex-shrink-0";
          ctrl.innerHTML =
            '<button type="button" onclick="scrollToLatestNews()" class="h-8 px-3 rounded-full bg-[#2E3D28] hover:bg-[#D48238] text-[#F2B880] hover:text-white text-xs font-bold whitespace-nowrap cursor-pointer transition">⏮️ Новые</button>' +
            '<button type="button" onclick="scrollNewsManual(-1)" class="w-8 h-8 rounded-full bg-[#2E3D28] hover:bg-[#D48238] text-white text-xs font-bold flex items-center justify-center flex-shrink-0 cursor-pointer">◀</button>' +
            '<button type="button" onclick="scrollNewsManual(1)" class="w-8 h-8 rounded-full bg-[#D48238] hover:bg-[#2E3D28] text-white text-xs font-bold flex items-center justify-center flex-shrink-0 cursor-pointer">▶</button>';
          hdr.appendChild(ctrl);
        }
        newsSec.querySelectorAll("a[href*='vk.com']").forEach(a => {
          if (!a.closest("#posts-grid")) a.style.display = "none";
        });
      }

      grid.className = "flex gap-4 overflow-x-auto no-scrollbar py-2 px-1 select-none";
      grid.onmouseenter = () => { window.newsAutoScrollPaused = true; };
      grid.onmouseleave = () => { window.newsAutoScrollPaused = false; };
      grid.ontouchstart = () => { window.newsAutoScrollPaused = true; };
      grid.ontouchend = () => { setTimeout(() => { window.newsAutoScrollPaused = false; }, 1800); };

      const loopPosts = [...posts, ...posts];
      grid.innerHTML = loopPosts.map((p, idxP) => {
        const realIdx = idxP % posts.length;
        const safeUrl = (p.vk_url && !p.vk_url.includes("-191992548")) ? p.vk_url : "https://vk.com/mirmir.cafe";
        const fb = NEWS_FALLBACKS[idxP % NEWS_FALLBACKS.length];
        const ph = p.photo || fb;
        return '<article onclick="window.openNewsReaderModal(' + realIdx + ')" onmouseenter="window.scheduleNewsHoverPop(event,' + realIdx + ',this)" onmouseleave="window.cancelNewsHoverPop()" class="zoom-card w-[290px] sm:w-[345px] flex-shrink-0 bg-[#FFFDF9] rounded-3xl p-4 border border-[#556432]/25 shadow-sm flex flex-col justify-between gap-3 cursor-pointer">' +
          '<div class="space-y-2.5">' +
            '<div class="flex items-center justify-between text-[11px] font-bold text-[#D48238]"><span>📅 ' + esc(p.date || "Новость") + '</span><span>❤️ ' + esc(p.likes || 25) + '</span></div>' +
            '<h3 class="text-base sm:text-lg font-bold text-[#1F2B1A] leading-snug line-clamp-2">' + esc(p.title || "Событие в «Мир Мир»") + '</h3>' +
            '<div class="relative rounded-2xl overflow-hidden bg-[#1D2918] h-[220px]">' +
              '<img src="' + esc(ph) + '" onerror="this.onerror=null;this.src=\'' + fb + '\'" onclick="event.stopPropagation();openSuperZoom(this.src, \'' + escJs(p.title) + '\')" class="w-full h-full cursor-zoom-in">' +
              '<button type="button" onclick="event.stopPropagation();openSuperZoom(\'' + escJs(ph) + '\', \'' + escJs(p.title) + '\')" class="absolute bottom-2 right-2 w-8 h-8 rounded-full bg-black/75 hover:bg-[#D48238] text-white text-xs cursor-pointer">🔍</button>' +
            '</div>' +
            '<p class="text-xs text-stone-700 leading-relaxed line-clamp-4 whitespace-pre-line">' + esc(p.text || "") + '</p>' +
          '</div>' +
          '<div class="pt-2 border-t border-stone-200/80 flex items-center justify-between gap-2">' +
            '<button type="button" onclick="event.stopPropagation();window.openNewsReaderModal(' + realIdx + ')" class="text-xs font-bold text-[#556432] hover:text-[#D48238] cursor-pointer">📖 Читать далее</button>' +
            '<a href="' + esc(safeUrl) + '" target="_blank" onclick="event.stopPropagation()" class="px-2.5 py-1 rounded-lg bg-[#0077FF] hover:bg-[#0055CC] text-white text-[11px] font-bold shadow">ВК ↗</a>' +
          '</div>' +
        '</article>';
      }).join("");
      window.applyNoCropAmbientPhotos();
      startNewsTicker();
    };

    // 10. Шестерёнка (Панель управления)
    window.openUnifiedSystemHub = function(tabId) {
      try { history.pushState({ guard: "hub" }, ""); } catch (e) {}
      if (tabId) window.hubActiveTab = hubActiveTab = tabId;
      const m = document.getElementById("unified-system-hub");
      if (m) {
        document.body.classList.add("hub-modal-open");
        m.classList.remove("hidden");
        m.classList.add("flex");
        window.renderUnifiedSystemHub();
      }
    };
    window.closeUnifiedSystemHub = function() {
      document.body.classList.remove("hub-modal-open");
      const m = document.getElementById("unified-system-hub");
      if (m) { m.classList.add("hidden"); m.classList.remove("flex"); }
    };
    window.setHubTab = function(t) { window.hubActiveTab = hubActiveTab = t; window.renderUnifiedSystemHub(); };
    window.setHubCategory = function(c) { window.hubDishCategoryFilter = hubDishCategoryFilter = c; window.renderUnifiedSystemHub(); };
    window.setHubSearch = function(q) { window.hubDishSearchQuery = hubDishSearchQuery = q; window.renderUnifiedSystemHub(); };

    const CURATED_VEGAN_HD_BANK = {
      soup: ["img/macro_tomyum_bowl.jpg", "img/macro_miso_tofu.jpg", "img/vk_5057_1.jpg", "img/vk_5053_0.jpg"],
      burger: ["img/macro_vegan_burger.jpg", "img/macro_avocado_burger.jpg", "img/macro_spicy_burger.jpg", "img/vk_5118_1.jpg"],
      salad: ["img/macro_caesar_romaine.jpg", "img/macro_greek_olives.jpg", "img/macro_tuna_chickpea.jpg", "img/macro_cucumbers_sesame.jpg", "img/vk_5128_1.jpg"],
      pizza: ["img/vk_5085_1.jpg", "img/vk_5118_0.jpg", "img/macro_pepperoni_pizza.jpg"],
      noodles: ["img/vk_5094_0.jpg", "img/macro_creamy_pasta.jpg", "img/vk_5118_2.jpg", "img/vk_5057_0.jpg"],
      drink: ["img/macro_strawberry_banana.jpg", "img/macro_berry_smoothie.jpg", "img/macro_pineapple_mint.jpg", "img/macro_citrus_mint.jpg", "img/macro_coffee_pine.jpg", "img/vk_5122_0.jpg"],
      dessert: ["img/vk_5069_0.jpg", "img/macro_syrniki_berries.jpg", "img/vk_5005_0.jpg", "img/vk_5103_1.jpg", "img/macro_vegan_icecream.jpg"],
      main: ["img/vk_5122_1.jpg", "img/vk_5121_0.jpg", "img/vk_5094_1.jpg", "img/vk_5055_0.jpg", "img/vk_5087_1.jpg"]
    };

    const RU_TO_EN_DISH_KEYWORDS = [
      { re: /том ям/i, q: "Tom Yum", f: "authentic Thai Tom Yum soup in matte stoneware bowl, clear spicy red lemongrass broth, oyster mushrooms, cherry tomatoes, lime wedge, fresh cilantro" },
      { re: /мисо/i, q: "Miso soup", f: "traditional Japanese miso soup with silken tofu cubes, wakame seaweed, green onions in dark ceramic bowl" },
      { re: /крем-суп.*горош/i, q: "Pea soup", f: "velvety emerald green pea and avocado cream soup with toasted pumpkin seeds and herbs" },
      { re: /суп/i, q: "Vegetable soup", f: "rustic homemade vegetable mushroom soup with herbs in ceramic bowl" },
      { re: /пад тай/i, q: "Pad Thai", f: "authentic Pad Thai stir-fried rice noodles with golden crispy tofu, crushed peanuts, lime wedge and bean sprouts" },
      { re: /лапша|паста/i, q: "Vegan pasta", f: "homemade vegan noodles with roasted vegetables, tofu and creamy sauce in stoneware bowl" },
      { re: /пицца/i, q: "Vegan pizza", f: "artisan wood-fired thin-crust vegan pizza with roasted mushrooms, fresh herbs and melted plant mozzarella" },
      { re: /бургер|сэндвич/i, q: "Vegan burger", f: "artisan plant-based burger with thick grilled patty, sliced avocado, crisp lettuce in sesame bun" },
      { re: /цезарь/i, q: "Caesar salad", f: "crisp romaine Caesar salad with golden garlic croutons, cherry tomatoes and creamy plant dressing" },
      { re: /греческий/i, q: "Greek salad", f: "fresh Greek salad with tomatoes, cucumbers, kalamata olives, tofu feta cubes and olive oil" },
      { re: /салат|пай хуан/i, q: "Green salad", f: "vibrant fresh vegan salad with avocado, cherry tomatoes, greens and seeds" },
      { re: /боул/i, q: "Buddha bowl", f: "nourishing colorful Buddha bowl with quinoa, roasted vegetables, falafel, avocado slices and tahini" },
      { re: /шакшука/i, q: "Shakshuka", f: "Middle Eastern Shakshuka in cast-iron skillet with spiced red tomato bell pepper sauce and tofu scramble" },
      { re: /омлет/i, q: "Chickpea omelet", f: "fluffy golden chickpea tofu omelet folded with spinach, cherry tomatoes and herbs" },
      { re: /сырники/i, q: "Syrniki", f: "golden pan-seared vegan tofu syrniki pancakes topped with fresh berries" },
      { re: /шарлотка/i, q: "Apple pie", f: "homemade rustic apple charlotte sponge cake dusted with cinnamon" },
      { re: /мороженое|десерт|батончик/i, q: "Vegan dessert", f: "artisan sugar-free vegan dessert with berries, dark chocolate and roasted nuts" },
      { re: /смузи|фреш|лимонад|кола/i, q: "Berry smoothie", f: "fresh colorful fruit smoothie or craft botanical lemonade in tall glass" },
      { re: /кофе|капучино|какао/i, q: "Cappuccino", f: "velvety oat-milk cappuccino with latte art foam in handmade ceramic cup" },
      { re: /чай|пуэр|улун|масала|глинтвейн/i, q: "Chinese tea", f: "Chinese Gongfu tea ceremony with clay teapot, amber brewed tea and porcelain cups" }
    ];

    function detectDishBankKey(d) {
      const nm = (d.name || "").toLowerCase(), cat = (d.category || "").toLowerCase();
      if (nm.includes("пицца")) return "pizza";
      if (cat.includes("суп") || nm.includes("суп") || nm.includes("том ям") || nm.includes("мисо") || nm.includes("ватапа")) return "soup";
      if (nm.includes("бургер") || nm.includes("сэндвич") || nm.includes("неряха")) return "burger";
      if (cat.includes("салат") || nm.includes("салат") || nm.includes("цезарь")) return "salad";
      if (cat.includes("лапша") || nm.includes("лапша") || nm.includes("пад тай") || nm.includes("паста")) return "noodles";
      if (cat.includes("чай") || cat.includes("барн") || nm.includes("чай") || nm.includes("смузи") || nm.includes("кофе")) return "drink";
      if (cat.includes("десерт") || nm.includes("сырники") || nm.includes("шарлотка") || nm.includes("мороженое")) return "dessert";
      return "main";
    }

    function pushDiagLog(idx, icon, eng, msg) {
      const tm = new Date().toLocaleTimeString("ru-RU");
      window.dishDiagLogs[idx] = window.dishDiagLogs[idx] || [];
      window.dishDiagLogs[idx].unshift("[" + tm + "] " + icon + " " + eng + ": " + msg);
      window.dishDiagLogs[idx] = window.dishDiagLogs[idx].slice(0, 4);
    }

    window.runEngineForDish = function(idx, engKey) {
      const inp = document.getElementById("hub-ai-prm-" + idx);
      if (inp) window.customPromptsPerDish[idx] = inp.value;
      window.selectedAiEnginePerDish[idx] = selectedAiEnginePerDish[idx] = engKey;
      window.generateDishCandidateAI(idx);
    };

    window.uploadDishPhotoFromPc = function(idx, ev) {
      const f = ev.target && ev.target.files && ev.target.files[0];
      if (!f) return;
      window.compressImageFileToDataUrl(f, 850, 0.84, function(dataUrl) {
        pushDiagLog(idx, "📁", "Загрузка с ПК", "Файл сжат (" + Math.round(dataUrl.length / 1024) + " КБ)");
        window.pendingDishCandidates[idx] = pendingDishCandidates[idx] = {
          url: dataUrl,
          source: "📁 Загружено с ПК (" + f.name.slice(0, 24) + ")"
        };
        window.renderUnifiedSystemHub();
      });
    };

    window.uploadNewDishPhotoFromPc = function(ev) {
      const f = ev.target && ev.target.files && ev.target.files[0];
      if (!f) return;
      window.compressImageFileToDataUrl(f, 850, 0.84, function(dataUrl) {
        const inp = document.getElementById("new-dish-photo");
        const prev = document.getElementById("new-dish-photo-preview");
        if (inp) inp.value = dataUrl;
        if (prev) { prev.src = dataUrl; prev.classList.remove("hidden"); }
        window.showToast("📁 Фото загружено и сжато для нового блюда!");
      });
    };

    window.toggleEditDishForm = function(idx) {
      window.editingDishIdx = (window.editingDishIdx === idx) ? null : idx;
      window.renderUnifiedSystemHub();
    };

    window.saveDishTextEdits = function(idx) {
      const d = DATA.menu[idx];
      if (!d) return;
      const newName = (document.getElementById("ed-dish-name-" + idx)?.value || "").trim();
      const newCat = (document.getElementById("ed-dish-cat-" + idx)?.value || d.category).trim();
      const newPrice = parseInt(document.getElementById("ed-dish-price-" + idx)?.value || d.price, 10);
      const newWeight = (document.getElementById("ed-dish-weight-" + idx)?.value || "").trim();
      const newDesc = (document.getElementById("ed-dish-desc-" + idx)?.value || "").trim();
      if (!newName) { alert("Название блюда не может быть пустым!"); return; }

      const edits = window.getDishEditsMap();
      const key = d.id || d.name;
      edits[key] = Object.assign({}, edits[key] || {}, {
        name: newName,
        category: newCat,
        price: isNaN(newPrice) ? d.price : newPrice,
        weight: newWeight,
        desc: newDesc,
        updated_at: new Date().toLocaleString("ru-RU")
      });
      if (!window.saveDishEditsMap(edits)) return;

      d.name = edits[key].name;
      d.category = edits[key].category;
      d.price = edits[key].price;
      if (d.sizes && d.sizes.length) d.sizes[0].price = edits[key].price;
      d.weight = edits[key].weight;
      d.desc = edits[key].desc;

      window.editingDishIdx = null;
      window.renderUnifiedSystemHub();
      window.renderDishes();
      window.renderHeroRightColumn();
      window.renderCategoryShowcaseAndRail();
      window.showToast("✅ Блюдо «" + d.name + "» обновлено!");
    };

    window.generateDishCandidateAI = async function(idx) {
      const d = DATA.menu[idx];
      if (!d) return;
      const inp = document.getElementById("hub-ai-prm-" + idx);
      if (inp && inp.value.trim()) window.customPromptsPerDish[idx] = inp.value.trim();
      const userRaw = window.customPromptsPerDish[idx] || "";
      window.dishVariantStep[idx] = (window.dishVariantStep[idx] || 0) + 1;
      const step = window.dishVariantStep[idx];
      const engine = window.selectedAiEnginePerDish[idx] || "wikimedia";

      let qTerm = "Vegan food", fluxDesc = d.ai_prompt || d.name;
      for (let i = 0; i < RU_TO_EN_DISH_KEYWORDS.length; i++) {
        if (RU_TO_EN_DISH_KEYWORDS[i].re.test(d.name || "")) {
          qTerm = RU_TO_EN_DISH_KEYWORDS[i].q;
          fluxDesc = RU_TO_EN_DISH_KEYWORDS[i].f;
          break;
        }
      }
      if (userRaw && /[а-яё]/i.test(userRaw) && userRaw !== d.name) {
        try {
          const tr = await fetch("https://api.mymemory.translated.net/get?q=" + encodeURIComponent(userRaw.slice(0, 120)) + "&langpair=ru|en");
          const tj = await tr.json();
          if (tj.responseData && tj.responseData.translatedText) {
            fluxDesc = tj.responseData.translatedText;
            qTerm = tj.responseData.translatedText.split(/\s+/).slice(0, 2).join(" ");
          }
        } catch (e) {}
      }

      if (engine === "flux_ai" || engine === "turbo_ai") {
        const mdl = engine === "flux_ai" ? "flux" : "turbo";
        const seed = Math.floor(Math.random() * 899999) + step * 197;
        const promptStr = "Editorial natural light food photography of " + fluxDesc +
          ", shot on 35mm camera, bright stylish linen cafe table, crisp sharp focus on dish, 100% plant-based vegan, no meat, no seafood, no text";
        const aiUrl = "https://image.pollinations.ai/prompt/" + encodeURIComponent(promptStr) +
          "?model=" + mdl + "&width=640&height=640&seed=" + seed + "&nologo=true";
        pushDiagLog(idx, "🎨", mdl.toUpperCase() + " AI", "Генерация (seed #" + seed + "): " + qTerm);
        window.pendingDishCandidates[idx] = pendingDishCandidates[idx] = { url: aiUrl, source: "🎨 " + mdl.toUpperCase() + " AI (Seed #" + seed + ")" };
        window.renderUnifiedSystemHub();
        return;
      }

      if (engine === "openverse_hd") {
        try {
          const queries = [qTerm, qTerm.split(" ")[0] + " food"];
          for (let qi = 0; qi < queries.length; qi++) {
            const curQ = queries[qi];
            pushDiagLog(idx, "📡", "Openverse HD", "Поиск: «" + curQ + "»...");
            const r = await fetch("https://api.openverse.org/v1/images/?q=" + encodeURIComponent(curQ) + "&page_size=25");
            if (r.ok) {
              const j = await r.json();
              const bad = /meat|beef|pork|chicken|shrimp|prawn|fish|salmon|bacon|egg|logo|vector|icon/i;
              const list = (j.results || []).filter(it => it.url && !bad.test((it.title || "") + " " + it.url));
              if (list.length) {
                const pick = list[(step - 1) % list.length];
                pushDiagLog(idx, "✅", "Openverse HD", "Найдено #" + step + " из " + list.length + " («" + curQ + "»)");
                window.pendingDishCandidates[idx] = pendingDishCandidates[idx] = { url: pick.url, source: "📸 Openverse HD (" + curQ + ")" };
                window.renderUnifiedSystemHub();
                return;
              }
            }
          }
          pushDiagLog(idx, "⚠️", "Openverse HD", "По «" + qTerm + "» фото не найдены.");
        } catch (e) {
          pushDiagLog(idx, "❌", "Openverse HD", "Ошибка сети: " + e.message);
        }
        window.renderUnifiedSystemHub();
        return;
      }

      if (engine === "wikimedia") {
        try {
          pushDiagLog(idx, "📡", "Wikimedia", "Поиск файлов: «" + qTerm + "»...");
          const wUrl = "https://commons.wikimedia.org/w/api.php?action=query&generator=search&gsrnamespace=6&gsrsearch=" +
            encodeURIComponent(qTerm) + "&gsrlimit=25&prop=imageinfo&iiprop=url&format=json&origin=*";
          const r = await fetch(wUrl);
          if (r.ok) {
            const j = await r.json();
            const pages = (j.query && j.query.pages) ? Object.values(j.query.pages) : [];
            const bad = /shrimp|prawn|chicken|meat|beef|pork|fish|salmon|logo|icon|flag|map|diagram|svg/i;
            const imgs = pages
              .map(p => p.imageinfo && p.imageinfo[0] && p.imageinfo[0].url)
              .filter(u => u && /\.(jpe?g|png|webp)$/i.test(u) && !bad.test(u));
            if (imgs.length) {
              const pick = imgs[(step - 1) % imgs.length];
              pushDiagLog(idx, "✅", "Wikimedia", "Найдено фото #" + step + " из " + imgs.length + " («" + qTerm + "»)");
              window.pendingDishCandidates[idx] = pendingDishCandidates[idx] = { url: pick, source: "🥗 Wikimedia (" + qTerm + ")" };
              window.renderUnifiedSystemHub();
              return;
            }
          }
          pushDiagLog(idx, "⚠️", "Wikimedia", "По «" + qTerm + "» веган-фото не найдены.");
        } catch (e) {
          pushDiagLog(idx, "❌", "Wikimedia", "Ошибка сети: " + e.message);
        }
        window.renderUnifiedSystemHub();
        return;
      }

      if (engine === "vk_food_archive") {
        const pool = (DATA.vk_food_photos && DATA.vk_food_photos.length) ? DATA.vk_food_photos : ["img/vk_5128_1.jpg"];
        const pick = pool[(step - 1) % pool.length];
        pushDiagLog(idx, "✅", "Архив ВК", "Кадр #" + step + ": " + pick);
        window.pendingDishCandidates[idx] = pendingDishCandidates[idx] = { url: pick, source: "🌿 Архив блюд ВК (" + pick + ")" };
        window.renderUnifiedSystemHub();
        return;
      }

      const bk = detectDishBankKey(d);
      const bank = CURATED_VEGAN_HD_BANK[bk] || CURATED_VEGAN_HD_BANK.main;
      const pick = bank[(step - 1) % bank.length];
      pushDiagLog(idx, "✅", "GastroBank [" + bk + "]", "Кадр #" + step + ": " + pick);
      window.pendingDishCandidates[idx] = pendingDishCandidates[idx] = { url: pick, source: "🍔 GastroBank HD (" + bk + ")" };
      window.renderUnifiedSystemHub();
    };

    window.previewManualUrlCandidate = function(idx) {
      const val = (document.getElementById("hub-url-inp-" + idx)?.value || "").trim();
      if (!val) { alert("Вставьте URL или путь img/..."); return; }
      window.pendingDishCandidates[idx] = pendingDishCandidates[idx] = { url: val, source: "🔗 Прямой URL" };
      window.renderUnifiedSystemHub();
    };

    window.selectReadyPhotoV10 = function(dishIdx, photoPath) {
      if (dishIdx === -1) {
        const inp = document.getElementById("new-dish-photo");
        const prev = document.getElementById("new-dish-photo-preview");
        if (inp) inp.value = photoPath;
        if (prev) { prev.src = photoPath; prev.classList.remove("hidden"); }
        closeReadyGalleryPopup();
        return;
      }
      const d = DATA.menu[dishIdx];
      if (!d) return;
      const edits = window.getDishEditsMap();
      const key = d.id || d.name;
      edits[key] = Object.assign({}, edits[key] || {}, { photo: photoPath, updated_at: new Date().toLocaleString("ru-RU") });
      if (!window.saveDishEditsMap(edits)) return;

      d.photo = photoPath;
      d.photo_type = "real";
      d.is_manual_override = true;
      try {
        if (typeof getManualDishOverrides === "function" && typeof saveManualDishOverrides === "function") {
          const ov = getManualDishOverrides();
          ov[d.name] = { photo: photoPath, updated_at: new Date().toLocaleString("ru-RU") };
          saveManualDishOverrides(ov);
        }
      } catch (e) {}

      delete window.pendingDishCandidates[dishIdx];
      closeReadyGalleryPopup();
      window.renderUnifiedSystemHub();
      window.renderDishes();
      window.renderHeroRightColumn();
      window.renderCategoryShowcaseAndRail();
      window.showToast("✅ Фото для «" + d.name + "» утверждено!");
    };

    window.approveDishCandidate = function(idx) {
      const c = window.pendingDishCandidates[idx];
      if (c && c.url) window.selectReadyPhotoV10(idx, c.url);
    };

    window.closeReadyGalleryPopup = function() {
      const modal = document.getElementById("ready-gallery-popup");
      if (modal) {
        modal.classList.add("hidden");
        modal.classList.remove("flex");
      }
    };

    window.openReadyGalleryPopup = function(dishIdx) {
      const d = dishIdx === -1 ? { name: "Новое блюдо" } : DATA.menu[dishIdx];
      const modal = document.getElementById("ready-gallery-popup");
      if (!modal || !d) return;
      const pool = (DATA.ready_photos || []).filter(p => !p.includes("ai_v") && !p.includes("ingr_") && !p.includes("5047_") && !p.includes("yorg_"));
      const card = modal.firstElementChild;
      if (card) {
        card.innerHTML =
          '<div class="bg-[#2E3D28] text-[#FFFDF9] px-5 py-3 pr-14 flex items-center justify-between relative">' +
            '<h3 class="text-base sm:text-lg font-bold">📸 Выберите фото для: <span class="text-[#F2B880]">' + esc(d.name) + '</span> (' + pool.length + ' шт.)</h3>' +
            '<button type="button" onclick="closeReadyGalleryPopup()" class="v10-top-right-close">✕</button>' +
          '</div>' +
          '<div class="p-4 overflow-y-auto max-h-[75vh] bg-[#FAF5EC] grid grid-cols-2 sm:grid-cols-4 gap-3">' +
            pool.map(ph =>
              '<div class="bg-white rounded-2xl p-2 border border-stone-200 flex flex-col justify-between gap-1.5">' +
                '<div class="relative h-32 rounded-xl overflow-hidden bg-stone-100">' +
                  '<img src="' + esc(ph) + '" loading="lazy" onclick="openSuperZoom(this.src, \'' + escJs(d.name) + '\')" class="w-full h-full object-cover cursor-zoom-in">' +
                  '<button type="button" onclick="openSuperZoom(\'' + escJs(ph) + '\', \'' + escJs(d.name) + '\')" class="absolute bottom-1 right-1 w-6 h-6 rounded-full bg-black/75 text-white text-[10px] cursor-pointer">🔍</button>' +
                '</div>' +
                '<div class="text-[10px] font-mono text-stone-500 truncate">' + esc(ph) + '</div>' +
                '<button type="button" onclick="selectReadyPhotoV10(' + dishIdx + ', \'' + escJs(ph) + '\')" class="w-full py-1.5 rounded-xl bg-emerald-700 hover:bg-[#D48238] text-white text-xs font-bold cursor-pointer">✅ Утвердить</button>' +
              '</div>'
            ).join("") +
          '</div>';
      }
      modal.classList.remove("hidden");
      modal.classList.add("flex");
    };

    // 11. Синхронизация задач (сервер + localStorage + ntfy)
    function getMasterTasksList() {
      const srv = (DATA.tz_synced && Array.isArray(DATA.tz_synced.tasks)) ? DATA.tz_synced.tasks : [];
      let loc = [];
      try { loc = JSON.parse(localStorage.getItem("mirmir_tasks_v10") || "[]"); } catch (e) { loc = []; }
      if (!Array.isArray(loc) || !loc.length) return srv.map(x => Object.assign({}, x));

      const locById = {};
      loc.forEach(item => { if (item && item.id) locById[String(item.id)] = item; });

      const merged = srv.map(sItem => {
        const sid = String(sItem.id);
        const lItem = locById[sid];
        if (lItem && lItem.userEdited && (Number(lItem.updatedTs || 0) >= Number(sItem.updatedTs || 0))) {
          delete locById[sid];
          return Object.assign({}, sItem, {
            done: Boolean(lItem.done),
            comment: lItem.comment !== undefined ? lItem.comment : sItem.comment,
            date: lItem.date || sItem.date,
            userEdited: true,
            updatedTs: Number(lItem.updatedTs || 0)
          });
        }
        delete locById[sid];
        return Object.assign({}, sItem);
      });

      const customLocal = Object.values(locById).filter(x => x && String(x.id).startsWith("t_u_"));
      return [...customLocal, ...merged];
    }

    function saveMasterTasksList(arr) {
      try {
        localStorage.setItem("mirmir_tasks_v10", JSON.stringify(arr));
        fetch(NTFY_SYNC_URL, {
          method: "POST",
          body: JSON.stringify({ type: "tz_tasks_sync", tasks: arr, ts: Date.now() })
        }).catch(() => {});
      } catch (e) {}
    }

    window.toggleTaskDoneV10 = function(i) {
      const l = getMasterTasksList();
      if (!l[i]) return;
      l[i].done = !l[i].done;
      l[i].userEdited = true;
      l[i].updatedTs = Date.now();
      l[i].date = new Date().toLocaleString("ru-RU").slice(0, 16);
      saveMasterTasksList(l);
      window.renderUnifiedSystemHub();
    };

    window.updateTaskCommentV10 = function(i, val) {
      const l = getMasterTasksList();
      if (!l[i]) return;
      l[i].comment = val;
      l[i].userEdited = true;
      l[i].updatedTs = Date.now();
      saveMasterTasksList(l);
    };

    window.addNewTaskV10 = function() {
      const t = (document.getElementById("new-tz-task-inp")?.value || "").trim();
      if (!t) return;
      const c = (document.getElementById("new-tz-comment-inp")?.value || "В работе").trim();
      const l = getMasterTasksList();
      l.unshift({
        id: "t_u_" + Date.now(),
        date: new Date().toLocaleString("ru-RU").slice(0, 16),
        title: t,
        done: false,
        comment: c,
        userEdited: true,
        updatedTs: Date.now()
      });
      saveMasterTasksList(l);
      window.renderUnifiedSystemHub();
      window.showToast("✅ Задача добавлена и отправлена в синхронизацию!");
    };

    window.addNewCustomDishFromHub = function() {
      const name = (document.getElementById("new-dish-name")?.value || "").trim();
      if (!name) { alert("Введите название блюда!"); return; }
      const obj = {
        id: "custom_" + Date.now(),
        category: (document.getElementById("new-dish-cat")?.value || "Сезонные спешлы от Шефа").trim(),
        name: name,
        weight: (document.getElementById("new-dish-weight")?.value || "260 г").trim(),
        price: parseInt(document.getElementById("new-dish-price")?.value || "450", 10) || 450,
        photo: (document.getElementById("new-dish-photo")?.value || "img/vk_5128_1.jpg").trim(),
        photo_type: "real",
        desc: (document.getElementById("new-dish-desc")?.value || "100% растительное блюдо.").trim(),
        ai_prompt: "Vegan plant-based " + name
      };
      const list = loadCustomAddedDishes().filter(x => x.name !== name);
      list.unshift(obj);
      try {
        localStorage.setItem("mirmir_custom_dishes_v1", JSON.stringify(list));
      } catch (e) {
        alert("Память браузера переполнена — выберите фото из галереи или ссылку.");
        return;
      }
      DATA.menu.unshift(obj);
      window.dishAddPanelOpen = false;
      window.renderUnifiedSystemHub();
      window.renderDishes();
      window.renderCategoryShowcaseAndRail();
      window.renderHeroRightColumn();
      window.showToast("✅ Новое блюдо «" + name + "» добавлено в меню!");
    };

    window.getSavedIdeasNotes = function() {
      try { return JSON.parse(localStorage.getItem("mirmir_ideas_notes_v1") || "[]"); } catch (e) { return []; }
    };
    window.addNewIdeaNote = function() {
      const inp = document.getElementById("new-idea-note-inp");
      const v = (inp?.value || "").trim();
      if (!v) return;
      const list = window.getSavedIdeasNotes();
      list.unshift({ text: v, date: new Date().toLocaleString("ru-RU") });
      try { localStorage.setItem("mirmir_ideas_notes_v1", JSON.stringify(list)); } catch (e) {}
      if (inp) inp.value = "";
      window.renderUnifiedSystemHub();
    };

    window.renderUnifiedSystemHub = function() {
      syncMenuWithCustomAndDeleted();
      if (typeof applyManualOverridesToMenuData === "function") applyManualOverridesToMenuData();
      const tabsBox = document.getElementById("hub-top-tabs") || document.getElementById("unified-hub-tabs");
      const body = document.getElementById("hub-main-body") || document.getElementById("unified-hub-body");
      if (!tabsBox || !body) return;

      const curTab = window.hubActiveTab || "dishes72";
      const tasks = getMasterTasksList();
      const doneCnt = tasks.filter(t => t.done).length;
      const logs = Array.isArray(DATA.full_build_logs) ? DATA.full_build_logs : [];
      const lcOn = Boolean(window.isLcEnabledInHub && window.isLcEnabledInHub());
      const delCnt = Object.keys(window.getDeletedDishesMap()).length;

      const tabDefs = [
        { id: "dishes72", lbl: "🍲 Блюда (" + DATA.menu.length + ")" },
        { id: "tasks", lbl: "📋 Задачи (" + doneCnt + "/" + tasks.length + ")" },
        { id: "logs", lbl: "📜 Логи (" + logs.length + ")" },
        { id: "ideas", lbl: "📝 Идеи" },
        { id: "toggles", lbl: "⚡ Режимы" }
      ];

      tabsBox.innerHTML = tabDefs.map(t =>
        '<button type="button" onclick="setHubTab(\'' + t.id + '\')" class="px-2.5 py-1.5 rounded-xl text-[11px] sm:text-xs font-bold whitespace-nowrap flex-shrink-0 cursor-pointer ' +
        (curTab === t.id ? 'bg-[#D48238] text-white shadow' : 'bg-white/10 text-stone-200 hover:bg-white/20') + '">' + t.lbl + '</button>'
      ).join("") +
      '<button type="button" onclick="if(window.setLcEnabledInHub)window.setLcEnabledInHub(' + (!lcOn) + ')" class="px-2.5 py-1.5 rounded-xl text-[11px] sm:text-xs font-bold whitespace-nowrap flex-shrink-0 cursor-pointer border ' +
        (lcOn ? 'bg-emerald-600 text-white border-amber-300' : 'bg-black/35 text-amber-200 border-amber-400/40') + '">' +
        (lcOn ? '🎛️ Констр: ВКЛ' : '🎛️ Констр: ВЫКЛ') +
      '</button>';

      if (curTab === "dishes72") {
        const cats = ["Все", ...Array.from(new Set(DATA.menu.map(d => d.category)))];
        const curCat = window.hubDishCategoryFilter || "Все";
        const curQ = (window.hubDishSearchQuery || "").toLowerCase();
        const filtered = DATA.menu.filter(d => (curCat === "Все" || d.category === curCat) && (!curQ || d.name.toLowerCase().includes(curQ)));
        const engines = [
          { k: "wikimedia", lbl: "🥗 1. Wikimedia" },
          { k: "openverse_hd", lbl: "📸 2. Openverse" },
          { k: "gastro_hd", lbl: "🍔 3. GastroBank HD" },
          { k: "vk_food_archive", lbl: "🌿 4. Архив ВК" },
          { k: "flux_ai", lbl: "🎨 5. Flux AI" },
          { k: "turbo_ai", lbl: "⚡ 6. Turbo AI" }
        ];

        body.innerHTML =
          '<div class="bg-white rounded-2xl p-3 border border-stone-200 space-y-2 mb-3">' +
            '<div class="flex flex-wrap items-center justify-between gap-2">' +
              '<input type="text" value="' + esc(window.hubDishSearchQuery || "") + '" oninput="setHubSearch(this.value)" placeholder="🔍 Поиск блюда..." class="flex-1 min-w-[160px] px-3 py-1.5 rounded-xl border border-stone-300 text-xs font-semibold">' +
              (delCnt > 0 ? '<button type="button" onclick="restoreAllDeletedDishes()" class="px-2.5 py-1.5 rounded-xl bg-amber-100 text-[#2E3D28] text-xs font-bold cursor-pointer">♻️ (' + delCnt + ')</button>' : '') +
              '<button type="button" onclick="window.dishAddPanelOpen=!window.dishAddPanelOpen;renderUnifiedSystemHub()" class="px-3 py-1.5 rounded-xl bg-[#2E3D28] text-[#F2B880] text-xs font-bold whitespace-nowrap cursor-pointer">' + (window.dishAddPanelOpen ? '▲ Скрыть' : '➕ Добавить блюдо') + '</button>' +
            '</div>' +
            (window.dishAddPanelOpen ? (
              '<div class="bg-[#2E3D28] text-white rounded-2xl p-3 space-y-2">' +
                '<div class="grid grid-cols-1 sm:grid-cols-4 gap-2 text-stone-900">' +
                  '<input id="new-dish-name" placeholder="Название блюда *" class="px-2.5 py-1.5 rounded-lg bg-white text-xs font-semibold">' +
                  '<select id="new-dish-cat" class="px-2.5 py-1.5 rounded-lg bg-white text-xs font-semibold">' + cats.filter(c => c !== "Все").map(c => '<option>' + esc(c) + '</option>').join("") + '</select>' +
                  '<div class="grid grid-cols-2 gap-1"><input id="new-dish-price" type="number" placeholder="450" class="px-2.5 py-1.5 rounded-lg bg-white text-xs font-semibold"><input id="new-dish-weight" placeholder="260 г" class="px-2.5 py-1.5 rounded-lg bg-white text-xs font-semibold"></div>' +
                  '<div class="flex items-center gap-1">' +
                    '<input id="new-dish-photo" placeholder="img/... или URL" class="flex-1 min-w-0 px-2 py-1.5 rounded-lg bg-white text-xs">' +
                    '<label class="px-2 py-1.5 rounded-lg bg-[#D48238] text-white text-[10px] font-bold cursor-pointer whitespace-nowrap" title="Загрузить фото с ПК">📁 ПК<input type="file" accept="image/*" class="hidden" onchange="uploadNewDishPhotoFromPc(event)"></label>' +
                    '<button type="button" onclick="openReadyGalleryPopup(-1)" class="px-2 py-1.5 rounded-lg bg-white/15 text-[#F2B880] text-[10px] font-bold cursor-pointer whitespace-nowrap" title="Выбрать из базы">📸</button>' +
                  '</div>' +
                '</div>' +
                '<div class="flex items-center gap-2">' +
                  '<img id="new-dish-photo-preview" src="" class="hidden w-10 h-10 rounded-lg object-cover border border-[#F2B880] flex-shrink-0">' +
                  '<input id="new-dish-desc" placeholder="Состав и описание блюда..." class="flex-1 px-2.5 py-1.5 rounded-lg bg-white text-stone-900 text-xs">' +
                  '<button type="button" onclick="addNewCustomDishFromHub()" class="px-4 py-1.5 rounded-lg bg-[#D48238] hover:opacity-95 text-white font-bold text-xs cursor-pointer whitespace-nowrap">✅ Сохранить</button>' +
                '</div>' +
              '</div>'
            ) : '') +
            '<div class="flex gap-1.5 overflow-x-auto no-scrollbar py-0.5">' +
              cats.map(c => '<button type="button" onclick="setHubCategory(\'' + escJs(c) + '\')" class="h-7 px-2.5 rounded-full text-[11px] font-semibold whitespace-nowrap inline-flex items-center flex-shrink-0 cursor-pointer ' + (curCat === c ? 'bg-[#2E3D28] text-[#F2B880]' : 'bg-stone-100 text-stone-700') + '">' + esc(c) + '</button>').join("") +
            '</div>' +
          '</div>' +
          '<div class="space-y-2.5">' + filtered.map(d => {
            const idx = DATA.menu.indexOf(d);
            const isOff = window.isDishDisabled(d.name);
            const isEd = window.editingDishIdx === idx;
            const curEng = window.selectedAiEnginePerDish[idx] || "wikimedia";
            const cand = window.pendingDishCandidates[idx];
            const pVal = window.customPromptsPerDish[idx] !== undefined ? window.customPromptsPerDish[idx] : (d.name || "");
            const diag = window.dishDiagLogs[idx] || [];
            const curPrice = d.sizes ? d.sizes[0].price : d.price;
            return '<div class="bg-white rounded-2xl p-3 border border-stone-200 space-y-2.5 ' + (isOff ? 'opacity-50' : '') + '">' +
              '<div class="grid grid-cols-1 lg:grid-cols-12 gap-3 items-start">' +
                '<div class="lg:col-span-5 flex items-start gap-2.5 min-w-0">' +
                  '<div class="relative w-16 h-16 sm:w-20 sm:h-20 rounded-xl overflow-hidden flex-shrink-0 border bg-stone-100" style="width:64px;height:64px;min-width:64px;">' +
                    '<img src="' + esc(d.photo) + '" onclick="openSuperZoom(this.src, \'' + escJs(d.name) + '\')" class="w-full h-full object-cover cursor-zoom-in">' +
                  '</div>' +
                  '<div class="min-w-0 flex-1 space-y-1">' +
                    '<span class="inline-block text-[9px] font-bold uppercase px-1.5 py-0.5 rounded bg-amber-100 text-[#2E3D28] truncate max-w-full">' + esc(d.category) + '</span>' +
                    '<h4 class="font-bold text-sm text-[#2E3D28] leading-snug break-words">' + esc(d.name) + ' <span class="text-[#D48238] text-xs whitespace-nowrap">(' + curPrice + ' ₽)</span></h4>' +
                    '<div class="flex items-center flex-wrap gap-1 pt-0.5">' +
                      '<button type="button" onclick="openReadyGalleryPopup(' + idx + ')" class="px-1.5 py-1 rounded-lg bg-[#2E3D28] text-[#F2B880] text-[10px] font-bold whitespace-nowrap cursor-pointer">📸 Готовые</button>' +
                      '<label class="px-1.5 py-1 rounded-lg bg-[#D48238] hover:opacity-90 text-white text-[10px] font-bold whitespace-nowrap cursor-pointer">📁 С ПК<input type="file" accept="image/*" class="hidden" onchange="uploadDishPhotoFromPc(' + idx + ', event)"></label>' +
                      '<button type="button" onclick="toggleEditDishForm(' + idx + ')" class="px-1.5 py-1 rounded-lg bg-[#556432] text-white text-[10px] font-bold whitespace-nowrap cursor-pointer">✏️ Ред.</button>' +
                      '<button type="button" onclick="toggleDishDisabled(' + idx + ')" class="px-1.5 py-1 rounded-lg ' + (isOff ? 'bg-emerald-700' : 'bg-amber-500') + ' text-white text-[10px] font-bold whitespace-nowrap cursor-pointer">' + (isOff ? '👁️ Вкл' : '⏸️ Откл') + '</button>' +
                      '<button type="button" onclick="deleteDishTripleConfirm(' + idx + ')" title="Удалить блюдо" class="px-1.5 py-1 rounded-lg bg-rose-700 text-white text-[10px] font-bold whitespace-nowrap cursor-pointer">🗑️</button>' +
                    '</div>' +
                  '</div>' +
                '</div>' +
                '<div class="lg:col-span-7 bg-amber-50/60 rounded-2xl p-2.5 border border-amber-200 space-y-2">' +
                  '<div class="flex flex-wrap gap-1">' +
                    engines.map(e => '<button type="button" onclick="runEngineForDish(' + idx + ',\'' + e.k + '\')" class="px-2 py-1 rounded-lg text-[10px] font-bold cursor-pointer ' + (curEng === e.k ? 'bg-[#2E3D28] text-[#F2B880]' : 'bg-white text-[#2E3D28] border border-amber-300') + '">' + e.lbl + '</button>').join("") +
                  '</div>' +
                  '<div class="grid grid-cols-1 sm:grid-cols-12 gap-2">' +
                    '<div class="sm:col-span-7 flex gap-1.5">' +
                      '<input id="hub-ai-prm-' + idx + '" value="' + esc(pVal) + '" oninput="window.customPromptsPerDish[' + idx + ']=this.value" class="flex-1 min-w-0 px-2.5 py-1.5 rounded-xl bg-white border border-amber-300 text-xs">' +
                      '<button type="button" onclick="generateDishCandidateAI(' + idx + ')" class="px-3 py-1.5 rounded-xl bg-[#D48238] text-white text-[11px] font-bold whitespace-nowrap cursor-pointer">🔍 ИИ</button>' +
                    '</div>' +
                    '<div class="sm:col-span-5 flex gap-1.5">' +
                      '<input id="hub-url-inp-' + idx + '" placeholder="🔗 URL или img/..." class="flex-1 min-w-0 px-2.5 py-1.5 rounded-xl bg-white border border-stone-300 text-xs">' +
                      '<button type="button" onclick="previewManualUrlCandidate(' + idx + ')" class="px-2.5 py-1.5 rounded-xl bg-[#556432] text-white text-[11px] font-bold whitespace-nowrap cursor-pointer">✅ URL</button>' +
                    '</div>' +
                  '</div>' +
                  (diag.length ? '<div class="bg-[#1A2416] text-emerald-300 rounded-xl px-2.5 py-1 font-mono text-[10px]">' + diag.map(l => '<div class="truncate">' + esc(l) + '</div>').join("") + '</div>' : '') +
                '</div>' +
              '</div>' +
              (isEd ? (
                '<div class="bg-[#F6EFE6] rounded-2xl p-3 border-2 border-[#556432]/50 space-y-2 text-xs">' +
                  '<div class="font-bold text-[#2E3D28]">✏️ Редактирование карточки блюда:</div>' +
                  '<div class="grid grid-cols-1 sm:grid-cols-4 gap-2">' +
                    '<input id="ed-dish-name-' + idx + '" value="' + esc(d.name) + '" placeholder="Название" class="sm:col-span-2 px-2.5 py-1.5 rounded-lg bg-white border border-stone-300 font-semibold">' +
                    '<select id="ed-dish-cat-' + idx + '" class="px-2.5 py-1.5 rounded-lg bg-white border border-stone-300 font-semibold">' +
                      cats.filter(c => c !== "Все").map(c => '<option ' + (c === d.category ? 'selected' : '') + '>' + esc(c) + '</option>').join("") +
                    '</select>' +
                    '<div class="grid grid-cols-2 gap-1">' +
                      '<input id="ed-dish-price-' + idx + '" type="number" value="' + curPrice + '" placeholder="Цена ₽" class="px-2.5 py-1.5 rounded-lg bg-white border border-stone-300 font-semibold">' +
                      '<input id="ed-dish-weight-' + idx + '" value="' + esc(d.weight || "") + '" placeholder="Вес" class="px-2.5 py-1.5 rounded-lg bg-white border border-stone-300">' +
                    '</div>' +
                  '</div>' +
                  '<div class="flex flex-wrap gap-2">' +
                    '<input id="ed-dish-desc-' + idx + '" value="' + esc(d.desc || "") + '" placeholder="Состав и описание" class="flex-1 min-w-[200px] px-2.5 py-1.5 rounded-lg bg-white border border-stone-300">' +
                    '<button type="button" onclick="saveDishTextEdits(' + idx + ')" class="px-4 py-1.5 rounded-lg bg-emerald-700 hover:bg-emerald-600 text-white font-bold cursor-pointer">💾 Сохранить</button>' +
                    '<button type="button" onclick="toggleEditDishForm(' + idx + ')" class="px-3 py-1.5 rounded-lg bg-stone-300 text-stone-800 font-semibold cursor-pointer">Отмена</button>' +
                  '</div>' +
                '</div>'
              ) : '') +
              (cand ? (
                '<div class="bg-[#23311E] text-white rounded-2xl p-3 border-2 border-[#D48238] flex flex-col sm:flex-row items-center justify-between gap-3">' +
                  '<div class="flex items-center gap-3">' +
                    '<div class="w-20 h-20 rounded-xl overflow-hidden border-2 border-[#F2B880] bg-stone-800 flex-shrink-0" style="width:80px;height:80px;min-width:80px;">' +
                      '<img src="' + esc(cand.url) + '" onclick="openSuperZoom(this.src, \'' + escJs(d.name) + '\')" class="w-full h-full object-cover cursor-zoom-in">' +
                    '</div>' +
                    '<div class="min-w-0"><span class="px-2 py-0.5 rounded-full bg-[#D48238] text-[10px] font-bold">' + esc(cand.source) + '</span><h5 class="text-sm font-bold text-[#F2B880] mt-1">👁️ Предпросмотр для «' + esc(d.name) + '»</h5></div>' +
                  '</div>' +
                  '<div class="flex sm:flex-col gap-1.5 w-full sm:w-auto">' +
                    '<button type="button" onclick="approveDishCandidate(' + idx + ')" class="flex-1 px-3 py-1.5 rounded-xl bg-emerald-600 text-white font-bold text-xs cursor-pointer">✅ Утвердить</button>' +
                    '<button type="button" onclick="generateDishCandidateAI(' + idx + ')" class="flex-1 px-3 py-1.5 rounded-xl bg-[#D48238] text-white font-bold text-xs cursor-pointer">🎲 Ещё</button>' +
                    '<button type="button" onclick="delete window.pendingDishCandidates[' + idx + '];renderUnifiedSystemHub()" class="px-3 py-1.5 rounded-xl bg-white/10 text-stone-300 text-[11px] cursor-pointer">✕</button>' +
                  '</div>' +
                '</div>'
              ) : '') +
            '</div>';
          }).join("") + '</div>';
        return;
      }

      if (curTab === "tasks") {
        body.innerHTML =
          '<div class="space-y-3">' +
            '<div class="bg-white rounded-2xl p-3 border grid grid-cols-1 sm:grid-cols-12 gap-2">' +
              '<input id="new-tz-task-inp" placeholder="➕ Новая задача..." class="sm:col-span-5 px-3 py-2 rounded-xl border text-xs font-semibold">' +
              '<input id="new-tz-comment-inp" placeholder="💬 Комментарий..." class="sm:col-span-5 px-3 py-2 rounded-xl border text-xs">' +
              '<button type="button" onclick="addNewTaskV10()" class="sm:col-span-2 py-2 rounded-xl bg-[#D48238] text-white font-bold text-xs cursor-pointer">+ Добавить</button>' +
            '</div>' +
            '<div class="md:hidden space-y-2.5">' + tasks.map((t, i) =>
              '<div class="bg-white rounded-2xl p-3 border border-stone-200 space-y-2">' +
                '<div class="flex items-center justify-between gap-2">' +
                  '<span class="font-mono text-[10px] text-stone-400">' + esc(t.date || "") + '</span>' +
                  '<button type="button" onclick="toggleTaskDoneV10(' + i + ')" class="px-2.5 py-1 rounded-xl font-bold text-[11px] text-white whitespace-nowrap cursor-pointer ' + (t.done ? 'bg-emerald-700' : 'bg-rose-600') + '">' + (t.done ? '✅ Сделано' : '❌ Нет') + '</button>' +
                '</div>' +
                '<div class="text-xs font-bold text-[#2E3D28] leading-snug">' + esc(t.title) + '</div>' +
                '<input value="' + esc(t.comment || "") + '" oninput="updateTaskCommentV10(' + i + ',this.value)" placeholder="Комментарий..." class="w-full px-2.5 py-1.5 rounded-lg border border-stone-200 bg-stone-50 text-xs">' +
              '</div>'
            ).join("") + '</div>' +
            '<div class="hidden md:block bg-white rounded-2xl border overflow-x-auto"><table class="w-full text-left border-collapse min-w-[740px]">' +
              '<thead class="bg-[#2E3D28] text-[#F2B880] text-[10px] uppercase"><tr><th class="p-3 w-32">Дата</th><th class="p-3">Задача</th><th class="p-3 w-28 text-center">Статус</th><th class="p-3 w-[38%]">Комментарий</th></tr></thead>' +
              '<tbody class="divide-y text-xs">' + tasks.map((t, i) =>
                '<tr><td class="p-3 font-mono text-[10px]">' + esc(t.date || "") + '</td><td class="p-3 font-semibold">' + esc(t.title) + '</td><td class="p-3 text-center"><button type="button" onclick="toggleTaskDoneV10(' + i + ')" class="px-2.5 py-1 rounded-xl font-bold text-[11px] text-white whitespace-nowrap cursor-pointer ' + (t.done ? 'bg-emerald-700' : 'bg-rose-600') + '">' + (t.done ? '✅ Сделано' : '❌ Нет') + '</button></td><td class="p-3"><input value="' + esc(t.comment || "") + '" oninput="updateTaskCommentV10(' + i + ',this.value)" class="w-full px-2.5 py-1.5 rounded-lg border text-xs"></td></tr>'
              ).join("") + '</tbody></table></div>' +
          '</div>';
        return;
      }

      if (curTab === "logs") {
        body.innerHTML = '<div class="space-y-2">' + logs.map(l => '<div class="bg-white rounded-2xl p-3 border"><div class="flex flex-wrap justify-between gap-1"><span class="px-2.5 py-0.5 rounded-full bg-[#2E3D28] text-[#F2B880] text-xs font-bold">' + esc(l.version) + '</span><span class="text-xs text-stone-400">' + esc(l.timestamp) + '</span></div><div class="text-xs font-bold text-[#D48238] mt-1">' + esc(l.model || "") + '</div><p class="text-xs text-stone-700">' + esc(l.status || "") + '</p></div>').join("") + '</div>';
        return;
      }

      if (curTab === "ideas") {
        const notes = window.getSavedIdeasNotes();
        body.innerHTML = '<div class="space-y-3"><div class="bg-white rounded-2xl p-3 border flex gap-2"><input id="new-idea-note-inp" placeholder="Запишите идею..." class="flex-1 px-3 py-1.5 rounded-xl border text-xs"><button type="button" onclick="addNewIdeaNote()" class="px-4 py-1.5 rounded-xl bg-[#2E3D28] text-[#F2B880] font-bold text-xs cursor-pointer">💾 Сохранить</button></div>' +
          notes.map(n => '<div class="bg-white rounded-2xl p-3 border flex justify-between gap-2"><p class="text-xs font-semibold">' + esc(n.text) + '</p><span class="text-[10px] text-stone-400 whitespace-nowrap">' + esc(n.date) + '</span></div>').join("") + '</div>';
        return;
      }

      body.innerHTML =
        '<div class="grid grid-cols-1 lg:grid-cols-2 gap-3">' +
          '<div class="bg-white rounded-2xl p-4 border space-y-3">' +
            '<h4 class="text-base font-bold text-[#2E3D28]">🛠️ Инженерные переключатели</h4>' +
            '<div class="p-3 rounded-xl bg-emerald-50 border border-[#556432]/40 space-y-2">' +
              '<div class="text-xs font-bold text-[#2E3D28]">🎛️ Кнопка «Живой конструктор окон и фото» на сайте:</div>' +
              '<div class="grid grid-cols-3 gap-1.5">' +
                '<button type="button" onclick="if(window.setLcEnabledInHub)window.setLcEnabledInHub(true)" class="h-9 px-2 rounded-lg text-[10px] sm:text-[11px] font-bold whitespace-nowrap inline-flex items-center justify-center cursor-pointer ' + (lcOn ? 'bg-[#2E3D28] text-[#F2B880]' : 'bg-white border') + '">👁️ Показать</button>' +
                '<button type="button" onclick="if(window.setLcEnabledInHub)window.setLcEnabledInHub(false)" class="h-9 px-2 rounded-lg text-[10px] sm:text-[11px] font-bold whitespace-nowrap inline-flex items-center justify-center cursor-pointer ' + (!lcOn ? 'bg-rose-700 text-white' : 'bg-white border') + '">🔒 Скрыть</button>' +
                '<button type="button" onclick="if(window.setLcEnabledInHub){window.setLcEnabledInHub(true);closeUnifiedSystemHub();window.toggleLcMode(true);}" class="h-9 px-2 rounded-lg bg-[#D48238] text-white text-[10px] sm:text-[11px] font-bold whitespace-nowrap inline-flex items-center justify-center cursor-pointer">🚀 Открыть</button>' +
              '</div>' +
            '</div>' +
            '<div class="p-3 rounded-xl bg-stone-50 border border-stone-200 space-y-2">' +
              '<div class="flex flex-wrap items-center justify-between gap-2">' +
                '<div class="text-xs text-stone-700"><strong>🔐 Видимость Шестерёнки ⚙️:</strong> сейчас видна в подвале.</div>' +
                '<button type="button" onclick="window.hideAdminGearWithLock()" class="h-9 px-3 rounded-lg bg-stone-800 hover:bg-rose-700 text-white text-[11px] font-bold whitespace-nowrap cursor-pointer">🔒 Скрыть Шестерёнку</button>' +
              '</div>' +
              '<div class="flex items-center gap-1.5 text-[11px] text-stone-500">' +
                '<span>Как вернуть после скрытия</span>' +
                '<span class="relative inline-flex items-center group">' +
                  '<button type="button" onclick="this.nextElementSibling.classList.toggle(\'hidden\')" aria-label="Показать пароль" class="w-5 h-5 rounded-full bg-stone-200 hover:bg-[#2E3D28] hover:text-[#F2B880] text-stone-700 text-[11px] font-bold inline-flex items-center justify-center cursor-pointer">?</button>' +
                  '<span class="hidden group-hover:block absolute bottom-full left-0 sm:left-auto sm:right-0 mb-2 w-60 p-2.5 rounded-xl bg-[#1B2616] text-[#FFFDF9] text-[11px] leading-snug shadow-2xl border border-[#F2B880]/45 z-50">' +
                    'Нажмите <strong>3 раза</strong> на логотип кафе (Голубку) и введите пароль: <code class="px-1.5 py-0.5 rounded bg-black/50 text-[#F2B880] font-mono font-bold">mirmirforever</code>' +
                  '</span>' +
                '</span>' +
              '</div>' +
            '</div>' +
          '</div>' +
          '<div class="bg-[#2E3D28] text-white rounded-2xl p-4 flex flex-col justify-between gap-3">' +
            '<div><span class="text-[10px] font-bold uppercase text-[#F2B880]">ДНК ПЛАТФОРМЫ • v1.3</span><h4 class="text-lg font-bold mt-0.5">🧬 Мастер-Промпт архитектуры</h4></div>' +
            '<div class="flex flex-wrap gap-2"><button type="button" onclick="openMasterPromptModal()" class="px-4 py-2 rounded-xl bg-[#D48238] text-white text-xs font-bold cursor-pointer">📖 Открыть Промпт</button><button type="button" onclick="downloadMasterPromptFile()" class="px-4 py-2 rounded-xl bg-white/15 text-white text-xs font-bold cursor-pointer">💾 Скачать .TXT</button></div>' +
          '</div>' +
        '</div>';
    };

    // 12. Отрисовка Электронного меню
    window.renderDishes = function() {
      syncMenuWithCustomAndDeleted();
      if (typeof applyManualOverridesToMenuData === "function") applyManualOverridesToMenuData();
      const tabsBox = document.getElementById("menu-cat-tabs");
      const grid = document.getElementById("menu-dishes-grid");
      if (!grid) return;
      const cats = ["Все", ...Array.from(new Set(DATA.menu.map(d => d.category)))];
      if (tabsBox) {
        tabsBox.className = "flex items-center gap-1.5 overflow-x-auto no-scrollbar py-2 shrink-0 min-h-[46px]";
        tabsBox.innerHTML =
          '<button type="button" onclick="window.hapticTick(8);closeMenu();openBowlBuilder()" class="h-8 px-3 rounded-full text-xs font-bold bg-[#D48238] text-white whitespace-nowrap inline-flex items-center flex-shrink-0 cursor-pointer">🥗 Собрать Боул</button>' +
          cats.map(c =>
            '<button type="button" onclick="window.hapticTick(8);currentMenuCategory=\'' + escJs(c) + '\';renderDishes()" class="h-8 px-3 rounded-full text-xs font-semibold whitespace-nowrap inline-flex items-center flex-shrink-0 cursor-pointer transition ' +
            (currentMenuCategory === c ? 'bg-[#2E3D28] text-[#F2B880]' : 'bg-white text-[#2E3D28] border border-stone-300 hover:bg-amber-50') + '">' + esc(c) + '</button>'
          ).join("");
      }
      const q = (document.getElementById("menu-search-inp")?.value || "").toLowerCase();
      const filtered = DATA.menu.filter(d => (currentMenuCategory === "Все" || d.category === currentMenuCategory) && (!q || d.name.toLowerCase().includes(q) || (d.desc || "").toLowerCase().includes(q)));

      grid.className = "grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3.5 items-start";
      grid.innerHTML = filtered.map(d => {
        const realIdx = DATA.menu.indexOf(d);
        const isOff = window.isDishDisabled(d.name);
        const actBtns = isOff
          ? '<div class="pt-2 border-t flex justify-between"><span class="text-xs font-bold text-amber-800">⏸️ Временно не готовится</span><span class="text-sm font-bold text-stone-400">' + (d.sizes ? d.sizes[0].price : d.price) + ' ₽</span></div>'
          : ((d.sizes && d.sizes.length > 1)
              ? '<div class="grid grid-cols-2 gap-1.5 pt-2">' + d.sizes.map((sz, sIdx) => '<button type="button" onclick="addToCart(' + realIdx + ',' + sIdx + ')" class="py-1.5 px-2 rounded-xl bg-[#556432] hover:bg-[#D48238] text-white font-bold text-[11px] cursor-pointer">' + esc(sz.label) + ' • ' + sz.price + ' ₽ +</button>').join("") + '</div>'
              : '<div class="flex items-center justify-between pt-2 border-t border-stone-100"><div><span class="text-[11px] text-stone-400 font-semibold block leading-none">' + esc(d.weight || "") + '</span><strong class="text-base font-bold text-[#2E3D28]">' + d.price + ' ₽</strong></div><button type="button" onclick="addToCart(' + realIdx + ',0)" class="px-3.5 py-1.5 rounded-xl bg-[#D48238] hover:opacity-95 text-white font-bold text-xs cursor-pointer">+ В корзину</button></div>');

        return '<div class="zoom-card bg-white rounded-2xl p-3 border border-stone-200 shadow-xs flex flex-col gap-2 ' + (isOff ? 'opacity-40 grayscale-[35%]' : '') + '">' +
          '<div class="relative h-40 rounded-xl overflow-hidden bg-[#1D2918]">' +
            '<img src="' + esc(d.photo) + '" onclick="openSuperZoom(this.src, \'' + escJs(d.name) + '\')" class="w-full h-full cursor-zoom-in">' +
            '<button type="button" onclick="openSuperZoom(\'' + escJs(d.photo) + '\', \'' + escJs(d.name) + '\')" class="absolute bottom-2 right-2 w-7 h-7 rounded-full bg-black/75 hover:bg-[#D48238] text-white text-xs cursor-pointer">🔍</button>' +
          '</div>' +
          '<div class="space-y-0.5">' +
            '<span class="text-[10px] font-bold uppercase text-[#556432] tracking-wide">' + esc(d.category) + '</span>' +
            '<h4 class="text-base font-bold text-[#2E3D28] leading-snug">' + esc(d.name) + '</h4>' +
            (d.desc ? '<p class="text-xs text-stone-600 leading-relaxed line-clamp-3">' + esc(d.desc) + '</p>' : '') +
          '</div>' +
          actBtns +
        '</div>';
      }).join("") +
      '<div class="col-span-full text-center text-[11px] text-stone-500 pt-2 pb-1 border-t border-stone-200/70">🍽️ Подача блюд может отличаться от представленных фотографий.</div>';

      window.applyNoCropAmbientPhotos();
    };

    // 13. Единое закрытие верхнего окна по Escape и мобильному жесту «Назад»
    function closeTopmostModal() {
      const order = [
        "super-zoom-lightbox", "mirmir-news-reader-modal", "lc-photo-picker-modal",
        "ready-gallery-popup", "master-prompt-modal", "cart-modal", "cart-drawer",
        "unified-system-hub", "menu-modal", "bowl-modal",
        "cafe-shop-modal", "book-table-modal", "delivery-modal", "radio-selector-modal"
      ];
      for (let i = 0; i < order.length; i++) {
        const id = order[i];
        const el = document.getElementById(id);
        if (el && !el.classList.contains("hidden") && window.getComputedStyle(el).display !== "none") {
          el.classList.add("hidden");
          el.classList.remove("flex");
          if (id === "unified-system-hub") document.body.classList.remove("hub-modal-open");
          return true;
        }
      }
      return false;
    }

    document.addEventListener("keydown", function(ev) {
      if (ev.key === "Escape") {
        window.closeNewsHoverPop();
        if (closeTopmostModal()) ev.preventDefault();
      }
    });

    window.addEventListener("popstate", () => {
      window.closeNewsHoverPop();
      closeTopmostModal();
    });

    // === [START v13_shop_cart_fix] ===
    (function() {
      function parseShopPrice(val) {
        if (typeof val === "number" && !isNaN(val)) return val;
        const m = String(val || "").replace(/\s+/g, "").match(/\d+/);
        return m ? parseInt(m[0], 10) : 0;
      }

      function getLiveCartRef() {
        try {
          if (typeof cart !== "undefined" && Array.isArray(cart)) return cart;
        } catch (e) {}
        if (!Array.isArray(window.cart)) window.cart = [];
        return window.cart;
      }

      function detectQtyField() {
        try {
          const src = (typeof addToCart === "function") ? addToCart.toString() : "";
          if (/\.count\b|\bcount\s*:/.test(src) && !/\.qty\b|\bqty\s*:/.test(src)) return "count";
        } catch (e) {}
        return "qty";
      }

      window.addShopItemToCart = function(idxOrObj) {
        const list = (window.DATA && Array.isArray(DATA.shop)) ? DATA.shop : [];
        let item = null;
        let idx = -1;
        if (typeof idxOrObj === "number") {
          idx = idxOrObj;
          item = list[idx];
        } else if (typeof idxOrObj === "string") {
          idx = list.findIndex(x => x && (String(x.id) === idxOrObj || x.name === idxOrObj));
          item = idx !== -1 ? list[idx] : null;
        } else if (idxOrObj && typeof idxOrObj === "object") {
          item = idxOrObj;
          idx = list.indexOf(item);
        }
        if (!item) {
          if (typeof showToast === "function") showToast("⚠️ Товар магазина не найден");
          return;
        }

        const c = getLiveCartRef();
        const qtyKey = detectQtyField();
        const priceNum = parseShopPrice(item.price);
        const itemId = "shop_" + (item.id || (idx >= 0 ? idx : item.name));
        const itemName = item.name || item.title || "Товар магазина";

        const existing = c.find(x => x && (x.id === itemId || x.key === itemId || x.name === itemName));
        if (existing) {
          existing[qtyKey] = (Number(existing[qtyKey]) || 1) + 1;
        } else {
          const entry = {
            id: itemId,
            key: itemId,
            name: itemName,
            price: priceNum,
            weight: item.weight || "",
            size: item.weight || "Магазин",
            label: item.weight || "Магазин",
            photo: item.photo || "img/cafe_shop_corner.jpg",
            category: "Магазин кафе"
          };
          entry[qtyKey] = 1;
          c.push(entry);
        }

        ["updateCartUI", "renderCart", "updateCart", "saveCart", "syncCart"].forEach(fn => {
          if (typeof window[fn] === "function") {
            try { window[fn](); } catch (e) {}
          }
        });
        if (typeof window.hapticTick === "function") window.hapticTick(12);
        if (typeof window.syncMainCartBadge === "function") window.syncMainCartBadge(true);
        if (typeof window.showToast === "function") {
          window.showToast("🛍️ В корзине: " + itemName + (priceNum ? " (" + priceNum + " ₽)" : ""));
        }
      };

      window.addShopToCart = window.addShopItemToCart;
      window.addShopItem = window.addShopItemToCart;
      window.addCafeShopItem = window.addShopItemToCart;

      function bindShopModalCartButtons() {
        const grid = document.getElementById("cafe-shop-grid");
        const list = (window.DATA && Array.isArray(DATA.shop)) ? DATA.shop : [];
        if (grid && list.length) {
          const cards = Array.from(grid.children).filter(el => el.tagName !== "SCRIPT");
          cards.forEach((card, cardIdx) => {
            const titleEl = card.querySelector("h3, h4, strong, .font-bold");
            const cardTitle = titleEl ? titleEl.textContent.trim().toLowerCase() : "";
            let shopIdx = list.findIndex(it => it && it.name && cardTitle && cardTitle.includes(it.name.toLowerCase()));
            if (shopIdx === -1 && cardIdx < list.length) shopIdx = cardIdx;
            if (shopIdx === -1) return;

            card.querySelectorAll("button").forEach(btn => {
              if (btn.dataset.v13ShopBound) return;
              const txt = (btn.textContent || "").toLowerCase();
              const oc = (btn.getAttribute("onclick") || "").toLowerCase();
              if (txt.includes("🔍") || oc.includes("opensuperzoom")) return;
              if (txt.includes("корзин") || txt.includes("заказ") || txt.includes("купить") || txt.includes("+") || oc.includes("shop") || oc.includes("cart")) {
                const clone = btn.cloneNode(true);
                clone.removeAttribute("onclick");
                clone.dataset.v13ShopBound = "1";
                clone.addEventListener("click", function(ev) {
                  ev.preventDefault();
                  ev.stopPropagation();
                  window.addShopItemToCart(shopIdx);
                });
                btn.replaceWith(clone);
              }
            });
          });
        }

        const shopModal = document.getElementById("cafe-shop-modal");
        const shopHeader = shopModal ? shopModal.querySelector("div > div:first-child") : null;
        if (shopHeader && !document.getElementById("v13-shop-modal-cart-btn")) {
          const existingBtn = Array.from(shopHeader.querySelectorAll("button")).find(b =>
            (b.getAttribute("onclick") || "").includes("toggleCart") || (b.textContent || "").includes("Корзина")
          );
          if (existingBtn) {
            existingBtn.id = "v13-shop-modal-cart-btn";
            if (!existingBtn.querySelector("#v13-shop-cart-count")) {
              const sp = document.createElement("span");
              sp.id = "v13-shop-cart-count";
              sp.className = "ml-1.5 px-1.5 py-0.5 rounded-full bg-[#1F2B1A] text-[#F2B880] text-[10px] leading-none font-bold";
              sp.textContent = "0";
              existingBtn.appendChild(sp);
            }
          } else {
            const btn = document.createElement("button");
            btn.id = "v13-shop-modal-cart-btn";
            btn.type = "button";
            btn.setAttribute("onclick", "toggleCart()");
            btn.className = "h-9 px-3 rounded-xl bg-[#D48238] hover:opacity-95 text-white font-bold text-xs inline-flex items-center gap-1.5 whitespace-nowrap cursor-pointer shadow flex-shrink-0";
            btn.innerHTML = '<span>🛒</span><span class="hidden sm:inline">Корзина</span><span id="v13-shop-cart-count" class="px-1.5 py-0.5 rounded-full bg-[#1F2B1A] text-[#F2B880] text-[10px] leading-none font-bold">0</span>';
            shopHeader.appendChild(btn);
          }
        }
        if (typeof window.syncMainCartBadge === "function") window.syncMainCartBadge(false);
      }

      if (typeof window.openCafeShopModal === "function" && !window.openCafeShopModal._v13ShopPatched) {
        const _origOpenShop = window.openCafeShopModal;
        window.openCafeShopModal = function() {
          const res = _origOpenShop.apply(this, arguments);
          setTimeout(bindShopModalCartButtons, 35);
          return res;
        };
        window.openCafeShopModal._v13ShopPatched = true;
      }

      if (typeof window.syncMainCartBadge === "function" && !window.syncMainCartBadge._v13ShopBadge) {
        const _origSync = window.syncMainCartBadge;
        window.syncMainCartBadge = function(allowPulse) {
          const res = _origSync.apply(this, arguments);
          const mainCnt = document.getElementById("v10-main-cart-count");
          const shopCnt = document.getElementById("v13-shop-cart-count");
          if (mainCnt && shopCnt) shopCnt.textContent = mainCnt.textContent;
          return res;
        };
        window.syncMainCartBadge._v13ShopBadge = true;
      }
    })();
    // === [END v13_shop_cart_fix] ===

    // === [START v13_vk_brand_assets] ===
    (function() {
      const AVATAR_SRC = "img/vk_brand_avatar.jpg";
      const COVER_SRC = "img/vk_brand_cover.jpg";

      function softenNewsCardsForWatermark() {
        const grid = document.getElementById("posts-grid");
        if (!grid) return;
        grid.querySelectorAll("article").forEach(card => {
          card.style.backgroundColor = "rgba(255, 253, 249, 0.90)";
          card.style.backdropFilter = "blur(3px)";
        });
      }

      window.applyVkBrandGraphics = function() {
        // 1. Возвращаем круглый аватар кафе везде (и в шапке/карте, и в боковых полях экрана)
        document.querySelectorAll("[data-dove-holder]").forEach(el => {
          el.style.removeProperty("display");
          if (el.dataset.vkBrandAvatarApplied === "1") return;
          el.dataset.vkBrandAvatarApplied = "1";
          const fallbackSvg = el.innerHTML || (typeof SIGN_DOVE_SVG !== "undefined" ? SIGN_DOVE_SVG : "");
          const img = document.createElement("img");
          img.src = AVATAR_SRC;
          img.alt = "Мир Мир — Веган кафе";
          img.className = "w-full h-full object-cover rounded-full border border-[#D48238]/60 shadow-xs";
          img.onload = function() {
            el.innerHTML = "";
            el.appendChild(img);
          };
          img.onerror = function() {
            if (!el.innerHTML.trim() && fallbackSvg) el.innerHTML = fallbackSvg;
          };
        });

        // 2. Единое полотно (#F7E7D5) от Новостей до низа Меню с водяным знаком обложки ВК
        const postsGrid = document.getElementById("posts-grid");
        const newsSec = document.getElementById("news-section-wrap") || (postsGrid ? postsGrid.closest("section") : null);
        const catGrid = document.getElementById("cat-showcase-grid");
        const menuSec = catGrid ? catGrid.closest("section") : null;

        if (newsSec && !document.getElementById("v13-brand-canvas-wrap")) {
          const probe = new Image();
          probe.onload = function() {
            if (document.getElementById("v13-brand-canvas-wrap")) return;

            ["v13-vk-brand-cover-banner", "v13-vk-brand-cover-hero", "v13-vk-bg-corner-link", "v13-cafe-pulse-bar"].forEach(oldId => {
              const oldEl = document.getElementById(oldId);
              if (oldEl) oldEl.remove();
            });

            const canvasWrap = document.createElement("div");
            canvasWrap.id = "v13-brand-canvas-wrap";
            canvasWrap.className = "relative rounded-[28px] sm:rounded-[32px] overflow-hidden border border-[#556432]/25 shadow-sm mb-5 bg-[#F7E7D5]";
            canvasWrap.style.backgroundImage =
              "radial-gradient(circle at 10% 58%, rgba(212, 130, 56, 0.12), transparent 38%), " +
              "radial-gradient(circle at 90% 64%, rgba(85, 100, 50, 0.12), transparent 40%), " +
              "radial-gradient(circle at 16% 96%, rgba(85, 100, 50, 0.12), transparent 42%), " +
              "radial-gradient(circle at 86% 95%, rgba(212, 130, 56, 0.12), transparent 42%)";

            // Слой водяного знака: обложка мягко впечатана в фон без лишней высоты
            const wmLayer = document.createElement("div");
            wmLayer.id = "v13-vk-watermark-layer";
            wmLayer.className = "pointer-events-none select-none absolute inset-x-0 top-0 z-0 overflow-hidden";
            wmLayer.style.webkitMaskImage = "linear-gradient(to bottom, rgba(0,0,0,0.95) 0%, rgba(0,0,0,0.72) 68%, rgba(0,0,0,0) 100%)";
            wmLayer.style.maskImage = "linear-gradient(to bottom, rgba(0,0,0,0.95) 0%, rgba(0,0,0,0.72) 68%, rgba(0,0,0,0) 100%)";
            wmLayer.innerHTML =
              '<img src="' + COVER_SRC + '" alt="" aria-hidden="true" ' +
              'class="w-full h-auto block object-contain opacity-[0.34] sm:opacity-[0.38] mix-blend-multiply">';

            newsSec.parentNode.insertBefore(canvasWrap, newsSec);
            canvasWrap.appendChild(wmLayer);
            canvasWrap.appendChild(newsSec);

            // Секция новостей прозрачная — заголовок и карточки лежат прямо поверх водяного знака
            newsSec.className = "relative z-10 px-3 sm:px-6 pt-4 sm:pt-6 pb-3 sm:pb-4";
            newsSec.style.background = "transparent";
            newsSec.style.border = "none";
            newsSec.style.boxShadow = "none";

            const hdr = newsSec.firstElementChild;
            if (hdr && hdr.id !== "posts-grid") {
              hdr.style.background = "transparent";
              hdr.style.border = "none";
              hdr.style.padding = "0";
            }

            // Присоединяем секцию «Меню кафе по разделам» (до Супов и ниже) в то же полотно
            if (menuSec && menuSec !== newsSec) {
              canvasWrap.appendChild(menuSec);
              menuSec.className = "relative z-10 px-3 sm:px-6 pt-3 sm:pt-4 pb-5 sm:pb-7 border-t border-[#556432]/15 mt-1";
              menuSec.style.background = "transparent";
              menuSec.style.borderLeft = "none";
              menuSec.style.borderRight = "none";
              menuSec.style.borderBottom = "none";
              menuSec.style.boxShadow = "none";
            }

            softenNewsCardsForWatermark();
            if (typeof window.applyNoCropAmbientPhotos === "function") {
              setTimeout(window.applyNoCropAmbientPhotos, 80);
            }
          };
          probe.src = COVER_SRC;
        } else {
          softenNewsCardsForWatermark();
        }
      };

      setTimeout(window.applyVkBrandGraphics, 60);
      setTimeout(window.applyVkBrandGraphics, 450);
    })();
    // === [END v13_vk_brand_assets] ===

    // === [START v13_ios_safari_ux] ===
    (function() {
      const ua = navigator.userAgent || "";
      const isIOS = /iPad|iPhone|iPod/.test(ua) || (navigator.platform === "MacIntel" && navigator.maxTouchPoints > 1);
      const hasNativeVibrate = Boolean(navigator && typeof navigator.vibrate === "function");

      // 1. Тактильный отклик: на Android — родной vibrate, на iOS — Taptic Engine через <input switch>
      let _iosTapticLabel = null;
      let _lastTapticTs = 0;

      function ensureIosTapticSwitch() {
        if (_iosTapticLabel || !document.body) return _iosTapticLabel;
        const lbl = document.createElement("label");
        lbl.setAttribute("aria-hidden", "true");
        lbl.style.cssText = "position:fixed;top:0;left:0;width:1px;height:1px;opacity:0.001;pointer-events:none;overflow:hidden;z-index:-1;";
        const inp = document.createElement("input");
        inp.type = "checkbox";
        inp.setAttribute("switch", "");
        inp.tabIndex = -1;
        inp.setAttribute("aria-hidden", "true");
        lbl.appendChild(inp);
        document.body.appendChild(lbl);
        _iosTapticLabel = lbl;
        return lbl;
      }

      window.triggerIosTaptic = function() {
        if (!isIOS || hasNativeVibrate) return;
        const now = Date.now();
        if (now - _lastTapticTs < 45) return;
        _lastTapticTs = now;
        try {
          const lbl = ensureIosTapticSwitch();
          if (lbl) lbl.click();
        } catch (e) {}
      };

      const _prevHaptic = window.hapticTick;
      window.hapticTick = function(ms) {
        if (hasNativeVibrate) {
          if (typeof _prevHaptic === "function") {
            _prevHaptic(ms);
          } else {
            try { navigator.vibrate(ms || 10); } catch (e) {}
          }
          return;
        }
        if (isIOS) window.triggerIosTaptic();
      };

      if (isIOS && !hasNativeVibrate) {
        document.addEventListener("pointerdown", function(ev) {
          const hit = ev.target && ev.target.closest("button, a, label, [role='button'], .zoom-card");
          if (hit) window.triggerIosTaptic();
        }, { passive: true, capture: true });
      }

      // 2. Стили для нормальной прокрутки списков внутри модалок (особенно в iOS WebKit)
      if (!document.getElementById("mirmir-ios-modal-scroll-css")) {
        const st = document.createElement("style");
        st.id = "mirmir-ios-modal-scroll-css";
        st.textContent = `
          #menu-modal, #cafe-shop-modal, #bowl-modal, #unified-system-hub,
          #cart-modal, #cart-drawer, #book-table-modal, #delivery-modal,
          #radio-selector-modal, #ready-gallery-popup, #master-prompt-modal,
          #super-zoom-lightbox, #mirmir-news-reader-modal {
            overscroll-behavior: contain !important;
          }
          #menu-modal > div, #cafe-shop-modal > div, #bowl-modal > div,
          #unified-system-hub > div, #cart-modal > div {
            max-height: 90dvh !important;
            display: flex !important;
            flex-direction: column !important;
            overflow: hidden !important;
          }
          #menu-dishes-grid, #cafe-shop-grid, #hub-main-body, #unified-hub-body,
          #menu-modal .overflow-y-auto, #cafe-shop-modal .overflow-y-auto,
          #bowl-modal .overflow-y-auto, #unified-system-hub .overflow-y-auto,
          #cart-modal .overflow-y-auto, #mirmir-news-reader-modal .overflow-y-auto {
            min-height: 0 !important;
            overflow-y: auto !important;
            -webkit-overflow-scrolling: touch !important;
            overscroll-behavior-y: contain !important;
            touch-action: pan-y !important;
          }
          #v10-quick-cats-strip, #menu-cat-tabs, #posts-grid, #hub-top-tabs, #unified-hub-tabs {
            -webkit-overflow-scrolling: touch !important;
            overscroll-behavior-x: contain !important;
          }
        `;
        document.head.appendChild(st);
      }

      // 3. Жёсткая фиксация подложки страницы при открытых модалках (ТОЛЬКО для iOS)
      if (isIOS) {
        const MODAL_IDS = [
          "menu-modal", "cafe-shop-modal", "bowl-modal", "unified-system-hub",
          "cart-modal", "cart-drawer", "book-table-modal", "delivery-modal",
          "radio-selector-modal", "ready-gallery-popup", "master-prompt-modal",
          "super-zoom-lightbox", "mirmir-news-reader-modal", "lc-photo-picker-modal"
        ];

        let _iosBodyLocked = false;
        let _iosSavedScrollY = 0;

        function isAnyModalVisible() {
          for (let i = 0; i < MODAL_IDS.length; i++) {
            const el = document.getElementById(MODAL_IDS[i]);
            if (!el) continue;
            if (!el.classList.contains("hidden") && window.getComputedStyle(el).display !== "none") {
              return true;
            }
          }
          return false;
        }

        function syncIosBodyScrollLock() {
          if (!document.body) return;
          const shouldLock = isAnyModalVisible();
          if (shouldLock && !_iosBodyLocked) {
            _iosSavedScrollY = window.scrollY || window.pageYOffset || 0;
            _iosBodyLocked = true;
            document.documentElement.style.overflow = "hidden";
            document.body.style.position = "fixed";
            document.body.style.top = "-" + _iosSavedScrollY + "px";
            document.body.style.left = "0";
            document.body.style.right = "0";
            document.body.style.width = "100%";
            document.body.style.overflow = "hidden";
          } else if (!shouldLock && _iosBodyLocked) {
            _iosBodyLocked = false;
            document.documentElement.style.removeProperty("overflow");
            document.body.style.removeProperty("position");
            document.body.style.removeProperty("top");
            document.body.style.removeProperty("left");
            document.body.style.removeProperty("right");
            document.body.style.removeProperty("width");
            document.body.style.removeProperty("overflow");
            window.scrollTo(0, _iosSavedScrollY);
          }
        }

        function hasScrollableAncestor(target) {
          let node = target;
          while (node && node !== document.body && node !== document.documentElement) {
            if (node.nodeType === 1) {
              const cs = window.getComputedStyle(node);
              const oy = cs.overflowY;
              const ox = cs.overflowX;
              if ((oy === "auto" || oy === "scroll") && node.scrollHeight > node.clientHeight + 2) return true;
              if ((ox === "auto" || ox === "scroll") && node.scrollWidth > node.clientWidth + 2) return true;
            }
            node = node.parentElement;
          }
          return false;
        }

        document.addEventListener("touchmove", function(ev) {
          if (!_iosBodyLocked) return;
          if (!hasScrollableAncestor(ev.target)) {
            ev.preventDefault();
          }
        }, { passive: false });

        function attachModalObservers() {
          if (!document.body) return;
          const obs = new MutationObserver(syncIosBodyScrollLock);
          MODAL_IDS.forEach(id => {
            const el = document.getElementById(id);
            if (el) obs.observe(el, { attributes: true, attributeFilter: ["class", "style"] });
          });
          obs.observe(document.body, { childList: true });
          syncIosBodyScrollLock();
        }

        if (document.readyState === "loading") {
          document.addEventListener("DOMContentLoaded", attachModalObservers);
        } else {
          attachModalObservers();
        }
        setInterval(syncIosBodyScrollLock, 350);
      }
    })();
    // === [END v13_ios_safari_ux] ===

    // === [START v13_gha_status_panel] ===
    (function() {
      const GHA_AUTO_ENABLED = false;
      const GHA_WORKFLOW_URL = 'https://github.com/vitvseom-stack/mirmir/actions/workflows/update_vk.yml';

      function injectGhaEngineeringBar() {
        const hub = document.getElementById('unified-system-hub');
        if (!hub) return;
        const card = hub.querySelector(':scope > div') || hub.firstElementChild;
        if (!card || document.getElementById('v13-gha-eng-bar')) return;

        const bar = document.createElement('div');
        bar.id = 'v13-gha-eng-bar';
        bar.className = 'px-3 sm:px-5 py-2.5 border-t border-[#556432]/20 bg-[#F7E7D5]/85 flex flex-wrap items-center justify-between gap-2 text-xs';
        const badge = GHA_AUTO_ENABLED
          ? '<span class="px-2 py-0.5 rounded-full bg-emerald-700 text-white font-bold">🟢 ВКЛ (2 раза/день)</span>'
          : '<span class="px-2 py-0.5 rounded-full bg-amber-700 text-white font-bold">⏸️ НА ПАУЗЕ</span>';

        bar.innerHTML =
          '<div class="flex items-center flex-wrap gap-2 text-[#2E3D28]">' +
            '<span class="font-bold">🤖 Автообновление ВК (GitHub Actions):</span>' +
            badge +
            '<span class="text-[11px] opacity-75">Переключить: run.bat → [9] или на GitHub</span>' +
          '</div>' +
          '<a href="' + GHA_WORKFLOW_URL + '" target="_blank" ' +
            'class="px-3 py-1 rounded-xl bg-[#2E3D28] hover:bg-[#556432] text-[#F2B880] font-bold transition whitespace-nowrap">' +
            'Открыть в GitHub Actions ↗</a>';
        card.appendChild(bar);
      }

      if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', () => setTimeout(injectGhaEngineeringBar, 250));
      } else {
        setTimeout(injectGhaEngineeringBar, 250);
      }
      setInterval(injectGhaEngineeringBar, 1200);
    })();
    // === [END v13_gha_status_panel] ===

    window.addEventListener("DOMContentLoaded", () => {
      syncMenuWithCustomAndDeleted();
      hookCartFunctions();
      applyV13CleanLayout();
      if (typeof applyManualOverridesToMenuData === "function") applyManualOverridesToMenuData();
      if (typeof rollRandomGastroPulse === "function") rollRandomGastroPulse();
      window.renderInteriorSlideState();
      window.renderHeroRightColumn();
      window.renderNewsPosts();
      window.renderCategoryShowcaseAndRail();
      window.applyNoCropAmbientPhotos();
      bindHoverPauseHandlers();
      window.resetInteriorTimer();
      window.reset3DTimer();
      window.resetSpecialsTimer();
      window.syncMainCartBadge(false);
      setInterval(() => window.syncMainCartBadge(false), 450);
    });
  </script>
  <script src="live_constructor.js?v=1.0"></script>
</body>
</html>
"""
    return tpl_html + v13_js


def build_clean_master_prompt_text():
    if os.path.exists("MASTER_PROMPT_MIRMIR.txt"):
        try:
            txt = sanitize_text(open("MASTER_PROMPT_MIRMIR.txt", "r", encoding="utf-8").read().strip())
            open("MASTER_PROMPT_MIRMIR.txt", "w", encoding="utf-8").write(txt)
            if len(txt) > 500:
                return txt
        except Exception:
            pass
    return "ТЕХНИЧЕСКОЕ ЗАДАНИЕ (МАСТЕР-ПРОМПТ) ПЛАТФОРМЫ ВЕГАН-КАФЕ «МИР МИР» (Релиз v1.3)"


def sync_files_to_root_repo():
    if os.path.abspath(ROOT_REPO_DIR) == os.path.abspath(BASE_DIR):
        return
    sync_names = [
        "index.html", "menu_data.py", "template.html", "app.py",
        "live_constructor.py", "live_constructor.js",
        "tz_mirmir.json", "build_history.json", "MASTER_PROMPT_MIRMIR.txt",
        "run_counter.txt", "cache_posts.json"
    ]
    for fn in sync_names:
        s, d = os.path.join(BASE_DIR, fn), os.path.join(ROOT_REPO_DIR, fn)
        if os.path.exists(s):
            try:
                shutil.copy2(s, d)
            except Exception:
                pass
    s_img, d_img = os.path.join(BASE_DIR, "img"), os.path.join(ROOT_REPO_DIR, "img")
    if os.path.exists(s_img):
        os.makedirs(d_img, exist_ok=True)
        for fn in os.listdir(s_img):
            if fn.lower().endswith((".jpg", ".jpeg", ".png", ".webp")) and not is_junk_image_name(fn):
                sf, df = os.path.join(s_img, fn), os.path.join(d_img, fn)
                if not os.path.exists(df) or os.path.getsize(df) != os.path.getsize(sf):
                    try:
                        shutil.copy2(sf, df)
                    except Exception:
                        pass


def main():
    migrate_legacy_logs_to_clean_v1()
    write_file_log("=== ЗАПУСК СБОРКИ APP.PY (Релиз v1.3) ===")
    prepare_and_clean_assets()
    extra_photos = import_new_cafe_photos()

    if os.path.exists(os.path.join(BASE_DIR, "live_constructor.py")):
        try:
            import live_constructor
            importlib.reload(live_constructor)
            live_constructor.build_constructor_js()
        except Exception as e:
            write_file_log(f"[WARN] Ошибка сборки live_constructor.js: {e}")

    import menu_data
    importlib.reload(menu_data)
    tz_data, build_logs, build_num = sync_tz_and_build_logs()
    dish_overrides = tz_data.get("dishes", {})
    vision_approved = load_approved_vision_overrides()

    clean_menu = []
    for item in menu_data.MENU_DATABASE:
        d = dict(item)
        if "photo_type" not in d:
            d["photo_type"] = d.pop("photo_type: ", "real")
        if any(bad in str(d.get("photo", "")) for bad in ["macro_mushrooms_raw", "macro_rice_noodles"]):
            d["photo"] = "img/macro_tomyum_bowl.jpg"
        nm = d.get("name", "")
        if nm in vision_approved:
            d["photo"] = vision_approved[nm]
            d["photo_type"] = "real"
            d["is_manual_override"] = True
        elif nm in dish_overrides and dish_overrides[nm].get("photo"):
            d["photo"] = dish_overrides[nm]["photo"]
            d["photo_type"] = "real"
            d["is_manual_override"] = True
        clean_menu.append(d)

    all_img_files = os.listdir("img") if os.path.exists("img") else []
    vk_files = sorted([fn for fn in all_img_files if fn.startswith("vk_") and "5047_" not in fn], reverse=True)
    other_clean = sorted([
        fn for fn in all_img_files
        if not fn.startswith(("vk_", "ai_v", "ingr_", "ymap_org_", "yorg_")) and "5047_" not in fn and not is_junk_image_name(fn)
    ])
    ready_photos = ["img/" + fn for fn in (vk_files + other_clean) if fn.lower().endswith((".jpg", ".jpeg", ".png", ".webp"))]

    banned_vk = ["5068_", "vk_cover", "vk_avatar", "5140_", "5138_", "5136_", "5134_", "5133_", "5129_", "5123_"]
    vk_food_photos = ["img/" + fn for fn in vk_files if not any(b in fn for b in banned_vk)]

    ymap_list = [p for p in [
        "img/ymap_org_0.jpg", "img/ymap_org_1.jpg", "img/vk_5068_0.jpg",
        extra_photos.get("shelf", ""), extra_photos.get("corridor", ""),
        extra_photos.get("shop_corner", ""), extra_photos.get("board", ""),
        "img/vk_5122_0.jpg", "img/vk_5134_0.jpg"
    ] if p and os.path.exists(p)]

    now_stamp = datetime.now().strftime("%d.%m.%Y %H:%M:%S")
    data_payload = {
        "version": f"Релиз v1.3 • Сборка #{build_num} ({now_stamp})",
        "menu": clean_menu,
        "shop": menu_data.CAFE_SHOP_ITEMS,
        "posts": fetch_vk_wall_posts(),
        "ymap_photos": ymap_list,
        "extra_photos": extra_photos,
        "ready_photos": ready_photos,
        "vk_food_photos": vk_food_photos,
        "menu_scans": ["img/vk_5047_0.jpg", "img/vk_5047_1.jpg", "img/vk_5047_2.jpg", "img/vk_5047_3.jpg"],
        "tz_synced": tz_data,
        "full_build_logs": build_logs,
        "master_prompt_text": build_clean_master_prompt_text(),
    }

    tpl_html = upgrade_template_html_in_place(open("template.html", "r", encoding="utf-8").read())
    open("template.html", "w", encoding="utf-8").write(tpl_html)
    final_html = tpl_html.replace("__MIRMIR_DATA_JSON__", json.dumps(data_payload, ensure_ascii=False).replace("</", "<\\/"))
    open("index.html", "w", encoding="utf-8").write(final_html)

    sync_files_to_root_repo()
    write_file_log(f"[OK] Сборка v1.3 #{build_num} завершена: {len(clean_menu)} блюд, {len(ready_photos)} фото, {len(data_payload['posts'])} постов ВК.")

    if os.environ.get("GITHUB_ACTIONS") != "true" and "--auto" not in sys.argv:
        try:
            os.startfile("index.html")
        except Exception:
            pass


def push_to_github():
    sync_files_to_root_repo()
    target = ROOT_REPO_DIR
    lock_f = os.path.join(target, ".git", "index.lock")
    if os.path.exists(lock_f):
        try:
            os.remove(lock_f)
        except Exception:
            pass
    subprocess.run(["git", "config", "user.name", "MirMir Cafe"], cwd=target, check=False)
    subprocess.run(["git", "config", "user.email", "admin@mirmir.cafe"], cwd=target, check=False)
    subprocess.run(["git", "remote", "remove", "origin"], cwd=target, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    subprocess.run(["git", "remote", "add", "origin", "https://github.com/vitvseom-stack/mirmir.git"], cwd=target, check=False)
    subprocess.run(["git", "checkout", "-B", "main"], cwd=target, check=False)
    subprocess.run([
        "git", "add", "-f", "index.html", "menu_data.py", "template.html", "app.py",
        "live_constructor.py", "live_constructor.js", "tz_mirmir.json",
        "build_history.json", "MASTER_PROMPT_MIRMIR.txt", "cache_posts.json"
    ], cwd=target, check=False)
    subprocess.run(["git", "add", "img/"], cwd=target, check=False)
    subprocess.run(["git", "add", "-f", ".github/"], cwd=target, check=False)
    subprocess.run(["git", "commit", "-m", f"Release MirMir v1.3 ({datetime.now().strftime('%d.%m.%Y %H:%M:%S')})"], cwd=target, check=False)
    subprocess.run(["git", "push", "-u", "origin", "main", "--force"], cwd=target, check=False)
    write_file_log("[OK] Деплой v1.3 в GitHub Pages (ветка main) выполнен.")


if __name__ == "__main__":
    if os.environ.get("GITHUB_ACTIONS") == "true" or "--auto" in sys.argv:
        main()
        sys.exit(0)
    try:
        print("=" * 64)
        print("  СБОРЩИК ПЛАТФОРМЫ «МИР МИР» (Релиз v1.3)")
        print("=" * 64)
        mode = input("👉 [1] Только ПК | [2] ПК + GitHub | [3] Только GitHub [по умолчанию 1]: ").strip() or "1"
        if mode == "1":
            main()
        elif mode == "3":
            push_to_github()
        else:
            main()
            push_to_github()
    except EOFError:
        main()
    except Exception:
        write_file_log(f"[CRITICAL]\n{traceback.format_exc()}")
    input("\nГотово! Нажмите Enter для закрытия...")