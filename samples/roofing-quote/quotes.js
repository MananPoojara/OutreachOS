// Shared by the customer page and the office page.
// shortcut: requests stay in this browser; a real site needs a small server that emails or texts the office.
const KEY = 'fernway-sample-requests';
const SPOTS = {
  chimney: 'Loose metal at the chimney',
  shingles: 'Missing shingles',
  valley: 'Leak where two slopes meet',
  gutter: 'Blocked gutter',
  whole: 'The whole roof',
  unsure: 'Not sure',
};
const WHEN = { now: 'Leaking now', month: 'This month', planning: 'Just planning' };
const hoursAgo = h => Date.now() - h * 3600e3;
const EXAMPLES = [
  { id: 2, at: hoursAgo(3), spot: 'valley', when: 'month', name: 'Dana Example', phone: '916 555 0117', zip: '95630', called: false },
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
// The picture the office sees: the roof with the customer's mark on it.
function spotPicture(spot) {
  const img = document.createElement('img');
  img.src = `shots/mark-${Object.hasOwn(SPOTS, spot) ? spot : 'unsure'}.jpg`;
  img.alt = ''; img.width = 640; img.height = 480;
  return img;
}
