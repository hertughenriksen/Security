# AI Security Swarm 🐝🛡️

Welcome to **AI Security Swarm**! This is a fully autonomous, multi-agent AI system designed to run 24/7. It continuously scours GitHub for popular and active repositories, analyzes them for code health and security vulnerabilities, and automatically submits Pull Requests to fix the issues it finds.

Website / Dashboard (Local): [http://localhost:3000](http://localhost:3000)

## Features

- **Multi-Agent Workflow:**
  - **Finder Agent:** Scans codebases to identify security flaws and bad practices.
  - **Verifier Agent:** Acts as a quality gate, verifying the Finder's discoveries to reduce false positives.
  - **Fixer Agent:** A "High IQ" model that rewrites the vulnerable code and generates a secure patch.
- **Autonomous GitHub Integration:** Automatically searches for repos based on themes/stars, forks them to your account, creates a branch, commits the AI-generated fix, and opens a detailed Pull Request.
- **Real-Time Live Terminals:** Watch the swarm work in real-time through WebSocket-powered terminal logs on the dashboard.
- **Model Agnostic & Cost Tracking:** Powered by `LiteLLM`, you can use OpenAI, Anthropic, Gemini, Groq or even local open-source models. The system tracks token usage and precise USD costs for every single action.
- **Easy Browser-based Admin Panel:** Configure everything directly from the Next.js frontend! No `.env` files required. Set your API keys, maximum number of parallel agents, target specific repository themes, turn the verifier on/off, and switch out LLM models on the fly.

## Tech Stack

- **Backend:** FastAPI, Python, SQLAlchemy, PostgreSQL, Redis, Celery (for 24/7 background tasks)
- **Frontend:** Next.js, React, Tailwind CSS
- **AI/LLM:** LiteLLM

## Setup & Installation

The application is fully containerized with Docker, making it easy to run locally or deploy to the cloud. You **do not** need to manually manage environment variables; you configure everything from the frontend Admin dashboard!

### Prerequisites
- Docker & Docker Compose

### Quick Start

1. **Clone the repository:**
   ```bash
   git clone https://github.com/yourusername/ai-security-swarm.git
   cd ai-security-swarm
   ```

2. **Run the Application:**
   ```bash
   docker-compose up --build
   ```

3. **Initialize the Database:**
   In a separate terminal, run the initial database migrations:
   ```bash
   docker-compose exec backend alembic upgrade head
   ```

4. **Access the Dashboard & Configure Keys:**
   - Open your browser and navigate to [http://localhost:3000](http://localhost:3000).
   - Go to the **Admin Settings** tab.
   - Enter your **GitHub Personal Access Token** (needs `repo` permissions to allow forking and opening PRs).
   - Enter your **API Keys** for your preferred AI providers (e.g., OpenAI, Anthropic, Gemini).
   - Configure your models, turn the master switch **ON**, and save to start the swarm!

## Architecture Overview

1. The **Celery Beat Schedule** triggers a discovery task every 15 minutes.
2. The discovery task uses the **GitHub API** to find repos matching your Admin criteria.
3. For each repo, a new **Celery Worker** (Agent) is spawned.
4. The Agent fetches the code, runs it through the **AI Engine** (Finder -> Verifier -> Fixer).
5. If a fix is generated, the **GitHub Service** forks the repo and submits a PR.
6. Throughout this process, logs and costs are saved to **PostgreSQL** and broadcasted via **Redis Pub/Sub** to the **Next.js Frontend**.

---

*Disclaimer: This tool automatically creates forks and Pull Requests on GitHub. Please use it responsibly and adhere to GitHub's Terms of Service regarding automated actions and spam.*
