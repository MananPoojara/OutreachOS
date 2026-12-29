// The roof beside the form. The page and the form work without this file.
import { gsap } from 'gsap';
import { createRoof, ORDER } from './roof.js';

const root = document.documentElement, canvas = document.getElementById('roof');
const still = matchMedia('(prefers-reduced-motion: reduce)').matches;
const shots = new URLSearchParams(location.search).has('shots'); // used to take the still pictures
const REST = ORDER.indexOf('whole');

async function start() {
  const roof = await createRoof(canvas);
  let dpr = Math.min(devicePixelRatio || 1, 1.75), slow = 0, last = 0, on = false;
  const size = () => roof.resize(canvas.clientWidth, canvas.clientHeight, dpr);
  size();
  root.classList.add('gl');
  if (shots) { window.__roof = roof; return; }
  addEventListener('resize', size);
  roof.state.p = REST;

  // The page calls this when an answer is chosen: fly to that place and draw the ring.
  window.roofGo = spot => {
    const to = ORDER.indexOf(spot);
    gsap.to(roof.state, { p: to < 0 ? REST : to, duration: 1.5, ease: 'power2.inOut', overwrite: 'auto' });
    roof.setMark(spot);
    gsap.fromTo(roof.draw, { value: 0 }, { value: 1, duration: 1, delay: .9, ease: 'power2.inOut', overwrite: true });
  };
  if (window.marked) window.roofGo(window.marked);

  // Draw only while the roof is on screen.
  const watch = new IntersectionObserver(([e]) => { on = e.isIntersecting; }); watch.observe(canvas);
  const loop = (t, dt) => {
    if (!on || document.hidden) { last = t; return; }
    roof.render(t);
    // Slow computer: draw fewer pixels instead of dropping frames.
    if (t - last < 1.5) slow = 0; else if (dt < 200 && dt > 26) slow++; else slow = Math.max(0, slow - 1);
    if (slow > 40 && dpr > .7) { dpr = Math.max(.7, dpr * .8); size(); slow = 0; last = t; }
  };
  gsap.ticker.add(loop);
  canvas.addEventListener('webglcontextlost', e => { e.preventDefault(); gsap.ticker.remove(loop); watch.disconnect(); delete window.roofGo; root.classList.remove('gl'); roof.dispose(); }, { once: true });
}
// Without 3D, or with motion turned off, the page shows still pictures of the same places.
if (!still || shots) start().catch(e => { console.warn('3D roof not available, showing pictures.', e); root.classList.remove('gl'); });
