# Comics scout – daily procedure

Instructions for the scheduled Claude task. Everything runs in the cloud; never use a browser or the user's computer.

## Goal
Find every current listing for (6 categories):
1. **Mighty Boys** – only **Přístav Země / Zatmění** (one book by Zack Kaplan) and **Trojka**, both normal and collector's (sběratelská) edition
2. **Tales from the Crypt** comics (any edition)
3. **Kolosální Conan** (Comics Centrum) – **vol. 1 only**. **Excluded:** every other volume – vol. 2 z Cimerie, vol. 3 Král aquilonský, vol. 4 Kapitán pirátů, vol. 5 Mstitel and any higher number. `report.py` drops these automatically; mixed bundle ads are kept.
4. **Banda** – Czech edition of *The Boys* by Garth Ennis (publisher Crew), every volume (Karty jsou rozdaný, Nakládačka, …). English *The Boys* editions are out of scope.
5. **Criminal** – comic by Ed Brubaker & Sean Phillips, **Czech edition only** (Criminal deluxe edice 1–2, Každý je zločinec, Noční rozhodnutí, Poslední z nevinných, …). English editions are out of scope. "Criminal" is a common word: on bazaar sites a listing counts only if it also mentions Brubaker, Phillips or komiks/comics; on book catalogues (Trh knih, Knihobot, Antikavion, …) a title starting with "Criminal" is enough. `report.py` applies this.
6. **Punisher** – only **Czech books written by Garth Ennis**: The Punisher 1–4 (BB/art, 2004–2008), Punisher MAX 1–10 (Na začátku, Irská kuchyně, Matička Rus, Dole je nahoře, černá je bílá, Otrokáři, Barracuda, Muž z kamene, Vdovy, Dlouhá chladná tma, Valley Forge, Valley Forge), Od kolébky do hrobu, Svět sovětů, Četa, and Vítej zpátky, Franku 1–2. `punisher.py` decides this and gives every find its **full name** (e.g. `Punisher MAX 4: Dole je nahoře, černá je bílá`); always show that name, never shorten it. Dropped: every ad that names **Steve Dillon** or **Jason Aaron**, other writers (Jason Aaron: Kingpin, Bullseye, Frank, Bez domova; Vánoce na odstřel; War Zone, which is by Chuck Dixon although shops often credit Ennis; Nejmocnější hrdinové 20; 1995 single issues), English editions, non-comic items, and **unclear ads** that do not say which book it is (e.g. just "Punisher").

**Agent strachu (Mighty Boys) is out of scope** – any listing whose **title** mentions "Agent strachu" is dropped, even if it also names Přístav Země (`report.py`, `chart.py` and the page do this). Only the title counts: a Přístav Země ad whose web address happens to contain "agent-strachu" (e.g. the 12 222 Kč collector's edition on Bazoš, Praha 4) stays as long as it is available.

**Omnibus and OHC editions are out of scope** (any title containing "omnibus" or "OHC"; `report.py` drops them).

**Sold-out items are out of scope:** anything marked "Vyprodáno", "Momentálně nedostupné", "Není skladem", "sold out" or "out of stock" is dropped everywhere (`report.py` does this).

Write ALL findings to a fresh dated file. Do **not** compare with earlier days.

## Steps

1. **Get the repo.** Call the add_repo tool (`mcp__claude-code-remote__add_repo`) with owner `lsalat`, repo `claudeai`, access `push`. If that tool is not in your tool list, first load it with ToolSearch, query `select:mcp__claude-code-remote__add_repo`. Clone exactly as add_repo instructs and work in `comics-scout/` on branch `main`.
   Do not use a personal GitHub token or `GH_TOKEN`: Claude's cloud only lets you reach repos attached through add_repo. If add_repo refuses (for example "link your GitHub account"), do not retry; report that GitHub must be reconnected in claude.ai Settings → Connectors.

2. **Search all sites** (takes about 6–8 minutes – give the command a 15-minute timeout):
   `python3 scout.py --terms search-terms.txt > /tmp/results.json`
   - Sites: Bazoš, Sbazar, KomiksBazar (collector ads + antiquarian offers, which also include many **Aukro** listings), Trh knih, Knihobot, Reknihy, Restorio, Antikavion, Antikvariaty.cz, Arkham, **UlovKnihu** (one search across 160+ Czech/Slovak antikvariáty; parser added 2026-11-28 without a live test – if its status says "parser found no results…", report it so the parser `ulovknihu()` in `scout.py` can be fixed).
   - **Facebook comic groups** (through Apify, actor `apify/facebook-groups-scraper`, key stored as a network secret for `api.apify.com` on the cloud environment and added to the request outside the script; an `APIFY_TOKEN` environment variable still works as a fallback): Comics Burza SK & CZ, Ultimátní komiksový komplet / NHM / DC, Komiksový bazar – nákup, prodej a výměna, Komiksový bazar (group URLs in `FB_GROUPS` in `scout.py`). One Apify call per group per run, newest **8 posts per group** (hard cap `FB_POSTS_PER_GROUP`, plus a spending cap per call) – about 960 posts ≈ $4.80 a month, inside Apify's free ~$5 credit. Facebook has no keyword search there: the scout keeps only post lines that match a search term (one listing per matching line; the link is the post). Posts starting with "Hledám / Sháním / Koupím" are wanted ads; sold or reserved posts are dropped (Czech/Slovak/English: prodáno, prodaný, prodal, predané, vyprodáno, sold, není skladem, už není, rezervováno, rezervace, zamluveno): a line that is only "PRODÁNO" (or a sold note on the first line, or any mention in a short post) drops the whole post; otherwise only the item lines marked sold are skipped. report.py applies the same sold words to every site. The `facebook` section of the JSON has a `groups` field with posts read and newest/oldest post time per group. If the key is missing or rejected, api.apify.com is blocked, the free credit is used up or a group returns nothing (private), Facebook is reported as stopped / partial and the other sites carry on. Facebook Marketplace is NOT searched.
   - Each site pauses 2–6 s between requests and stops at its first error/block. Exit code 2 means at least one site stopped – check the `status` field per site and report it. Never retry a blocked site.

3. **Publisher shops** – none. mightyboys.cz and comicscentrum.cz are **not** checked (removed from the scout on 2026-11-19).

4. **Build the daily file:**
   `python3 report.py /tmp/results.json history/listings-YYYY-MM-DD.txt` (today's date, Prague time).
   Then open the file and review it:
   - remove anything that is clearly not one of the wanted comics (the script removes known noise, but new noise can appear),
   - remove any excluded Conan volume the script missed (z Cimerie, Král aquilonský, Kapitán pirátů, Mstitel, any volume other than 1) and any Punisher that is not a Czech book by Garth Ennis,
   - mark suspiciously cheap listings with `CHECK:`.
   If a file for today already exists, overwrite it.

5. **Commit and push** straight to `main`:
   `git add comics-scout && git commit -m "Comics scout: listings YYYY-MM-DD" && git push origin main` (fetch/rebase first if the push is rejected).

6. **Update the Claude page** "Comics scout – latest findings"
   (slug `4debf014-8821-4d59-9a58-2fbf034acd4e`, https://claude.ai/artifact/Ad5jGHU2bTPriSMAjBxNow). Never create a new artifact.
   - Read it with `read_artifact` (gives the HTML and the live version).
   - Replace ONLY the JSON inside `<script id="scout-data" type="application/json"> ... </script>`; keep everything else unchanged.
   - JSON shape: `{"date": "YYYY-MM-DD", "timestamp": "YYYY-MM-DD HH:MM" (Prague time, `TZ=Europe/Prague date '+%Y-%m-%d %H:%M'`), "note": "", "sites_checked": [...], "sites_failed": [...], "items": [{"cat": "Mighty Boys" | "Tales from the Crypt" | "Kolosální Conan" | "Banda" | "Criminal" | "Punisher", "title": "short title incl. edition; for Punisher the full book name exactly as in the listings file", "price": number in Kč or null, "price_text": "price as shown", "site": "site name", "place": "location or short note", "url": "listing URL"}]}`
   - Include every listing from today's file. Leave `note` empty unless something important needs saying (e.g. a site could not be checked).
   - Publish the full updated HTML with `publish_version` (slug + `base_version` from `read_artifact`; omit title and icon). On a version conflict, read again and retry once.
   - If the scout itself failed, still update the page: keep the old items, set `date` and `timestamp` to now and `note` to a one-line explanation of what failed.
   - **History database:** after publishing, save the run with one `db_write` call (slug `4debf014-8821-4d59-9a58-2fbf034acd4e`): `{"op":"set","path":"runs/YYYY-MM-DD_HH-MM","data":<the same JSON as the scout-data block>}`. Never change or delete older `runs/` documents. Skip it if the scout failed.

7. **Report – in Conan comic style.** Send the report twice: with SendUserMessage (Markdown) and with PushNotification (this one becomes the phone push banner and the Gmail body, so it must be sent every run, inside `<routine_summary>` tags). Same facts in both.
   - **Style:** a short sword-and-sorcery comic issue. Cover headline in capitals with ⚔️ (e.g. `⚔️ COMICS SCOUT – THE HUNT OF 19 NOVEMBER ⚔️`), narrator caption boxes in an old-chronicle voice (in Markdown use `>` blockquotes; in the e-mail use lines framed like `【 … 】`), one "panel" per category with a bold/CAPS heading and a 💰 loot list, sound effects for highlights (`KRAKK!` for a bargain, `TICK-TOCK…` for an auction ending soon, `SKREEE!` for a blocked site), and a closing `NEXT ISSUE: …` line. Write the narration yourself – never quote Robert E. Howard or any comic.
   - **The facts stay exact and complete:** number of listings per category and per site; the most interesting finds – cheapest offer per title, anything clearly below normal price (e.g. Kolosální Conan vol. 1 under ~30 000 Kč, Přístav Země / Zatmění or Trojka near their original price (1 969 Kč / 528 Kč), Banda, Criminal or Punisher volumes under their shop price), auctions ending soon – with price and site, the item's name linked to its listing; any site that stopped or could not be checked; links to the new file on GitHub and to the Claude page.
   - **Links in rich text:** never write a URL out as visible text (no Link column, no bare `https://…`). Make the item's name itself the hyperlink: `[Book name](URL)` in Markdown, `<a href="URL">Book name</a>` in HTML (HTML report and the Gmail e-mail, which is sent as `htmlBody`). Link the Claude page on the words "All offers". The phone push is plain text, so it leaves URLs out. The listings .txt file and the page's JSON keep raw URLs (data).
   - The first sentence of the PushNotification is a plain, informative banner (e.g. `⚔️ 18 finds today – Kolosální Conan vol. 1 from 37 000 Kč on Bazoš!`). Keep the e-mail under ~450 words, rich text (HTML, no tables), with item names as links.

## History database
The page's code (Latest run + History tabs) is kept in `page/index.html` in this folder.
Every run is stored as one document `runs/YYYY-MM-DD_HH-MM` in the Claude page's own database (one snapshot of all findings + which sites were checked/failed). The page's **History** tab builds one row per listing from these snapshots: first seen, last seen, price changes, and status – *active*, *gone* (missing although its site was checked successfully; likely sold) or *not checked* (its site failed since). Nothing is ever deleted. The History tab has a **Download CSV** button for backup/Excel. Capacity: ~7 KB per run, 25 000 documents / 100 MB per database – decades of daily runs; the page loads the newest 1 000 runs.

## Price-dot chart
After the history save the run downloads the page's `runs` collection (read-only) to a folder and draws a PNG chart:
`python3 chart.py "$PWD/comics-scout-chart-YYYY-MM-DD.png" --run /tmp/scout-run.json --history <folder>` (keep the PNG in the working folder, not /tmp – Gmail cannot attach files from /tmp) (needs matplotlib; install once with `pip install --break-system-packages matplotlib` if missing).
- One row per book (grouped by category), price on a log axis, **one dot per listing**.
- **Red dot = active offer** (in today's run), **grey dot = past offer** (seen in an earlier run but gone today, or an older price of an ad that is still active), **blue dashed tick = alert limit** (the `ALERT_LIMITS` list at the top of `chart.py`).
- Each row ends with a count, e.g. `2 active · 3 past`. Listings without a price are left out.
- Without `--history` it draws today's run only (red dots only).
- No external database is used; the page's own database is the only history.

## Daily e-mail
One e-mail per run – **Gmail with the chart**, sent with the Gmail connector's `send_message` only (never read, search or change mail) from ladislav.salat@gmail.com to **ladislav.salat@seznam.cz**, subject `⚔️ Comics scout – YYYY-MM-DD – N finds`, plain-text body = the same text as the PushNotification, chart PNG attached as `comics-scout-chart-YYYY-MM-DD.png` (attached by file reference `sha256:<hash>:<path>`, not base64). Sent once, never retried; a failure is reported as "Chart e-mail not sent – …".
Claude's own summary e-mail is switched off (task settings → notifications → Email: off); the PushNotification is only the phone push banner.
Details: `claude_scheduler.txt`, steps 4–6.

## Not covered
- **Aukro directly** – Cloudflare blocks cloud requests (partly covered through KomiksBazar).
- **ComicsDB Bazar** – blocks automated access ("Access Forbidden").
- **Facebook Marketplace** – excluded by the user (only the 4 Facebook comic groups are read).

## Rules
- Read only: never contact sellers, log in or buy anything.
- Never retry a blocked site.
- Keep this file in sync with the scheduled task's instructions (see `claude_scheduler.txt`).
