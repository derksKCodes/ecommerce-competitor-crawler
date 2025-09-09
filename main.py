# main.py (updated)
import json
import pandas as pd
from datetime import datetime
import os
import time

from scrapers.rebatekey_scraper import RebateKeyScraper
from scrapers.vipon_scraper import ViponScraper
from scrapers.slickdeals_scraper import SlickdealsScraper
from scrapers.amazon_scraper import AmazonScraper

from utils.helpers import load_config, save_dataframe, logger
from utils.logger import setup_logger


def main():
    """Main function to run the scraper"""
    # Setup logger
    setup_logger('amazon_deal_scraper')
    logger.info("Starting Amazon Deal Scraper")
    
    try:
        config = load_config()
    except Exception as e:
        logger.error(f"Failed to load configuration: {e}")
        return
    
    # Initialize scrapers
    scrapers = {
        'rebatekey': RebateKeyScraper(config),
        'vipon': ViponScraper(config),
        'slickdeals': SlickdealsScraper(config)
    }
    
    amazon_scraper = AmazonScraper(config)
    
    all_results = []
    
    # Run each scraper
    for site_name, scraper in scrapers.items():
        logger.info(f"Starting {site_name} scraper...")
        try:
            start_time = time.time()
            results = scraper.run()
            elapsed_time = time.time() - start_time
            
            # Scrape Amazon pages for each product
            amazon_products = []
            for product in results:
                if product and product.get('amazon_link'):
                    try:
                        amazon_scraper.scrape_amazon_page(product['amazon_link'], product)
                        amazon_products.append(product)
                    except Exception as e:
                        logger.error(f"Error scraping Amazon page for {product.get('product_url')}: {e}")
                        # Still add the product even if Amazon scraping fails
                        all_results.append(product)
                elif product:
                    all_results.append(product)
            
            logger.info(f"Completed {site_name} scraper in {elapsed_time:.2f} seconds. "
                       f"Found {len(results)} products, {len(amazon_products)} with Amazon data.")
            
        except Exception as e:
            logger.error(f"Error running {site_name} scraper: {e}")
    
    # Save results
    if all_results:
        try:
            df = pd.DataFrame(all_results)
            save_dataframe(df, 'amazon_deals_data')
            logger.info(f"Total products scraped: {len(all_results)}")
            
            # Log summary statistics
            sites_summary = df['source_site'].value_counts().to_dict()
            logger.info(f"Products by site: {sites_summary}")
            
        except Exception as e:
            logger.error(f"Error saving results: {e}")
    else:
        logger.warning("No products were scraped.")
    
    logger.info("Amazon Deal Scraper completed")


if __name__ == "__main__":
    main()