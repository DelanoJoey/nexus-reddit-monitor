# Reddit Mention Monitor

A read-only Reddit mention alerting tool for small businesses. Helps business owners find and respond to customer questions on Reddit.

## What it does

- Periodically searches Reddit's public search API for mentions of a business name
- Displays mentions in a private dashboard for the business owner to review
- Business owner decides whether to manually visit Reddit and respond

## What it does NOT do

- Never posts, comments, votes, or sends messages on Reddit
- Never auto-generates or auto-publishes responses
- Never interacts with Reddit on behalf of any user
- Never trains AI/ML models on Reddit data
- Never resells or shares Reddit data with third parties

## Data handling

- Mentions are stored for **30 days** then automatically deleted
- Only public post/comment metadata is stored (title, text, author, subreddit, score)
- No private messages, no user profiles, no voting data
- All data is scoped to a single business owner's configured keywords

## API usage

- Uses Reddit OAuth2 "script" type application (server-side, no user login)
- Calls `/search.json` endpoint only
- ~10-15 requests per 15-minute cycle (well within 100 req/min free tier)
- Respects Reddit's rate limiting headers

## Architecture

```
Reddit Search API (read-only)
       |
       v
  AWS Lambda (Python 3.12)
  - Fetches mentions matching keywords
  - Stores in DynamoDB (30-day TTL)
       |
       v
  Private Dashboard (Next.js)
  - Business owner reviews mentions
  - Decides to respond manually on Reddit
```

## Setup

1. Create a Reddit "script" app at https://www.reddit.com/prefs/apps
2. Set environment variables:
   - `REDDIT_CLIENT_ID`
   - `REDDIT_CLIENT_SECRET`
3. Configure keywords and subreddits to monitor

## License

MIT
