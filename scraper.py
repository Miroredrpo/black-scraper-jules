import asyncio
from playwright.async_api import async_playwright, Playwright, Page
import os
import json
import time

# --- Configuration ---
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
JSON_OUTPUT_PATH = os.path.join(SCRIPT_DIR, "scraped_data.json")
HTML_REPORT_PATH = os.path.join(SCRIPT_DIR, "report.html")
START_ORDER_ID = 25427
END_ORDER_ID = 999
LOGIN_URL = "https://himalayansolution.com/my-account/"

def generate_html_report(data, output_path):
    """
    Generates a nicely formatted HTML report from the scraped data.
    """
    html = """
    <html>
    <head>
        <title>Scraped Order Details</title>
        <style>
            body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif; margin: 20px; background-color: #f4f7f6; color: #333; }
            h1 { color: #2c3e50; text-align: center; }
            .order-container { background-color: #fff; border: 1px solid #e0e0e0; border-radius: 8px; margin-bottom: 20px; padding: 20px; box-shadow: 0 2px 5px rgba(0,0,0,0.1); }
            .order-id { font-size: 1.5em; font-weight: bold; margin-bottom: 15px; color: #3498db; border-bottom: 2px solid #3498db; padding-bottom: 10px; }
            table { width: 100%; border-collapse: collapse; }
            th, td { padding: 12px; text-align: left; border-bottom: 1px solid #ddd; }
            th { background-color: #ecf0f1; }
            address { font-style: normal; line-height: 1.6; }
            .error { color: #e74c3c; font-weight: bold; }
        </style>
    </head>
    <body>
        <h1>Scraped Order Details</h1>
    """

    for item in data:
        html += f'<div class="order-container">'
        html += f'<div class="order-id">Order ID: {item["order_id"]}</div>'
        html += '<div>'
        if "Error" in item["html_content"]:
            html += f'<p class="error">{item["html_content"]}</p>'
        else:
            html += item["html_content"]
        html += '</div>'
        html += '</div>'

    html += """
    </body>
    </html>
    """

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"HTML report generated: {output_path}")

async def login(page: Page, username, password) -> bool:
    """
    Logs into the website and handles the CAPTCHA prompt.
    """
    print(f"Navigating to login page: {LOGIN_URL}")
    await page.goto(LOGIN_URL)
    await page.wait_for_load_state('networkidle')

    login_form_selector = 'div.featured-box form[action="https://himalayansolution.com/public/login"]'
    login_form = page.locator(login_form_selector)

    print("Filling in login details...")
    await login_form.locator('input[name="email"]').fill(username)
    await login_form.locator('input[name="password"]').fill(password)

    print("Please solve the CAPTCHA in the browser window.")
    captcha_checkbox = login_form.locator('label:has-text("Check If You Are A Human")')
    if await captcha_checkbox.is_visible():
        await captcha_checkbox.click()

    print("Waiting for you to solve the CAPTCHA... (5-minute timeout)")
    login_button = login_form.locator('input[type="submit"]')

    start_time = time.time()
    while not await login_button.is_enabled():
        if time.time() - start_time > 300:
            raise Exception("Timeout waiting for login button to be enabled.")
        await page.wait_for_timeout(1000)

    print("CAPTCHA solved, attempting to log in...")
    await login_button.click()

    # After clicking, wait for the login form to disappear as a sign of success
    try:
        await login_form.wait_for(state='hidden', timeout=30000)
        print("Login successful!")
        return True
    except Exception:
        print("Login failed. The login form is still visible.")
        return False

def get_existing_data(json_path):
    """Loads existing data from the JSON file if it exists."""
    if not os.path.exists(json_path):
        return [], set()

    try:
        with open(json_path, "r", encoding="utf-8") as f:
            data = json.load(f)
            existing_ids = {item['order_id'] for item in data}
            return data, existing_ids
    except (json.JSONDecodeError, FileNotFoundError):
        return [], set()

async def scrape_orders(page: Page, json_output_path: str):
    """
    Iterates through order pages, scrapes data, and saves it in real-time.
    """
    scraped_data, existing_ids = get_existing_data(json_output_path)
    print(f"Found {len(existing_ids)} existing orders. Resuming scrape.")

    for order_id in range(START_ORDER_ID, END_ORDER_ID - 1, -1):
        if order_id in existing_ids:
            print(f"Skipping already scraped order {order_id}")
            continue

        url = f"https://himalayansolution.com/my-account/order/view/{order_id}"
        print(f"Scraping order {order_id} from {url}")

        order_info = {"order_id": order_id}
        try:
            await page.goto(url, wait_until="domcontentloaded")
            data_div = page.locator('div.col-md-9.col-md-push-3.my-account')
            await data_div.wait_for(timeout=10000)

            page_content = await data_div.inner_text()
            if "Order not found" in page_content or "You have not placed any orders" in page_content:
                print(f"Order {order_id} not found or not accessible.")
                continue

            order_info["html_content"] = await data_div.inner_html()
            print(f"Successfully scraped order {order_id}")

        except Exception as e:
            print(f"Could not scrape order {order_id}. Error: {e}")
            order_info["html_content"] = "Error: Could not scrape this page."

        scraped_data.append(order_info)

        # --- Real-time JSON update ---
        with open(json_output_path, "w", encoding="utf-8") as f:
            json.dump(scraped_data, f, indent=4)
        print(f"Updated {json_output_path} with order {order_id}")

async def run(playwright: Playwright):
    """
    Main function to orchestrate the scraper.
    """
    username = os.getenv("WEBSITE_USERNAME")
    password = os.getenv("WEBSITE_PASSWORD")

    if not username or not password:
        print("WEBSITE_USERNAME and WEBSITE_PASSWORD environment variables are not set.")
        return

    browser = await playwright.chromium.launch(headless=False)
    context = await browser.new_context()
    page = await context.new_page()

    try:
        if await login(page, username, password):
            await scrape_orders(page, JSON_OUTPUT_PATH)
        else:
            print("Scraping process aborted due to login failure.")

    except Exception as e:
        print(f"An unexpected error occurred during the process: {e}")
    finally:
        print("Generating final HTML report...")
        final_data, _ = get_existing_data(JSON_OUTPUT_PATH)
        if final_data:
            generate_html_report(final_data, HTML_REPORT_PATH)
        else:
            print("No data was scraped, skipping HTML report.")

        print("Closing browser.")
        await browser.close()

async def main():
    async with async_playwright() as playwright:
        await run(playwright)

if __name__ == "__main__":
    asyncio.run(main())
