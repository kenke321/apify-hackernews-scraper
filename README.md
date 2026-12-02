# Hacker News Search, Show HN & Jobs Scraper

Extract **Hacker News** stories, **Show HN** startup launches, **Ask HN** founder pain points, **YC / Who's Hiring** job posts, and comments in seconds — **zero proxy, instant JSON & AI/RAG Markdown output**.

## Key Business Use Cases

- **Startup & VC Deal Flow**: Monitor daily `Show HN` launches by keyword (`AI agent`, `devtool`, `SaaS`) with points and comment velocity.
- **Tech Recruiting & Job Leads**: Extract YC and engineering job posts (`contentType: job`) automatically into your CRM or n8n workflow.
- **Developer Sentiment & Brand Monitoring**: Track every mention of your product or competitors across Hacker News threads and comments.

## Sample Output (JSON)

```json
{
  "objectId": "42319876",
  "contentType": "story",
  "title": "Show HN: Fast Open-Source AI Agent Workflow",
  "author": "founder_dev",
  "points": 148,
  "numComments": 62,
  "createdAt": "2026-12-01T16:10:00Z",
  "url": "https://example.com",
  "hnUrl": "https://news.ycombinator.com/item?id=42319876"
}
```

## Pricing

Simple **Pay-Per-Event** pricing at **$1.50 per 1,000 Hacker News items** (`$0.0015 / item`).
