# run_daily.py
import schedule
import time
from main import main


def job():
    print("Running daily scraper...")
    main()
    print("Daily scraping completed.")


# Schedule the job to run every day at 2 AM
schedule.every().day.at("02:00").do(job)

print("Scheduler started. Waiting for scheduled runs...")

while True:
    schedule.run_pending()
    time.sleep(60)  # Wait one minute between checks