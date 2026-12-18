# Ten minutes with Playlist Bridge

Start a fresh clock after the 15-minute presentation. Use [Discover and Lab](http://127.0.0.1:8508/) for the entire demonstration. Allow about 9 minutes 20 seconds, leaving 40 seconds to finish or recover. These timings are practice targets.

## The apps in everyday language

### Discover and Lab share one result
[Tab 1 / The main app](http://127.0.0.1:8508/) runs on the prepared Mac. Discover is for someone making a playlist. Lab explains the original recommendation. Switching modes keeps the same result. A new build or a change of model creates a different request. A manual edit belongs to you. The app keeps the original model explanation separate.

### The other tabs are backups
[Tab 2 / Compare and remix](http://127.0.0.1:8507/) compares the answers from different models. [Tab 3 / Studio](http://127.0.0.1:8506/) is the older, stable song editor. It also helps someone who has no song in mind. These are separate sessions. Use them only if needed.

### What the audience can open
The [QR editor](https://rayyanpasha89.github.io/playlist-bridge/) uses 72 example songs and simple style and energy rules in the browser. A phone cannot use the Mac’s local address. [GitHub](https://github.com/rayyanpasha89/playlist-bridge) holds the reviewed source and reports. The 85,051-song research catalogue and trained models stay on the Mac.

### What to prepare
Keep the short slide PDF ready on pages 2, 4 and 10. Before projecting, open the three tabs in order in a fresh private window. Use the numeric addresses above. Keep the terminal windows open but out of sight. Hide notifications. Share the app window only. Keep the guide on paper or on a second screen.

### Your first line
“You saw the idea on the slides. Now I’ll use it as a listener, then follow one recommendation through the model. Watch what happens to the same pair when I change views.”

## Start as a listener

### 0:00-0:45 / Enter Discover
**Click** In tab 1, choose Discover. Point to Fake Plastic Trees by Radiohead and The Scientist by Coldplay. Keep Journey on Balanced.

**Say** I can choose where the playlist starts and where I want it to end. The two question marks are the songs I need help with. Each suggestion gives me a complete four-song sequence.

**Look for** Two fixed covers and two empty spaces. The sleeves are illustrations.

### 0:45-1:30 / Find a song
**Click** Select the opening cover. Type radiohaed in search. Pause on Similar spellings. Click Try this pair below the search field to restore the demonstration.

**Say** I’ve misspelled Radiohead on purpose. Search still gives me possible matches. I choose a specific recording because two versions of a song can have the same title.

**Look for** The Radiohead and Coldplay pair with Balanced selected. Use Try this pair again if the endpoints differ.

### 1:30-2:20 / Make the bridge
**Click** Press Make a bridge once. Point to the middle songs, then scroll down to Five ways across. Keep row 01. Scroll back to the top.

**Say** Here are five different pairs. The ends stay fixed. For this row we have examples of the first pick following my opener and the second leading into my destination. That is the reason the app gives me.

**Look for** Five rows. Repeated songs are possible. Each ordered pair differs.

### 2:20-3:10 / Switch to Lab
**Click** Press Lab at the top. Point to Request and the six Journey steps. Keep Bridge 1 and Gap 1. Open Inputs, then Retrieval.

**Say** This is the same recommendation. The training happened earlier. The model already knows how songs relate. Lab checks the result and lets us inspect it. The animation shows the completed calculation.

**Look for** 85,049 eligible songs after removing the two endpoints from 85,051. The request code stays the same while you explore.

### 3:10-4:05 / Compare the two lists
**Click** Under Retrieval, open Compare channel lists. Point to the two lists. Then close that section. Stay on Gap 1.

**Say** One list finds songs with similar learned patterns. The other uses songs that actually followed the opening track. Together they give me 1,234 entries. Sixty-seven appear in both lists, leaving 1,167 different songs. I can keep only a hundred.

**Look for** 1,000 neural entries and 234 graph entries. These counts describe this one request.

## Follow the recommendation

### 4:05-5:15 / Trace a winner and a rejection
**Click** Press Ranking. Under Song trace, point to Fusion and Ranked. Choose Gap 2. Press Rejected song below the contribution bars, then Selected song.

**Say** The first winner moved from third to first. The second moved from tenth to first. Now look at this other song. It finished 101st when the lists merged. The cutoff was 100, so the next model never scored it. The blank here has a reason.

**Look for** The two winning scores are 0.75039 and 0.66339. Read ranks aloud. The scores compare candidates. They cannot tell us whether a listener will approve.

### 5:15-6:10 / Form pairs and give people variety
**Click** Select Pairs. Point to 9,953. Select Diversity, scroll to Pick 5 and press it. Find Winner and raw #9.

**Say** A hundred songs on each side make ten thousand possible combinations. I removed 47 that would repeat the same song. When two pairs share artists, I give the later one a small penalty. That moved the ninth pair up to fifth.

**Look for** MMR picks five from the best 100 pairs. It can keep a repeated song when its rank is strong enough.

### 6:10-6:50 / Explain an honest limitation
**Click** Scroll up to Output. Keep the first row selected. Point to Training transitions below the five pairs.

**Say** I saw these three links four times, zero times and twice. The middle link is an inference. The system can suggest this pair even though the training playlists never put these two tracks directly together in this direction.

**Look for** The counts 4, 0 and 2. They measure adjacent occurrences. They cannot prove what the transition sounds like.

### 6:50-8:10 / Explain the research and AWS
**Click** Return to the top. Open Evaluation, then V2 training. Point to 443 and 461. Open Architecture, then Serve and Neptune. Return to Journey.

**Say** These are saved experiments across many playlists. Adding sequence and music features found 18 more individual answers, but the model lost all five exact pairs. I kept it experimental. Serve shows what runs on this Mac. Neptune shows evidence from the earlier AWS checks.

**Look for** The labels Local now, AWS archive and Proposed. The same request code remains at the top. If behind, skip this step.

### 8:10-9:20 / Edit, save and finish
**Click** Press Discover, then Edit. Lock the first middle song. Press Replace beside the second, then Done and Save. Open Library. Point to Export and Recent bridges.

**Say** I like the first suggestion, so I keep it. I’m changing only the second. I can save my version here or export the track list. The original explanation stays with the recommendation. That gives the listener the last word. I’m happy to take questions.

**Look for** Saved to your library. Export produces a local JSON track list without audio. Keep the file on this Mac. Stop here.

## If anything goes wrong

### At 9:20, stop clicking
Use the last 40 seconds to close the demo. If interrupted earlier, jump from Ranking straight to Discover, Edit and Save. Say “The point of the two views is that I can explain a choice and still let the listener change it.”

### If the main tab is unavailable
Before the talk, double-click [Start-Bridge.command](../scripts/Start-Bridge.command) to recover the local app. For the backups use [Start-Workshop.command](../scripts/Start-Workshop.command) and [Start-Studio.command](../scripts/Start-Studio.command). An occupied port belongs to its existing process. Leave it alone.

### If recommendations stall
A popular fallback has no ranked trace. Wait briefly, then press Build again once. If it persists, use tab 2. The preset builds automatically. Choose Why these songs? and Compare & remix. Or use tab 3, select Why these songs? and then Edit mix. If all tabs fail, show the short PDF on slides 2, 4 and 10. State that these are saved screens.

### If they ask about playback
At the bottom of Discover, choose Apple Music sampler, then The Scientist. Press the provider’s Play button only if sound is appropriate. The two samples are separately verified public editions. The local preset’s album metadata differs. Listen supports a file you have permission to play. If playback fails, close the dialog and continue. Never sign in on the projector.

### If they ask for a second example
After the main demo, use Swap ends and build once. Expect five alternatives with different evidence. For the original result, choose Library, then its entry under Recent bridges. For a new listener, use Studio in tab 3, then Create, Moods & genres and Build my bridges.

### If they ask for cloud proof
Use Lab, Architecture, then OpenSearch or Neptune. The saved local review also has [search](http://127.0.0.1:8502/?section=OpenSearch) and [graph](http://127.0.0.1:8502/?section=Neptune) pages. Say “These are earlier checks. Today’s recommendation used local files.” Keep the AWS console and private settings off screen.
