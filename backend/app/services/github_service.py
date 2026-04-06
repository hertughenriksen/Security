import os
import random
import logging
import base64
from datetime import datetime, timedelta
from github import Github, GithubException
from github.Repository import Repository as GithubRepository
from sqlalchemy.orm import Session
from app.models.models import Repository, Vulnerability
from app.core.config import settings

logger = logging.getLogger(__name__)

class GitHubService:
    def __init__(self, db: Session):
        self.db = db
        self.token = settings.GITHUB_TOKEN
        self.gh = Github(self.token) if self.token else None

    def search_repositories(self, theme: str = None, max_age_days: int = 30, limit: int = 10) -> list[GithubRepository]:
        if not self.gh:
            logger.error("GitHub token not configured.")
            return []

        date_limit = datetime.now() - timedelta(days=max_age_days)
        date_str = date_limit.strftime("%Y-%m-%d")

        query = f"pushed:>{date_str}"
        if theme:
            query += f" topic:{theme}"
        else:
            # Maybe look for repos with security in mind or just random popular
            query += " stars:>100"

        try:
            repos = self.gh.search_repositories(query=query, sort="stars", order="desc")

            # Convert to list and limit
            results = []
            for repo in repos:
                results.append(repo)
                if len(results) >= limit:
                    break

            return results
        except Exception as e:
            logger.error(f"Error searching repositories: {str(e)}")
            return []

    def get_or_create_repo_record(self, repo: GithubRepository) -> Repository:
        db_repo = self.db.query(Repository).filter(Repository.full_name == repo.full_name).first()
        themes = repo.get_topics()

        if not db_repo:
            db_repo = Repository(
                full_name=repo.full_name,
                stars=repo.stargazers_count,
                themes=themes
            )
            self.db.add(db_repo)
        else:
            db_repo.stars = repo.stargazers_count
            db_repo.themes = themes

        self.db.commit()
        self.db.refresh(db_repo)
        return db_repo

    def fork_repository(self, repo_full_name: str) -> GithubRepository:
        if not self.gh:
            raise Exception("GitHub token not configured.")

        repo = self.gh.get_repo(repo_full_name)
        try:
            # This creates a fork in the authenticated user's account
            forked_repo = self.gh.get_user().create_fork(repo)
            return forked_repo
        except Exception as e:
            logger.error(f"Error forking {repo_full_name}: {str(e)}")
            raise

    def create_branch_and_commit(self, forked_repo: GithubRepository, branch_name: str, file_path: str, new_content: str, commit_message: str):
        # Get default branch
        source_branch = forked_repo.default_branch
        ref = forked_repo.get_git_ref(f"heads/{source_branch}")

        # Create new branch
        try:
            forked_repo.create_git_ref(ref=f"refs/heads/{branch_name}", sha=ref.object.sha)
        except GithubException as e:
            if e.status == 422: # Reference already exists
                pass
            else:
                raise

        # Get file contents to update
        try:
            contents = forked_repo.get_contents(file_path, ref=branch_name)
            forked_repo.update_file(contents.path, commit_message, new_content, contents.sha, branch=branch_name)
        except GithubException as e:
            if e.status == 404: # File doesn't exist, create it
                forked_repo.create_file(file_path, commit_message, new_content, branch=branch_name)
            else:
                raise

    def create_pull_request(self, original_repo_full_name: str, fork_owner: str, branch_name: str, title: str, body: str) -> str:
        if not self.gh:
            raise Exception("GitHub token not configured.")

        repo = self.gh.get_repo(original_repo_full_name)
        head = f"{fork_owner}:{branch_name}"
        base = repo.default_branch

        try:
            pr = repo.create_pull(title=title, body=body, head=head, base=base)
            return pr.html_url
        except Exception as e:
            logger.error(f"Error creating PR for {original_repo_full_name}: {str(e)}")
            raise
