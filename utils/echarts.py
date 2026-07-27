import os
import sys
import urllib.request

# Cache directory for offline assets
ASSETS_DIR = os.path.join(
    getattr(sys, '_MEIPASS', os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
    "ui",
    "assets"
)
LOCAL_ECHARTS_PATH = os.path.join(ASSETS_DIR, "echarts.min.js")
CDN_URL = "https://cdn.jsdelivr.net/npm/echarts@5.4.3/dist/echarts.min.js"

_cached_script_tag = None


def get_echarts_script_tag() -> str:
    """
    Returns the ECharts JavaScript library as an inline <script> block for 100% offline rendering in QWebEngineView.
    If local cache exists, uses inline content.
    If not cached, attempts to download and save locally for future offline use and bundling.
    Falls back to CDN link if offline and uncached.
    """
    global _cached_script_tag
    if _cached_script_tag is not None:
        return _cached_script_tag

    # 1. Check local disk or bundled PyInstaller _MEIPASS directory
    if os.path.exists(LOCAL_ECHARTS_PATH):
        try:
            with open(LOCAL_ECHARTS_PATH, "r", encoding="utf-8", errors="ignore") as f:
                content = f.read()
                if len(content) > 1000:
                    _cached_script_tag = f"<script>\n{content}\n</script>"
                    return _cached_script_tag
        except Exception as e:
            print(f"[ECharts Loader] Failed reading local ECharts script: {e}")

    # 2. Attempt download to populate local cache
    try:
        os.makedirs(ASSETS_DIR, exist_ok=True)
        req = urllib.request.Request(CDN_URL, headers={'User-Agent': 'Kuber-App'})
        with urllib.request.urlopen(req, timeout=5) as resp:
            js_data = resp.read().decode('utf-8', errors='ignore')
            if len(js_data) > 1000:
                # Save to disk for future offline runs and PyInstaller builds
                try:
                    with open(LOCAL_ECHARTS_PATH, "w", encoding="utf-8") as f:
                        f.write(js_data)
                    print(f"[ECharts Loader] Cached ECharts offline script to {LOCAL_ECHARTS_PATH}")
                except Exception:
                    pass
                _cached_script_tag = f"<script>\n{js_data}\n</script>"
                return _cached_script_tag
    except Exception as e:
        print(f"[ECharts Loader] Could not fetch ECharts from CDN: {e}")

    # 3. Fallback to external script link
    _cached_script_tag = f'<script src="{CDN_URL}"></script>'
    return _cached_script_tag
