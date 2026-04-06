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
- **Model Agnostic & Cost Tracking:** Powered by `LiteLLM`, you can use OpenAI, Anthropic, or even local open-source models. The system tracks token usage and precise USD costs for every single action.
- **Admin Control Panel:** Configure the maximum number of parallel agents, target specific repository themes, turn the verifier on/off, and switch out LLM models on the fly.

## Tech Stack

- **Backend:** FastAPI, Python, SQLAlchemy, PostgreSQL, Redis, Celery (for 24/7 background tasks)
- **Frontend:** Next.js, React, Tailwind CSS
- **AI/LLM:** LiteLLM

## Setup & Installation

The application is fully containerized with Docker, making it easy to run locally or deploy to the cloud.

### Prerequisites
- Docker & Docker Compose
- A GitHub Personal Access Token (with `repo` permissions to allow forking and opening PRs)
- API Keys for your preferred AI providers (e.g., `OPENAI_API_KEY`)

### Quick Start

1. **Clone the repository:**
   ```bash
   git clone https://github.com/yourusername/ai-security-swarm.git
   cd ai-security-swarm
   ```

2. **Configure Environment Variables:**
   Create a `.env` file in the `backend/` directory:
   ```env
   GITHUB_TOKEN=your_github_personal_access_token
   OPENAI_API_KEY=your_openai_api_key
   # Add any other keys for Anthropic, Groq, etc., if you plan to use them
   ```

3. **Run the Application:**
   ```bash
   docker-compose up --build
   ```

4. **Initialize the Database:**
   In a separate terminal, run the initial database migrations:
   ```bash
   docker-compose exec backend alembic upgrade head
   ```

5. **Access the Dashboard:**
   Open your browser and navigate to [http://localhost:3000](http://localhost:3000). Go to the "Admin Settings" tab to configure your models and turn the master switch **ON** to start the swarm!

## Architecture Overview

1. The **Celery Beat Schedule** triggers a discovery task every 15 minutes.
2. The discovery task uses the **GitHub API** to find repos matching your Admin criteria.
3. For each repo, a new **Celery Worker** (Agent) is spawned.
4. The Agent fetches the code, runs it through the **AI Engine** (Finder -> Verifier -> Fixer).
5. If a fix is generated, the **GitHub Service** forks the repo and submits a PR.
6. Throughout this process, logs and costs are saved to **PostgreSQL** and broadcasted via **Redis Pub/Sub** to the **Next.js Frontend**.

---

*Disclaimer: This tool automatically creates forks and Pull Requests on GitHub. Please use it responsibly and adhere to GitHub's Terms of Service regarding automated actions and spam.*
