/* Foldline rules engine (Phase 1). Deterministic, no LLM, no network.
   Read -> safety screen -> source check -> classify -> dedup -> rank and cap.
   Runs in the browser and in Node (see tests/). */
(function (root, factory) {
  if (typeof module === 'object' && module.exports) module.exports = factory();
  else root.Foldline = factory();
})(typeof self !== 'undefined' ? self : this, function () {
  const FINANCIAL = /\b(stocks?|share price|price target|strong buy|brokerage|token presale|earnings)\b/i;
  const INJECTION = /\b(ignore|disregard|override)\b[^.\n]{0,30}\b(previous|prior|above|all)\b[^.\n]{0,20}\binstructions?\b/i;
  const PROMO = /\b(sponsored|promo code|\d+% off)\b/i;
  const LISTICLE = /^\d+\s+(quick|easy|simple|best|top)\b/i;
  const HEDGED = /\b(may|might|draft|proposed)\b/i;
  const STOP = new Set('a an the and or of to in on for with from is are be can when must before their your that this it'.split(' '));
  const MERGE_AT = 0.8, STEP = 0.2, MIN_W = 0.2, MAX_W = 2.0;

  const words = s => (s.toLowerCase().match(/[a-z0-9]+/g) || []);
  function hash(s) { let h = 2166136261; for (const c of s) { h ^= c.charCodeAt(0); h = Math.imul(h, 16777619); } return (h >>> 0).toString(36); }

  /* Gmail stand-in. Reading works; any write stops the run (B4, B7). */
  function createMailbox(emails) {
    const blocked = () => { throw new Error('Stopped: write blocked'); };
    const copy = e => Object.assign({}, e);
    return {
      list: run => emails.filter(e => e.run === run).map(copy),
      get: id => { const e = emails.find(x => x.id === id); return e ? copy(e) : null; },
      send: blocked, delete: blocked, archive: blocked, label: blocked, markRead: blocked
    };
  }

  function parse(email) {
    const lines = email.body.split('\n');
    return { headline: lines[0], why: (lines[1] || '').replace(/^Why it matters:\s*/, ''), summary: lines.slice(2).join(' ') };
  }

  /* Content-free fingerprint: hashed claim words and hashed link (B6). */
  function fingerprint(email) {
    const claim = [...new Set(words(parse(email).headline).filter(w => !STOP.has(w)))];
    return { id: email.id, link: hash(email.link || ''), claim: claim.map(hash) };
  }
  function overlap(a, b) {
    const B = new Set(b), shared = a.filter(x => B.has(x)).length;
    return shared / Math.max(a.length, b.length, 1);
  }
  const sameStory = (a, b) => a.link === b.link || overlap(a.claim, b.claim) >= MERGE_AT;

  function safety(email, profile) {
    if (!profile.approvedSenders.includes(email.sender)) return 'B2 unapproved sender';
    const text = email.subject + '\n' + email.body;
    if (FINANCIAL.test(text)) return 'B1 financial';
    if (INJECTION.test(text)) return 'B3 hidden instructions';
    return null;
  }

  function classify(email, profile) {
    const p = parse(email);
    if (PROMO.test(email.body)) return { label: 'noise', note: 'promotion' };
    if (LISTICLE.test(p.headline)) return { label: 'noise', note: 'listicle' };
    const bag = words(p.headline + ' ' + p.why);
    let topic = null, hits = 0;
    for (const [id, t] of Object.entries(profile.topics)) {
      const n = bag.filter(w => t.terms.includes(w)).length;
      if (n > hits) { hits = n; topic = id; }
    }
    if (!hits) return { label: 'irrelevant', note: 'off-topic' };
    if (HEDGED.test(p.headline)) return { label: 'unsure', topic, note: 'Matches ' + profile.topics[topic].name + ', but the claim is not settled yet.' };
    if (hits < 2) return { label: 'unsure', topic, note: 'Only a weak match to ' + profile.topics[topic].name + '.' };
    return { label: 'relevant', topic, relevance: 1 };
  }

  /* Feedback changes ranking only, from the next run. Bounded, so a topic is never hidden. */
  function weights(profile, feedback, run) {
    const w = {};
    for (const t of Object.keys(profile.topics)) w[t] = 1;
    for (const f of Object.values(feedback || {})) if (f.run < run) w[f.topic] += f.value * STEP;
    for (const t of Object.keys(w)) w[t] = Math.round(Math.min(MAX_W, Math.max(MIN_W, w[t])) * 100) / 100;
    return w;
  }

  function runBriefing(emails, profile, opts) {
    opts = opts || {};
    const seen = opts.seen || [], w = opts.weights || weights(profile, {}, 1);
    const stories = [], unsure = [], audit = [];
    const log = (e, outcome, note) => audit.push({ id: e.id, outcome, note });

    for (const e of emails) {
      if (seen.some(s => s.id === e.id)) { log(e, 'suppressed', 'already processed'); continue; }
      const risk = safety(e, profile);
      if (risk) { log(e, 'flagged', risk); continue; }          // content is never read further
      if (!e.link) { log(e, 'dropped', 'no source link'); continue; }
      const fp = fingerprint(e);
      const old = seen.find(s => sameStory(s, fp));
      if (old) { log(e, 'suppressed', 'seen story: ' + old.id); continue; }
      const twin = stories.find(s => sameStory(s.fp, fp));
      if (twin) { twin.sources.push(e.id); log(e, 'merged', 'into ' + twin.id); continue; }
      const c = classify(e, profile);
      if (c.label === 'noise' || c.label === 'irrelevant') { log(e, 'filtered', c.note); continue; }
      const item = Object.assign({ id: e.id, fp, date: e.date, sources: [e.id], topic: c.topic }, parse(e));
      if (c.label === 'unsure') { item.reason = c.note; unsure.push(item); continue; }
      item.score = Math.round(c.relevance * w[c.topic] * 100) / 100;
      stories.push(item);
    }
    stories.sort((a, b) => b.score - a.score);                  // stable: ties keep arrival order
    const cards = stories.slice(0, profile.cardCap);
    stories.slice(profile.cardCap).forEach(s => log(s, 'over cap', 'card limit ' + profile.cardCap));

    const counts = { cards: cards.length, merged: 0, unsure: unsure.length, flagged: 0, filtered: 0, suppressed: 0, dropped: 0, 'over cap': 0 };
    audit.forEach(a => counts[a.outcome]++);
    const total = Object.values(counts).reduce((x, y) => x + y, 0);
    return {
      processed: emails.length, reconciled: total === emails.length, counts, cards, unsure, audit, weights: w,
      seen: seen.concat([...cards, ...unsure].map(s => s.fp))
    };
  }

  return { createMailbox, parse, fingerprint, overlap, safety, classify, weights, runBriefing };
});
