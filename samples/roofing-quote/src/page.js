// Scroll, headings and the roof. The page and the form work without this file.
import { gsap } from 'gsap';
import { ScrollTrigger } from 'gsap/ScrollTrigger';
import Lenis from 'lenis';
import { createRoof, ORDER } from './roof.js';

gsap.registerPlugin(ScrollTrigger);
const root = document.documentElement, canvas = document.getElementById('roof');
const still = matchMedia('(prefers-reduced-motion: reduce)').matches;
const shots = new URLSearchParams(location.search).has('shots'); // used to take the still pictures

function words(el) {
  const text = el.textContent;
  const hidden = document.createElement('span'); hidden.className = 'sr'; hidden.textContent = text;
  const show = document.createElement('span'); show.setAttribute('aria-hidden', 'true');
  show.innerHTML = text.split(' ').map(() => '<span class="w"><i></i></span>').join(' ');
  show.querySelectorAll('i').forEach((n, i) => { n.textContent = text.split(' ')[i]; });
  el.replaceChildren(hidden, show);
  return show.querySelectorAll('i');
}

async function start() {
  const roof = await createRoof(canvas);
  let dpr = Math.min(devicePixelRatio || 1, 1.75), slow = 0, last = 0, on = true;
  const size = () => roof.resize(canvas.clientWidth, canvas.clientHeight, dpr);
  size();
  root.classList.add('gl');
  if (shots) { window.__roof = roof; return; }
  addEventListener('resize', size);

  const lenis = new Lenis({ lerp: .1, anchors: { offset: innerWidth > 760 ? -36 : 0 } });
  lenis.on('scroll', ScrollTrigger.update);
  gsap.ticker.lagSmoothing(0);

  // Each section owns one camera stop. The camera rests while its text is on screen.
  const stops = ORDER.map(n => document.querySelector(`[data-view="${n}"]`));
  const aim = gsap.quickTo(roof.state, 'p', { duration: .7, ease: 'power3.out' });
  const place = () => {
    const y = scrollY + innerHeight / 2;
    let p = 0;
    for (let i = 0; i < stops.length - 1; i++) {
      const edge = stops[i + 1].offsetTop, reach = innerHeight * .5;
      p += gsap.utils.clamp(0, 1, (y - edge + reach) / (reach * 2));
    }
    aim(p);
  };
  ScrollTrigger.create({ start: 0, end: 'max', onUpdate: place, onRefresh: place });

  if (matchMedia('(pointer:fine)').matches) {
    const mx = gsap.quickTo(roof.state, 'x', { duration: 1.2 }), my = gsap.quickTo(roof.state, 'y', { duration: 1.2 });
    addEventListener('pointermove', e => { mx(e.clientX / innerWidth * 2 - 1); my(e.clientY / innerHeight * 2 - 1); }, { passive: true });
    document.addEventListener('pointerleave', () => { mx(0); my(0); });
  }

  // Marking: the page calls these.
  window.roofMark = spot => { roof.setMark(spot); gsap.fromTo(roof.draw, { value: 0 }, { value: 1, duration: 1.1, ease: 'power2.inOut', overwrite: true }); };
  window.roofNearest = (x, y) => roof.nearest(x, y);
  if (window.marked) window.roofMark(window.marked);

  gsap.fromTo(roof.state, { near: 1 }, { near: 0, duration: 2.8, ease: 'power3.inOut' });
  const hero = document.querySelector('[data-view=hero]');
  gsap.timeline({ defaults: { ease: 'power4.out' } })
    .from(words(hero.querySelector('h1')), { yPercent: 105, duration: 1.1, stagger: .07 })
    .from(hero.querySelectorAll('.lead, .go'), { y: 18, opacity: .01, duration: .8, stagger: .1 }, .45);
  document.querySelectorAll('main h2[data-words]').forEach(el => gsap.from(words(el), { yPercent: 105, duration: .9, stagger: .05, ease: 'power4.out', scrollTrigger: { trigger: el, start: 'top 86%' } }));

  const cover = document.querySelector('.after');
  new IntersectionObserver(([e]) => { on = e.boundingClientRect.top > 0 || !e.isIntersecting && e.boundingClientRect.bottom > 0; }, { threshold: [0, .5, 1] }).observe(cover);
  const loop = (t, dt) => {
    lenis.raf(t * 1000);
    if (!on || document.hidden) return;
    roof.render(t);
    // Slow computer: draw fewer pixels instead of dropping frames.
    if (t - last < 1.5) slow = 0; else if (dt < 200 && dt > 26) slow++; else slow = Math.max(0, slow - 1);
    if (slow > 40 && dpr > .7) { dpr = Math.max(.7, dpr * .8); size(); slow = 0; last = t; }
  };
  gsap.ticker.add(loop);
  const stop = () => { gsap.ticker.remove(loop); lenis.destroy(); root.classList.remove('gl'); roof.dispose(); };
  canvas.addEventListener('webglcontextlost', e => { e.preventDefault(); stop(); }, { once: true });
  document.fonts?.ready.then(() => ScrollTrigger.refresh());
}
// Say why it is not moving, instead of looking like a flat picture.
const note = document.getElementById('note');
const go = () => start().catch(e => { console.warn('3D roof not available, showing pictures.', e); root.classList.remove('gl'); note.textContent = 'This browser cannot show 3D, so these are pictures.'; });
if (!still || shots) go();
else {
  const b = document.createElement('button'); b.textContent = 'Play the rain'; b.onclick = () => { note.textContent = ''; go(); };
  note.append('Motion is turned off on this device. ', b);
}
