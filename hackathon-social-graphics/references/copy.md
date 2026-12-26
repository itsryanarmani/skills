# Post copy

Write the shortest post that carries what, when, where to watch, and where to sign up.
No hype words, no emoji walls, and no hashtags unless the owner asks for them.

## LinkedIn

LinkedIn shows about three lines before "see more". Put the hook and the news there.

```text
<The event's question or one-line hook.>

We're presenting <Event> live on the <Host A> × <Host B> livestream, [day, date] at [time and time zone].

<Dates>. <One sentence on what people build or do>, in <n> tracks: <Track>, <Track> and <Track>.

<Who can join, in one sentence.>

Watch live: [stream link]
Join the list: <signup URL>
```

- One post, one image. Portrait 1080×1350 takes the most feed space.
- A post can hold 3,000 characters. Stay under about 1,300.
- Tag a partner's page only if they agreed to be named.

## X

```text
<Hook.>

<Event>, live on the <Host A> × <Host B> livestream [date, time].

<Dates>. <Format>. <n> tracks.

Join the list: <signup URL>
```

- 280 characters. Every link counts as 23, whatever its length. Count with brackets filled at their likely length.
- Attach the landscape or square image.
- Posting through a scheduling API: see `social-launch-post` for the X rule on links in automated posts.

## Alt text

One sentence for the picture, then every word on the image, in order.

```text
Poster for <Event>: <one-line description of the art>. Text: <kicker>. <dates>. <format>. Tracks: <list>.
```

## Brackets

List every bracket left in the posts for the owner, with who can answer it:

| Bracket | Who knows |
|---|---|
| stream date and time, with time zone | the partner running the stream |
| stream link | the partner running the stream |
| permission to name each host | each host |

Once the time is known, put it in `config.json` as `when` (for example
`"Stream: Thu, Feb 11 · 10am PT"`), re-render, and replace the bracket in both posts.
