# URL Shortener - High Level Design

## 1. Overview

This project implements a lightweight URL shortener service using FastAPI and SQLite. It accepts a long URL, stores a mapping in a local database, returns a shortened URL, and redirects users to the original destination when the short link is visited.

The service is intentionally simple and focuses on reliability, minimal dependencies, and a clear request flow rather than advanced features such as authentication, analytics, or custom aliases.

## 2. Goals

- Provide a simple API for creating short URLs
- Store mappings persistently using SQLite
- Generate deterministic short codes from the input URL
- Support redirect behavior for users visiting the shortened link
- Keep the implementation easy to understand and extend

## 3. Non-Goals

- User accounts or authentication
- Expiring links
- Usage analytics or click tracking
- Custom vanity short URLs
- Distributed or cloud-based storage

## 4. High-Level Architecture

The system follows a thin client-server pattern:

```text
Client Request
    |
    v
FastAPI Application
    |
    +--> Validation and Request Handling
    |
    +--> SQLite Database (urls table)
    |
    +--> Redirect Response
```

### Main Components

- FastAPI app: exposes the HTTP endpoints and handles request/response logic
- SQLite database: stores the mapping between long URLs and short codes
- Short code generator: creates a compact short identifier using SHA-256 hashing
- Redirect handler: resolves the short code back to the original long URL

## 5. Data Model

The application uses a single SQLite table named `urls` with the following structure:

```text
urls
- id: integer primary key
- long_url: text, unique
- short_code: text, unique
```

This design ensures that each long URL maps to one short code and each short code resolves to one destination.

## 6. API Design

### Health Check

- GET `/health`
- Returns the current service status

### Root Endpoint

- GET `/`
- Returns a simple welcome message

### Create Short URL

- POST `/shorten`
- Request body:

```json
{
  "long_url": "https://example.com/very/long/path"
}
```

- Response:

```json
{
  "long_url": "https://example.com/very/long/path",
  "short_url": "http://127.0.0.1:8000/abc12345"
}
```

### Redirect Short URL

- GET `/{short_code}`
- Returns an HTTP 301 redirect to the original long URL

## 7. Request Flow

1. A client sends a long URL to `/shorten`.
2. The API checks whether that URL already exists in the database.
3. If the URL already exists, the same short code is reused.
4. If it does not exist, a new short code is generated and stored.
5. The API returns the shortened URL.
6. When the shortened URL is visited, the service looks up the short code and redirects to the original URL.

## 8. Setup and Run

### Prerequisites

- Python 3.12 or newer
- uv

### Install dependencies

```powershell
uv sync
```

### Start the server

```powershell
uv run python main.py
```

### Access the service

Open the following URLs in your browser or API client:

- http://127.0.0.1:8000/
- http://127.0.0.1:8000/health

## 9. Example Usage

### Create a short URL

```powershell
curl -X POST "http://127.0.0.1:8000/shorten" -H "Content-Type: application/json" -d "{\"long_url\":\"https://example.com\"}"
```

### Visit the shortened link

```powershell
curl -I http://127.0.0.1:8000/abc12345
```

## 10. Testing

The project includes automated tests for shorten and redirect behavior.

Run tests with:

```powershell
uv run pytest -q
```

## 11. Project Structure

```text
app.py          # FastAPI routes, DB setup, and URL logic
main.py         # Server entry point using uvicorn
tests/          # API and behavior tests
pyproject.toml  # Project metadata and dependencies
```

## 12. Future Enhancements

Possible improvements for a production-ready version include:

- Persistent deployment database instead of local SQLite
- Expiration and cleanup of old links
- Click analytics and reporting
- User authentication and API keys
- Custom short aliases
