import sys
from pathlib import Path
from downloader import AudioCrawler

def main():
    # Configuration
    url = "https://xinghuoshumei.com.cn/#/video-resources"
    download_dir = Path(__file__).parent.parent / "downloads"
    log_dir = Path(__file__).parent.parent / "logs"

    # Create crawler instance
    crawler = AudioCrawler(
        download_dir=str(download_dir),
        log_dir=str(log_dir),
        timeout=10,
        rate_limit=1  # 1 second between downloads
    )

    # Start crawling
    success = crawler.crawl(url)

    if success:
        print(f"\n[OK] Crawl completed. Files saved to: {download_dir}")
    else:
        print("\n[FAILED] Crawl failed. Check logs for details.")
        sys.exit(1)

if __name__ == "__main__":
    main()
