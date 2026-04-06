import logging
import random
import string
from celery import shared_task
from app.core.database import SessionLocal
from app.services.github_service import GitHubService
from app.services.ai_engine import AIEngine
from app.services.terminal_logger import TerminalLogger
from app.models.models import BotConfig, Vulnerability, VulnerabilityStatus, Repository, IssueFix

logger = logging.getLogger(__name__)

def get_config_val(db, key, default):
    conf = db.query(BotConfig).filter(BotConfig.key == key).first()
    return conf.value if conf else default

@shared_task
def scan_repository_task(repo_full_name: str, bot_id: str):
    db = SessionLocal()
    try:
        gh_service = GitHubService(db)
        ai_engine = AIEngine(db)

        TerminalLogger.log(bot_id, "INIT", f"Starting scan for {repo_full_name}")

        # 1. Fetch config
        finder_model = get_config_val(db, "finder_model", "gpt-4o-mini")
        verifier_model = get_config_val(db, "verifier_model", "gpt-4o-mini")
        fixer_model = get_config_val(db, "fixer_model", "gpt-4o")
        use_verifier = get_config_val(db, "use_verifier", True)
        scan_issues = get_config_val(db, "scan_issues", False)

        TerminalLogger.log(bot_id, "SCRAPING", f"Fetching contents from {repo_full_name}")
        if not gh_service.gh:
            TerminalLogger.log(bot_id, "ERROR", "GitHub token not configured")
            return

        repo = gh_service.gh.get_repo(repo_full_name)
        db_repo = gh_service.get_or_create_repo_record(repo)

        try:
            readme = repo.get_readme()
            content = readme.decoded_content.decode('utf-8')
            file_path = readme.path
        except Exception:
            TerminalLogger.log(bot_id, "INFO", f"No README found in {repo_full_name}, aborting scan.")
            return

        # 3. Code Health
        TerminalLogger.log(bot_id, "ANALYZING", "Checking code health...", model=finder_model)
        health_res = ai_engine.analyze_code_health(content, model=finder_model)
        score = health_res["result"].get("score_percent", 0)

        db_repo.code_quality_percent = float(score)
        db.commit()

        if "stats" in health_res:
            TerminalLogger.log(bot_id, "COST", f"Health check cost", model=health_res["stats"].get("model"), cost=health_res["stats"].get("cost"))

        # --- GITHUB ISSUES WORKFLOW ---
        if scan_issues:
            TerminalLogger.log(bot_id, "SCANNING", "Looking for open GitHub issues...")
            issues = gh_service.get_open_issues(repo_full_name, limit=3)

            for issue in issues:
                TerminalLogger.log(bot_id, "ANALYZING", f"Can I fix issue #{issue.number}: {issue.title}?", model=fixer_model)
                issue_res = ai_engine.analyze_and_fix_issue(content, issue.title, issue.body or "", model=fixer_model)

                if "stats" in issue_res:
                    TerminalLogger.log(bot_id, "COST", f"Issue analysis cost", model=issue_res["stats"].get("model"), cost=issue_res["stats"].get("cost"))

                can_fix = issue_res["result"].get("can_fix", False)
                if can_fix:
                    new_content = issue_res["result"].get("fixed_code")
                    TerminalLogger.log(bot_id, "FIXING", f"Attempting to fix issue #{issue.number}...")

                    try:
                        forked_repo = gh_service.fork_repository(repo_full_name)
                        branch_name = f"ai-sec-issue-{issue.number}-{random.randint(1000,9999)}"
                        gh_service.create_branch_and_commit(
                            forked_repo, branch_name, file_path, new_content,
                            f"Fix: {issue.title} (#{issue.number})"
                        )
                        pr_url = gh_service.create_pull_request(
                            repo_full_name, forked_repo.owner.login, branch_name,
                            title=f"Fix: {issue.title}",
                            body=f"This PR was generated automatically by AI Security Swarm to resolve #{issue.number}.\n\n**Reasoning:** {issue_res['result'].get('reason')}"
                        )

                        fix_record = IssueFix(
                            repo_id=db_repo.id,
                            issue_number=issue.number,
                            issue_title=issue.title,
                            status=VulnerabilityStatus.FIXED,
                            pr_url=pr_url
                        )
                        db.add(fix_record)
                        db.commit()
                        TerminalLogger.log(bot_id, "SUCCESS", f"Created PR for Issue #{issue.number}: {pr_url}")
                    except Exception as e:
                        logger.error(f"Failed to fix issue: {e}")
                        TerminalLogger.log(bot_id, "ERROR", f"Failed to PR for Issue #{issue.number}")

        # --- SECURITY VULNERABILITIES WORKFLOW ---
        TerminalLogger.log(bot_id, "SCANNING", "Looking for security vulnerabilities...", model=finder_model)
        find_res = ai_engine.find_vulnerabilities(content, model=finder_model)

        if "stats" in find_res:
            TerminalLogger.log(bot_id, "COST", f"Scanning cost", model=find_res["stats"].get("model"), cost=find_res["stats"].get("cost"))

        vulns = find_res["result"].get("vulnerabilities", [])

        if not vulns:
            TerminalLogger.log(bot_id, "SUCCESS", f"No vulnerabilities found in {repo_full_name}")
            return

        TerminalLogger.log(bot_id, "FOUND", f"Found {len(vulns)} potential vulnerabilities")

        for v in vulns:
            desc = v.get("description", "Unknown")
            severity = v.get("severity", "medium").lower()

            vuln_record = Vulnerability(
                repo_id=db_repo.id, file_path=file_path, severity=severity,
                description=desc, status=VulnerabilityStatus.FOUND
            )
            db.add(vuln_record)
            db.commit()

            is_valid = True
            if use_verifier:
                TerminalLogger.log(bot_id, "VERIFYING", f"Verifying vulnerability: {desc[:30]}...", model=verifier_model)
                verify_res = ai_engine.verify_vulnerability(content, desc, model=verifier_model)
                is_valid = verify_res["result"].get("is_real", False)

                if "stats" in verify_res:
                    TerminalLogger.log(bot_id, "COST", f"Verification cost", model=verify_res["stats"].get("model"), cost=verify_res["stats"].get("cost"))

                if not is_valid:
                    TerminalLogger.log(bot_id, "INFO", "Vulnerability rejected by verifier")
                    vuln_record.status = VulnerabilityStatus.FAILED
                    db.commit()
                    continue
                else:
                    vuln_record.status = VulnerabilityStatus.VERIFIED
                    db.commit()

            if is_valid:
                TerminalLogger.log(bot_id, "FIXING", f"Generating fix for: {desc[:30]}...", model=fixer_model)
                fix_res = ai_engine.fix_vulnerability(content, desc, model=fixer_model)
                new_content = fix_res.get("fixed_code", content)

                if "stats" in fix_res:
                    TerminalLogger.log(bot_id, "COST", f"Fixing cost", model=fix_res["stats"].get("model"), cost=fix_res["stats"].get("cost"))

                if new_content and new_content != content:
                    TerminalLogger.log(bot_id, "PR", "Forking repository and preparing PR...")
                    try:
                        forked_repo = gh_service.fork_repository(repo_full_name)
                        branch_name = f"ai-sec-fix-{random.randint(1000,9999)}"
                        gh_service.create_branch_and_commit(
                            forked_repo, branch_name, file_path, new_content,
                            f"Security Fix: {desc[:50]}"
                        )

                        pr_url = gh_service.create_pull_request(
                            repo_full_name, forked_repo.owner.login, branch_name,
                            title=f"Security Fix: Automated resolution of {severity} vulnerability",
                            body=f"This PR was generated automatically by AI Security Bot.\n\n**Issue:** {desc}\n\n**Severity:** {severity.upper()}"
                        )

                        vuln_record.status = VulnerabilityStatus.FIXED
                        vuln_record.pr_url = pr_url
                        db.commit()

                        TerminalLogger.log(bot_id, "SUCCESS", f"Created PR: {pr_url}")
                    except Exception as e:
                        logger.error(f"Failed to create PR: {e}")
                        TerminalLogger.log(bot_id, "ERROR", f"Failed to create PR: {str(e)}")
                        vuln_record.status = VulnerabilityStatus.FAILED
                        db.commit()
                else:
                    TerminalLogger.log(bot_id, "ERROR", "Fixer failed to generate new code")

    except Exception as e:
        logger.error(f"Error in scan_repository_task: {e}")
        TerminalLogger.log(bot_id, "ERROR", f"Fatal error: {str(e)}")
    finally:
        db.close()

@shared_task
def discover_and_dispatch():
    db = SessionLocal()
    try:
        is_active = get_config_val(db, "is_active", True)
        if not is_active: return

        max_agents = int(get_config_val(db, "max_agents", 4))
        target_theme = get_config_val(db, "target_theme", None)
        max_age = int(get_config_val(db, "max_repo_age_days", 30))

        gh_service = GitHubService(db)
        repos = gh_service.search_repositories(theme=target_theme, max_age_days=max_age, limit=max_agents)

        for i, repo in enumerate(repos):
            bot_id = f"BOT-{i+1}-{random.choice(string.ascii_uppercase)}{random.randint(10,99)}"
            scan_repository_task.delay(repo.full_name, bot_id)

    finally:
        db.close()
