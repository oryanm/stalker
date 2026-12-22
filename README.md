# stalker

A personal, self-hosted RSS feed tracker in the spirit of [Fraidycat](https://fraidyc.at). Follow blogs, YouTube channels,
subreddits and anything else with an RSS, Atom or JSON feed. Follows are grouped by tag and by how closely you watch them, so a quiet friend's blog is not buried under a busy news site.

https://github.com/user-attachments/assets/6d94efb1-ae82-470a-ab4f-e5d35cc09037

To install, host or configure stalker, see [DEPLOYMENT.md](DEPLOYMENT.md).

## Adding follows

Paste any page URL on the Add page: stalker discovers the feed for you, and lets you choose when it finds several. It knows
YouTube channels, handles and playlists, subreddits and Reddit users, GitHub users and repositories, Bluesky profiles, Medium
and Substack. On other sites it looks for the feeds the page links to, then tries common feed paths.

To bring follows from Fraidycat or another feed reader, import an OPML file from the Settings page. Folders become tags, and
feeds you already follow are skipped. Every imported follow is due at once, so rows fill in as feeds arrive. Settings also has
the export, which downloads your follows as an OPML file.

## Themes

Settings has a theme picker. **Receiver** (the default) looks like a dark 1980s cassette radio.
The top keys select tags, and the dial places each follow at the age of its latest post.
**Classic** is the original Fraidycat-style list and follows your system's light or dark setting.

## Finding follows

Press `/` or click the magnifying glass to filter the current tag and tier by follow name or site URL as you type.
Press Enter to jump to the first match. Escape in the field or **Done** clears the filter. Changing views also resets it.

Receiver shows five tag keys at a time, including Home. With more than five tags, swipe the keys or use the arrow buttons
beside them. An arrow lights up when the selected tag is out of view on that side.
Each tag opens at its highest populated tier. Click a tier beside the knob, click the knob to advance one tier,
or drag it up or down. Point at the age scale to preview the nearest follow and click to jump to it.
When lines overlap, choose a follow from the list under the scale.
Press Escape to dismiss the list. With the scale focused, the arrow keys step through follows by date and Enter jumps to the selected row.
On small screens, Receiver keeps the dial visible and puts the sort options in a menu.

## Keyboard shortcuts

Press `?` for the list, or use the button in Settings. The cursor is ordinary keyboard focus, so `Cmd+Enter` or `Ctrl+Enter` opens a link in the background.

| Key                   | Does                                                         |
|-----------------------|--------------------------------------------------------------|
| `j` `k`               | Next or previous follow, or post when its posts are showing |
| `J` `K`               | Next or previous follow                                      |
| `Enter`               | Open the site or post under the cursor                       |
| `l` `h`               | Show a follow's posts and step into them, or back out        |
| `o`                   | Open the follow's newest post                                |
| `e`                   | Edit the follow                                              |
| `r`                   | Fetch it now                                                 |
| `Esc`                 | Close its posts or edit form                                 |
| `,` `.`               | Previous or next tag                                         |
| `1` to `9`            | The first to ninth tag                                       |
| `[` `]`               | More or less important tier                                  |

The arrow keys work like `j` `k` `l` `h`, so they only scroll pages without follows. Shortcuts are ignored
while typing in a form field, apart from `Esc` in a follow's edit form.

## Importance tiers

A follow's tier sets how often it is checked.

| Tier       |    | Checked every |
|------------|----|---------------|
| Realtime   | 🚄 | 10 to 15 min  |
| Frequent   | 🌄 | 1 to 1.5 h    |
| Occasional | 🐇 | 4 to 6 h      |
| Sometime   | 🍊 | 12 to 18 h    |
| Rarely     | ☂  | 24 to 36 h    |

- **Update limit** (Settings): a minimum interval such as `3h`, `90m` or `2d`. Tiers checked more often than that slow down
  to it (with a 3h limit, Realtime and Frequent are checked every 3 hours) and slower tiers are unaffected. Changing it
  reschedules follows right away. The refresh button and newly added follows ignore it.
- A follow's row only shows a warning once it has been failing for 24 hours (straight away if it has never had a post),
  so a feed that is down for a few hours stays quiet. YouTube's feeds sometimes return false 404s for hours at a time.
  Settings lists every failing follow, including the ones not flagged yet.
- The refresh button on a row fetches it immediately, whatever its schedule.
- Each follow keeps its newest 50 posts plus anything from the last 180 days, up to 500 posts, and whatever its feed still
  lists. Posts the feed drops although they are newer than its oldest entry (deleted or re-uploaded videos) are removed, as
  Fraidycat does.
- YouTube Shorts are skipped, so a channel's row shows only its videos and livestreams.
