# Distribution platforms, packaging and software/model licensing for an HTML/JS rhythm game with an ML audio pipeline (as of 13 Dec 2026)

Scope note: I checked license facts against the GitHub API, raw LICENSE/README files and Hugging Face API metadata on 2026-12-13. I also read the copies vendored in the project (`/Users/juanribeiro/Documents/CrazyLife/vendor/`). Steam and itch.io facts come from partner.steamgames.com, itch.io/docs and press coverage. Nothing here is legal advice. Where a license is ambiguous, I say so rather than resolving it.

## Steam: fees, revenue share, AI disclosure, Next Fest 2027, Coming Soon timing, wishlists, Remote Play Together, payouts from Brazil

### Takeaway
Steam Direct costs US$100 per app. The fee is recouped once the app reaches US$1,000 adjusted gross revenue. Valve takes 30% up to US$10M. Pre-made AI-assisted charts are "Pre-Generated" content and must be described in the content survey. Charts the shipped app generates from user files while running fit the "Live-Generated" definition, which also requires describing guardrails. Valve cancelled the Feb 2027 Next Fest, so the next one is June 14–21, 2027. Brazil has no US tax treaty, so expect 30% withholding on the US-source share of Steam revenue.

### Cited Findings
**Fees and revenue share**
- Steam Direct fee: "a $100 USD (or equivalent) fee for each new app"; "The Steam Direct Fee is not refundable"; it is "recoupable in the payment made after your product has at least $1,000.00 Adjusted Gross Revenue" — [Steamworks: Steam Direct Fee](https://partner.steamgames.com/doc/gettingstarted/appfee)
- Revenue share tiers (announced Nov/Dec 2018, effective for revenue from Oct 1, 2018): Valve takes 30% up to US$10M, 25% from US$10M to US$50M, and 20% above US$50M. Packages, DLC, in-game sales and Community Market game fees count toward the thresholds — [Fortune](https://fortune.com/2018/12/01/steam-valve-developer-revenue-agreement/); [PC Gamer](https://www.pcgamer.com/uk/valves-new-revenue-sharing-favours-big-budget-games-and-indie-devs-arent-happy). Press reports disagree on whether the lower rate applies only to revenue above each threshold (marginal) or to all further sales. I found no 2026 Valve page that restates the tiers, so the current Steam Distribution Agreement should be checked.

**AI-generated content disclosure (Content Survey)**
- The AI section "is concerned with the use of AI in creating content that ships with your game, and is consumed by players"; "Efficiency gains through the use of these tools is not the focus of this section." — [Steamworks: Content Survey](https://partner.steamgames.com/doc/gettingstarted/contentsurvey)
- **Pre-Generated** means content created with AI tools during development and shipped with the game. Valve reviews it like any other content and checks that the game is "consistent with your marketing materials." — [Steamworks: Content Survey](https://partner.steamgames.com/doc/gettingstarted/contentsurvey)
- **Live-Generated** means "Any kind of content created with the help of AI tools while the game is running." It carries the Pre-Generated rules plus one more requirement: "you'll need to tell us what kind of guardrails you're putting on your AI to ensure it's not generating illegal content." — [Steamworks: Content Survey](https://partner.steamgames.com/doc/gettingstarted/contentsurvey)
- The page names no exemption for code assistants and has no "last updated" date — [Steamworks: Content Survey](https://partner.steamgames.com/doc/gettingstarted/contentsurvey)
- Valve's position is that avoiding copyright infringement in AI assets is the developer's responsibility — [PC Gamer](https://www.pcgamer.com/valve-is-scrutinizing-games-with-ai-assets-on-steam-says-avoiding-copyright-violation-is-the-developers-responsibility); [The Register, Jan 2024](https://www.theregister.com/2024/01/10/developers_steam_ai/)

**Steam Next Fest and 2027 events**
- The Next Fest of Feb 22 – Mar 1, 2027 is listed as **Cancelled**. The next one is **June 14–21, 2027**. Eligibility: "Upcoming (unreleased) games with a playable demo are eligible to participate." — [Steamworks: Upcoming Events](https://partner.steamgames.com/doc/marketing/upcoming_events)
- Valve announced the cancellation in a Steamworks blog post on Nov 30, 2026. It cited a review backlog: more games, DLC and demos are arriving than review can handle on schedule. There is no replacement event, and Valve plans an update in early 2027. A game released before June 14, 2027 can no longer enter any Next Fest — [Shacknews](https://shacknews.com/article/151510/steam-next-fest-feb-2027-canceled); [GodisaGeek](https://godisageek.com/2026/12/steam-next-fest-cancelled-february-2027/); [Insider Gaming](https://insider-gaming.com/steam-cancels-next-fest-february-2027/)
- itch.io opened submissions on Dec 1, 2026 for its first "New games, demos and more festival", set for late February 2027. This comes from press coverage summarised in search results. I did not find the itch.io announcement itself — [GG Recon](https://www.ggrecon.com/articles/steam-next-fest-february-2027-cancelled/); [Inven Global](https://www.invenglobal.com/articles/29291/valve-cancels-february-2027-steam-next-fest)
- 2027 dates relevant to a rhythm game: **Rhythm Fest Mar 8–15, 2027**; Spring Sale Mar 18–25; Summer Sale Jun 24 – Jul 8; Winter Sale 2026 runs Dec 17, 2026 – Jan 4, 2027; Couch Co-Op Fest Feb 8–15. To join a sale with a discount, a game must have released at least 30 days before the event starts — [Steamworks: Upcoming Events](https://partner.steamgames.com/doc/marketing/upcoming_events)

**Coming Soon page and wishlists**
- "For new products, you must have a Coming Soon page up for at least two weeks before releasing." Submit the page for review "at least 7 business days before you want your page live." — [Steamworks: Coming Soon](https://partner.steamgames.com/doc/store/coming_soon)
- Valve says a long lead time is not a clear drawback. Players who wishlist years ahead buy at roughly the same rate as late wishlisters, unless the game changes a lot. Valve advises publishing once the art direction and core features are fairly settled — [Steamworks: Coming Soon](https://partner.steamgames.com/doc/store/coming_soon)
- Wishlist benchmark (Chris Zukowski, howtomarketagame.com): about 7,000 wishlists is "typically the number of wishlists you need to get into Popular Upcoming at launch." In his Next Fest benchmark, wishlists held before the festival correlated most strongly with wishlists gained during it. He recommends launching after the last Next Fest a game can enter — [How To Market A Game: Next Fest benchmarks](https://howtomarketagame.com/2025/03/26/benchmarks-how-many-wishlists-can-i-get-from-steam-next-fest/); [archive Jan 2026](https://howtomarketagame.com/2025/03/26/archive-january-2026-benchmarks-how-many-wishlists-can-i-get-from-steam-next-fest/). Secondary sites quote other tier numbers (5k/8k/50k/90k) that I could not trace to Zukowski, so treat those as unverified.

**Remote Play Together**
- Steam enables it automatically "for games that are listed with Local Multiplayer, Local Co-op, or Shared/Split Screen capability." The developer can switch it on or off. "Only the host needs to own and install the game." No SDK integration is required. `ISteamRemotePlay::BSendRemotePlayTogetherInvite` is optional, for in-game invite UI — [Steamworks: Remote Play](https://partner.steamgames.com/doc/features/remoteplay)

**Payouts and tax from Brazil**
- Non-US partners claiming treaty benefits fill in Form W-8BEN in the tax interview, which "requires either a foreign TIN or a US TIN." Without treaty benefits: "We will be required by the IRS to withhold 30% of your revenue share payment." Withholding applies only to US-source income, the "US Share" column on the monthly report. Non-US partners receive a Form 1042-S — [Steamworks: Tax FAQ](https://partner.steamgames.com/doc/finance/taxfaq)
- Brazil is **not** on the IRS list of US income-tax treaty countries. The "B" entries are Bangladesh, Barbados, Belarus, Belgium and Bulgaria — [IRS: Tax treaties A–Z](https://www.irs.gov/businesses/international-businesses/united-states-income-tax-treaties-a-to-z)

### Inferences
- **Charts the shipped app generates while running**: Valve defines Live-Generated as "any kind of content created with the help of AI tools while the game is running". By that wording, the desktop version that runs Demucs/Basic Pitch on a player's MP3 at runtime would most likely need a Live-Generated disclosure plus a description of guardrails. In practice the guardrails are easy to argue: the output is note timings, not text or images, and the input is the user's own file. Even so, the disclosure would likely appear on the store page. The pre-made-chart edition is Pre-Generated, but only if the charts were made with ML tools and shipped. Valve does not define "AI" precisely, and I found no ruling on classical MIR/transcription models. That is a gap.
- With the Feb 2027 Next Fest cancelled, June 14–21, 2027 is the next chance. A Coming Soon page and demo would need to be ready before then, and launch would come after June 21. Rhythm Fest (Mar 8–15, 2027) only helps a game that is already released or has a demo, depending on that fest's rules. I did not check its rules.
- Brazil has no treaty, so the developer should budget for 30% withholding on the US share of Steam revenue, not on all revenue.

### Gaps
- I found no official Valve page confirming the 2018 revenue tiers are unchanged in 2026, or whether they apply marginally.
- Payout mechanics from Valve (minimum payout, wire to a Brazilian bank, the 30-day waiting period after paying the fee) were not on the pages I read.
- I found no official Valve statement on whether classical ML transcription or source separation counts as "AI" for the survey.
- I did not read the Rhythm Fest participation rules.

## itch.io: revenue share, HTML5 hosting limits, paid browser games, demos, jams

### Takeaway
On itch.io the creator chooses the revenue share (default 10%, adjustable from 0 to 100%), plus about 2.9% + $0.30 in processor fees. HTML5 uploads are limited to 1,000 files, 500 MB extracted and 200 MB per file. itch.io has historically not supported selling a browser-playable build behind a paywall, so the paid product should be a download, with the HTML5 build as a free demo.

### Cited Findings
- Revenue share is "open revenue sharing": the creator picks what percentage goes to itch.io — [itch.io Creator FAQ](https://itch.io/docs/creators/faq). The default is 10%, adjustable from 0% to 100% in Seller Settings — [itch.io: Payments](https://itch.io/docs/creators/payments)
- PayPal and Stripe generally charge $0.30 + 2.9% per transaction. Under "Collected by itch.io, paid later" (Payouts), revenue becomes available 7 days after purchase (sometimes 30). Payout review takes at least 7 days, typically 10–14. The minimum payout is US$5.00, and at most 3 payouts can be in progress at once — [itch.io: Payments](https://itch.io/docs/creators/payments)
- A tax interview is required before payouts. "Without a Tax Identification Number, the default 30% withholding applies, even if a reduced treaty rate would otherwise apply." EU VAT is collected automatically in Payouts mode, and itch.io remits it quarterly via VAT MOSS in Ireland. In "Direct to you" mode the creator handles VAT — [itch.io: Payments](https://itch.io/docs/creators/payments)
- HTML5 ZIP limits: no more than **1,000 files** after extraction, **500 MB** total extracted, **200 MB** per file, and file paths of at most 240 characters. File names are case-sensitive UTF-8. The page states no limit for the ZIP itself. "Audio may be muted on some browsers when using auto-start." WAV files are gzip-compressed automatically by the CDN. A "Mobile Friendly" option exists — [itch.io: HTML5 docs](https://itch.io/docs/creators/html5)
- Paid browser games: community forum answers say a browser-playable build cannot be sold behind a paywall ("HTML5 games are free, with an optional donation"). The reason given is to protect purchases if an account is closed. I found no current official statement — [itch.io forum feature request (Mar 2022)](https://itch.io/t/1969316/feature-request-purchaseable-htlm5-games); [itch.io post](https://itch.io/post/1318843)
- Download keys exist ("a special URL that gives someone full access to download your game without having to buy it"), and a minimum price can be set, including 0 — [itch.io Creator FAQ](https://itch.io/docs/creators/faq)

### Inferences
- Song audio is loaded as separate instrument tracks (stems). That means many files: e.g., 30 songs × 5 stems plus charts is already about 150+ files, and lossless audio could approach the 500 MB limit. Packing stems per song, or using Ogg/Opus, keeps a browser build under the 1,000-file / 500 MB limits.
- Likely structure: a free browser demo of a few songs on itch.io (and as a Steam demo), with the paid full game as a downloadable build (Electron/Tauri) on itch.io and Steam.

### Gaps
- I found no official itch.io doc stating whether paid HTML5 builds are now supported. The forum evidence dates from 2021–2022.
- I did not research game jams as marketing (no sourced data gathered).

## Packaging the HTML/JS game for Steam (Electron vs Tauri vs NW.js; Steamworks; gamepad and audio latency; precedents)

### Takeaway
Electron with steamworks.js is the most travelled route and runs the same Chromium everywhere, which is good for Web Audio consistency. Tauri gives far smaller installers but uses each OS's own webview (WebKit on macOS, WebKitGTK on Linux), has no off-the-shelf Steamworks JS binding, and has reported overlay problems. CrossCode (NW.js) and the original Vampire Survivors (Phaser) show that HTML5 games can succeed on Steam.

### Cited Findings
- steamworks.js (npm) supports Electron and provides `electronEnableSteamOverlay()`. Its maintainers say it works only with Electron among desktop shells, and point Tauri users to steamworks-rs (the Rust crate it is built on) — [npm steamworks.js](https://www.npmjs.com/package/steamworks.js); [steamworks.js issue #71](https://www.github.com/ceifa/steamworks.js/issues/71)
- Tauri has no built-in Steamworks support. Developers link the Steamworks libraries in Rust and expose functions through Tauri commands — [GDevelop forum: Steam achievements with Tauri](https://forum.gdevelop.io/t/implementing-steam-achievements-with-tauri/73202)
- One user reports the Steam overlay works with Chromium-based apps (Electron, NW.js) but not with Tauri on WebView2. This is anecdotal — [WebView2Feedback discussion #4019](https://github.com/MicrosoftEdge/WebView2Feedback/discussions/4019)
- steamworks.js's last release was v0.22.0 (Sept 2025), and its overlay reportedly worked only on Windows. This claim comes from an author promoting a competing library (steamworks-ffi-node, which advertises an experimental native overlay for Electron on macOS, Windows and Linux) — [DEV: steamworks-ffi-node](https://dev.to/arty_prof/steamworks-ffi-node-a-steamworks-sdk-library-for-javascript-game-frameworks-15h1)
- Greenworks is in best-effort maintenance. Drawize shipped on Steam with Electron 16 + Greenworks — [Drawize blog](https://www.drawize.com/blog/tech-how-to-release-html5-game-on-steam); [electron-steam-notes](https://github.com/JamesMoulang/electron-steam-notes)
- Size: Tauri apps measured at about 3 MB "hello world" vs about 85 MB for Electron 34, and Linux installers at 17 MB (Tauri .deb) vs 207 MB (Electron). Figures vary by methodology — [DEV: Tauri vs Electron](https://dev.to/gethopp/tauri-vs-electron-performance-bundle-size-and-the-real-trade-offs-1el4); [Better Stack comparison](https://betterstack.com/community/guides/scaling-nodejs/tauri-vs-electron-vs-deno-vs-electrobun/)
- Tauri relies on the OS webview. WebView2, WKWebView and WebKitGTK do not implement web standards identically, and on Linux WebKitGTK brings issues across distros, GPUs and Wayland/X11. Electron avoids this by bundling Chromium — [Better Stack comparison](https://betterstack.com/community/guides/scaling-nodejs/tauri-vs-electron-vs-deno-vs-electrobun/); [HackerNoon: six months with Tauri](https://hackernoon.com/six-months-with-tauri-the-benefits-and-the-bill)
- Precedents: CrossCode shipped on Steam as an HTML5 game running in NW.js — [Drawize blog](https://www.drawize.com/blog/tech-how-to-release-html5-game-on-steam). Vampire Survivors was built in Phaser. Its tech director called the launch version "basically a browser game", and the studio moved to Unity in August 2023 for cross-platform support and performance. The Phaser build remains a beta branch on Steam — [Xbox Wire](https://news.xbox.com/en-us/2023/04/13/vampire-survivors-dlc-2-launch/); [GamingOnLinux](https://www.gamingonlinux.com/2023/07/vampire-survivors-switching-to-new-game-engine-on-august-17)

### Inferences
- For a rhythm game, timing consistency matters most: AudioContext latency and `outputLatency` behaviour. Electron's bundled Chromium gives one Web Audio implementation across Windows, macOS, Linux and Steam Deck. Tauri would mean testing Safari/WebKit audio on macOS and WebKitGTK on Linux/Deck. Electron's extra ~150–200 MB is small next to the song audio.
- Electron also leaves room for the later pipeline edition: a Node main process can spawn a bundled Python/ONNX sidecar.

### Gaps
- I found no measured Web Audio latency comparison across Electron, Tauri and NW.js, and no Steam Deck data.
- I did not research gamepad issues (Gamepad API vs Steam Input remapping in Electron).
- I did not check NW.js's current Steamworks support or its maintenance status in 2026.

## Packaging the Python + PyTorch pipeline in a consumer desktop app

### Takeaway
A PyInstaller bundle with CPU-only PyTorch usually lands between several hundred MB and a few GB. CUDA builds are much larger. Exporting Demucs to ONNX (community exports exist, including htdemucs_6s) and running it on ONNX Runtime is a viable way to cut size and speed up CPU inference. The official Demucs guidance is that CPU processing takes about 1.5× the track's duration.

### Cited Findings
- Demucs README: "With Demucs, processing time should be roughly equal to 1.5 times the duration of the track" on CPU. GPU use needs at least 3 GB VRAM, about 7 GB with default arguments. Hybrid Transformer models support a maximum segment of 7.8 s. `htdemucs_6s` adds piano and guitar, "piano source is not working great at the moment" — [adefossez/demucs README](https://github.com/adefossez/demucs/blob/main/README.md)
- The canonical repo moved: facebookresearch/demucs is **archived** (last push Apr 2024), and adefossez/demucs is maintained (last push Oct 2026) — GitHub API, [facebookresearch/demucs](https://github.com/facebookresearch/demucs), [adefossez/demucs](https://github.com/adefossez/demucs)
- ONNX: `torch.onnx.export` cannot handle the complex STFT. The demucs-onnx package works around this (opset 17, legacy exporter) and reports parity of about 1.6e-4. The author reports htdemucs taking about 1.6 s per 7.8 s segment on Apple M4 Pro CPU (real-time factor about 0.20), with ONNX Runtime 1.31× faster than PyTorch CPU. These are single-machine author benchmarks — [demucs-onnx (PyPI)](https://pypi.org/project/demucs-onnx/); [demucs-onnx docs](https://stemsplit.github.io/demucs-onnx/)
- A community ONNX export of the 6-stem model exists — [adowu/htdemucs-6s-onnx (HF)](https://huggingface.co/adowu/htdemucs-6s-onnx). Browser/WebGPU builds also exist — [monteslu/htdemucs-web-onnx](https://huggingface.co/monteslu/htdemucs-web-onnx)
- Some community model cards label the converted weights "MIT". This **contradicts** the Demucs README's own statement that the weight license is unclear (see the licensing section). Do not rely on third-party model cards — [StemSplitio/htdemucs-onnx](https://huggingface.co/StemSplitio/htdemucs-onnx)
- PyTorch size: a CPU-only torch 2.0 wheel is about 195 MB, vs about 620 MB for the default build and about 1.8 GB for the CUDA build — [PyTorch forum: Large CPU file size](https://discuss.pytorch.org/t/large-cpu-file-size/112709). Unpacked size is much larger than the wheel (a 184 MB wheel unpacked to 936 MB) — same thread. One Docker case study found a CPU-only build cut image size by about 78% — [Analytics India Mag](https://analyticsindiamag.com/ai-news/pytorch-configuration-change-reduces-docker-image-size-by-78). PyInstaller builds with PyTorch are reported at 2.6 GB (onefile, CUDA) to 4 GB dist folders — [PyInstaller discussion #8552](https://github.aipraa306.workers.dev/orgs/pyinstaller/discussions/8552); [PyTorch forum: 3 GB torch](https://discuss.pytorch.org/t/how-to-reduce-the-size-of-the-pytorch-package-after-using-pyinstaller-with-d-option-resulting-in-a-3gb-size-for-the-torch-file/194822). A handbook gives about 500 MB – 1.5 GB before tuning — [pydevtools PyInstaller](https://pydevtools.com/handbook/reference/pyinstaller.md)

### Inferences
- The local pipeline has several models (Demucs htdemucs_6s, Basic Pitch, ADTOF-pytorch, YourMT3, strum). With PyTorch CPU, librosa and their dependencies, a full embedded pipeline would plausibly add 1–3 GB to the download. Converting the models that can ship (see the license section) to ONNX and using onnxruntime instead of torch could cut this a lot. Basic Pitch already ships ONNX/TFLite/CoreML variants (not verified in this session).
- At about 1.5× track length on CPU for Demucs alone, a 4-minute song needs about 6 minutes for separation, before transcription. On Apple Silicon, ONNX/CoreML would be faster. Windows users without CUDA would see the slow path. Shipping a GPU-enabled torch to Windows inflates size heavily.

### Gaps
- I found no independent benchmark of full-song htdemucs_6s on typical Windows laptop CPUs.
- I found no data on Apple notarization or code-signing friction for embedded Python, or on Windows SmartScreen.
- I did not check whether YourMT3 or ADTOF-pytorch export cleanly to ONNX.

## Licenses of each component (exact names and URLs)

### Takeaway
Clean for a paid product: librosa (ISC), Basic Pitch code and model (Apache-2.0), strum code and weights (MIT), and the GeneralUser GS SoundFont (permissive custom license, commercial use explicitly allowed). Problems: **ADTOF is CC BY-NC-SA 4.0 (non-commercial)**. **Demucs weights have no clear license** (code is MIT, and the author says htdemucs_6s "likely" falls under CC BY-NC). **YourMT3 code on GitHub is GPL-3.0**, the HF checkpoints are tagged Apache-2.0, and it was trained partly on MAESTRO (CC BY-NC-SA). **ADTOF-pytorch has no license at all.** Charts generated offline and shipped as data are a different question from shipping the models. Even so, NC terms on weights make both risky without the rights holders' permission.

### Cited Findings
**Demucs (code + htdemucs_6s weights)**
- Code: **MIT License** — [adefossez/demucs LICENSE](https://github.com/adefossez/demucs/blob/main/LICENSE) (GitHub API: `MIT`). facebookresearch/demucs is also MIT and archived — [facebookresearch/demucs](https://github.com/facebookresearch/demucs)
- Weights, quoted from the README "License" section: "The license of the weights is not clear: MusDB contains some data that were only usable for research purpose... The 6 source variant of htdemucs was trained only on Meta internal dataset, which likely means CC-NC-BY license is applicable, as it was the case for all models released by FAIR. Do not write me to ask about it, I won't be able to clarify the situation further" — [adefossez/demucs README](https://github.com/adefossez/demucs/blob/main/README.md)

**Basic Pitch (Spotify)**
- Code and bundled model: **Apache License 2.0** — [spotify/basic-pitch](https://github.com/spotify/basic-pitch) (GitHub API: `Apache-2.0`; last push Nov 2025)
- The paper (Bittner et al., ICASSP 2022, arXiv 2203.09893) says the authors "only use public datasets for training and evaluation" — [arXiv 2203.09893](https://arxiv.org/abs/2203.09893). I could not extract the exact training-dataset list in this session.

**ADTOF (Mickaël Zehren) — original repo, model and dataset**
- Repo license file: **Creative Commons Attribution-NonCommercial-ShareAlike 4.0 International (CC BY-NC-SA 4.0)**. The README says "The content of this repository is licensed under a Creative Commons Attribution-NonCommercial-ShareAlike 4.0 International License" — [MZehren/ADTOF LICENSE](https://github.com/MZehren/ADTOF/blob/master/LICENSE); [README](https://github.com/MZehren/ADTOF/blob/master/README.md); [CC BY-NC-SA 4.0](http://creativecommons.org/licenses/by-nc-sa/4.0/)
- Dataset: 359 hours, "available upon request on Zenodo", built from community rhythm-game custom charts (e.g., from Rhythm Gaming World) converted to PhaseShift format. The README warns "we do not control any material, possibly copyrighted, linked there" — [MZehren/ADTOF README](https://github.com/MZehren/ADTOF/blob/master/README.md); [Zenodo 10.5281/zenodo.10084510](https://zenodo.org/doi/10.5281/zenodo.10084510)

**ADTOF-pytorch (Xavier Riley port)**
- **No license stated.** The GitHub API returns `license: null`, and the repo has no LICENSE file (contents: README, data, dev, examples, figs, pyproject.toml, requirements.txt, src). The vendored pyproject.toml has no license field. Its weights are converted "directly from the officially released weights" of ADTOF, so they derive from CC BY-NC-SA material — [xavriley/ADTOF-pytorch](https://github.com/xavriley/ADTOF-pytorch)

**YourMT3 / YourMT3+ (Minz Won/Chang et al., mimbres)**
- GitHub code: **GNU General Public License v3.0** (GitHub API: `GPL-3.0`; last push Nov 2024) — [mimbres/YourMT3](https://github.com/mimbres/YourMT3)
- Hugging Face checkpoints: tagged **apache-2.0**. The model card says only "We use this repository solely to host the model checkpoints of YourMT3+" — [huggingface.co/mimbres/YourMT3](https://huggingface.co/mimbres/YourMT3). The HF Space (the source of the project's `vendor/yourmt3`) is also tagged apache-2.0 — [HF Space mimbres/YourMT3](https://huggingface.co/spaces/mimbres/YourMT3)
- This GPL-3.0 (GitHub) vs Apache-2.0 (HF) mismatch is unresolved. The paper does not state a checkpoint license — [arXiv 2407.04822](https://arxiv.org/html/2407.04822v3)
- Training data per the YourMT3+ paper: Slakh, MusicNet-EM, GuitarSet, MIR-ST500, ENST-Drums, EGMD, **MAESTRO v3.0.0**, CMedia ("obtained directly from its author"), URMP, IDMT-SMT-Bass. Evaluation only: MusicNet ext. test, MAPS, RWC-Pop. The paper calls MIR-ST500 songs "licensed mix-tracks" — [arXiv 2407.04822v3](https://arxiv.org/html/2407.04822v3)
- MAESTRO: Google releases it under **Creative Commons Attribution Non-Commercial Share-Alike 4.0 (CC BY-NC-SA 4.0)** — [Magenta: MAESTRO](https://magenta.tensorflow.org/datasets/maestro)

**strum (opria123)**
- Code: **MIT** (pyproject `license = {text = "MIT"}`, "License :: OSI Approved :: MIT License") — [github.com/opria123/strum](https://github.com/opria123/strum). The GitHub API returned no data for the repo (it may be private, renamed or deleted). The vendored README also points to `github.com/oprialopez/strum`
- Weights: **MIT** (HF tag `license:mit`, last modified May 2026) — [huggingface.co/opria123/strum](https://huggingface.co/opria123/strum)
- The weights README says training data is "Clone Hero / YARG community charters" charts — vendored `strum-weights/README.md`; [HF opria123/strum](https://huggingface.co/opria123/strum)

**librosa**
- **ISC License** — [librosa/librosa LICENSE](https://github.com/librosa/librosa/blob/main/LICENSE.md) (GitHub API: `ISC`)

**GeneralUser GS SoundFont (S. Christian Collins), v2.0.3, "License v2.0"**
- "You may use GeneralUser GS without restriction for your own music creation, private or commercial... Please feel free to use it in your software projects, and to modify the SoundFont bank or its packaging." — [GeneralUser-GS documentation/LICENSE.txt](https://github.com/mrbumpy409/GeneralUser-GS/blob/main/documentation/LICENSE.txt)
- Caveat in the same file: the author "cannot be 100% sure where all of the samples originated", though "none of them came from commercially published SoundFont packages". He notes this "may concern you if you intend to use GeneralUser GS in a commercial software product", but says no complaint has been received since 2000. He asks that sites not hotlink his download files — [LICENSE.txt](https://github.com/mrbumpy409/GeneralUser-GS/blob/main/documentation/LICENSE.txt)
- The GitHub API reports no SPDX license (custom text) — [mrbumpy409/GeneralUser-GS](https://github.com/mrbumpy409/GeneralUser-GS)

### Inferences
- **Version 1 (pre-made charts, no pipeline):** the shipped product contains no model code or weights, only chart files and audio. Whether charts produced with NC-licensed models (ADTOF, possibly Demucs 6s and YourMT3 via MAESTRO) are restricted is legally unsettled. CC licenses govern the licensed material (code, weights), and ML outputs are generally not considered derivative works of the weights. Still, ADTOF's NC term arguably covers "use" in a commercial production workflow. The safest options: (a) make shipped charts with permissively licensed tools only (Basic Pitch, strum, librosa, hand editing), or (b) treat ML output as a draft that is substantially hand-edited, or (c) get written permission. This is an inference, not legal advice.
- **Version 2 (embedded pipeline):** shipping ADTOF or ADTOF-pytorch weights in a paid app conflicts with CC BY-NC-SA 4.0. ADTOF-pytorch has no license, so by default there is no permission to redistribute it at all. Shipping htdemucs_6s weights is risky because the author himself suggests CC BY-NC. If the GitHub GPL-3.0 applies to YourMT3's code, embedding it means GPL obligations for the linked Python component. The MAESTRO NC training data adds risk to its weights even with the HF Apache tag. Clean pieces to embed: Basic Pitch, strum (MIT), librosa, GeneralUser GS. Safe drum transcription would need strum's drum model (MIT) instead of ADTOF. Source separation would need a model with clearly commercial weights, or written permission from Meta. I did not research alternatives here.
- strum's MIT weights were trained on community Clone Hero/YARG charts of commercial songs. That copyright status is a separate, unresolved risk (the same situation as ADTOF's dataset). The MIT tag grants only what the licensor holds.

### Gaps
- I did not verify Basic Pitch's training datasets. If MAESTRO was included, the same NC-training-data question applies, though Spotify licenses the model Apache-2.0.
- I found no statement from Meta on a commercial license for Demucs weights, and no case law on whether NC-trained weights or outputs of NC models bind commercial users.
- The YourMT3 GitHub GPL-3.0 vs HF Apache-2.0 conflict could not be resolved. The author would need to be asked.
- The strum GitHub repo could not be reached via the API, so I could not confirm the LICENSE file on GitHub. Only pyproject and HF metadata were checked.
- I did not research Web Audio libraries; the game appears to use the native Web Audio API, so none are listed.

## Steam/itch.io policies on games with user-imported music

### Takeaway
I found no specific Valve or itch.io policy on games where players import their own music files. Steam's general rule bars shipping content the developer has no rights to. Common practice (osu!, 7th Beat, workshop rhythm games) is to share chart data rather than audio and to put rights responsibility on uploaders. Music in games on Steam is under active legal pressure (PRS lawsuit).

### Cited Findings
- No specific Valve policy found. A Steam Community developer-forum answer (informal) says letting players use their own music is fine "as long as the music itself could not be directly copied or shared to other users" — [Steam Community discussion](https://steamcommunity.com/discussions/forum/1/1644295067076321966)
- The UK Performing Right Society took legal action against Valve over distributing music in Steam games without a licence. Its position is that a license to use music in a game "does not constitute the right to distribute that music" to the public — [PC Gamer](https://www.pcgamer.com/games/notorious-uk-rights-group-launches-legal-action-against-valve-for-distributing-music-in-games-on-steam-without-a-license)
- osu! warns that beatmaps uploaded without permission are at risk of removal — [osu! wiki: Usage permissions](https://osu.ppy.sh/wiki/en/Usage_permissions). 7th Beat lets creators post levels using their own songs and may flag unknown uploaders — [7th Beat notion](https://7thbeat.notion.site/If-you-are-the-artist-a58454a1745b44218664d38e605fb1b6). A fan Workshop rhythm game allows uploads only of legally redistributable songs and relies on Steam DMCA — [Tied to the Beat FAQ](https://javilianes8.github.io/tied-to-the-beat-workshop/faq.html)

### Inferences
- The desktop pipeline version processes local files the user already owns, keeps stems on the user's machine, and has no sharing of audio. That fits the informal "no copying/sharing" line. Any chart-sharing feature should share chart data only, never stems or MP3s.
- The pre-made-chart edition needs licenses (or original/royalty-free music) for every song shipped. Charts of songs the developer has no rights to cannot ship.

### Gaps
- I found no official Steamworks documentation on user-imported music or audio-to-chart features.
- I found no itch.io content policy specific to this.
- I did not look up how existing Steam titles with this feature (Audiosurf, Beat Saber custom songs, etc.) word their store pages and EULAs.
