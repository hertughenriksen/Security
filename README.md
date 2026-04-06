# AI Security Swarm 🐝🛡️

![License](https://img.shields.io/badge/license-MIT-blue.svg)
![Python](https://img.shields.io/badge/python-3.11+-purple.svg)
![Next.js](https://img.shields.io/badge/Next.js-15-black.svg)
![Docker](https://img.shields.io/badge/docker-ready-blue.svg)
![LiteLLM](https://img.shields.io/badge/LiteLLM-supported-green.svg)

Welcome to **AI Security Swarm**! A fully autonomous, multi-agent AI system designed to run 24/7. It continuously scours GitHub for popular and active repositories, runs high-speed static analysis, verifies findings with AI, and **automatically submits Pull Requests with fixed code**.

🌍 **Live Local Dashboard:** [http://localhost:3000](http://localhost:3000)

---

## ⚡ Key Features

*   **Multi-Agent Workflow:**
    *   **Finder Agent (Semgrep + Context):** Clones codebases locally and uses lightning-fast static analysis (Semgrep) to pinpoint vulnerabilities.
    *   **Verifier Agent:** Acts as a strict quality gate, reviewing the Finder's discoveries using a fast LLM to drastically reduce false positives.
    *   **Fixer Agent (High IQ):** Rewrites the vulnerable code locally to generate a secure patch.
*   **The Sandbox Testing Loop 🧪:** The Swarm doesn't just guess! It applies the AI's fix locally and attempts to run the repository's test suite (e.g., `npm test`, `pytest`). If the test fails, it feeds the error back to the AI for a second attempt before opening a PR!
*   **GitHub Issue Fixer 🐛:** The swarm can be configured to autonomously find open GitHub Issues on repositories, read the codebase context, and submit PRs resolving them.
*   **Intelligent Quota Fallback 🔄:** Supply multiple API keys for each provider (OpenAI, Anthropic, Gemini, Groq, Vertex). If one key hits a rate limit, the Swarm rolls over to the next. If all exhaust, it randomly shifts to a different provider to maintain 100% uptime.
*   **Real-Time Live Terminals 💻:** Watch the swarm work in real-time through WebSocket-powered terminal logs. **Click any log** to instantly view the exact prompt and response the AI processed!
*   **Beautiful Analytics 📊:** Featuring a dark glassmorphism UI, real-time charts tracking vulnerabilities over 7 days, and a Top Secured Repositories Leaderboard.

## 🛠 Tech Stack

*   **Backend:** FastAPI, Python, SQLAlchemy, PostgreSQL, Redis, Celery (for 24/7 background tasks)
*   **Frontend:** Next.js (App Router), React, Tailwind CSS, Recharts, Lucide Icons
*   **AI Routing:** LiteLLM (Supports 100+ Models natively)
*   **Static Analysis:** Semgrep

## 🚀 Setup & Installation

The application is fully containerized with Docker. You **do not** need to manually manage `.env` files; you configure everything directly from the gorgeous frontend Admin dashboard!

### Prerequisites
*   Docker & Docker Compose

### Quick Start

1.  **Clone the repository:**
    ```bash
    git clone https://github.com/hertughenriksen/ai-security-swarm.git
    cd ai-security-swarm
    ```

2.  **Run the Application:**
    ```bash
    docker-compose up --build
    ```

3.  **Initialize the Database:**
    In a separate terminal window, run the initial database migrations:
    ```bash
    docker-compose exec backend alembic upgrade head
    ```

4.  **Access the Dashboard & Configure Keys:**
    *   Open your browser and navigate to [http://localhost:3000](http://localhost:3000).
    *   Go to the **Admin Settings** tab.
    *   Enter your **GitHub Personal Access Token** (needs `repo` permissions to allow forking and opening PRs).
    *   Add your **API Keys** for your preferred AI providers.
    *   Select your models from the searchable dropdown, turn the master switch **ON**, and hit Save to launch the swarm!

---

## 🧠 Architecture Overview

1.  The **Celery Beat Schedule** triggers a discovery task every 15 minutes.
2.  The task uses the **GitHub API** to find repos matching your Admin criteria (themes, age, stars).
3.  For each repo, a new **Celery Worker** is spawned.
4.  The Worker securely clones the repo to a local temporary sandbox and runs **Semgrep**.
5.  If issues are found, the **AI Engine** runs the Verifier -> Fixer -> Sandbox Test Loop.
6.  If a fix succeeds, the **GitHub Service** forks the repo and submits a Pull Request.
7.  The local sandbox is aggressively wiped to save disk space.
8.  Throughout this process, exact token usage and USD costs are saved to **PostgreSQL** and broadcasted via **Redis Pub/Sub** to the **Next.js Frontend**.

---

*Disclaimer: This tool automatically creates forks and Pull Requests on GitHub. Please use it responsibly and adhere to GitHub's Terms of Service regarding automated actions and spam.*
