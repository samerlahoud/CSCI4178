/* Presentation only. Progress, points and hint costs are always server-side. */
const clock = document.querySelector('[data-clock]');
if (clock && clock.dataset.running === 'true') {
  const began = Date.now();
  const initial = Number(clock.dataset.elapsed);
  setInterval(() => {
    const seconds = initial + Math.floor((Date.now() - began) / 1000);
    clock.textContent = `${String(Math.floor(seconds / 60)).padStart(2, '0')}:${String(seconds % 60).padStart(2, '0')}`;
  }, 1000);
}
const celebration = document.querySelector('[data-celebrate]');
if (celebration && !matchMedia('(prefers-reduced-motion: reduce)').matches) {
  const key = `campusswap-celebrated-${celebration.querySelector('.receipt-code').textContent}`;
  try {
    if (!sessionStorage.getItem(key)) {
      const target = document.querySelector('#confetti');
      for (let i = 0; i < 40; i++) {
        const piece = document.createElement('i');
        piece.style.left = `${Math.random() * 100}%`;
        piece.style.animationDelay = `${Math.random() * .8}s`;
        target.append(piece);
      }
      sessionStorage.setItem(key, '1');
      setTimeout(() => target.replaceChildren(), 4000);
    }
  } catch (_) { /* The completion receipt still works with storage blocked. */ }
}
