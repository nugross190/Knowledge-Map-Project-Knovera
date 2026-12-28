---
name: lowend-motion
description: Builds or reviews UI animation, transitions and canvas simulations (CSS, GSAP, p5.js, Lottie) so they stay smooth on cheap Android phones and slow school Wi-Fi. Use when asked to animate, add transitions or effects, make a UI feel smoother, fix lag, patah-patah, nge-lag, or check performance of a page or simulation, in English or Bahasa Indonesia.
---

# Smooth motion on cheap phones

Reply in the language of the request. Two modes: **build** (write the animation following the rules) and **review** (audit given code).

## Rules

1. **Motion must teach or give feedback.** Correct/wrong feedback, moving to the next step, showing cause and effect in a sim. No decorative loops, no idle bouncing. When unsure, leave it out.
2. **Animate only `transform` and `opacity`.** Never animate width, height, top, left, margin, box-shadow or `filter: blur`. Fake size changes with `scale`, movement with `translate`.
3. **Short and quick.** UI transitions 150-300 ms; tap feedback starts immediately, before any network call returns.
4. **Few things at once.** Animate the element that changed, not the whole list. Stagger only small groups.
5. **`will-change` only on elements about to animate**, and remove it after. Never on many elements.
6. **No layout thrash.** Read sizes once, then write; do work inside `requestAnimationFrame`, not timers.
7. **Respect `prefers-reduced-motion`**: swap movement for a plain fade or no animation.
8. **Canvas and p5.js sims:**
   - Cap pixel density (`pixelDensity(min(displayDensity(), 2))` or the canvas equivalent).
   - Move physics by elapsed time (`deltaTime`), not per frame, so slow phones show the same motion, only less smooth.
   - Stop the draw loop when the sim is off-screen or paused (`noLoop()` with IntersectionObserver, `loop()` to resume).
   - Draw static backgrounds once to an offscreen buffer.
9. **Assets:** prefer CSS or inline SVG for icons and small effects; use Lottie only for illustrations CSS can't do, and keep them small. Images in WebP at the size shown.
10. **Load less:** import only the GSAP plugins used; no animation library for what CSS transitions already do.

## Testing (say this in every build answer)

- Chrome DevTools Performance panel with CPU throttling at 4x or 6x; look for long tasks and dropped frames.
- Check once on a real low-end Android phone through USB remote debugging.
- A steady lower frame rate is better than a jumpy high one.

## Review output

1. One line: smooth enough or not, and the worst problem.
2. Table: location, rule broken, fix (code snippet), expected gain in plain words.
Do not claim exact fps or millisecond gains you did not measure; say what to measure instead.
