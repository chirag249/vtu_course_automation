import time
import re
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeoutError
from playwright._impl._errors import TargetClosedError

# ================= CONFIG =================
USERNAME = "YOUR_EMAIL_HERE"
PASSWORD = "YOUR_PASSWORD_HERE"

COURSE_URL = "https://online.vtu.ac.in/student/learning/1-sustainable-transportation-systems"

LECTURES = [
    "Lec 42",
    "Lec 43",
    "Lec 44",
    "Lec 45",
    "Lec 47",
    "Lec 48",
    "Lec 49",
    "Lec 50",
    "Lec 52",
    "Lec 53",
    "Lec 54",
    "Lec 55",
    "Lec 56",
    "Lec 57",
    "Lec 58",
    "Lec 59",
    "Lec 60"
    
]

# ==========================================

progress_store = {}

LECTURE_WEEK_MAP = {
    "Lec 42": "09",
    "Lec 43": "09",
    "Lec 44": "09",
    "Lec 45": "09",
    "Lec 47": "10",
    "Lec 48": "10",
    "Lec 49": "10",
    "Lec 50": "10",
    "Lec 52": "11",
    "Lec 53": "11",
    "Lec 54": "11",
    "Lec 55": "11",
    "Lec 56": "12",
    "Lec 57": "12",
    "Lec 58": "12",
    "Lec 59": "12",
    "Lec 60": "12",
}


def get_lecture_digits(lec):
    return "".join(c for c in lec if c.isdigit())


def get_week_for_lecture(lec):
    if lec in LECTURE_WEEK_MAP:
        return LECTURE_WEEK_MAP[lec]
    # fallback for minor label variants
    digits = get_lecture_digits(lec)
    for k, week in LECTURE_WEEK_MAP.items():
        if get_lecture_digits(k) == digits:
            return week
    return None


def is_lecture_visible(page, lec):
    digits = get_lecture_digits(lec)
    if not digits:
        return False

    lec_pattern = re.compile(rf"\blec[-\s_]*0*{digits}\b", re.IGNORECASE)
    candidates = page.get_by_text(lec_pattern)

    for i in range(candidates.count()):
        try:
            if candidates.nth(i).is_visible():
                return True
        except:
            continue
    return False


def open_week_for_lecture(page, lec):
    week = get_week_for_lecture(lec)
    if not week:
        return False

    week_pattern = re.compile(rf"\bweek[-\s_]*0?{week}\b", re.IGNORECASE)

    for _ in range(5):
        try:
            week_header = page.get_by_text(week_pattern).first
            if week_header.count() == 0:
                time.sleep(1)
                continue

            if is_lecture_visible(page, lec):
                return True

            week_header.scroll_into_view_if_needed()
            expanded = week_header.get_attribute("aria-expanded")
            if expanded is None or expanded.lower() == "false":
                week_header.click(force=True, timeout=5000)
            else:
                # already expanded, avoid toggling closed repeatedly
                pass
        except:
            pass

        # wait for lecture to appear after expansion
        for _ in range(4):
            if is_lecture_visible(page, lec):
                return True
            time.sleep(0.5)

        # second-chance expand when aria state isn't exposed
        try:
            week_header = page.get_by_text(week_pattern).first
            week_header.click(force=True, timeout=5000)
        except:
            pass
        time.sleep(0.5)

    return False


def safe_click_lecture(page, lec):
    try:
        print(f"Trying to find: {lec}")

        if not open_week_for_lecture(page, lec):
            print("Week/lecture block not visible")
            return "not_found"

        digits = get_lecture_digits(lec)
        lec_pattern = re.compile(rf"\blec[-\s_]*0*{digits}\b", re.IGNORECASE)
        candidates = page.get_by_text(lec_pattern)
        count = candidates.count()
        found_candidate = False

        for i in range(count):
            el = candidates.nth(i)

            try:
                if not el.is_visible():
                    continue
                text = el.inner_text().lower()

                if digits in text:
                    found_candidate = True
                    clicked = False

                    click_targets = [
                        el.locator("xpath=ancestor-or-self::*[@role='button' or self::button or self::a][1]"),
                        el.locator("xpath=ancestor::*[self::div or self::li][1]"),
                        el,
                    ]
                    for target in click_targets:
                        try:
                            target.scroll_into_view_if_needed()
                            target.click(timeout=5000, force=True)
                            clicked = True
                            break
                        except:
                            continue
                    if not clicked:
                        try:
                            el.evaluate("(node) => node.click()")
                            clicked = True
                        except:
                            clicked = False

                    if clicked:
                        print("CLICKED:", text)
                        return "clicked"

            except:
                continue

        if found_candidate:
            return "click_failed"
        return "not_found"

    except:
        return "click_failed"


def is_lecture_completed(page, lec):
    try:
        # Ensure target week is expanded so lecture row is visible in DOM/UI.
        if not open_week_for_lecture(page, lec):
            return False

        digits = get_lecture_digits(lec)
        if not digits:
            return False

        lec_pattern = re.compile(rf"\blec[-\s_]*0*{digits}\b", re.IGNORECASE)
        candidates = page.get_by_text(lec_pattern)

        for i in range(candidates.count()):
            el = candidates.nth(i)
            try:
                if not el.is_visible():
                    continue

                completed = el.evaluate("""(node) => {
                    let el = node;
                    for (let i = 0; i < 6; i++) {
                        if (!el) break;

                        const cls = (el.className || '').toLowerCase();
                        if (cls.includes('completed') || cls.includes('success') || cls.includes('done')) {
                            return true;
                        }

                        const style = window.getComputedStyle(el);
                        const color = style.color || '';
                        const rgb = color.match(/\\d+/g);
                        if (rgb && rgb.length >= 3) {
                            const r = +rgb[0], g = +rgb[1], b = +rgb[2];
                            if (g > r + 20 && g > b + 20 && g > 60) return true;
                        }

                        el = el.parentElement;
                    }
                    return false;
                }""")

                if completed:
                    return True
            except:
                continue

        return False
    except:
        return False


def get_video_progress(page):
    try:
        return page.evaluate("""
        () => {
            const active = document.querySelector(".playing, .active");
            if (!active) return null;

            const bar = active.querySelector(".progress-bar");
            if (!bar) return null;

            const w = bar.style.width;  // "45%"
            if (!w) return 0;

            return parseFloat(w) / 100;
        }
        """)
    except:
        return None

def has_progress_bar(page):
    try:
        p = get_video_progress(page)
        return p is not None
    except:
        return False

def get_video_frame(page):
    for frame in page.frames:
        try:
            if frame.locator("video").count() > 0:
                return frame
        except:
            continue
    return None

def set_low_quality(page):
    frame = get_video_frame(page)
    if not frame:
        return

    try:
        frame.evaluate("""
        () => {
            const player = document.querySelector('.html5-video-player');
            if (!player) return;

            if (player.setPlaybackQualityRange) {
                player.setPlaybackQualityRange('small');
            }

            if (player.setPlaybackQuality) {
                player.setPlaybackQuality('small');
            }
        }
        """)
    except:
        pass

def restore_progress(page, lec):
    if lec not in progress_store:
        return

    progress = progress_store[lec]

    if progress < 0.05:
        return

    for _ in range(3):
        frame = get_video_frame(page)
        if not frame:
            return

        try:
            frame.evaluate(f"""
            () => {{
                const v = document.querySelector("video");
                if (v && v.duration) {{
                    v.currentTime = v.duration * {progress};
                }}
            }}
            """)
        except:
            return

        time.sleep(0.5)

def login(page):
    try:
        page.goto("https://online.vtu.ac.in/auth/login", wait_until="load")

        page.fill("input[type='email'], input[name='email']", USERNAME)
        page.fill("input[type='password'], input[name='password']", PASSWORD)

        page.click("button[type=submit]")

        # wait until logged in OR timeout
        for _ in range(20):
            if not is_logged_out(page):
                break
            time.sleep(0.5)

        # ALWAYS force navigation
        page.goto(COURSE_URL, wait_until="load")

        return True

    except:
        return False


def is_logged_out(page):
    try:
        if page.is_closed():
            return True
        return (
            "login" in page.url.lower() or
            page.locator("input[type=password], input[name='password']").count() > 0
        )
    except:
        return True


def ensure_login(page):
    if is_logged_out(page):
        return login(page)
    return True


def recover_page(context):
    try:
        page = context.new_page()
        ok = login(page)
        if not ok:
            return None
        return page
    except:
        return None


def navigate_to_course(page):
    for _ in range(5):
        try:
            page.goto(COURSE_URL, wait_until="load", timeout=30000)

            # wait for lecture list container (critical)
            page.wait_for_selector("text=week", timeout=10000)

            try:
                page.evaluate("document.body.style.zoom = '0.67'")
            except:
                pass

            return True
        except:
            time.sleep(2)

    return False


def ensure_video_loaded(page):
    last_url = None

    for _ in range(20):
        frame = get_video_frame(page)

        if frame:
            try:
                url = frame.url
                if url != last_url:
                    last_url = url
                    time.sleep(1)  # allow player init
                    return frame
            except:
                pass

        time.sleep(1)

    return None


def start_video_in_frame(frame):
    try:
        frame.evaluate("""
        () => {
            const player = document.querySelector('.html5-video-player');
            if (player) {
                if (typeof player.mute === 'function') player.mute();
                if (typeof player.playVideo === 'function') player.playVideo();
            }

            const v = document.querySelector("video");
            if (v) {
                v.muted = true;
                v.playbackRate = 2;
                const p = v.play();
                if (p && typeof p.catch === 'function') p.catch(() => {});
            }
        }
        """)
    except:
        pass

    # UI fallback for autoplay-blocked embeds
    for selector in [
        "button.ytp-large-play-button",
        "button.ytp-play-button",
        ".ytp-cued-thumbnail-overlay",
    ]:
        try:
            btn = frame.locator(selector).first
            if btn.count() > 0:
                btn.click(timeout=2000, force=True)
                break
        except:
            continue


def ensure_playing(page):
    for _ in range(15):
        frame = get_video_frame(page)
        if not frame:
            time.sleep(1)
            continue

        start_video_in_frame(frame)

        time.sleep(2)

        try:
            playing = frame.evaluate("""
            () => {
                const v = document.querySelector("video");
                return v && !v.paused && v.currentTime > 1;
            }
            """)
        except:
            continue

        if playing:
            return True

    return False


def keep_playing(page, lec):
    last_time = 0

    start_time = time.time()
    progress_detected = False
    last_quality_enforce = 0

    while True:
        if "login" in page.url:
            return False

        frame = get_video_frame(page)
        if not frame:
            time.sleep(2)
            continue

        # --- detect refresh / crash ---
        try:
            state = frame.evaluate("""
            () => {
                const v = document.querySelector("video");
                return {
                    time: v ? v.currentTime : 0,
                    duration: v ? v.duration : 0,
                    paused: v ? v.paused : true
                };
            }
            """)
        except:
            time.sleep(2)
            continue

        # --- progress detection (non-blocking) ---
        ui_progress = get_video_progress(page)
        if ui_progress is not None:
            progress_store[lec] = ui_progress
            progress_detected = True

        # --- 15 min rule ---
        if not progress_detected and (time.time() - start_time > 900):
            print(f"{lec} skipped (no progress bar)")
            return False

        # fallback tracking
        elif state["duration"]:
            progress_store[lec] = state["time"] / state["duration"]

        # --- stabilize playback ---
        try:
            if state["paused"]:
                start_video_in_frame(frame)
        except:
            time.sleep(2)
            continue

        # --- keep low quality enforced ---
        now = time.time()
        if now - last_quality_enforce >= 10:
            set_low_quality(page)
            last_quality_enforce = now

        # --- detect reload / reset ---
        if state["time"] < 2 and progress_store.get(lec, 0) > 0.1:
            restore_progress(page, lec)

        # --- keep timeline close to expected progress ---
        if progress_store.get(lec, 0) > 0.1 and state["duration"]:
            expected = progress_store[lec]
            actual = state["time"] / state["duration"]
            if abs(actual - expected) > 0.2:
                restore_progress(page, lec)

        last_time = state["time"]

        # --- completion ---
        if state["duration"] and state["time"] >= state["duration"] - 2:
            progress_store[lec] = 1
            return True

        time.sleep(1)


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        context = browser.new_context()
        page = context.new_page()
        page.set_default_timeout(20000)
        try:
            if not login(page):
                print("Initial login failed")
                return

            if "dashboard" in page.url:
                page.goto(COURSE_URL)

            if not navigate_to_course(page):
                print("Could not open course page after login")
                return

            for lec in LECTURES:
                try:
                    if not ensure_login(page):
                        new_page = recover_page(context)
                        if not new_page:
                            print("Session recovery failed")
                            break
                        new_page.set_default_timeout(20000)
                        page = new_page
                except TargetClosedError:
                    new_page = recover_page(context)
                    if not new_page:
                        print("Session recovery failed")
                        break
                    new_page.set_default_timeout(20000)
                    page = new_page

                try:
                    if not navigate_to_course(page):
                        print(f"{lec} skipped (course page not reachable)")
                        continue
                except TargetClosedError:
                    new_page = recover_page(context)
                    if not new_page:
                        print("Session recovery failed")
                        break
                    new_page.set_default_timeout(20000)
                    page = new_page
                    if not navigate_to_course(page):
                        print(f"{lec} skipped (course page not reachable)")
                        continue

                if is_lecture_completed(page, lec):
                    print(f"{lec} already completed -> skipping")
                    continue

                click_result = safe_click_lecture(page, lec)
                if click_result != "clicked":
                    if click_result == "click_failed":
                        print(f"{lec} found but click failed -> skipping")
                    else:
                        print(f"{lec} not found -> skipping")
                    continue

                page.wait_for_timeout(2000)

                active = page.locator(".playing, .active").first
                if active.count() == 0:
                    print(f"{lec} click failed -> retrying")
                    retry_result = safe_click_lecture(page, lec)
                    if retry_result != "clicked":
                        print(f"{lec} click retry failed -> skipping")
                        continue

                frame = ensure_video_loaded(page)
                if not frame:
                    print(f"{lec} skipped (video frame not loaded)")
                    continue
                ensure_playing(page)
                set_low_quality(page)
                restore_progress(page, lec)

                ok = keep_playing(page, lec)
                if not ok:
                    continue

                print(f"{lec} completed")
        except KeyboardInterrupt:
            print("Stopped by user")
        finally:
            try:
                browser.close()
            except:
                pass


if __name__ == "__main__":
    main()
