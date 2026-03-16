import asyncio
import json
from pathlib import Path
from typing import Any, Dict, List, Optional
from urllib.parse import urljoin

from playwright.async_api import Browser, Page, async_playwright


ENTERTAINMENT_URL = "https://ekantipur.com/entertainment"
CARTOON_URL = "https://ekantipur.com/cartoon"


async def get_text_or_none(element_handle, selector: str) -> Optional[str]:
    if not element_handle:
        return None
    inner = await element_handle.query_selector(selector)
    if not inner:
        return None
    text = (await inner.text_content()) or ""
    return text.strip() or None


async def get_attr_or_none(element_handle, selector: str, attr: str) -> Optional[str]:
    if not element_handle:
        return None
    inner = await element_handle.query_selector(selector)
    if not inner:
        return None
    value = await inner.get_attribute(attr)
    if not value:
        return None
    return value.strip() or None


def parse_srcset_first_url(srcset: str) -> Optional[str]:
    srcset = (srcset or "").strip()
    if not srcset:
        return None
    # srcset format: "url1 1x, url2 2x" or "url1 300w, url2 600w"
    first_candidate = srcset.split(",", 1)[0].strip()
    if not first_candidate:
        return None
    url = first_candidate.split(" ", 1)[0].strip()
    return url or None


async def get_image_url_from_img(img_handle) -> Optional[str]:
    if not img_handle:
        return None

    for attr in ("src", "data-src", "data-lazy-src", "data-original"):
        val = await img_handle.get_attribute(attr)
        if val and val.strip():
            return val.strip()

    srcset = await img_handle.get_attribute("srcset")
    if srcset and srcset.strip():
        return parse_srcset_first_url(srcset)

    return None


async def pick_best_article_href(block) -> Optional[str]:
    href = await get_attr_or_none(block, "h2 a", "href")
    if href and href != "/":
        return href

    anchors = await block.query_selector_all("a")
    candidates: List[str] = []
    for a in anchors:
        h = await a.get_attribute("href")
        if not h:
            continue
        h = h.strip()
        if not h or h == "/":
            continue
        candidates.append(h)

    for h in candidates:
        if "/entertainment/" in h:
            return h
    return candidates[0] if candidates else None


async def scrape_entertainment(page: Page) -> List[Dict[str, Any]]:
    await page.goto(ENTERTAINMENT_URL, wait_until="networkidle")
    await page.wait_for_selector(".category")

    items: List[Dict[str, Any]] = []
    article_blocks = await page.query_selector_all(".category")

    for block in article_blocks[:5]:
        title = await get_text_or_none(block, "h2")

        img = await block.query_selector(".category-image img")
        if not img:
            img = await block.query_selector("img")
        image_url = await get_image_url_from_img(img)

        author = await get_text_or_none(block, ".author-name")
        href = await pick_best_article_href(block)
        source_url = urljoin(ENTERTAINMENT_URL, href) if href else ENTERTAINMENT_URL

        item = {
            "title": title or "",
            "image_url": image_url or "",
            "author": author or "",
            "category": "मनोरञ्जन",
            "source_url": source_url,
        }
        items.append(item)

    return items


async def scrape_cartoon(page: Page) -> List[Dict[str, Any]]:
    await page.goto(CARTOON_URL, wait_until="networkidle")
    await page.wait_for_selector(".cartoon-wrapper")

    results: List[Dict[str, Any]] = []
    wrappers = await page.query_selector_all(".cartoon-wrapper")
    if not wrappers:
        return results

    wrapper = wrappers[0]

    img = await wrapper.query_selector("img")
    title: Optional[str] = None
    image_url: Optional[str] = None

    if img:
        title = await img.get_attribute("alt")
        if title:
            title = title.strip() or None
        image_url = await get_image_url_from_img(img)

    desc_el = await wrapper.query_selector(".cartoon-description")
    author_raw: Optional[str] = None
    if desc_el:
        text = (await desc_el.text_content()) or ""
        text = text.strip()
        # Remove "गजब छ बा!" and "-" (various hyphen chars), keep author only.
        text = text.replace("गजब छ बा!", "")
        for hyphen in ("-", "–", "—", "−"):
            text = text.replace(hyphen, " ")
        text = " ".join(text.split())
        for i, ch in enumerate(text):
            if ch.isdigit():
                text = text[:i].strip()
                break
        if "चैत्र" in text:
            text = text.split("चैत्र", 1)[0].strip()
        if " " in text:
            text = text.split(" ", 1)[0].strip()
        author_raw = text or None

    result = {
        "title": title or "",
        "image_url": image_url or "",
        "author": author_raw or "",
        "category": "cartoon",
        "source_url": CARTOON_URL,
    }
    results.append(result)

    return results


async def main() -> None:
    async with async_playwright() as p:
        browser: Browser = await p.chromium.launch(headless=True)
        try:
            page: Page = await browser.new_page()

            entertainment_items: List[Dict[str, Any]] = []
            cartoon_items: List[Dict[str, Any]] = []

            print("Entertainment scraping started...")
            try:
                entertainment_items = await scrape_entertainment(page)
                print("Entertainment scraping completed.")
            except Exception:
                print("Entertainment scraping failed.")

            print("Cartoon scraping started...")
            try:
                cartoon_items = await scrape_cartoon(page)
                print("Cartoon scraping completed.")
            except Exception:
                print("Cartoon scraping failed.")

            all_items: List[Dict[str, Any]] = entertainment_items + cartoon_items
            json_output = json.dumps(all_items, ensure_ascii=False, indent=2)
            # Save to output.json in the same directory as this script
            output_path = Path(__file__).resolve().parent / "output.json"
            output_path.write_text(json_output, encoding="utf-8")
        finally:
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())

