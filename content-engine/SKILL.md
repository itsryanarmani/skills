---
name: content-engine
description: "Repeatable creator-research and content pipeline for an AI / AI-and-money creator: pull viral and everyday posts from a watchlist (YouTube, TikTok, Reddit, X) with free sources, break each post down (transcript, key frames, storyboard, framing, on-camera style, audio, hook, structure, CTA), suggest posts in the creator's voice (text, image, carousel, short and long video), produce videos (fully AI-generated or self-recorded plus AI edit), and log each run (feedback, wall time, tokens, quality) so the next round is faster, cheaper and better. Use when running a content round, studying a creator's posts, or turning viral formats into post ideas."
---

# Content engine

Scripts live in `itsryanarmani/scripts` under `content-engine/`. Round output goes to `/workspace/content-engine/round-NN/`.

## Rules
- Free sources and cliproxy hubs / free OpenRouter models only. No paid API call without an OK. WaveSpeed generation only when approved.
- Never print keys. Keys live in `~/.secrets/*.env` on the box (Monid, OpenRouter) and the owner's secrets folder.
- Drafts only. Never post or send without an OK. Keep voice short, casual, a few emoji.
- Keep the agent's own tokens low: scripts and hubs do the bulk work, the agent reads digests.

## Pipeline
1. **Pull** (`pull_youtube.py`, `pull_monid.py`, X connector `search_posts_all` / `get_trends_by_woeid`). Take ~3 viral + ~2 everyday posts per creator, plus cross-niche trending short-form (TikTok search: pov, storytime, skit, day in my life, ai money). Run `digest.py` so later steps read small files.
2. **Break down** the top posts: `breakdown_fetch.py` (TikTok and most sites: clip, subs, frames, audio stats) or `yt_fallback.py` (YouTube when blocked: Monid transcript + thumbnails). Then `BACKEND=hub analyze_post.py DIR SLUG "context"`.
3. **Suggest**: `suggest_ideas.sh ROUND_DIR` writes `cross_niche_formats.md` and `ideas.md` (10 ideas, at least 3 adapting a cross-niche format, each with format, hook, outline, why it works, and AI-generated vs self-recorded for short video).
4. **Produce**: (a) fully AI-generated: WaveSpeed (ask first). (b) self-recorded: record, then AI edit (cuts, captions, audio) with the HyperFrames-style skills in this repo.
5. **Log**: `log_run.py runs.jsonl ...` after every run: feedback, wall minutes, tokens (agent vs free), quality 1-10 and why. Goal across rounds: 50% faster, 50% fewer tokens, 50% higher quality than round 1.

## Known limits (round 1)
- yt-dlp YouTube downloads hit the bot check from the box; use `yt_fallback.py`. Do not scrape browser cookies.
- Reddit direct JSON is 403; use Monid `/free/reddit/subreddit-posts` (no time filter on top).
- Monid free tier: 50 calls/hour, 200/day shared; each call takes about 20-50 s, run in parallel.
- Free OpenRouter vision models were rate limited or unauthorized; `analyze_post.py` falls back to claude-hub.
- X connector: 30 calls/min, 1000/day. `search_posts_all` with `from:` filters works; user handles must be exact.

## Breakdown checklist
Hook (first 3 s, quote it, type) / structure beats with times / storyboard / framing and shots / on-camera style / audio and music / CTA / why it works / one steal-able pattern.

## Storyboard template
For planning a TikTok short (hook options, beat table, captions, audio, props and setup, CTA, pre-post checklist), copy [tiktok-short-storyboard-template.md](tiktok-short-storyboard-template.md), one per video.
