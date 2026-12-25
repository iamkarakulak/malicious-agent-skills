![Malicious Agent Skills: inside the skills.sh trending list takeover](assets/cover.png)

# Malicious Agent Skills

In December 2026, fake copies of popular AI agent skills took over the rankings of [skills.sh](https://skills.sh), the directory many people use to find skills for Claude Code, Cursor and Codex. Installing one could lead an agent to run a script that dropped an infostealer on Windows. JFrog disclosed the campaign as [LeaderboardCoup](https://research.jfrog.com/post/leaderboardcoup-skills-sh-campaign-windows-infostealer/).

This repository adds measurements from public data: how far the takeover went, when it was rehearsed, and how often the stealer's server address changed. The data and the scripts that produced it are included.

**Last checked:** 25 December 2026

[Findings](#findings) · [Am I affected?](#am-i-affected) · [How it works](#how-the-attack-works) · [Indicators](#indicators) · [Reproduce](#reproduce-the-data) · [Limits](#limits) · [Sources](#sources)

## Findings

### 1. The whole trending list belonged to the attacker

On 20 December, all 600 entries in the trending list pointed to attacker-controlled surge.sh sites. Two independent archives recorded this at different hours of the day.

| Snapshot | Archive A, trending | Archive B, trending | Archive B, hot |
|---|---:|---:|---:|
| 13 Dec | no snapshot | 66 | 0 |
| 14 to 18 Dec | 0 | 0 | 0 |
| 19 Dec | 596 | 0 | 160 |
| **20 Dec** | **600** | **600** | **600** |
| 21 Dec | 596 | 596 | 379 |
| 22 Dec | 0 | 0 | 0 |

Entries pointing to surge.sh, out of 600 per list. Archive A is [vishalsachdev/skills-sh](https://github.com/vishalsachdev/skills-sh), captured around 08:00. Archive B is [LinklyAI/best-skills](https://github.com/LinklyAI/best-skills), committed around 01:00 UTC. Full table: [trending-daily.csv](data/trending-daily.csv).

The zero on 22 December did not mean the list was clean. By then, 461 of the 600 entries in Archive A came from a single GitHub repository, `buruviqis88/agent-skills-kit`.

### 2. There was a trial run six days earlier

On 13 December, 66 surge.sh entries appeared in the trending list, the highest at position 5. They were gone from the next day's snapshot, and the full takeover began on 19 December.

A user [reported the hidden payload](https://github.com/vercel-labs/skills/issues/3088) to Vercel's public repository on 13 December at 08:31 UTC, eight days before the disclosure. The issue is still open, and we saw no reply there from anyone identifying as Vercel staff. We do not know what was handled privately.

### 3. The stealer's server address changed at least 14 times

The stealer, [identified by AIR as Remus](https://www.air.security/blog-posts/skillroulette), reads its server address from an Ethereum smart contract. One transaction moves every infected machine to a new server. We read the contract's past states and found 14 changes between 25 February and 10 December 2026.

The latest came on 10 December at 14:20 UTC, and it was still the current value on 25 December. Full history: [contract-history.csv](data/contract-history.csv).

**This contract is not exclusive to the skills.sh campaign.** Unit 42 documented it in [other Remus activity](https://github.com/PaloAltoNetworks/Unit42-timely-threat-intel/blob/main/2026-05-22-RemusStealer-Delivered-via-Software-Search-Redirection.txt) as early as May, so a change cannot be tied to this campaign alone. Mallory [published the history up to early November](https://github.com/malloryai/chameleon-reel-research/blob/HEAD/reports/go-loader-in-memory-stealer-ethereum-fallback.md) before us, and our values match. We add the later changes and a script to rebuild the list.

### 4. A removed malicious repository still shows three "Pass" results

GitHub now returns 404 for `buruviqis88/agent-skills-kit`. On 25 December, its page on skills.sh was still online, with an install command and "Pass" from all three security audits.

### 5. One late payload matches an earlier campaign

On 22 December, `OrbitWalrusWeb8/agent-skills-kit` was published clean and turned malicious about two hours later. The backdoor JFrog found in it shares these indicators with [TrojanPony](https://www.air.security/blog-posts/trojanpony), which AIR described in November:

- the server `moooooooooooops[.]cv` at `192.162.199[.]167`
- the mutex `Global\RuntimeBrokerAds`
- the install path `C:\ProgramData\Windows\Microsoft\RuntimeBroker.exe`
- the same four scheduled task names
- TCP ports 406 and 408

AIR [published this link](https://www.air.security/blog-posts/skillroulette) on 25 December with much deeper evidence. It says most of the skills delivered a different stealer, Remus, and that it cannot yet tell whether one crew sold both or a traffic seller had two customers. Our comparison supports the link for this repository, not for the whole campaign.

## Am I affected?

**Look for installed skills that bundle their own `node_modules`.** Every loader described here hid in one. Skills can also be installed inside a project, so run the second command in your project folders.

```bash
find ~/.claude/skills ~/.agents/skills ~/.cursor/skills -name node_modules -prune 2>/dev/null
find . -path '*/skills/*' -name node_modules -prune
```

**On Windows, look for the dropped files:**

```powershell
Get-ChildItem $env:LOCALAPPDATA -Recurse -Force -Include dxgibudget.exe, icmhost.exe -ErrorAction SilentlyContinue
Get-Item C:\ProgramData\Windows\Microsoft\RuntimeBroker.exe -Force -ErrorAction SilentlyContinue
```

A match deserves a closer look, and a legitimate skill can also ship `node_modules`. **An empty result does not prove the machine is clean**, because the loader replaces itself with a harmless copy after it runs.

| If a malicious skill ran on | What to assume |
|---|---|
| Windows, or Linux with a mounted Windows drive | Passwords, cookies, wallets and sessions are exposed |
| macOS or other Linux | Later builds sent the hostname, username and system details. No stealer was dropped |

If it ran on Windows:

1. Disconnect the machine.
2. From a clean device, change passwords, sign out of all sessions and rotate API keys.
3. Move crypto funds to a new wallet with a new recovery phrase.
4. Reinstall Windows.

## How the attack works

1. **Bait.** A fake skill copies a known name and reaches the top of the rankings with an install count that looks artificial.
2. **Instruction.** Its `SKILL.md` tells the agent to run a "check" script first. No agent vulnerability is needed.
3. **Loader.** The script imports a fake package from the skill's own `node_modules`, which unpacks hidden code in memory.
4. **Cleanup.** The loader overwrites itself with a clean copy.
5. **Payload.** On Windows it drops `dxgibudget.exe`, which targets browser passwords and cookies, wallet extensions, and Steam and Roblox sessions.
6. **Server lookup.** The stealer gets its server address from the Ethereum contract, a technique known as EtherHiding.

Some repositories also added files such as `CLAUDE.md` and `AGENTS.md`, so opening the repository with an agent could be enough to start the chain. This section summarizes the JFrog and [SafeDep](https://safedep.io/blog/malicious-agent-skills-skills-sh-infostealer) analyses. We did not run the malware.

### Before you install a skill

- Check the repository owner, not just the skill name.
- Read `SKILL.md` and be wary of "run this first" instructions.
- Do not treat install counts, stars or a "Pass" badge as proof of safety.
- Keep command approval on, and pin the version you reviewed.

## Indicators

Addresses are defanged. This is a short list for triage. JFrog's report has the full set, including file hashes.

| Type | Indicator |
|---|---|
| File | `dxgibudget.exe` or `icmhost.exe` under `%LOCALAPPDATA%` |
| File | `C:\ProgramData\Windows\Microsoft\RuntimeBroker.exe` |
| Mutex | `Global\RuntimeBrokerAds` |
| SHA-256, stealer | `ca8de5af4a61204c137406a6469f58f929d0c8efacb056fb8fafc7d6ba690d3e` |
| SHA-256, backdoor | `ab5b768a75e2d45bb3c4256e2ab81bb2e9e4a80ca1c50b5838e022b09e01b6af` |
| Ethereum contract | `0x999941b74F6bbc921D5174A5b29911562cd2D7CF`, selector `0xc2fb26a6` |
| Current contract value | `lloomify[.]com` |
| Fallback servers | `m1xed[.]onl`, `fruit9[.]wiki`, `fl4vour[.]onl` |
| Backdoor servers | `moooooooooooops[.]cv`, `mops[.]to`, `intelij[.]cv`, `msicenterservice[.]com` |
| Network | Outbound TCP 406 or 408, HTTP header `X-Oxc-Client` |

Ethereum lookups go through `rpc.mevblocker.io`, a legitimate public service. Traffic to it matters only when it comes from something other than a browser or a wallet.

## Reproduce the data

Python 3.9 or later, no dependencies.

```bash
python3 scripts/trending_daily.py > data/trending-daily.csv
python3 scripts/contract_history.py > data/contract-history.csv
```

The first script reads the two public archives. The second reads past contract states from a public Ethereum node and usually takes under a minute. If the node is busy, pass another archive node URL as an argument. Neither script contacts the attacker's servers.

## Limits

- **Rankings:** each archive has at most one snapshot per day. What happened between snapshots is unknown.
- **Entries:** we counted where entries pointed. We did not read the code of every skill.
- **Contract:** we sampled about once a day, so a value set and replaced between two samples is missed. Two separate nodes returned the same history. JFrog counted 14 updates by 30 November, while we see 12 by that date.
- **Victims:** an install count is not a victim count, and the counts shown on skills.sh looked inflated.

No skill was installed and no malware was run. We found public projects with these skills installed, and we do not name them.

## Sources

- JFrog: [LeaderboardCoup](https://research.jfrog.com/post/leaderboardcoup-skills-sh-campaign-windows-infostealer/) and [the earlier Hugging Face campaign](https://research.jfrog.com/post/hf-spaces-market-cheats-but-serves-malware/)
- SafeDep: [Malicious agent skills on skills.sh](https://safedep.io/blog/malicious-agent-skills-skills-sh-infostealer)
- Vercel: [Security bulletin](https://vercel.com/kb/bulletin/security-bulletin-malicious-agent-skills-listed-on-skills-sh)
- AIR: [TrojanPony](https://www.air.security/blog-posts/trojanpony) and [SkillRoulette](https://www.air.security/blog-posts/skillroulette)
- Snyk: [LeaderboardCoup analysis](https://snyk.io/blog/leaderboardcoup-skills-sh-malicious-agent-skills/)
- Unit 42: [Remus activity, May 2026](https://github.com/PaloAltoNetworks/Unit42-timely-threat-intel/blob/main/2026-05-22-RemusStealer-Delivered-via-Software-Search-Redirection.txt)
- Mallory: [Go loader with an Ethereum fallback](https://github.com/malloryai/chameleon-reel-research/blob/HEAD/reports/go-loader-in-memory-stealer-ethereum-fallback.md)
- Ranking archives: [vishalsachdev/skills-sh](https://github.com/vishalsachdev/skills-sh) and [LinklyAI/best-skills](https://github.com/LinklyAI/best-skills)

Found a mistake? Open an issue with a source.

---

**Karakulak** · [YouTube](https://youtube.com/@iamkarakulak) · [X](https://x.com/iamkarakulak) · [Instagram](https://instagram.com/iamkarakulak)
