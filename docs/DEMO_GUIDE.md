# How to Create Animated Product Demo GIFs/Videos

## For GitHub README (Animated GIFs)

### Option 1: Screen Recording → GIF (Best for GitHub)

**Tools (all free):**

| Tool | Platform | Best For |
|------|----------|----------|
| **LICEcap** | Windows/Mac | Simplest — records directly to GIF |
| **Kap** | Mac | Beautiful, lightweight, exports GIF/MP4 |
| **Peek** | Linux | Simple GIF recorder |
| **ScreenToGif** | Windows | Full editor + recording |
| **OBS Studio** | All | Record MP4, convert to GIF later |

**Workflow:**
1. Record screen interaction (30-60 seconds max)
2. Convert to GIF if needed: `ffmpeg -i demo.mp4 -vf "fps=12,scale=800:-1" demo.gif`
3. Optimize: `gifsicle -O3 --lossy=80 demo.gif -o demo-opt.gif`
4. Keep under 10MB for GitHub (or host on imgur/giphy)

### Option 2: VHS — Terminal GIF Generator (for CLI demos)
```bash
# https://github.com/charmbracelet/vhs
brew install vhs  # or go install github.com/charmbracelet/vhs@latest
```
Write a `.tape` script → renders beautiful terminal GIFs. Perfect for `pip install anvaya` demos.

### Option 3: Automated Browser Demo with Playwright
```bash
# Record browser interaction programmatically
npx playwright codegen http://localhost:8080 --save-storage=demo
# Then replay + record as video
```

---

## For LinkedIn (Animated Videos/Carousels)

LinkedIn doesn't support GIFs in posts (they autoplay muted). You need **MP4 videos** or **document carousels**.

### The LinkedIn Product Showcase Playbook

#### Type 1: Screen Recording with Voiceover (Most Common)
**Tools:**
- **Loom** (free plan) — record screen + face + voice, auto-generates captions
- **OBS Studio** (free) — screen record → edit in DaVinci Resolve
- **Tella.tv** (free plan) — screen recording with presenter bubble

**Format:** 1080x1080 (square) or 1920x1080 (landscape), under 10 minutes

#### Type 2: Animated Product Walkthrough (The Polished Look)
These are the slick ones you see from startups:

| Tool | Price | What It Does |
|------|-------|-------------|
| **Canva** | Free / $13/mo | Video templates, drag-and-drop, export MP4 |
| **Lottie / Rive** | Free | Programmatic animations (for devs) |
| **Motion** (Framer) | Free | Web-based animation tool |
| **Kapwing** | Free | Online video editor, add text overlays |
| **Animotica** | Free | Windows video editor |

**The formula that goes viral on LinkedIn:**
1. **Hook frame** (3 sec): Bold text — "Your notes can think for you."
2. **Problem** (5 sec): "I was spending $50/mo on 5 tools and still losing ideas"
3. **Demo** (20-30 sec): Screen recording of the actual product (dark theme = 🔥)
4. **Feature highlights** (15 sec): Quick cuts between graph view, morning brief, AI chat
5. **CTA** (3 sec): "Star on GitHub → link"

#### Type 3: Carousel Post (Highest Engagement on LinkedIn)
- Create 8-10 slides (1080x1350 PDF or images)
- Use **Canva** or **Figma** to design
- Upload as PDF document to LinkedIn

**Slide template:**
1. Hook: "I built an AI second brain. It's free."
2. Problem: "Every tool is either dumb storage or closed-source AI"
3. What it does (3-4 feature slides with screenshots)
4. Tech stack
5. Before/After comparison
6. "It's open source. Star on GitHub."

---

## Recommended Approach for Anvaya

### For GitHub README:
1. Start Anvaya locally
2. Record 4 short GIFs (5-10 sec each):
   - **Home dashboard** — stats cards, quick capture
   - **Notes page** — create a note, see type badges
   - **Graph view** — nodes floating, hover to see connections
   - **AI Chat** — ask a question, get answer with sources
3. Use `ffmpeg` to optimize, embed in README

### For LinkedIn Launch:
1. **Video post** (60-90 sec): screen record of the full flow with text overlays
2. **Carousel** (10 slides): feature-by-feature showcase with screenshots
3. Post text: personal story ("I was frustrated with...") + features + GitHub link

### For Hacker News:
- Plain text "Show HN" post — no media needed
- Link to GitHub repo
- Let the README sell it

---

## Quick Commands

```bash
# Record screen on Linux (your server)
ffmpeg -f x11grab -video_size 1920x1080 -i :99 -t 30 demo.mp4

# Convert MP4 to GIF (high quality, small size)
ffmpeg -i demo.mp4 -vf "fps=12,scale=800:-1:flags=lanczos,split[s0][s1];[s0]palettegen[p];[s1][p]paletteuse" demo.gif

# Optimize GIF size
gifsicle -O3 --lossy=80 --colors=128 demo.gif -o demo-small.gif

# Record terminal session as GIF (needs vhs installed)
echo 'Output demo.gif
Set FontSize 16
Set Width 1200
Set Height 600
Type "pip install anvaya"
Enter
Sleep 2
Type "anvaya"
Enter
Sleep 3' > demo.tape
vhs demo.tape
```
