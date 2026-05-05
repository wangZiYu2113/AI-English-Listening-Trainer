import os
import logging
import requests
from pathlib import Path
from urllib.parse import urljoin, urlparse
from tqdm import tqdm
import time
import json
import re
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service

logger = logging.getLogger(__name__)

AUDIO_EXTENSIONS = ('.mp3', '.wav', '.m4a', '.ogg', '.flac', '.aac', '.wma')


class AudioCrawler:
    def __init__(self, download_dir="downloads", log_dir="logs", timeout=15, rate_limit=1):
        self.download_dir = Path(download_dir)
        self.log_dir = Path(log_dir)
        self.timeout = timeout
        self.rate_limit = rate_limit
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })

        self.download_dir.mkdir(exist_ok=True)
        self.log_dir.mkdir(exist_ok=True)
        self._setup_logging()

    def _setup_logging(self):
        log_file = self.log_dir / "crawler.log"
        # Avoid duplicate handlers on re-import
        if not logger.handlers:
            handler = logging.FileHandler(log_file, encoding='utf-8')
            formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
            handler.setFormatter(formatter)
            logger.addHandler(handler)
            console = logging.StreamHandler()
            console.setFormatter(formatter)
            logger.addHandler(console)
        logger.setLevel(logging.INFO)

    def _make_driver(self, capture_network=False):
        chrome_options = Options()
        chrome_options.add_argument("--headless=new")
        chrome_options.add_argument("--no-sandbox")
        chrome_options.add_argument("--disable-dev-shm-usage")
        chrome_options.add_argument("--disable-gpu")
        chrome_options.add_argument(
            "user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        )
        if capture_network:
            chrome_options.set_capability("goog:loggingPrefs", {"performance": "ALL"})
        return webdriver.Chrome(options=chrome_options)

    def _extract_urls_from_network_log(self, driver):
        """Pull audio URLs out of Chrome performance logs (XHR/fetch responses)."""
        audio_urls = []
        try:
            logs = driver.get_log("performance")
        except Exception:
            return audio_urls

        for entry in logs:
            try:
                msg = json.loads(entry["message"])["message"]
                method = msg.get("method", "")
                # Capture response URLs
                if method in ("Network.responseReceived", "Network.requestWillBeSent"):
                    url = (
                        msg.get("params", {}).get("response", {}).get("url")
                        or msg.get("params", {}).get("request", {}).get("url")
                        or ""
                    )
                    if url and any(url.lower().endswith(ext) for ext in AUDIO_EXTENSIONS):
                        audio_urls.append(url)
                    # Also scan JSON responses for embedded audio URLs
                    if method == "Network.responseReceived":
                        mime = msg.get("params", {}).get("response", {}).get("mimeType", "")
                        if "json" in mime:
                            req_id = msg["params"].get("requestId")
                            if req_id:
                                try:
                                    body = driver.execute_cdp_cmd(
                                        "Network.getResponseBody", {"requestId": req_id}
                                    )
                                    text = body.get("body", "")
                                    found = re.findall(r'https?://[^\s"\'<>]+', text)
                                    for u in found:
                                        if any(u.lower().endswith(ext) for ext in AUDIO_EXTENSIONS):
                                            audio_urls.append(u)
                                except Exception:
                                    pass
            except Exception:
                continue

        return list(set(audio_urls))

    def _extract_urls_from_html(self, html, base_url):
        """Fallback: parse rendered HTML for audio URLs."""
        from bs4 import BeautifulSoup

        audio_urls = []
        soup = BeautifulSoup(html, 'html.parser')

        for tag in soup.find_all(['audio', 'source', 'a', 'video']):
            for attr in ('src', 'href', 'data-src', 'data-url'):
                val = tag.get(attr, '')
                if val and any(val.lower().endswith(ext) for ext in AUDIO_EXTENSIONS):
                    audio_urls.append(urljoin(base_url, val))

        # Scan inline scripts for audio URLs
        for script in soup.find_all('script'):
            text = script.string or ''
            found = re.findall(r'https?://[^\s"\'<>]+', text)
            for u in found:
                if any(u.lower().endswith(ext) for ext in AUDIO_EXTENSIONS):
                    audio_urls.append(u)

        # Scan raw HTML for any audio URLs
        found = re.findall(r'https?://[^\s"\'<>]+', html)
        for u in found:
            if any(u.lower().endswith(ext) for ext in AUDIO_EXTENSIONS):
                audio_urls.append(u)

        return list(set(audio_urls))

    def fetch_and_extract(self, url):
        """Load page with Selenium, capture network traffic, return audio URLs."""
        driver = None
        try:
            logger.info(f"Opening: {url}")
            driver = self._make_driver(capture_network=True)
            driver.get(url)

            # Wait for the page to finish loading
            WebDriverWait(driver, self.timeout).until(
                lambda d: d.execute_script("return document.readyState") == "complete"
            )
            # Extra wait for async API calls to complete
            time.sleep(4)

            # Scroll to trigger lazy-loaded content
            driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            time.sleep(2)

            html = driver.page_source

            # Try network log first (most reliable for SPAs)
            audio_urls = self._extract_urls_from_network_log(driver)
            logger.info(f"Network log found {len(audio_urls)} audio URLs")

            # Fallback to HTML parsing
            if not audio_urls:
                audio_urls = self._extract_urls_from_html(html, url)
                logger.info(f"HTML parse found {len(audio_urls)} audio URLs")

            return audio_urls
        except Exception as e:
            logger.error(f"Failed to fetch {url}: {e}")
            return []
        finally:
            if driver:
                driver.quit()

    def download_file(self, url, filename=None):
        """Download a single audio file with progress bar."""
        try:
            if filename is None:
                filename = urlparse(url).path.split('/')[-1]
                if not filename or '.' not in filename:
                    filename = f"audio_{int(time.time())}.mp3"

            # Sanitize filename
            filename = re.sub(r'[\\/:*?"<>|]', '_', filename)
            filepath = self.download_dir / filename

            if filepath.exists():
                logger.info(f"Already exists, skipping: {filename}")
                return True

            logger.info(f"Downloading: {url}")
            response = self.session.get(url, timeout=self.timeout, stream=True)
            response.raise_for_status()

            total_size = int(response.headers.get('content-length', 0))
            with open(filepath, 'wb') as f:
                if total_size > 0:
                    with tqdm(total=total_size, unit='B', unit_scale=True, desc=filename) as pbar:
                        for chunk in response.iter_content(chunk_size=8192):
                            if chunk:
                                f.write(chunk)
                                pbar.update(len(chunk))
                else:
                    for chunk in response.iter_content(chunk_size=8192):
                        if chunk:
                            f.write(chunk)

            logger.info(f"Saved: {filename}")
            time.sleep(self.rate_limit)
            return True
        except Exception as e:
            logger.error(f"Failed to download {url}: {e}")
            return False

    def crawl(self, url):
        """Main entry point."""
        logger.info(f"Starting crawl: {url}")

        audio_urls = self.fetch_and_extract(url)
        if not audio_urls:
            logger.warning("No audio URLs found on page")
            return False

        logger.info(f"Found {len(audio_urls)} audio files to download")
        success_count = sum(self.download_file(u) for u in audio_urls)
        logger.info(f"Done: {success_count}/{len(audio_urls)} files downloaded")
        return success_count > 0
