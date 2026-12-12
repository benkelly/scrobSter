# Rooms and cameras

Rooms have their own tab. An administrator adds rooms there. Each room has a
name, which the history shows, and one input:

- **A microphone on this server.** Pick a device, or leave the default, which
  is `AUDIO_DEVICE`.
- **A camera or stream.** Give its URL: `rtsp://`, `rtsps://`, `http://` or
  `https://`. ffmpeg asks an RTSP camera for its audio only, over TCP, so the
  video is never sent.
- **A browser in the room.** A tablet by the hi-fi records the clips and sends
  them. It shows what plays, too. See
  [A tablet as the room's microphone](#a-tablet-as-the-rooms-microphone).

**Test level** records three seconds and reports the peak and the floor, before you save. A
camera with its audio turned off says so.

![The room form editing the living room turntable: the device list shows the USB Audio CODEC picked by its card name, Listen every is empty to follow the 15 seconds under Recognition, and Test level reports a peak of -14.2 dBFS](images/rooms-edit.png)

Each room runs its own capture loop, and the Rooms tab shows each room's level
and what it hears, live. Every user turns on **scrobble for me** for the rooms
they want. A room scrobbles for nobody until then, except for the
administrator who added it. A song that two rooms hear at once is still one play for
someone who receives both.

![The Rooms tab: a turntable playing Dreams by Fleetwood Mac, known, asking again in 2:33, and a kitchen camera that listens every 30 seconds, each with a live level meter and a scrobble for me switch, and an office microphone that is turned off](images/rooms.png)

An administrator also sees how often Shazam is asked, below the rooms:

![The Recognition card: 4 seconds between Shazam requests, 15 seconds between listens in each room, enough for two rooms with one at its own interval, the request count of the last ten minutes, and who asked: the kitchen camera 17 times, the turntable 9 and alex's microphone 6](images/rooms-recognition.png)

A camera reaches its room directly, or through a restream:

```mermaid
flowchart LR
  accTitle: Camera audio reaching a stream room
  accDescr: On your network, an IP camera with audio on, in AAC at 16 kHz or more, feeds a scrobSter stream room directly, or optionally through a go2rtc or Frigate restream. UniFi Protect feeds the room over RTSPS. The room reads RTSP over TCP and takes the audio only.
  subgraph net["Your network"]
    cam(["IP camera<br/>audio on<br/>AAC, 16 kHz or more"])
    rs["go2rtc or Frigate restream<br/>rtsp://host:8554/camera"]
    unifi["UniFi Protect<br/>rtsps://host:7441/..."]
  end
  subgraph server["Server"]
    room["scrobSter stream room<br/>RTSP over TCP, audio only"]
  end
  cam -->|"optional"| rs
  rs --> room
  cam -->|"direct"| room
  unifi --> room
```

Tips for cameras:

- **Turn the audio on**, in the camera and in the stream you use. A camera's
  low-resolution substream is fine if it carries audio.
- **Choose AAC at 16 kHz or more** where the camera offers it. G.711 at 8 kHz
  loses everything above 4 kHz, and Shazam's fingerprint uses up to about
  5.5 kHz, so it matches less often.
- **Use a restream** if you have one, for example go2rtc or Frigate at
  `rtsp://host:8554/<camera>`. Many cameras accept only a few connections.
- **UniFi Protect** shares an RTSPS URL per camera, on port 7441. Its
  self-signed certificate is accepted.
- **The camera password stays on the server.** The page shows it as `***`,
  and leaving `***` in place keeps it when you edit the URL. Errors are
  cleaned of it before anyone sees them. The log and errors also hide the
  URL's path, because UniFi Protect's path is a token that opens the camera.
  A log is safe to paste into an issue.
- **Audio stays on your network.** Each clip lives in a temporary file. Only
  the fingerprint, computed locally, goes to Shazam.
- **Anything ffmpeg can read works**, not only cameras. A home-made device,
  for example a microcontroller that digitises a line-out, can serve its audio
  over HTTP or RTSP and be added as a stream. Send 16 kHz or more, for the
  reason above.

A home-made stream looks like this:

```mermaid
flowchart LR
  accTitle: A line out streamed by a microcontroller
  accDescr: A line out goes, as analogue sound, to an ADC. The digital signal goes to a microcontroller such as an ESP32, which streams it over HTTP or RTSP at 16 kHz or more to a scrobSter stream room.
  out(["Line out"]) -->|"analogue"| adc(["ADC"])
  adc -->|"digital"| mcu(["Microcontroller<br/>for example an ESP32"])
  mcu -->|"HTTP or RTSP<br/>16 kHz or more"| room["scrobSter stream room"]
```

**A turntable with a USB output** is the best input for vinyl. It sends the
record as digital audio, with no microphone or room noise in between. Plug it
into the server and it appears as a sound card:

```sh
arecord -l
# card 1: CODEC [USB Audio CODEC], device 0: USB Audio [USB Audio]
```

Add a microphone room with that device, here `hw:1,0`, or pick it from the
list in the form. Use **Test level** while a record plays. Turntables send a
fixed level, so near -20 dB is typical, and anything near -91 dB means the
wrong card, or the turntable is set to its Bluetooth output. Card numbers can
change between boots when more than one USB audio device is connected. To
pin it, use the card's name instead, for example `hw:CARD=CODEC,DEV=0`.

The turntable is a sound card on the server, so no other hardware sits in between:

```mermaid
flowchart LR
  accTitle: A USB turntable on the server
  accDescr: A USB turntable with a built-in preamp and USB codec connects by USB cable to the server, for example a Raspberry Pi. There it is the ALSA card hw:CARD=CODEC,DEV=0, which feeds a scrobSter microphone room.
  subgraph hifi["Hi-fi"]
    tt(["USB turntable<br/>built-in preamp<br/>and USB codec"])
  end
  subgraph server["Server, for example a Raspberry Pi"]
    alsa["ALSA card<br/>hw:CARD=CODEC,DEV=0"]
    room["scrobSter microphone room"]
  end
  tt -->|"USB cable"| alsa
  alsa --> room
```

A turntable or hi-fi without USB needs a USB audio interface, or a line input, at line level:

```mermaid
flowchart LR
  accTitle: A turntable or amplifier into a line input
  accDescr: A turntable with no built-in preamp sends phono level, with its ground wire, to a phono preamp, which sends line level over RCA to a USB audio interface or line in on the server. A turntable with a built-in preamp switched to LINE, or an amplifier's tape out or line out, connects to that input directly at line level. The input feeds a scrobSter microphone room.
  subgraph hifi["Hi-fi"]
    bare(["Turntable<br/>no built-in preamp"])
    pre(["Phono preamp, RIAA"])
    built(["Turntable with<br/>built-in preamp<br/>switch on LINE"])
    amp(["Amplifier<br/>tape out or line out"])
  end
  subgraph server["Server"]
    iface(["USB audio interface<br/>or line in"])
    room["scrobSter microphone room"]
  end
  bare -->|"phono level<br/>and ground wire"| pre
  pre -->|"line level, RCA"| iface
  built -->|"line level, RCA"| iface
  amp -->|"line level, RCA"| iface
  iface --> room
```

Never plug a turntable without a preamp straight into a line input: its signal is far too quiet, and its bass is not corrected.

**A camera that goes offline is logged once.** The first failure logs a
warning with the reason, then the room retries quietly, more gently each time
up to once a minute. The log gets a reminder every 15 minutes while it lasts,
a line for each new reason, and one line when the room works again. Over MQTT
the room's **Problem** sensor is on meanwhile, for an automation that tells you.

**Shazam's rate limit is shared.** Every room asks from the same address, so
requests take turns: at most one per `RECOGNITION_GAP_SECONDS`, whatever the
number of rooms. A silent room asks nothing. A 429 pauses every room, from one
minute up to ten. The pause keeps growing while the 429s keep coming, even if a
request gets through in between. It starts at a minute again only when a 429
comes more than ten minutes after the last pause ended.

**A known song is not asked about again.** Once a room matches the same song
twice in a row, it stops asking Shazam until that song should end, and for at
most `SKIP_KNOWN_SECONDS`, 60 by default. The length comes from MusicBrainz,
through the ISRC that Shazam returns, and the room asks again a few seconds
before the end, so the next song is caught as it starts. A song changed half-way
is noticed within `SKIP_KNOWN_SECONDS`. Silence makes the room forget the song
at once. While music plays this saves most requests, so more rooms fit within
the rate limit. Set `SKIP_KNOWN_SECONDS=0` to ask every cycle. The Rooms tab
shows it next to the song, *known, asks again in 2:33*, and hovering it says how
many requests the room has saved. The Listening tab's phone microphone skips a
known song the same way.

**A room can listen at its own pace.** Set **Listen every** in the room's form,
12 to 600 seconds, to make one room ask less often than the rest, such as a
camera in a bedroom that hears the same radio as the kitchen. Leave it empty to
follow **Seconds between listens in each room**. The room shows its own interval
as a tag, and a change applies at once.

**A room can have its own quiet level.** A camera's microphone never falls
silent: it sends its own hiss and the noise of the room, far above the -70 dBFS
that counts as silence. So a camera room asks Shazam about an empty room at
every listen, all day, which is the surest way to be rate-limited. Set **Quiet
below** in the room's form, -90 to -10 dBFS. A clip whose floor, its median
level, is below that asks nothing and forgets the song, like silence. To choose
the value, press **Test level** with nothing playing and note the floor, then
again while music plays. Pick a value between the two, closer to the empty
room. Leave it empty to follow `QUIET_DBFS`. The room shows its own level as a
tag, says *Quiet.* while it skips, and a change applies at once.

An administrator tunes both rates under **Recognition** on the Rooms tab, and a
change applies at once. The card counts the requests of the last ten minutes,
says when Shazam last limited them, and warns when the rooms that are on would
want requests faster than the limit allows. Under **Who asked** it lists each
room and each person's own phone or browser microphone with its requests and a
bar for its share, most first, so you can see which one to slow down. A rate chosen there outranks
`RECOGNITION_GAP_SECONDS` and `MATCH_INTERVAL`, until **Back to the configured
rates**.

An upgrade from 0.2 keeps working as before. The microphone becomes the first
room, named "Server mic", with the device chosen in Settings. Everyone who
received the microphone receives that room. Rename it after the room it is in
with **Edit** on the Rooms tab.

## A tablet as the room's microphone

A room does not need a microphone on the server. A tablet, an old phone, or
any browser by the hi-fi can be the room's screen and its microphone at once.

1. On the Rooms tab, add a room that listens through **A browser in the room**.
2. Press the room's **Display** button. Keep **Use this browser as the room's
   microphone** ticked, and make the link.
3. Open the link on the tablet, over HTTPS. Allow the microphone.

The link looks like `/display?room=3&listen=1&token=...`. The tablet shows the
cover of what plays, as any display does. A small line at the bottom left says
that it listens, with a level bar.

```mermaid
flowchart LR
  accTitle: A tablet that is a room's screen and its microphone
  accDescr: Speakers play into the room. A tablet's browser hears them and asks the server's listen route whether to record. It records a clip and posts it to the room's clip route over HTTPS. The server goes the same way as for a server room, asks Shazam through the shared queue, and scrobbles for the room's members. The tablet reads the room's now and cover routes to show what plays.
  spk(["Speakers"]) -.->|"sound in the room"| tab(["Tablet browser<br/>/display?listen=1"])
  subgraph server["Server"]
    listen["GET /api/rooms/{id}/listen"]
    clip["POST /api/rooms/{id}/clip"]
    room["scrobSter browser room<br/>silence, known song, Shazam queue"]
    now["GET /api/rooms/{id}/now and cover"]
  end
  tab -->|"record now?"| listen
  tab -->|"clips over HTTPS"| clip
  clip --> room
  room --> now
  now -->|"what plays"| tab
```

A browser room is a real room. People turn on **scrobble for me** for it, the
history says "via" its name, and it has its own Home Assistant device.

Each clip goes the same way as a server room's capture:

- A silent clip, or one below `QUIET_DBFS`, is not sent to Shazam. The song ends.
- A song the room knows is not sent again, see `SKIP_KNOWN_SECONDS`.
- Anything else waits its turn in the Shazam queue that every room shares.
- A match scrobbles once per play for each member.

Before each clip, the tablet asks the server whether it should record. The
server says to wait while the room is turned off, while Shazam limits requests,
or while the room hears a song it knows. So the tablet sends nothing it does
not need to. It records one clip of `CHUNK_SECONDS` per `MATCH_INTERVAL`, as a
server room does.

When no clip arrives for two cycles, and at least 60 seconds, the room fails
with "the browser stopped sending". The Rooms tab shows it, and so does the
room's Problem sensor in Home Assistant. A page that waits as the server told
it does not count as gone. The room works again with the next clip.

The link's token is a room token. It reads this room and nothing else, and it
sends audio to this room only. A plain display token cannot send audio.
Removing the room revokes its room tokens. See [Security](../SECURITY.md).

Tips:

- **Use HTTPS.** Browsers allow the microphone only in a secure context. The
  page says so when it is not. The [phone guide](guides/phone.md) shows ways
  to get HTTPS.
- **Keep the page open and in front.** It keeps the screen on where the
  browser allows it. Plug the tablet in.
- **Old tablets work.** Without MediaRecorder, as on iOS before 14.3 or an old
  Android WebView, the page records through WebAudio and sends 16 kHz WAV.
  Add `&wav=1` to try that path on a newer browser.
- **Tap the screen** if the microphone was blocked, once you have allowed it in
  the browser's settings. Safari may also need a tap before it records.

## Find your audio device

The easy way: sign in as an administrator, open Rooms, and edit a room, or
add one. The form lists the devices ffmpeg can see, and **Test level** records
three seconds from the one you pick and reports the peak, so a silent device is
caught before you choose it. A room's own device outranks `AUDIO_DEVICE`. The
steps below do the same by hand.

Step 1. List the devices.

macOS:

```sh
ffmpeg -f avfoundation -list_devices true -i ""
# use the audio index, for example AUDIO_DEVICE=":1"
```

Linux:

```sh
arecord -l
# "card 1: CODEC [USB Audio CODEC], device 0" is AUDIO_DEVICE="hw:CARD=CODEC,DEV=0".
# Prefer the name to hw:1,0: card numbers can change when USB devices appear
# in another order at boot. AUDIO_DEVICE="default" also works.
```

Step 2. Confirm that the device hears sound. Do not skip this step. A silent
device captures a file of the correct size, so size alone proves nothing.

```sh
ffmpeg -f avfoundation -i ":1" -t 5 -ac 1 -ar 44100 /tmp/t.wav -y
ffmpeg -i /tmp/t.wav -af volumedetect -f null - 2>&1 | grep mean_volume
```

Play music, then read the result. A value near -91 dB is digital silence, and
that device is the wrong one. A value near -20 dB is good.

The Rooms tab shows each room's level while it listens, updated a few times a
second while the room records, and warns you when a room is silent.

Index 0 is not always the microphone. On a Mac with virtual audio software, index
0 is often a loopback device that stays silent until you route audio through it.

## Two ways to listen

For a phone, see the [phone guide](guides/phone.md).

**Server microphone (default).** The Python process records the host audio
device with ffmpeg. It runs headless, needs no browser, and survives a closed
tab. Use this for an always-on machine.

The microphone hears the speakers, and ffmpeg records it on the server:

```mermaid
flowchart LR
  accTitle: A microphone hearing the speakers
  accDescr: Speakers play into the room, and a microphone or USB microphone picks up the sound. On the server, ffmpeg records it from AUDIO_DEVICE and passes it to a scrobSter microphone room.
  spk(["Speakers"]) -.->|"sound in the room"| mic(["Microphone<br/>or USB microphone"])
  subgraph server["Server"]
    ff["ffmpeg<br/>AUDIO_DEVICE"]
    room["scrobSter microphone room"]
  end
  mic --> ff
  ff --> room
```

**Browser microphone (optional).** Open the page and select *use this device's
mic*. Once the browser has permission, a menu next to the button lets you pick
which microphone, and the page remembers it. A live meter under the buttons
shows what that microphone hears, with a mark holding the loudest of the last
second, so you can aim a phone without waiting for a clip to be sent. The
browser records 12-second clips and posts them to `POST /api/match`.
The server identifies and scrobbles them through the same path, so both inputs
share one history and one duplicate filter. Use this for a phone or a laptop in
another room.

<img src="images/phone-mic.png" width="320" alt="A phone using its own microphone: the live meter under the buttons, a match for Here Comes the Sun by The Beatles, and the track shown as playing now via this device">

The browser asks for raw audio, because echo cancellation, noise suppression,
and automatic gain control remove the detail that Shazam needs.

The tab must stay open and in front. While the microphone is on, the page asks
the browser to keep the screen on, where the browser can. A phone stops
recording when the screen sleeps. When a call or another app takes the
microphone, the page opens it again once the page is back in front.

As a room does, the server skips a clip that is silent, or below `QUIET_DBFS`
when that is set, without asking Shazam.

Browsers permit microphone access only in a secure context. `http://localhost`
works. A plain `http://` address on your network does not. To use a phone, put
the app behind HTTPS, for example with a reverse proxy or Tailscale.

A phone reaches the server like this:

```mermaid
flowchart LR
  accTitle: A browser recording on a phone
  accDescr: A phone or laptop browser sends 12-second clips over HTTPS to a reverse proxy or Tailscale, which passes them to scrobSter as POST /api/match.
  phone(["Phone or laptop browser"]) -->|"12-second clips<br/>over HTTPS"| proxy["Reverse proxy or Tailscale"]
  proxy -->|"POST /api/match"| app["scrobSter"]
```
