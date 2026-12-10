# Image that holds the Selenium test cases plus headless Chromium and ChromeDriver
FROM python:3.11-slim

RUN apt-get update \
    && apt-get install -y --no-install-recommends chromium chromium-driver \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /tests

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY conftest.py test_notes_app.py ./

# APP_URL points at the app container by its name on the shared Docker network.
# HOME=/tmp lets Chromium write its profile when the container runs as a non-root user.
ENV APP_URL=http://notes-app:5000 \
    CHROME_BIN=/usr/bin/chromium \
    CHROMEDRIVER_PATH=/usr/bin/chromedriver \
    HOME=/tmp

# Reports go to /reports, which the pipeline mounts from the Jenkins workspace
CMD ["pytest", "-v", "-p", "no:cacheprovider", "--junitxml=/reports/report.xml"]
