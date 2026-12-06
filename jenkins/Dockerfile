# Jenkins LTS + everything the pipeline needs: Python 3 with venv, and Google Chrome.
# Note: Google Chrome is only published for amd64 (x86-64). On Apple Silicon or other
# ARM hosts, uncomment "platform: linux/amd64" in docker-compose.yml (runs under emulation).
FROM jenkins/jenkins:lts-jdk21

USER root

# Python 3 (Debian bookworm ships 3.11) with venv and pip.
RUN apt-get update \
    && apt-get install -y --no-install-recommends python3 python3-venv python3-pip wget ca-certificates \
    && rm -rf /var/lib/apt/lists/*

# Google Chrome stable. Selenium Manager downloads the matching chromedriver at test time.
RUN wget -q -O /tmp/chrome.deb https://dl.google.com/linux/direct/google-chrome-stable_current_amd64.deb \
    && apt-get update \
    && apt-get install -y --no-install-recommends /tmp/chrome.deb \
    && rm -f /tmp/chrome.deb \
    && rm -rf /var/lib/apt/lists/*

USER jenkins

# Plugins the Jenkinsfile uses: Pipeline, Git, HTML Publisher, Credentials Binding.
RUN jenkins-plugin-cli --plugins \
    workflow-aggregator \
    git \
    htmlpublisher \
    credentials-binding
