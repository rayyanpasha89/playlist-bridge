# Listening and recording identity

Checked 18 December 2026 on the prepared Mac. The local application has no provider login, licensed commercial catalogue or right to redistribute recordings. The 85,051 records are recommendation metadata. No dataset track, title, album, identifier, search string or artist is sent for matching. The illustrated sleeves are original graphics. Provider art appears inside the official player.

## What works

- **Listen** opens the four-song queue. A missing file pauses the queue. Choose an audio file and confirm both permission and the exact edition. The browser uses a temporary object URL. The file stays in the tab. Previous, next, seek, volume and play/pause operate on local files. The queue survives a mode change. **Queue → Clear local audio** releases object URLs. A reload also clears file access. A generated tone tested the controls, including recovery after invalid bytes.
- **Apple Music sampler** offers two independently identified public album editions. The local preset has different album metadata. Matching only the title and artist would silently attach a different edition. Automatic association requires exact title, artist, album and year against this two-entry list. The sampler labels the distinction. Apple controls artwork, preview availability, duration, sign-in and region. A provider frame loads only after an explicit selection, with no referrer. Network contact reveals ordinary connection information to Apple.
- In an isolated Chrome session both official frames loaded in the application. After a user-initiated Play action the media clock advanced to 4.337 of 90.004 seconds for [The Scientist, Coldplay, A Rush of Blood to the Head, 2002](https://music.apple.com/in/album/a-rush-of-blood-to-the-head/1122775993?i=1122776155) and 4.638 of 90 seconds for [Fake Plastic Trees, Radiohead, The Bends, 1995](https://music.apple.com/in/album/the-bends/1097862703?i=1097862845). No media error was reported. These observations verify playback initiation only. They do not establish full-song playback, sound through classroom speakers or future provider availability.
- If a frame fails, use its official page link, or close the dialog. For an unverified edition, **Copy title & artist** is optional. Spotify, Apple Music and YouTube Music launch without a query. Searching or pasting into a provider is a separate user decision. No automatic requests, scraping, offline copying of previews or cross-origin audio control.

## Provider decision record

|Option|Current boundary|Decision|
|---|---|---|
|[Apple Music embed](https://embed.music.apple.com/in/album/the-bends/1097862703?i=1097862845)|Official controls and region-dependent playback. Two public IDs checked against album pages.|Opt-in sampler. The rest of the application operates offline.|
|[MusicKit](https://developer.apple.com/musickit/)|Developer setup and tokens, user authorization and an eligible subscription for full catalogue playback.|Defer until account access, rights and consent are available.|
|[Spotify Web Playback SDK](https://developer.spotify.com/documentation/web-playback-sdk)|OAuth, eligible Premium account, supported browser and Spotify developer terms. Mobile-only plans are excluded.|No shared token or unauthenticated imitation.|
|[Spotify embeds](https://developer.spotify.com/documentation/embeds)|An official resource identifier and provider-controlled access are needed. A title alone is ambiguous.|External search only.|
|[iTunes Search API](https://developer.apple.com/library/archive/documentation/AudioVideo/Conceptual/iTuneSearchAPI/)|Preview and artwork use is promotional and subject to attribution, links and usage conditions. A returned URL does not license a streaming service.|Do not cache, proxy or build a general player from preview URLs.|
|[YouTube IFrame API](https://developers.google.com/youtube/iframe_api_reference)|Embeddable public video, permitted origin and verified identity required. Rights holders can block videos.|No guessed uploads or background playback.|
|Local audio|The user identifies a lawfully playable recording. No project-owned music samples were available.|Tab-only playback. Do not provide tracks or research media with the submission.|

Provider documentation and storefront behavior can change. Recheck permissions before a pilot. A local confirmation is no proof of commercial rights.
