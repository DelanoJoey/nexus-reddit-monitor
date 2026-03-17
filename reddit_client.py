"""
Reddit Mention Monitor — Read-only client for Reddit's search API.

This module handles OAuth2 authentication and search queries.
It ONLY reads public data. It never posts, comments, votes, or
interacts with Reddit on behalf of any user.

Data retention: mentions are stored for 30 days then deleted.
No data is used for AI/ML training or resold to third parties.
"""

import json
import os
import urllib3
from datetime import datetime, timezone, timedelta

http = urllib3.PoolManager()

REDDIT_CLIENT_ID = os.environ.get('REDDIT_CLIENT_ID', '')
REDDIT_CLIENT_SECRET = os.environ.get('REDDIT_CLIENT_SECRET', '')
REDDIT_USER_AGENT = 'NexusRedditMonitor/1.0 (read-only mention alerts for small businesses)'

# Token cache (in-memory, refreshed before expiry)
_token = None
_token_expiry = None


def get_access_token():
    """
    Get Reddit OAuth2 bearer token using client credentials grant.
    This is an application-only token — no user context, read-only access.
    """
    global _token, _token_expiry

    if _token and _token_expiry and datetime.now(timezone.utc) < _token_expiry:
        return _token

    if not REDDIT_CLIENT_ID or not REDDIT_CLIENT_SECRET:
        raise ValueError("REDDIT_CLIENT_ID and REDDIT_CLIENT_SECRET are required")

    headers = urllib3.make_headers(
        basic_auth=f'{REDDIT_CLIENT_ID}:{REDDIT_CLIENT_SECRET}'
    )
    headers['User-Agent'] = REDDIT_USER_AGENT
    headers['Content-Type'] = 'application/x-www-form-urlencoded'

    resp = http.request(
        'POST',
        'https://www.reddit.com/api/v1/access_token',
        body='grant_type=client_credentials',
        headers=headers,
    )

    if resp.status != 200:
        raise RuntimeError(f'Reddit auth failed: {resp.status}')

    data = json.loads(resp.data.decode())
    _token = data.get('access_token')
    expires_in = data.get('expires_in', 3600)
    _token_expiry = datetime.now(timezone.utc) + timedelta(seconds=expires_in - 60)

    return _token


def search_mentions(query, sort='new', limit=25, time_filter='week'):
    """
    Search Reddit for public posts/comments matching a query.

    This is a read-only operation using Reddit's search endpoint.
    Returns a list of normalized mention dicts.

    Args:
        query: Search term (e.g., business name)
        sort: Sort order ('new', 'relevance', 'hot', 'top')
        limit: Max results per request (max 100)
        time_filter: Time range ('hour', 'day', 'week', 'month', 'year', 'all')

    Returns:
        List of mention dicts with: post_id, type, title, text, author,
        subreddit, score, url, created_at
    """
    token = get_access_token()

    headers = {
        'Authorization': f'Bearer {token}',
        'User-Agent': REDDIT_USER_AGENT,
    }

    params = {
        'q': query,
        'sort': sort,
        'limit': str(min(limit, 100)),
        't': time_filter,
        'type': 'link,comment',
    }

    query_string = '&'.join(
        f'{k}={urllib3.util.url.quote(str(v))}' for k, v in params.items()
    )
    url = f'https://oauth.reddit.com/search?{query_string}'

    resp = http.request('GET', url, headers=headers)

    if resp.status != 200:
        return []

    data = json.loads(resp.data.decode())
    mentions = []

    for child in data.get('data', {}).get('children', []):
        post = child.get('data', {})
        post_id = post.get('id', '')
        if not post_id:
            continue

        is_comment = post.get('body') is not None
        text = post.get('body', '') or post.get('selftext', '') or ''
        title = post.get('title', '') or post.get('link_title', '') or ''

        created_utc = post.get('created_utc', 0)
        if created_utc:
            created_at = datetime.fromtimestamp(
                created_utc, tz=timezone.utc
            ).isoformat()
        else:
            created_at = datetime.now(timezone.utc).isoformat()

        mentions.append({
            'post_id': post_id,
            'type': 'comment' if is_comment else 'post',
            'title': title[:500],
            'text': text[:2000],
            'author': post.get('author', '[deleted]'),
            'subreddit': post.get('subreddit', ''),
            'score': int(post.get('score', 0)),
            'num_comments': int(post.get('num_comments', 0)),
            'url': f"https://reddit.com{post.get('permalink', '')}",
            'created_at': created_at,
        })

    return mentions


def search_subreddit(subreddit, query=None, sort='new', limit=15):
    """
    Search within a specific subreddit, or get new posts if no query.

    Args:
        subreddit: Subreddit name (without r/ prefix)
        query: Optional search term (if None, returns new posts)
        sort: Sort order
        limit: Max results

    Returns:
        List of mention dicts (same format as search_mentions)
    """
    token = get_access_token()

    headers = {
        'Authorization': f'Bearer {token}',
        'User-Agent': REDDIT_USER_AGENT,
    }

    sub = subreddit.strip().lstrip('r/')

    if query:
        params = {
            'q': query,
            'sort': sort,
            'limit': str(min(limit, 100)),
            'restrict_sr': 'on',
            't': 'week',
        }
        query_string = '&'.join(
            f'{k}={urllib3.util.url.quote(str(v))}' for k, v in params.items()
        )
        url = f'https://oauth.reddit.com/r/{sub}/search?{query_string}'
    else:
        url = f'https://oauth.reddit.com/r/{sub}/new?limit={limit}'

    resp = http.request('GET', url, headers=headers)

    if resp.status != 200:
        return []

    data = json.loads(resp.data.decode())
    mentions = []

    for child in data.get('data', {}).get('children', []):
        post = child.get('data', {})
        post_id = post.get('id', '')
        if not post_id:
            continue

        is_comment = post.get('body') is not None
        text = post.get('body', '') or post.get('selftext', '') or ''
        title = post.get('title', '') or post.get('link_title', '') or ''

        created_utc = post.get('created_utc', 0)
        if created_utc:
            created_at = datetime.fromtimestamp(
                created_utc, tz=timezone.utc
            ).isoformat()
        else:
            created_at = datetime.now(timezone.utc).isoformat()

        mentions.append({
            'post_id': post_id,
            'type': 'comment' if is_comment else 'post',
            'title': title[:500],
            'text': text[:2000],
            'author': post.get('author', '[deleted]'),
            'subreddit': post.get('subreddit', ''),
            'score': int(post.get('score', 0)),
            'num_comments': int(post.get('num_comments', 0)),
            'url': f"https://reddit.com{post.get('permalink', '')}",
            'created_at': created_at,
        })

    return mentions
