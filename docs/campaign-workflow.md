# Campaign-aware clipping: initial API contract

## Current behavior

- `POST /campaigns/inspect` validates a campaign reference and returns a normalized intake response.
- Whop links are identified by hostname only. The endpoint does not scrape the page or claim that a public link grants access to private campaign content.
- Non-Whop links use the generic/manual workflow. Campaign briefs and source URLs are supplied by the user.
- Source URLs are treated as references only. The endpoint does not download or process them.
- Only footage the user owns, has licensed, or is otherwise authorized to process should be supplied to the clipping pipeline.

## Request

```json
{
  "url": "https://whop.com/experience/example/",
  "title": "Example campaign",
  "brief": "Create short vertical clips. Avoid unsupported claims.",
  "authorized_source_urls": ["https://example.org/my-authorized-video"]
}
```

## Provider integration policy

Whop API integration is intentionally not simulated. Before implementing it, verify the current official API documentation, authentication flow, required scopes, and the user's access to the relevant experience. Keep credentials server-side.

No Content Rewards API endpoint is assumed. Until an official supported integration is verified, use the generic/manual intake path and user-provided campaign material.

## Next implementation stages

1. Add a verified Whop API client with server-side credentials and explicit scope checks.
2. Add persistent campaign/project storage and ownership boundaries.
3. Connect authorized source ingestion to the existing transcription and clip-rendering pipeline.
4. Add campaign-specific moment selection, caption presets, compliance checks, and editable publishing copy.
5. Add worker-backed job persistence so status survives process restarts and supports multiple API instances.
