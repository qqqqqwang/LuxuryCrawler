import requests
import urllib.parse
from .base import Crawler

class Area02Crawler(Crawler):
    def get_new_items(self):
        items = []
        seen_hashes = set()
        try:
            url = "https://api.area02.com/api/V3/nodes"
            headers = {
                "Content-Type": "application/json",
                "Accept": "application/json",
                "Accept-Language": "zh-TW",
                "Content-Language": "zh-TW",
                "x-area02-region": "TW",
                "Origin": "https://www.area02.com",
                "Referer": "https://www.area02.com/",
                "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
            }

            all_nodes = []
            cursor = None
            max_pages = 15

            # Fetch all pages of the Boutique category (ptc=[9]) because Area02's
            # sortBy="latest" can place newly added items after page 1.
            for page in range(1, max_pages + 1):
                payload = {
                    "ptc": [9],
                    "sortBy": "latest",
                    "page": page,
                    "perPage": 100
                }
                if cursor:
                    payload["cursor"] = cursor

                resp = requests.post(url, json=payload, headers=headers, timeout=15)
                if resp.status_code != 200:
                    print(f"[Area02] Failed to fetch V3 API (page {page}), status: {resp.status_code}")
                    break

                body = resp.json()
                if not body.get("success"):
                    print(f"[Area02] V3 API returned unsuccessful response on page {page}: {body.get('errors')}")
                    break

                data = body.get("data") or {}
                nodes = data.get("list") or []
                if not nodes:
                    break

                all_nodes.extend(nodes)
                cursor = data.get("nextCursor")
                if not data.get("hasNextPage") or not cursor:
                    break

            # Sort by numeric node id descending so the newest listings appear first
            all_nodes.sort(key=lambda x: x.get("id") or 0, reverse=True)
            print(f"[Area02] Found {len(all_nodes)} luxury items via V3 API.")

            for h in all_nodes:
                hash_key = h.get("hashKey")
                brand = h.get("brand")
                title = h.get("title") or h.get("titleEn")

                if not hash_key or not brand or not title or hash_key in seen_hashes:
                    continue
                seen_hashes.add(hash_key)

                price_val = h.get("displayPrice") or h.get("price") or 0
                price = f"NT$ {int(price_val):,}" if price_val else "NT$ 0"

                brand_path = urllib.parse.quote(brand.lower().replace(" ", "-"))
                series = h.get("series") or brand
                series_path = urllib.parse.quote(series.lower().replace(" ", "-"))
                slug = urllib.parse.quote(title.replace(" ", "-").replace("/", "-").lower())

                link = f"https://www.area02.com/{brand_path}/{series_path}/i-{hash_key}--{slug}"
                cover = h.get("cover") or {}
                image_url = cover.get("url") or ""

                items.append({
                    "id": link,
                    "title": title,
                    "price": price,
                    "link": link,
                    "image": image_url,
                    "source": "Area02",
                    "brand": brand
                })

        except Exception as e:
            print(f"Error in Area02Crawler: {e}")

        return items

