# API

Every route needs a signed-in session, a personal API token, or a request
through Home Assistant ingress. The display routes below also take a display
token. The pages and their files need none: `/`, `/login`, `/display`,
`/app.css`, `/icon.png`, `/mic.js` (the browser microphone), and
`/manifest.webmanifest`, which lets a phone add the page to its home screen as
an app.

| Endpoint | Purpose |
|---|---|
| `POST /api/login` `{username, password}` | sign in, sets a session cookie |
| `GET /api/status` | version, listening state, last match, profile links, and `rooms`: each room's state, level and last match, and `skipped`, the cycles that did not ask Shazam because the song was known, and `failing_since`, the unix time a room started failing, or `null`. `known_for` is the seconds a room still skips Shazam because it hears a song it matched twice. `floor_db` is the last clip's median level, and `quiet` says it was below `quiet_below`, the room's own quiet level or `QUIET_DBFS`, or `null` while neither is set. `level_db` and `last_error` describe the first room. `mqtt` says whether the broker is connected |
| `GET /api/events` | what happens, as it happens, as [server-sent events](https://developer.mozilla.org/docs/Web/API/Server-sent_events). Each event is named by its kind: `match`, `colors`, `scrobble`, `cleared`, `listening`, `rooms`, `member`, `users`, `services`, `rates`. You see what the rest of the API would show you. `resync` means events were lost, so read `/api/status` again |
| `GET /api/levels` | `{room_id: dBFS}`: the live peak of each room that is listening, or `null` between two recordings |
| `POST /api/listen` `{"on": true}` | start or stop listening in every room that is turned on. Administrator only |
| `POST /api/match` (raw audio body) | identify one clip and scrobble it for the caller. Answers `{match, level_db, floor_db, skipped}`: `match` is the track or `null`, `level_db` the clip's peak and `floor_db` its median level. `skipped` is `"silent"` when the peak is below -70 dBFS, `"quiet"` when the floor is below `QUIET_DBFS`, `"known"` while your microphone hears a song it matched twice, and `null` otherwise. A skipped clip does not ask Shazam. While Shazam limits requests, the answer is `429` with a `Retry-After` header in seconds |
| `GET /api/recent?limit=50` | that user's scrobble history |
| `GET /api/me` | account details, with the rooms that scrobble for you, and your browser microphone's `mic_interval` (your own, or `null`), `mic_every` (the seconds it uses) and `mic_default` (what `null` follows) |
| `PUT /api/me` `{"mic_interval": 30}` | how often your own browser microphone sends a clip, 12 to 600 seconds, or `null` to listen as often as the rooms |
| `GET /api/match/listen` | for the Listening tab's microphone, asked before each clip: `{record, wait, reason, clip_seconds, interval}`. `interval` is your seconds between clips. `record` is false, with `wait` in seconds, while Shazam limits requests (`reason: busy`) or your microphone hears a song it matched twice (`known`) |
| `GET /api/services`, `PUT/DELETE /api/services/{name}` | that user's service credentials |
| `GET /api/rooms` | the rooms. An administrator also sees each input, with a camera password masked |
| `POST /api/rooms`, `PUT/DELETE /api/rooms/{id}` `{name, kind, device, backend, url, enabled, interval, quiet_dbfs}` | add, change or remove a room. `kind` is `device`, `stream` or `browser`. `interval` is the room's own seconds between listens, 12 to 600, or `null` to follow `MATCH_INTERVAL`. `quiet_dbfs` is the room's own quiet level, -90 to -10 dBFS, or `null` to follow `QUIET_DBFS`. Each room in the answer also has `every`, the seconds it uses, and `quiet_below`, the level it uses. Administrator only |
| `PUT /api/rooms/{id}/member` `{"on": true}` | receive what that room hears, or stop |
| `GET/PUT/DELETE /api/recognition` `{gap, interval}` | how often Shazam is asked, with the request count of the last ten minutes. `sources` says who asked, most first: `{kind, id, name, requests, per_minute, every}`, where `kind` is `room` or `mic` (a person's own browser microphone, `id` their user id). `room_intervals` lists the rooms' own intervals, `null` where one follows `interval`. `DELETE` goes back to the environment. Administrator only |
| `GET /api/audio` | the devices ffmpeg can see, and the environment's default. Administrator only |
| `POST /api/audio/test` `{kind, device, backend, url, room_id}` | record three seconds and report `level_db`, the peak, and `floor_db`, the median level. Administrator only |
| `GET/POST/DELETE /api/users` | accounts. Administrator only |
| `GET /api/displays`, `POST /api/displays` `{name}`, `DELETE /api/displays/{id}` | display tokens. `POST` answers with the token, the only time it is shown. Administrator only |

Home Assistant REST sensor, if you do not use MQTT. Copy the token from Settings:

```yaml
sensor:
  - platform: rest
    name: scrobSter
    resource: http://your-host:8000/api/status
    headers:
      Authorization: !secret scrobster_token
    value_template: "{{ value_json.last_match.title if value_json.last_match else 'none' }}"
    json_attributes: [listening, last_match, level_db]
    scan_interval: 30
```

Put `scrobster_token: Bearer your-token-here` in `secrets.yaml`.

The token is under Settings, hidden until you select Show:

![Settings, Your API token: the token hidden, with Show, Copy and Replace token buttons](images/settings-token.png)

For a sensor per room, such as "what is playing in the kitchen", use this
`value_template` instead:

```yaml
    value_template: >-
      {% set room = value_json.rooms | selectattr('name', 'eq', 'Kitchen') | first %}
      {{ room.last_match.title if room and room.last_match else 'none' }}
```

## Displays

A screen by the hi-fi reads these with a display token, made under Settings,
Displays. [A display by the hi-fi](displays.md) has a recipe for a tablet, a
Raspberry Pi, a Home Assistant dashboard and ESPHome. The token reads these routes and nothing else. Send it as
`Authorization: Bearer <token>`, or as `?token=<token>` for a client that cannot
set a header. Only a display token is read from the URL, never a personal one.

| Endpoint | Purpose |
|---|---|
| `GET /display?room=1&idle=clock` | a full-screen page: the cover, title, artist and album. Without `room`, whichever room matched last. `idle` is `clock` or `blank`. Add `&token=` on a screen that is not signed in. `&listen=1` with a room token also makes it the room's microphone |
| `GET /api/rooms/{id}/now` | `{room_id, room, playing, artist, title, album, since, heard, art, art_key, colors}`. The song fields are `null` while nothing plays. `since` is when the room started hearing the song, `heard` its last match, `art` the room's cover route, and `art_key` changes with the cover. `colors` is the cover's colours for a light, see below |
| `GET /api/now` | the same, for whichever room that plays matched last, or `room_id: null` |
| `GET /api/rooms/{id}/cover?size=600&idle=204` | the cover itself, fetched once per song and kept in memory. It carries an `ETag`, so asking again with `If-None-Match` costs a `304`. `size` is 32 to 1200 pixels square: Apple's covers are fetched at that size, any other is served as it is |
| `GET /api/cover` | the same, for the room `/api/now` picks |
| `GET /api/events` | a display token sees only `match` and `colors` events with their `room_id`, and `rooms` and `listening`. Read `now` again on each |
| `GET /api/rooms/{id}/listen` | for a browser room's page: `{record, wait, reason, clip_seconds, interval}`. `record` is false while the room is off (`reason: off`), Shazam limits requests (`busy`), or the room hears a song it knows (`known`). `wait` is the seconds to wait first. Needs the room's own room token, or an administrator |
| `POST /api/rooms/{id}/clip` | one clip from a browser room's page, as the raw body (WebM, Ogg, MP4 or WAV, up to 10 MB). The answer is `{skipped, match, level_db, floor_db, next}`: `skipped` is `silent`, `quiet`, `known` or `null`, and `next` is what `listen` would say now. `429` with `Retry-After` while Shazam limits requests, `409` for a room that is not a browser room or is not listening, `415` for audio that does not decode. Needs the room's own room token, or an administrator |

A display token made with a room and **Use this browser as the room's
microphone** is a room token. It reads that room only: `/api/now` and
`/api/cover` answer with that room, another room's routes answer `403`, and its
event stream carries that room's matches only. It is the only display token
that may use `listen` and `clip`, and only for its own room. A plain display
token gets `403` there. `POST /api/displays` takes `{name, room_id, listen}`;
`listen` needs a browser room.

A room plays from its match until `NOW_PLAYING_STOP_SECONDS` pass without
another, its last clip is silence or below `QUIET_DBFS`, or it stops listening.
While nothing plays, or the song has no cover, `idle` chooses what the cover
route answers: `204` (the default), `404`, or `image`, a black JPEG of `size`
pixels, 400 without one. Shazam's covers are JPEGs too, so a client that
decodes one format, such as ESPHome, shows both.

### The cover's colours

`colors` in `now` is `null` while nothing plays, or the song has no cover, or
its colours are not worked out yet. They are worked out once per cover, when
a room starts the song, and a `colors` event with the `room_id` says when they
are ready, usually within a second. Otherwise:

```json
{"primary": {"rgb": [225, 1, 27], "hex": "#e1011b"},
 "secondary": {"rgb": [16, 64, 192], "hex": "#1040c0"},
 "brightness": 225, "saturated": true}
```

| Field | Meaning |
|---|---|
| `primary` | the most common colour on the cover that a light can show: not near black, near white or grey |
| `secondary` | the next such colour that a light would show differently, or `null` |
| `brightness` | 0 to 255: how light the primary colour is on the cover |
| `saturated` | `false` for a cover with no such colour, such as a black and white photo. `primary` is then a warm white, and `brightness` follows how light the cover is |

ffmpeg shrinks the cover to 24×24 pixels, which are grouped into up to eight
colours. A colour counts when it covers at least 4 % of the cover, its HSV
value is at least 0.22 and its saturation at least 0.25. The same cover always
gives the same colours. A cover ffmpeg cannot read gives `null`, and never
holds up the match.
