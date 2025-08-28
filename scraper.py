import asyncio
from playwright.async_api import async_playwright, Playwright, Page
import os
import json

def generate_html_report(data):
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

    with open("report.html", "w", encoding="utf-8") as f:
        f.write(html)
    print("HTML report generated: report.html")

async def login(page: Page, username, password) -> bool:
    """
    Logs into the website and handles the CAPTCHA prompt.
    Returns True on success, False on failure.
    """
    print("Navigating to the login page...")
    await page.goto("https://himalayansolution.com/my-account/")
    await page.wait_for_load_state('networkidle')

    # There are two login forms on the page, one in a modal.
    # We need to target the one in the main content area.
    login_form_selector = 'div.featured-box form[action="https://himalayansolution.com/public/login"]'
    login_form = page.locator(login_form_selector)

    print("Filling in login details...")
    await login_form.locator('input[name="email"]').fill(username)
    await login_form.locator('input[name="password"]').fill(password)

    print("Please solve the CAPTCHA in the browser window.")
    # The checkbox to enable the submit button.
    captcha_checkbox = login_form.locator('label:has-text("Check If You Are A Human")')
    if await captcha_checkbox.is_visible():
        await captcha_checkbox.click()

    print("Waiting for you to solve the CAPTCHA...")
    print("The script will continue automatically after the login button is enabled.")

    login_button = login_form.locator('input[type="submit"]')

    import time
    start_time = time.time()
    while not await login_button.is_enabled():
        if time.time() - start_time > 300: # 5 minute timeout
            raise Exception("Timeout waiting for login button to be enabled.")
        await page.wait_for_timeout(1000) # wait 1 second

    print("CAPTCHA solved, attempting to log in...")
    await login_button.click()

    try:
        # After login, the user is redirected to the /my-account page.
        # If the URL is still the same, but the form is gone, it's a success.
        await page.wait_for_url("https://himalayansolution.com/public/my-account", timeout=30000)
        print("Login successful!")
        return True
    except Exception:
        # Check for a welcome message or a logout button as a sign of success
        if await page.locator("text=Welcome,").is_visible() or await page.locator("text=Logout").is_visible():
             print("Login seems successful, continuing...")
             return True
        else:
            print("Login failed. Please check your credentials and the CAPTCHA.")
            return False


async def scrape_orders(page: Page, start_order: int, end_order: int) -> list:
    """
    Iterates through order pages and scrapes the required data.
    """
    scraped_data = []
    for order_id in range(start_order, end_order - 1, -1):
        url = f"https://himalayansolution.com/my-account/order/view/{order_id}"
        print(f"Scraping order {order_id} from {url}")
        try:
            await page.goto(url, wait_until="domcontentloaded")

            data_div = page.locator('div.col-md-9.col-md-push-3.my-account')
            await data_div.wait_for(timeout=10000)

            page_content = await data_div.inner_text()
            if "Order not found" in page_content or "You have not placed any orders" in page_content:
                 print(f"Order {order_id} not found or not accessible.")
                 continue

            html_content = await data_div.inner_html()
            scraped_data.append({"order_id": order_id, "html_content": html_content})
            print(f"Successfully scraped order {order_id}")

        except Exception as e:
            print(f"Could not scrape order {order_id}. Error: {e}")
            scraped_data.append({"order_id": order_id, "html_content": "Error: Could not scrape this page."})

    return scraped_data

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

    scraped_data = []
    try:
        if await login(page, username, password):
            scraped_data = await scrape_orders(page, start_order=25427, end_order=999)
        else:
            print("Scraping process aborted due to login failure.")

    except Exception as e:
        print(f"An unexpected error occurred during the process: {e}")
    finally:
        if scraped_data:
            with open("scraped_data.json", "w", encoding="utf-8") as f:
                json.dump(scraped_data, f, indent=4)
            print("Scraped data saved to scraped_data.json")
            generate_html_report(scraped_data)

        print("Closing browser.")
        await browser.close()

async def main():
    async with async_playwright() as playwright:
        await run(playwright)

if __name__ == "__main__":
    asyncio.run(main())
