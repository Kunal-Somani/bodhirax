# Phaos — Launch & Growth Plan

> Document 7 of 8. How a finished V1 becomes a repo with 1,000+ stars. Stars are earned through a specific, repeatable sequence — not luck.

---

## 1. The honest mechanics of GitHub stars

Stars come from a combination, not from quality alone:
1. A sharp, nameable pain that a definable group hits often.
2. A 10-second "wow" — a GIF that explains the value before anyone reads a word.
3. Self-hostable and free — the open-source crowd stars what they can run without a credit card.
4. A clear wedge against incumbents — "like X but Y."
5. Being developer-adjacent — devs are the ones who star.

Phaos is built to hit all five. The launch plan turns that into actual stars.

## 2. Pre-launch checklist (do not launch without these)

The single biggest determinant of a launch's success is the README and the demo GIF. Get these right before posting anywhere.

- [ ] **A 30-60 second demo GIF** at the top of the README: paste two prompt versions → run against a dataset → watch the comparison view light up with improved/regressed cases. It must be understandable on mute, with no narration needed.
- [ ] **The five-minute quickstart works** on a clean machine: clone, one command up, load an example, run an eval with Ollama (zero keys). Test this on a friend's machine.
- [ ] **README is tight and professional** (see Doc 8). Mermaid architecture graph. No marketing fluff.
- [ ] **A live demo or a hosted playground** if feasible — even a read-only one — lowers the barrier to "get it."
- [ ] **Example datasets included** so the first run needs zero writing.
- [ ] **A clear comparison** to Promptfoo/DeepEval in the README ("Why Phaos?") that's fair, not dismissive.
- [ ] **LICENSE (MIT or Apache 2.0), CONTRIBUTING.md, SECURITY.md** present.
- [ ] **Issues enabled, a few "good first issue" tickets** seeded so contributors have an on-ramp.

## 3. Launch sequence (the two weeks that matter)

Order matters. Each channel feeds the next.

**Day 0 — Show HN**
Post on Hacker News, Tuesday–Thursday, 9–11am EST. Title:
```
Show HN: Phaos – local-first, visual LLM eval studio (free, runs on your machine)
```
Body: three sentences. What it does, why you built it (the manual-spot-checking pain), links to repo + demo. No pitch. HN punishes marketing language. Respond to every comment fast and substantively — engagement keeps you on the front page. Front page = 50-150 stars in a day.

**Day 0-1 — Reddit**
Post to r/LocalLLaMA (perfect audience — they care about local + free), then r/MachineLearning (use "[P]" project tag), then r/devtools. Different title per subreddit. Space them a day apart. r/LocalLLaMA is your highest-value target because local-first is exactly their value system.

**Day 2 — Dev.to / Hashnode technical article**
Write "Why I built a local-first alternative to Promptfoo" — the engineering story: the orchestrator, the bias-handling in LLM-judge, the bootstrap confidence intervals. Technical depth attracts the developers who star and contribute. Cross-post to your own blog if you have one.

**Day 3-4 — Product Hunt**
Schedule a Tuesday/Wednesday launch, 9am PST. Prepare a tagline, 3 UI screenshots, the demo GIF. Line up 5-10 people to upvote at launch (normal and expected on PH). PH reaches the non-engineer builders in your "for everyone" audience.

**Week 1 — Communities**
Post in: the LocalLLaMA Discord, the Ollama Discord, relevant Slack communities (MLOps, LLM dev), and any "awesome-llm-tools" lists (open a PR to add Phaos). These awesome-lists are a slow, compounding star source.

**Ongoing — be alive**
Respond to every issue and PR within a day. A repo that feels maintained gets starred and shared; a dead one doesn't. The difference between 100 and 1,000 stars is largely responsiveness over the first two months.

## 4. The content flywheel (weeks 2-12)

- Publish short posts on specific features: "How Phaos handles LLM-judge bias", "Bootstrap confidence intervals for prompt eval", "Comparing 5 local models on the same task with Phaos." Each is a reason for someone to share the repo.
- When someone files an interesting use case in an issue, write it up as an example and credit them.
- Post comparison results: "I ran the same 50 prompts across Llama, Qwen, and Mistral locally — here's what Phaos showed." Concrete results spread.

## 5. Metrics to watch

- Stars per day (is a channel working?)
- Issues opened (real usage signal — more valuable than stars)
- PRs from strangers (the strongest signal of a healthy project)
- Forks (people building on it)

Optimize for *use*, not vanity. A repo with 300 stars and 40 contributors beats one with 2,000 stars and zero engagement, both for the world and for your interviews.

## 6. The naming decision

You have "Phaos" used across projects. Before launch, pick a distinct, memorable, available name:
- Check the name is free on GitHub, npm/PyPI, and as a .com or .dev domain.
- Short, pronounceable, not easily confused with an existing tool.
- Avoid "AI", "GPT", "LLM" in the name — dates the project and crowds with thousands of others.
- A real word or a coined one with a clean ring beats a descriptive mouthful.

Decide this early — it's painful to rename after launch.

## 7. The interview narrative this builds

Once launched and used, you can say: "I built and shipped an open-source LLM evaluation studio. It's local-first — runs on your machine, your keys and data never leave it. It has N stars and M contributors. The hard part was the concurrent eval orchestrator handling rate-limited providers, and the eval methodology — tiered metrics, LLM-judge bias mitigation, and bootstrap confidence intervals so users don't chase statistical noise."

That is a senior-level story backed by a real artifact people use. It's the difference between "I did a project" and "I shipped something the market adopted."
