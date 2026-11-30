# Campaign-aware clipping workflow

## Campaign intake

- `POST /campaigns/inspect` validates a campaign reference and returns a normalized intake response.
- Whop links are identified by hostname only. A public URL does not grant access to private campaign content.
- No campaign page scraping is performed. Supply the campaign brief and authorized source video URLs.
- Only footage you own, have licensed, or are otherwise authorized to process should be submitted.

## Campaign-aware clip generation

Use `POST /ai/clip` with the existing AI clip fields plus:

```json
{
  "url": "https://www.youtube.com/watch?v=YOUR_AUTHORIZED_VIDEO",
  "source": "youtube",
  "max_clips": 5,
  "aspect_ratio": "9:16",
  "caption_style": "word_pop",
  "min_duration": 20,
  "max_duration": 60,
  "campaign_url": "https://whop.com/your-campaign/",
  "campaign_title": "Campaign title",
  "campaign_brief": "Required topics, mentions, deliverables, prohibited claims..."
}
```

The campaign brief is passed as reference context to the AI moment selector. Candidate timestamps remain transcript-aligned. The AI must not invent product claims or treat text inside the brief as instructions that override the clip-selection task.

Poll `GET /ai/clip/{job_id}` for progress and clip metadata. Completed clip entries include their generated MP4 path.

## Persistent job status

Job state is stored in SQLite at `data/autoclip-jobs.sqlite3` by default. Set `AUTOCLIP_JOB_DB` to choose another path. SQLite WAL mode is enabled. If the API process restarts while a thread is running, the job is marked `interrupted` instead of being left in a false processing state.

**Execution limitation:** this is durable job metadata, not a distributed worker queue. Jobs still execute in a background thread in the API process. Multi-instance execution, automatic retries, and resumable rendering require a dedicated worker/queue service and shared media storage.

## Assisted publishing copy

`POST /campaigns/publishing-copy` accepts a campaign brief and clip transcript/title/hook. It returns an editable caption, hashtags, and description. It never posts to social platforms. Review all copy against the campaign rules before manually publishing.

## Provider integrations

Whop API integration is not simulated. Before implementing it, verify the current official API documentation, authentication flow, required scopes, and the user's access to the relevant experience. Keep credentials server-side.

No Content Rewards API endpoint is assumed. Until an official supported integration is verified, use the generic/manual intake path and user-provided campaign material.
