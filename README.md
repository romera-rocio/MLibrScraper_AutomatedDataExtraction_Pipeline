# MercadoLibre Scraper – Automated Data Extraction Pipeline

## Author

***Rocio Belen Romera Sily– Data Science & Automation Engineering Portfolio***

***Contacto:***

***www.linkedin.com/in/rocio-romera***

***romerarocio85@gmail.com***

## Overview

This project implements a fully controlled, browser-driven scraping workflow using Playwright and Flask, designed for academic and research purposes. The system allows analysts to manually configure filters (such as ZIP code, shipping location, pricing ranges, and product ordering) in a live browser session before executing an automated multi‑page data extraction pipeline. ***The application is intended strictly for educational, analytical, and non‑commercial use.***

## Key Features

- Single-browser, multi-tab synchronized workflow using Playwright.
- Manual configuration stage enabling interaction with MercadoLibre’s UI prior to automation.
- Automatic extraction of product listing data across a user-defined number of pages.
- Clean dataset generation in XLSX format.
- Modular architecture separating the scraping engine (`scraper_worker.py`) and REST API server (`app.py`).
- Data dictionary defining all output fields for downstream analytics workflows.

## Technical Architecture

### Backend Stack

- **Python 3.10+**
- **Playwright (Chromium)**Used for deterministic browser automation with a persistent session context.
- **Flask (REST API)**Exposes endpoints to initialize configuration, trigger scraping, and monitor job state.
- **Pandas**Used for dataset construction and XLSX export.
- **Threading / Background Workers**
  Asynchronous scraping job execution without blocking the API.

### Execution Flow

1. User submits a search query from the web UI.
2. Flask starts a background worker and launches a single Playwright browser window.
3. The system opens **Tab 1**, where the user manually configures filters.
4. After user confirmation, the system opens **Tab 2** inside the same browser context.
5. Automated scraping begins using:
   - The base query URL
   - The number of pages specified by the user
6. Extracted data is compiled, transformed, validated, and exported as XLSX.

## Data Dictionary

The generated dataset contains the following fields:

| Field            | Description                                                                |
| ---------------- | -------------------------------------------------------------------------- |
| `title`        | Product title extracted from the listing card.                             |
| `link`         | Direct URL to the product’s listing page.                                 |
| `seller`       | Seller name or store identification string.                                |
| `price`        | Current listed price (float, normalized without currency formatting).      |
| `old_price`    | Previous price before discount (if available).                             |
| `discount`     | Percentage discount shown in listing (if present).                         |
| `installments` | Installment payment details extracted from UI.                             |
| `shipping`     | Shipping-type indicator (e.g., free shipping, full, etc.).                 |
| `rating`       | Compact rating summary string.                                             |
| `image`        | URL of the primary product image.                                          |
| `MLA`          | Unique MercadoLibre product identifier (parsed from multiple URL formats). |

## Hard Skills Demonstrated

- Advanced web automation using Playwright.
- REST API development with Flask.
- Browser context lifecycle engineering (multi‑tab session sharing).
- Complex DOM extraction and safe‑selector patterns.
- Regex‑based identifier extraction for heterogeneous link structures.
- Asynchronous background job orchestration.
- Data engineering fundamentals: normalization, validation, error handling.
- XLSX dataset generation using Pandas.
- Clean architectural separation between application layers.

## Academic and Legal Notice

This project is intended strictly for:

- Educational use
- Academic demonstrations
- Research and portfolio documentation

It is not intended for commercial deployment, competitive intelligence, or high‑frequency data extraction.
Users are responsible for complying with MercadoLibre’s Terms of Service and all applicable data‑access regulations.

## Installation

```bash
pip install -r requirements.txt
playwright install chromium
```

## Running the Application

```bash
python app.py
```

The server will launch on `http://127.0.0.1:5000/`.

## File Structure

```
/app.py                -> Flask API server
/scraper_worker.py     -> Playwright scraping engine
/templates/index.html  -> Web interface
/static/               -> Front-end assets
```
