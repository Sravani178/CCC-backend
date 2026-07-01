"""
Custom exceptions used across the application.
"""


class GitHubAuthenticationError(Exception):
    """Raised when GitHub authentication fails."""
    pass


class GitHubRateLimitError(Exception):
    """Raised when GitHub API rate limit is exceeded."""
    pass


class GitHubConnectionError(Exception):
    """Raised when GitHub cannot be reached."""
    pass


class RepositoryNotFoundError(Exception):
    """Raised when a repository does not exist."""
    pass


class ConfigurationError(Exception):
    """Raised when required configuration is missing."""
    pass

class GitHubAPIError(Exception):
    pass


class SlackAPIError(Exception):
    pass


class GemmaError(Exception):
    pass


class ProductivityError(Exception):
    pass