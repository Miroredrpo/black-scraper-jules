# Himalayan Solution Scraper

This project contains a Python script to scrape order details from the website `himalayansolution.com`. It uses Playwright for browser automation.

## Features

- Logs into the website with user-provided credentials.
- Handles the manual CAPTCHA solving step by pausing and waiting for user interaction.
- Iterates through a range of order IDs to scrape order details.
- Saves all scraped data to a `scraped_data.json` file in real-time.
- Resumes scraping from the last scraped order if the script is interrupted.
- Generates a formatted `report.html` file for easy viewing of the scraped data.

## Setup and Usage

1.  **Clone the repository:**
    ```bash
    git clone <repository_url>
    cd <repository_directory>
    ```

2.  **Install dependencies:**
    Make sure you have Python 3 installed. Then, install the required packages using pip:
    ```bash
    pip install -r requirements.txt
    ```

3.  **Install Playwright browsers:**
    ```bash
    playwright install
    playwright install-deps
    ```

4.  **Set up your credentials:**
    Copy the example environment file `.env.example` to a new file named `.env`:
    ```bash
    cp .env.example .env
    ```
    Open the `.env` file and replace the placeholder values with your actual username and password for `himalayansolution.com`.

5.  **Run the scraper:**
    Execute the script from your terminal:
    ```bash
    python scraper.py
    ```

6.  **Solve the CAPTCHA:**
    A browser window will open and navigate to the login page. The script will fill in your credentials and then pause. You will need to manually solve the "Check If You Are A Human" CAPTCHA in the browser window. The script will detect when you have solved it and will continue automatically.

7.  **View the output:**
    The script will create two files in the same directory:
    - `scraped_data.json`: Contains the raw scraped data.
    - `report.html`: A formatted HTML report that you can open in your browser to view the scraped orders.
