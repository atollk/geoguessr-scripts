import contextlib
import dataclasses
import html
import re
from typing import Any, Generator

from playwright.sync_api import Locator, Page, sync_playwright
from tqdm import tqdm

import os.path
from .shared import BASE_URL
import logging

logger = logging.getLogger(__name__)


@dataclasses.dataclass
class MetaMap:
    name: str
    author: str
    description: str
    map_id: str
    difficulty: str


def _string_to_xpath_expr(string: str) -> str:
    # XPath doesn't have string escaping so we need to be creative.
    if "'" in string:
        parts = string.split("'")
        joined_parts = ', "\'", '.join(f"'{p}'" for p in parts)
        xpath_meta_name = f"concat({joined_parts})"
    else:
        xpath_meta_name = f"'{string}'"
    return xpath_meta_name


def _get_raw_html_text(element: Locator) -> str:
    # Since we are using this value in Xpath later, it needs to be HTML-accurate, not the rendered text.
    return html.unescape(re.sub(r"<!--.*?-->", "", element.inner_html(), flags=re.DOTALL))


@contextlib.contextmanager
def _browser_page() -> Generator[Page, Any, None]:
    # Chromium doesn't work with Learnable Metas at the moment, so Firefox is used.
    with sync_playwright() as playwright:
        browser = playwright.firefox.launch(headless=True)
        try:
            page = browser.new_page()
            page.set_default_timeout(1000)
            page.set_default_navigation_timeout(60_000)
            yield page
        finally:
            browser.close()


def load_map_list(base_url: str) -> list[MetaMap]:
    """
    Extracts a list of all available maps from the learnable metas site.
    base_url is the URL of the "Maps" page.
    """

    def extract_map_id(href: str) -> str | None:
        if not href:
            return None

        # Extract the map ID from URLs like "https://www.geoguessr.com/maps/66fda352ee1c8ee4735e1aa8"
        match = re.search(r"maps/([a-zA-Z0-9]+)", href)
        if match:
            return match.group(1)
        return None

    with _browser_page() as page:
        page.goto(base_url)

        # Find all map containers
        page.wait_for_selector("div[data-slot=card]")
        map_containers = page.locator("div[data-slot=card]").all()

        maps_data = []
        for container in tqdm(map_containers):
            # Extract name
            name_element = container.locator("[data-slot=card-title]").first
            name = _get_raw_html_text(name_element)

            # Extract author
            author_element = container.locator("[data-slot=card-description]").first
            author = author_element.inner_text().strip()

            # Extract description
            description_element = container.locator("div[data-slot=card-content]").first
            # Only take the paragraphs, as the card content also holds the "Play" and "Meta List" buttons.
            description_parts = description_element.locator(":scope > p").all()
            description = "\n".join(part.inner_text().strip() for part in description_parts)

            # Extract difficulty
            # difficulty_element = container.locator("xpath=.//svg[contains(@class, 'iconify--carbon')]/parent::div")
            # difficulty = difficulty_element.inner_text().strip()
            difficulty = "?"

            # Extract map_id from play link
            play_link = container.locator("a[href*='maps/']").first
            href = play_link.get_attribute("href")
            map_id = extract_map_id(href)

            maps_data.append(
                {
                    "name": name,
                    "author": author,
                    "description": description,
                    "map_id": map_id,
                    "difficulty": difficulty,
                }
            )

    return [MetaMap(**x) for x in maps_data]


def scrape_map(meta_map: MetaMap) -> dict[str, str]:
    """
    Extracts a list of all metas from a single list.
    Returns a dict which maps meta names to their HTML content.
    """
    result: dict[str, str] = {}

    with _browser_page() as page:
        # Navigate to the URL
        url = os.path.join(BASE_URL, "maps", meta_map.map_id)
        page.goto(url)

        # Wait for the content to load
        page.wait_for_selector("table", state="attached", timeout=5000)

        # Find all td elements
        td_elements = page.locator("td").filter(has_not=page.locator("button")).all()

        # Click on each td element and process the results
        for td in tqdm(td_elements):
            try:
                td_title = td.locator("span.whitespace-normal").first
                td_text = td_title.inner_text().strip()

                # Click the td element
                td.click()

                # Find the div with main contents
                xpath_meta_name = _string_to_xpath_expr(td_text)
                xpath_map_name = _string_to_xpath_expr(meta_map.name)

                # xpath_condition = f"[node()[contains(., {xpath_map_name})] and node()[contains(., {xpath_meta_name})]]"
                # xpath = f"//*{xpath_condition}[not(./descendant::*{xpath_condition})]/div[not(./descendant::h1)]"
                # target_div = page.locator(f"xpath={xpath}")

                # temp solution but the above one would be nicer
                target_div = page.locator("div.overflow-hidden.flex.flex-col").first

                # Store the data in our result list
                outer_html = target_div.evaluate("element => element.outerHTML")
                if outer_html:
                    result[td_text] = outer_html
                else:
                    logger.warning(f"No outer HTML found for {td_text}")
            except Exception as e:
                logger.warning(str(e))

    return result
