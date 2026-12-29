// Shared by the customer page and the office page.
// shortcut: requests stay in this browser; a real site needs a small server that emails or texts the office.
const KEY = 'fernway-sample-requests';
const SPOTS = {
  valley: 'Water is coming in',
  chimney: 'Stain on the ceiling',
  shingles: 'Shingles missing or loose',
  gutter: 'Gutter overflowing',
  whole: 'I want a new roof',
  unsure: 'Not sure',
};
const WHEN = { now: 'Leaking now', month: 'This month', planning: 'Just planning' };
const hoursAgo = h => Date.now() - h * 3600e3;
const EXAMPLES = [
  { id: 2, at: hoursAgo(3), spot: 'shingles', when: 'month', name: 'Dana Example', phone: '916 555 0117', zip: '95630', photo: 'photos/example.jpg', called: false },
  { id: 1, at: hoursAgo(26), spot: 'whole', when: 'planning', name: 'Lee Example', phone: '916 555 0131', zip: '95825', called: true },
];
let memory = null; // used when the browser blocks storage
function loadRequests() {
  try { return JSON.parse(localStorage.getItem(KEY)) || memory || EXAMPLES; } catch { return memory || EXAMPLES; }
}
function saveRequests(list) {
  memory = list;
  try { localStorage.setItem(KEY, JSON.stringify(list)); return true; } catch { return false; }
}
// The customer's own photo, if there is one. Returns a list so callers can spread it.
function photoOf(r) {
  if (!/^(data:image\/jpeg;base64,|photos\/example\.jpg$)/.test(r.photo || '')) return [];
  const img = document.createElement('img');
  img.src = r.photo; img.alt = 'Photo from the customer';
  return [img];
}
