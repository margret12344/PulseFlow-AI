import os

# Where the PulseFlow API lives. Inside docker compose: http://api:8000
API_URL = os.getenv("PULSEFLOW_API_URL", "http://localhost:8000").rstrip("/")
REQUEST_TIMEOUT = float(os.getenv("PULSEFLOW_API_TIMEOUT", "15"))

PAGE_SIZE = 10
REVIEW_PAGE_SIZE = 5

# How long (seconds) a ticket counts as "just created": the AI analysis is
# still expected to arrive, so the page keeps checking for it.
AI_EXPECTED_WITHIN_SECONDS = 180
AI_POLL_SECONDS = 3
AI_MAX_POLLS = 60